# Uso: python novo_video.py <nome_do_video> [video_bruto.mp4] [--titulo "Titulo do video"]
# Cria vinicius_tec/<nome_do_video>/ a partir de vinicius_tec/_template/ e, se for informado,
# copia o video bruto para <nome_do_video>/video/<nome_do_video>.mp4.
# O nome so pode ter letras, numeros, _ e - (o visualizador usa o nome na URL).
import argparse, json, os, re, shutil, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # .../vinicius_tec

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("nome")
    ap.add_argument("video", nargs="?", help="video bruto (sera copiado para video/<nome>.mp4)")
    ap.add_argument("--titulo", help="titulo exibido no visualizador (padrao: o nome com espacos)")
    ap.add_argument("--completar", action="store_true",
                    help="a pasta do video ja existe (ex.: so com o bruto em video/): copia do _template apenas o que falta")
    a = ap.parse_args()

    if not re.match(r"^[A-Za-z0-9_\-]+$", a.nome):
        sys.exit("Nome invalido: use so letras, numeros, _ e - (sem espacos nem acentos).")
    modelo, destino = os.path.join(RAIZ, "_template"), os.path.join(RAIZ, a.nome)
    if not os.path.isdir(modelo):
        sys.exit("Pasta _template nao encontrada em " + RAIZ)
    if os.path.exists(destino) and not a.completar:
        sys.exit("Ja existe: " + destino + " (use --completar para preencher so o que falta)")
    if a.completar and not os.path.isdir(destino):
        sys.exit("Com --completar a pasta precisa existir: " + destino)
    if a.video and not os.path.isfile(a.video):
        sys.exit("Video nao encontrado: " + a.video)

    if a.completar:
        shutil.copytree(modelo, destino, dirs_exist_ok=True,
                        ignore=lambda d, nomes: [n for n in nomes if os.path.exists(os.path.join(destino, os.path.relpath(os.path.join(d, n), modelo)))
                                                 and os.path.isfile(os.path.join(d, n))])
    else:
        shutil.copytree(modelo, destino)
    titulo = a.titulo or a.nome.replace("_", " ").replace("-", " ").capitalize()
    caminho = os.path.join(destino, "timeline.json")
    tl = json.load(open(caminho, encoding="utf-8"))
    tl["titulo"] = titulo
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(tl, f, ensure_ascii=False, indent=2); f.write("\n")
    readme = os.path.join(destino, "README.md")
    txt = open(readme, encoding="utf-8").read().replace("# <Nome do vídeo>", "# " + titulo, 1)
    open(readme, "w", encoding="utf-8").write(txt)
    if a.video:
        shutil.copy2(a.video, os.path.join(destino, "video", a.nome + ".mp4"))
        print("video copiado para video/%s.mp4" % a.nome)
    print("Projeto criado:", destino)
    print("Proximo passo (cerca de 12 min para 15 min de video):")
    print("  .venv\\Scripts\\python.exe vinicius_tec\\recursos\\scripts_tratamento_video\\preparar_video.py vinicius_tec\\" + a.nome)

if __name__ == "__main__":
    main()
