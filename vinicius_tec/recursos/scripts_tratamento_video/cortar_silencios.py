# Uso: python cortar_silencios.py <pasta_do_projeto> [--limiar auto|-48] [--pausa 0.45] [--respiro 0.22] [--so-medir]
# Remove os espacos vazios na fala (pausas longas) cortando video e audio juntos, ANTES de transcrever, tratar a voz e criar o B-roll.
#   - detecta pausas de pelo menos --pausa segundos abaixo de --limiar dBFS (ffmpeg silencedetect, no audio do bruto);
#     com --limiar auto (padrao) o limiar e o piso de ruido do proprio video + 14 dB (cada gravacao tem um piso diferente)
#   - mantem um respiro de --respiro segundos em cada pausa (a fala nao fica "seca")
#   - o bruto vai para video/original/<nome>_original.mp4 e o video cortado passa a ser video/<nome>.mp4
#   - grava video/cortes_silencio.json (pausas cortadas e tempo removido) e imprime o resumo
# Com --so-medir, apenas mostra quanto seria removido (nada e alterado). Precisa de ffmpeg no PATH.
import argparse, glob, json, os, re, shutil, subprocess, sys, tempfile
import numpy as np
from scipy.io import wavfile

def run(cmd, **kw):
    r = subprocess.run(cmd, stdin=subprocess.DEVNULL, **kw)
    if r.returncode != 0:
        sys.exit("Erro ao rodar: " + " ".join(str(c) for c in cmd[:6]) + " ...")
    return r

def duracao(arq):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", arq], capture_output=True, text=True)
    return float(r.stdout.strip())

def limiar_automatico(arq):
    """Piso de ruido = 2o percentil do nivel em janelas de 50 ms; limiar = piso + 14 dB (entre -52 e -38 dBFS)."""
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "a.wav")
        run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", arq, "-vn", "-ac", "1", "-ar", "16000", wav])
        sr, x = wavfile.read(wav)
    x = x.astype(np.float64) / 32768.0
    j = int(0.05 * sr); n = len(x) // j
    db = 20 * np.log10(np.sqrt(np.mean(x[:n * j].reshape(n, j) ** 2, axis=1)) + 1e-9)
    piso = float(np.percentile(db, 2))
    return int(round(min(max(piso + 14, -52), -38))), piso

def detectar(arq, limiar, pausa):
    r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", arq, "-vn", "-af", "silencedetect=n=%sdB:d=%s" % (limiar, pausa), "-f", "null", "-"],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    ini = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
    fim = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    return [(max(a, 0.0), b) for a, b in zip(ini, fim)]

def trechos_mantidos(pausas, total, respiro):
    """Corta o miolo de cada pausa, deixando 'respiro' (metade em cada ponta). Devolve [(inicio, fim)] a manter."""
    manter, atual = [], 0.0
    for s, e in pausas:
        cut_i, cut_f = s + respiro / 2, e - respiro / 2
        if cut_f - cut_i < 0.05:
            continue
        manter.append((atual, cut_i)); atual = cut_f
    manter.append((atual, total))
    return [(a, b) for a, b in manter if b - a > 0.05]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("projeto"); ap.add_argument("--limiar", default="auto"); ap.add_argument("--pausa", default="0.45", type=float)
    ap.add_argument("--respiro", default=0.22, type=float); ap.add_argument("--so-medir", action="store_true")
    a = ap.parse_args()
    p = os.path.abspath(a.projeto)
    brutos = [f for f in glob.glob(os.path.join(p, "video", "*.mp4")) if os.path.basename(f) != "video_mudo.mp4"]
    if len(brutos) != 1:
        sys.exit("Esperava 1 video bruto em %s\\video (achei %d). Se ja cortou, o original esta em video/original/." % (p, len(brutos)))
    bruto = brutos[0]; nome = os.path.splitext(os.path.basename(bruto))[0]
    total = duracao(bruto)
    if a.limiar == "auto":
        lim, piso = limiar_automatico(bruto)
        print("piso de ruido %.1f dBFS -> limiar automatico %d dBFS" % (piso, lim))
        a.limiar = str(lim)
    pausas = detectar(bruto, a.limiar, a.pausa)
    manter = trechos_mantidos(pausas, total, a.respiro)
    removido = total - sum(b - a_ for a_, b in manter)
    print("%d pausas >= %.2f s abaixo de %s dBFS; remover %.1f s de %.1f s (%.1f%%), sobra %.1f s" % (len(pausas), a.pausa, a.limiar, removido, total, 100 * removido / total, total - removido))
    if a.so_medir:
        return
    if len(manter) < 2:
        print("Nada a cortar."); return
    os.makedirs(os.path.join(p, "video", "original"), exist_ok=True)
    original = os.path.join(p, "video", "original", nome + "_original.mp4")
    cortado = os.path.join(p, "video", nome + "_cortado_tmp.mp4")
    partes = []
    for i, (ini, fim) in enumerate(manter):
        partes.append("[0:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS[v%d];[0:a]atrim=start=%.3f:end=%.3f,asetpts=PTS-STARTPTS[a%d]" % (ini, fim, i, ini, fim, i))
    partes.append("%sconcat=n=%d:v=1:a=1[v][a]" % ("".join("[v%d][a%d]" % (i, i) for i in range(len(manter))), len(manter)))
    roteiro = os.path.join(p, "video", "_cortes_filtro.txt")
    open(roteiro, "w", encoding="utf-8").write(";\n".join(partes))
    run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", bruto, "-/filter_complex", roteiro, "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", cortado])
    os.remove(roteiro)
    shutil.move(bruto, original)
    shutil.move(cortado, bruto)
    novo = duracao(bruto)
    json.dump({"original": os.path.relpath(original, p), "duracao_original": round(total, 3), "duracao_nova": round(novo, 3), "limiar_db": a.limiar,
               "pausa_min_s": a.pausa, "respiro_s": a.respiro, "removido_s": round(total - novo, 3),
               "trechos_mantidos": [[round(x, 3), round(y, 3)] for x, y in manter]},
              open(os.path.join(p, "video", "cortes_silencio.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("pronto: %s (%.1f s). Original guardado em %s" % (bruto, novo, original))

if __name__ == "__main__":
    main()
