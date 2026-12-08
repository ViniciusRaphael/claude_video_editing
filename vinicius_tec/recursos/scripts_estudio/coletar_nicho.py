#!/usr/bin/env python
"""Coleta um corpus público do nicho SEM API do Google (yt-dlp, só metadados + miniaturas pequenas).

Etapas (com cache em dados_nicho/corpus.jsonl; reexecutar continua de onde parou):
  1. busca por termos (ytsearch)           -> canais candidatos
  2. últimos N uploads de cada canal       -> views de cada vídeo (linha de base do canal)
  3. miniaturas mqdefault (320x180) de uma amostra -> dados_nicho/thumbs/<id>.jpg

Alvo de engajamento: razão = views / mediana(views dos outros uploads do canal). Controla tamanho do canal.
Uso: python coletar_nicho.py [--termos "a;b"] [--por-termo 15] [--uploads 25] [--max-thumbs 400] [--pausa 2.5]
"""
import argparse, json, os, subprocess, sys, time, urllib.request

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dados_nicho")
YT = os.path.join(os.path.dirname(sys.executable), "yt-dlp.exe") if os.name == "nt" else "yt-dlp"
TERMOS = ["inteligência artificial carreira", "IA produtividade", "como usar ChatGPT", "agentes de IA",
          "ferramentas de IA para trabalhar", "tecnologia e inovação", "automação com IA", "programação com IA"]


def flat(url, n, pausa):
    for tent in range(4):
        p = subprocess.run([YT, "--flat-playlist", "--dump-json", "--playlist-end", str(n), url],
                           capture_output=True, text=True, encoding="utf-8", errors="ignore")
        out = [json.loads(l) for l in p.stdout.splitlines() if l.startswith("{")]
        if out or "429" not in p.stderr:
            time.sleep(pausa); return out
        time.sleep(30 * (tent + 1))
    return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--termos", default=";".join(TERMOS)); ap.add_argument("--por-termo", type=int, default=15)
    ap.add_argument("--uploads", type=int, default=25); ap.add_argument("--max-thumbs", type=int, default=400)
    ap.add_argument("--pausa", type=float, default=2.5); ap.add_argument("--max-canais", type=int, default=45)
    a = ap.parse_args()
    os.makedirs(os.path.join(RAIZ, "thumbs"), exist_ok=True)
    arq = os.path.join(RAIZ, "corpus.jsonl")
    vistos = {}
    if os.path.exists(arq):
        for l in open(arq, encoding="utf-8"): j = json.loads(l); vistos[j["id"]] = j
    canais_feitos = {j["canal_id"] for j in vistos.values() if j.get("fonte") == "canal"}
    canais = {}
    for t in a.termos.split(";"):
        for e in flat(f"ytsearch{a.por_termo}:{t}", a.por_termo, a.pausa):
            if e.get("channel_id"): canais.setdefault(e["channel_id"], e.get("channel"))
        print("busca:", t, "| canais:", len(canais), flush=True)
    novos = [c for c in canais if c not in canais_feitos][: a.max_canais]
    with open(arq, "a", encoding="utf-8") as f:
        for i, c in enumerate(novos, 1):
            for e in flat(f"https://www.youtube.com/channel/{c}/videos", a.uploads, a.pausa):
                if e["id"] in vistos or not e.get("view_count") or (e.get("duration") or 0) < 180: continue  # sem Shorts
                r = {"id": e["id"], "titulo": e.get("title"), "canal_id": c, "canal": canais[c], "views": e["view_count"],
                     "duracao": e.get("duration"), "fonte": "canal"}
                vistos[e["id"]] = r; f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush(); print(f"canal {i}/{len(novos)}: {canais[c]} | total {len(vistos)}", flush=True)
    # miniaturas: amostra espalhada entre canais
    porcanal = {}
    for v in vistos.values(): porcanal.setdefault(v["canal_id"], []).append(v)
    ids = []
    for k in range(a.uploads):
        for vs in porcanal.values():
            if k < len(vs): ids.append(vs[k]["id"])
    n = 0
    for vid in ids[: a.max_thumbs]:
        dest = os.path.join(RAIZ, "thumbs", vid + ".jpg")
        if os.path.exists(dest): continue
        try:
            urllib.request.urlretrieve(f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg", dest); n += 1
        except Exception as ex: print("thumb falhou", vid, ex)
        time.sleep(0.15)
    print(f"FIM: {len(vistos)} vídeos, {n} miniaturas novas")


if __name__ == "__main__":
    main()
