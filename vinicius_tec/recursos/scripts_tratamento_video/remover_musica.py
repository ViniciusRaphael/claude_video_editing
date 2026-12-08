# Vertente "cortes de entrevistas": tira a musica da fonte (vinheta) de trechos do corte, mantendo so a voz (demucs).
#
# Uso (da raiz do repositorio):
#   python remover_musica.py vinicius_tec/<projeto> --trechos "0-31.78[,a-b]"
#
# - Le o audio de video/<projeto>.mp4 (original, sem normalizacao), separa a voz (htdemucs, 2 stems) so nos trechos,
#   com 1 s de margem para o modelo, e troca o audio desses trechos pela voz (crossfade de 40 ms nas pontas).
# - Guarda o audio anterior em video/audio_antes_remover_musica.m4a, regrava o audio do video (video copiado, sem
#   reencode) e refaz som_fundo/mix_final.m4a a -14 LUFS / TP <= -1,5 (igual ao montar_corte.py).
# - Mede a energia do residuo (stem "no_vocals") de cada trecho para o relatorio.
# Na 1a vez o demucs baixa o modelo htdemucs (~80 MB).
import argparse, os, shutil, subprocess, sys, tempfile
import numpy as np
import soundfile as sf

sys.stdout.reconfigure(encoding="utf-8")
SR = 44100


def ff(*a):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *a], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("projeto"); ap.add_argument("--trechos", required=True)
    a = ap.parse_args()
    proj = os.path.abspath(a.projeto); nome = os.path.basename(proj.rstrip("\\/"))
    video = os.path.join(proj, "video", nome + ".mp4")
    antes = os.path.join(proj, "video", "audio_antes_remover_musica.m4a")
    tmp = tempfile.mkdtemp(dir=os.path.join(proj, "video"))
    if not os.path.exists(antes):
        ff("-i", video, "-vn", "-c:a", "copy", antes)
    todo = os.path.join(tmp, "todo.wav")
    ff("-i", antes, "-ac", "2", "-ar", str(SR), todo)
    audio, _ = sf.read(todo, dtype="float32")
    n = len(audio)

    for k, tr in enumerate(a.trechos.split(",")):
        i, f = (float(x) for x in tr.split("-"))
        ia, fa = max(0, int((i - 1) * SR)), min(n, int((f + 1) * SR))
        trecho = os.path.join(tmp, f"t{k}.wav")
        sf.write(trecho, audio[ia:fa], SR)
        subprocess.run([sys.executable, "-m", "demucs", "--two-stems=vocals", "-n", "htdemucs", "-o", tmp, trecho],
                       check=True, capture_output=True)
        base = os.path.join(tmp, "htdemucs", f"t{k}")
        voz, _ = sf.read(os.path.join(base, "vocals.wav"), dtype="float32")
        resto, _ = sf.read(os.path.join(base, "no_vocals.wav"), dtype="float32")
        ii, ff_ = int(i * SR) - ia, int(f * SR) - ia
        seg = voz[ii:ff_].copy()
        x = int(0.04 * SR)  # crossfade nas pontas (so quando o trecho nao comeca/termina no limite do audio)
        rampa = np.linspace(0, 1, x, dtype="float32")[:, None]
        orig = audio[int(i * SR):int(i * SR) + len(seg)]
        if int(i * SR) > 0:
            seg[:x] = orig[:x] * (1 - rampa) + seg[:x] * rampa
        if int(f * SR) < n:
            seg[-x:] = seg[-x:] * (1 - rampa) + orig[-x:] * rampa
        audio[int(i * SR):int(i * SR) + len(seg)] = seg
        rms = lambda s: 20 * np.log10(np.sqrt(np.mean(s ** 2)) + 1e-9)
        print(f"trecho {i:.2f}-{f:.2f}: voz {rms(voz[ii:ff_]):.1f} dBFS, musica removida {rms(resto[ii:ff_]):.1f} dBFS")

    limpo = os.path.join(tmp, "limpo.wav")
    sf.write(limpo, audio, SR)
    novo = os.path.join(tmp, "novo.mp4")
    ff("-i", video, "-i", limpo, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
       "-ar", "48000", "-shortest", "-movflags", "+faststart", novo)
    shutil.move(novo, video)
    mix = os.path.join(proj, "som_fundo", "mix_final.m4a")
    ff("-i", video, "-vn", "-af",
       "loudnorm=I=-14:TP=-2:LRA=11,alimiter=limit=0.79:level=false:attack=1:release=50,aresample=48000",
       "-c:a", "aac", "-b:a", "192k", mix)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", mix, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    print("mix_final.m4a:", " | ".join(l.strip() for l in r.splitlines() if l.strip().startswith(("I:", "Peak:")))[-60:])
    shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
