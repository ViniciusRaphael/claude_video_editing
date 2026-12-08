# Uso: python servidor.py [--porta 8765] [--sem-navegador] [--projeto _modelo]
# Serve a pasta vinicius_tec em http://127.0.0.1:<porta>/ e abre o visualizador.
# Suporta Range (necessario para avancar/voltar no video) e grava a validacao do visualizador.
import argparse, functools, json, os, re, sys, webbrowser
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQUIVOS_GRAVAVEIS = {"validacao.json", "legenda/estilo.json", "timeline.json"}
PROJETO_OK = re.compile(r"^[A-Za-z0-9_\-]+$")
CHUNK = 256 * 1024

def listar_projetos():
    """Pastas de video (com timeline.json), da mais antiga para a mais recente; o _template nao e um video."""
    nomes = [d for d in os.listdir(RAIZ) if d != "_template" and os.path.isfile(os.path.join(RAIZ, d, "timeline.json"))]
    return sorted(nomes, key=lambda d: os.path.getmtime(os.path.join(RAIZ, d, "timeline.json")))

class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Accept-Ranges", "bytes")
        if self.path.split("?")[0].endswith((".json", ".srt", ".html", ".js")):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        pass

    def _json(self, status, obj):
        corpo = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/api/projetos":
            return self._json(HTTPStatus.OK, listar_projetos())
        caminho = self.translate_path(url.path)
        faixa = self.headers.get("Range")
        if faixa and os.path.isfile(caminho):
            m = re.match(r"bytes=(\d*)-(\d*)$", faixa.strip())
            if m:
                tamanho = os.path.getsize(caminho)
                ini = int(m.group(1)) if m.group(1) else max(0, tamanho - int(m.group(2) or 0))
                fim = int(m.group(2)) if m.group(1) and m.group(2) else tamanho - 1
                fim = min(fim, tamanho - 1)
                if ini > fim or ini >= tamanho:
                    self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                    self.send_header("Content-Range", f"bytes */{tamanho}")
                    self.end_headers()
                    return
                self.send_response(HTTPStatus.PARTIAL_CONTENT)
                self.send_header("Content-Type", self.guess_type(caminho))
                self.send_header("Content-Range", f"bytes {ini}-{fim}/{tamanho}")
                self.send_header("Content-Length", str(fim - ini + 1))
                self.end_headers()
                try:
                    with open(caminho, "rb") as f:
                        f.seek(ini)
                        restante = fim - ini + 1
                        while restante > 0:
                            dados = f.read(min(CHUNK, restante))
                            if not dados:
                                break
                            self.wfile.write(dados)
                            restante -= len(dados)
                except (BrokenPipeError, ConnectionResetError):
                    pass
                return
        return super().do_GET()

    def do_POST(self):
        url = urlparse(self.path)
        if url.path != "/api/salvar":
            return self._json(HTTPStatus.NOT_FOUND, {"ok": False, "erro": "rota desconhecida"})
        q = parse_qs(url.query)
        projeto = (q.get("projeto") or [""])[0]
        arquivo = (q.get("arquivo") or [""])[0]
        if not PROJETO_OK.match(projeto) or arquivo not in ARQUIVOS_GRAVAVEIS:
            return self._json(HTTPStatus.BAD_REQUEST, {"ok": False, "erro": "projeto ou arquivo invalido"})
        pasta = os.path.join(RAIZ, projeto)
        if not os.path.isdir(pasta):
            return self._json(HTTPStatus.NOT_FOUND, {"ok": False, "erro": "projeto nao existe"})
        try:
            tam = int(self.headers.get("Content-Length", "0"))
            dados = json.loads(self.rfile.read(tam).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return self._json(HTTPStatus.BAD_REQUEST, {"ok": False, "erro": "JSON invalido"})
        destino = os.path.join(pasta, *arquivo.split("/"))
        with open(destino, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
            f.write("\n")
        return self._json(HTTPStatus.OK, {"ok": True})

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--porta", type=int, default=8765)
    ap.add_argument("--sem-navegador", action="store_true")
    ap.add_argument("--projeto", default="", help="nome da pasta do video (padrao: o mais recente)")
    a = ap.parse_args()
    if not a.projeto:
        projetos = listar_projetos()
        a.projeto = projetos[-1] if projetos else ""
    handler = functools.partial(Handler, directory=RAIZ)
    srv = ThreadingHTTPServer(("127.0.0.1", a.porta), handler)
    url = f"http://127.0.0.1:{a.porta}/viewer/?projeto={a.projeto}"
    print("Visualizador em", url, "(Ctrl+C para encerrar)", flush=True)
    if not a.sem_navegador:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass

if __name__ == "__main__":
    main()
