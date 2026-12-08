# Vertente "cortes de entrevistas" (CC BY): baixa e transcreve as fontes listadas em
# vinicius_tec/cortes_entrevistas/fontes.tsv. Um processo pesado por vez.
#
# Uso:
#   python fonte_entrevista.py baixar [pasta ...]       # sem pasta = todas
#   python fonte_entrevista.py transcrever [pasta ...]
#   python fonte_entrevista.py status
#
# Saída por fonte (cortes_entrevistas/<pasta>/):
#   original.mp4 (até 1080p), info.json (metadados enxutos), ATRIBUICAO.md,
#   transcricao/palavras.json, transcricao/en.srt, transcricao/compacta.txt (blocos de 15 s)
# Pula o que já existe (cache). Fonte sem "Creative Commons" na licença é recusada.
import csv, json, os, subprocess, sys, time

sys.stdout.reconfigure(line_buffering=True, encoding="utf-8")
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # vinicius_tec
BASE = os.path.join(RAIZ, "cortes_entrevistas")
PY = sys.executable


def fontes(filtro):
    with open(os.path.join(BASE, "fontes.tsv"), encoding="utf-8") as f:
        linhas = list(csv.DictReader(f, delimiter="\t"))
    return [l for l in linhas if not filtro or l["pasta"] in filtro]


def baixar(f):
    pasta = os.path.join(BASE, f["pasta"])
    os.makedirs(pasta, exist_ok=True)
    video, info_p = os.path.join(pasta, "original.mp4"), os.path.join(pasta, "info.json")
    url = "https://www.youtube.com/watch?v=" + f["id"]
    if not os.path.exists(info_p):
        r = subprocess.run([PY, "-m", "yt_dlp", "-J", "--no-warnings", url], capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            print(f"[{f['pasta']}] ERRO metadados: {r.stderr.strip()[:300]}"); return False
        j = json.loads(r.stdout)
        info = {k: j.get(k) for k in ("id", "title", "channel", "channel_url", "uploader", "upload_date",
                                       "duration", "license", "webpage_url", "chapters")}
        json.dump(info, open(info_p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    info = json.load(open(info_p, encoding="utf-8"))
    lic = info.get("license") or ""
    print(f"[{f['pasta']}] licença: {lic or '(vazia)'}")
    if "creative commons" not in lic.lower():
        print(f"[{f['pasta']}] RECUSADO: sem licença Creative Commons nos metadados"); return False
    with open(os.path.join(pasta, "ATRIBUICAO.md"), "w", encoding="utf-8") as a:
        a.write(f"Trecho de \"{info['title']}\", de {f['canal']} ({info.get('channel_url')}).\n"
                f"Vídeo original: {info['webpage_url']}\n"
                f"Licença: Creative Commons Atribuição 3.0 (CC BY 3.0) - https://creativecommons.org/licenses/by/3.0/\n"
                f"Alterações: trecho cortado, traduzido (legenda pt-BR), editado e com elementos visuais adicionados.\n"
                f"Os autores originais não endossam este canal.\n")
    if os.path.exists(video):
        print(f"[{f['pasta']}] vídeo já baixado ({os.path.getsize(video)/1e6:.0f} MB)"); return True
    t0 = time.time()
    r = subprocess.run([PY, "-m", "yt_dlp", "--no-warnings", "--no-progress", "--no-playlist",
                        "-f", "bv*+ba/b", "-S", "res:1080,fps:30,vcodec:avc", "--merge-output-format", "mp4", "-o", video, url])
    if r.returncode or not os.path.exists(video):
        print(f"[{f['pasta']}] ERRO no download"); return False
    print(f"[{f['pasta']}] baixado: {os.path.getsize(video)/1e6:.0f} MB em {time.time()-t0:.0f} s")
    return True


_modelo = None
def modelo():
    global _modelo
    if _modelo is None:
        from faster_whisper import WhisperModel
        # GPU (GTX 1060) falha sem cublas64_12.dll: CPU int8, igual ao resto do pipeline
        _modelo = WhisperModel("small", device="cpu", compute_type="int8")
    return _modelo


def ts(t):
    h, rem = divmod(t, 3600); m, s = divmod(rem, 60)
    return f"{int(h):02}:{int(m):02}:{s:06.3f}".replace(".", ",")


def mmss(t):
    t = int(t); h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return f"{h}:{m:02}:{s:02}" if h else f"{m}:{s:02}"


def transcrever(f):
    pasta = os.path.join(BASE, f["pasta"])
    video, saida = os.path.join(pasta, "original.mp4"), os.path.join(pasta, "transcricao")
    if not os.path.exists(video):
        print(f"[{f['pasta']}] sem original.mp4"); return False
    if os.path.exists(os.path.join(saida, "compacta.txt")):
        print(f"[{f['pasta']}] transcrição já existe"); return True
    os.makedirs(saida, exist_ok=True)
    wav = os.path.join(saida, "_audio.wav")
    t0 = time.time()
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
    segs, info = modelo().transcribe(wav, language="en", vad_filter=True, word_timestamps=True, beam_size=5)
    palavras, ultimo = [], -1
    for seg in segs:
        b = int(seg.end / info.duration * 10)
        if b > ultimo:
            print(f"[{f['pasta']}] {b*10}% ({seg.end:.0f}/{info.duration:.0f} s)"); ultimo = b
        for w in seg.words or []:
            if w.word.strip():
                palavras.append({"i": round(w.start, 2), "f": round(w.end, 2), "p": w.word.strip()})
    os.remove(wav)
    json.dump(palavras, open(os.path.join(saida, "palavras.json"), "w", encoding="utf-8"), ensure_ascii=False)
    blocos, cur = [], []
    for w in palavras:
        if cur and (w["i"] - cur[-1]["f"] > 0.5 or len(" ".join(c["p"] for c in cur + [w])) > 42):
            blocos.append(cur); cur = []
        cur.append(w)
        if w["p"].endswith((".", "?", "!")):
            blocos.append(cur); cur = []
    if cur: blocos.append(cur)
    with open(os.path.join(saida, "en.srt"), "w", encoding="utf-8") as s:
        for n, b in enumerate(blocos, 1):
            s.write(f"{n}\n{ts(b[0]['i'])} --> {ts(b[-1]['f'])}\n{' '.join(c['p'] for c in b)}\n\n")
    with open(os.path.join(saida, "compacta.txt"), "w", encoding="utf-8") as c:
        balde = -1
        for w in palavras:
            if int(w["i"] // 15) != balde:
                balde = int(w["i"] // 15); c.write(f"\n[{mmss(w['i'])}] ")
            c.write(w["p"] + " ")
        c.write("\n")
    print(f"[{f['pasta']}] transcrito: {len(palavras)} palavras em {time.time()-t0:.0f} s")
    return True


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("baixar", "transcrever", "status"):
        sys.exit(__doc__ or "uso: baixar|transcrever|status [pasta ...]")
    acao, filtro = sys.argv[1], sys.argv[2:]
    for f in fontes(filtro):
        if acao == "baixar": baixar(f)
        elif acao == "transcrever": transcrever(f)
        else:
            p = os.path.join(BASE, f["pasta"])
            v = os.path.join(p, "original.mp4")
            print(f"{f['pasta']}: vídeo {'%.0f MB' % (os.path.getsize(v)/1e6) if os.path.exists(v) else '-'}, "
                  f"transcrição {'ok' if os.path.exists(os.path.join(p, 'transcricao', 'compacta.txt')) else '-'}")


if __name__ == "__main__":
    main()
