# Vertente "cortes de entrevistas": monta o video base de um corte a partir da fonte baixada.
#
# Uso (da raiz do repositorio):
#   python montar_corte.py vinicius_tec/<projeto> --fonte <pasta em cortes_entrevistas> --blocos "0.0-30.2,60.1-405.3,..."
#
# Cada bloco (segundos da fonte) tem as pontas ajustadas para o meio da pausa entre palavras mais proxima
# (transcricao/palavras.json da fonte), para nunca cortar no meio de palavra. Saidas no projeto:
#   video/<projeto>.mp4                 1920x1080, 30 fps, h264 + aac (audio original, sem tratamento)
#   broll_revisao/v3/palavras.json      palavras remapeadas para a linha do tempo do corte (formato do motor)
#   video/blocos_corte.json             blocos pedidos, ajustados, e o deslocamento de cada um
# Emenda: corte seco no video, fade de 30 ms no audio em cada ponta (sem estalo).
import argparse, json, os, subprocess, sys

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # vinicius_tec


def ajustar(t, palavras, lado):
    """Leva t para o meio da pausa entre palavras mais proxima. lado='ini' ou 'fim'."""
    melhor, dist = t, 1e9
    for a, b in zip(palavras, palavras[1:]):
        gap_i, gap_f = a["f"], b["i"]
        meio = (gap_i + gap_f) / 2 if gap_f > gap_i else gap_i
        d = abs(meio - t)
        if d < dist:
            melhor, dist = meio, d
    if lado == "ini" and t <= palavras[0]["i"]:
        return max(0.0, palavras[0]["i"] - 0.15)
    return round(melhor, 3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("projeto"); ap.add_argument("--fonte", required=True); ap.add_argument("--blocos", required=True)
    ap.add_argument("--respiro", type=float, default=0.12, help="folga (s) antes da 1a palavra e depois da ultima de cada bloco")
    a = ap.parse_args()
    proj = os.path.abspath(a.projeto); nome = os.path.basename(proj.rstrip("\\/"))
    fonte = os.path.join(RAIZ, "cortes_entrevistas", a.fonte)
    palavras = json.load(open(os.path.join(fonte, "transcricao", "palavras.json"), encoding="utf-8"))
    original = os.path.join(fonte, "original.mp4")

    blocos = []
    for txt in a.blocos.split(","):
        i, f = (float(x) for x in txt.split("-"))
        ii, ff = ajustar(i, palavras, "ini"), ajustar(f, palavras, "fim")
        dentro = [p for p in palavras if p["i"] >= ii - 0.01 and p["f"] <= ff + 0.01]
        if dentro:  # respiro limitado pela pausa (nunca pega pedaco da palavra vizinha)
            ii = max(ii, dentro[0]["i"] - a.respiro) if ii < dentro[0]["i"] - a.respiro else ii
            ff = min(ff, dentro[-1]["f"] + a.respiro) if ff > dentro[-1]["f"] + a.respiro else ff
        blocos.append({"pedido": [i, f], "ini": round(ii, 3), "fim": round(ff, 3)})

    tmp = os.path.join(proj, "video", "_tmp_corte"); os.makedirs(tmp, exist_ok=True)
    partes, novas, t_corte = [], [], 0.0
    for n, b in enumerate(blocos):
        dur = b["fim"] - b["ini"]
        parte = os.path.join(tmp, f"b{n:02}.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{b['ini']:.3f}", "-i", original, "-t", f"{dur:.3f}",
                        "-vf", "scale=1920:1080:flags=lanczos,fps=30,setsar=1",
                        "-af", f"afade=t=in:d=0.03,afade=t=out:st={max(0, dur - 0.03):.3f}:d=0.03",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", parte], check=True)
        real = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", parte],
                                    capture_output=True, text=True).stdout)
        b["inicio_no_corte"] = round(t_corte, 3); b["duracao"] = round(real, 3)
        for p in palavras:
            if p["i"] >= b["ini"] and p["f"] <= b["fim"]:
                novas.append({"palavra": p["p"], "inicio": round(p["i"] - b["ini"] + t_corte, 3),
                              "fim": round(p["f"] - b["ini"] + t_corte, 3)})
        t_corte += real; partes.append(parte)
        print(f"bloco {n}: {b['ini']:.2f}-{b['fim']:.2f} (pedido {b['pedido'][0]}-{b['pedido'][1]}) -> {real:.2f} s")

    lista = os.path.join(tmp, "lista.txt")
    with open(lista, "w", encoding="utf-8") as f:
        f.writelines(f"file '{os.path.basename(p)}'\n" for p in partes)
    saida = os.path.join(proj, "video", nome + ".mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lista, "-c", "copy",
                    "-movflags", "+faststart", saida], check=True)
    os.makedirs(os.path.join(proj, "broll_revisao", "v3"), exist_ok=True)
    segs, cur = [], []  # formato do motor: [{inicio, fim, palavras:[{t, fim, w}]}], frase a frase
    for p in novas:
        if cur and p["inicio"] - cur[-1]["fim"] > 0.6:
            segs.append(cur); cur = []
        cur.append(p)
        if p["palavra"].endswith((".", "?", "!")):
            segs.append(cur); cur = []
    if cur: segs.append(cur)
    motor = [{"inicio": s[0]["inicio"], "fim": s[-1]["fim"],
              "palavras": [{"t": p["inicio"], "fim": p["fim"], "w": p["palavra"]} for p in s]} for s in segs]
    json.dump(motor, open(os.path.join(proj, "broll_revisao", "v3", "palavras.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    json.dump({"fonte": a.fonte, "blocos": blocos, "duracao_total": round(t_corte, 3)},
              open(os.path.join(proj, "video", "blocos_corte.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    for p in partes + [lista]:
        os.remove(p)
    os.rmdir(tmp)
    print(f"corte: {saida} ({t_corte:.2f} s, {len(novas)} palavras)")

    # legenda/en_corte.srt: base da traducao (blocos <= 80 car., <= 6 s, quebra em fim de frase)
    def ts(t):
        h, r = divmod(t, 3600); m, s = divmod(r, 60)
        return f"{int(h):02}:{int(m):02}:{s:06.3f}".replace(".", ",")
    blocos_srt, cur = [], []
    for w in novas:
        txt = " ".join(x["palavra"] for x in cur + [w])
        if cur and (w["inicio"] - cur[-1]["fim"] > 0.6 or len(txt) > 80 or w["fim"] - cur[0]["inicio"] > 6.0):
            blocos_srt.append(cur); cur = []
        cur.append(w)
        if w["palavra"].endswith((".", "?", "!")) and len(" ".join(x["palavra"] for x in cur)) > 25:
            blocos_srt.append(cur); cur = []
    if cur: blocos_srt.append(cur)
    os.makedirs(os.path.join(proj, "legenda"), exist_ok=True)
    with open(os.path.join(proj, "legenda", "en_corte.srt"), "w", encoding="utf-8") as f:
        for n, b in enumerate(blocos_srt, 1):
            f.write(f"{n}\n{ts(b[0]['inicio'])} --> {ts(b[-1]['fim'])}\n{' '.join(x['palavra'] for x in b)}\n\n")
    print(f"legenda/en_corte.srt: {len(blocos_srt)} blocos")

    # som_fundo/mix_final.m4a: audio original a -14 LUFS, true peak <= -1,5 dBTP (limitador)
    os.makedirs(os.path.join(proj, "som_fundo"), exist_ok=True)
    mix = os.path.join(proj, "som_fundo", "mix_final.m4a")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", saida, "-vn", "-af",
                    "loudnorm=I=-14:TP=-2:LRA=11,alimiter=limit=0.79:level=false:attack=1:release=50,aresample=48000",
                    "-c:a", "aac", "-b:a", "192k", mix], check=True)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", mix, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    med = [l.strip() for l in r.splitlines() if l.strip().startswith(("I:", "Peak:"))][-2:]
    print("mix_final.m4a:", " | ".join(med))


if __name__ == "__main__":
    main()
