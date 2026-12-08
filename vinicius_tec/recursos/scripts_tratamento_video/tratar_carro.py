"""Trata vídeos gravados no carro (v3): ruído (voz preservada), luz do fundo e estabilização.

v3 (26/11/2026): a v1 travava o deslocamento (maxshift 70, zoom 8%) e o tremor continuava; a v2
(estabilizador próprio por pontos do fundo/rosto) não superou o vid.stab. Ficou vid.stab com
suavização de 3 s e zoom ótimo estático. Luz: escurece só as áreas estouradas (máscara local),
sem achatar o contraste (a v1 lavou a imagem).

Uso: python tratar_carro.py <entrada.mp4> <saida.mp4> [--trecho INI DUR] [--lado-a-lado] [--suavizacao 90]
"""
import argparse, os, shutil, subprocess, sys, tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RNN = os.path.abspath(os.path.join(AQUI, "cb.rnnn"))

LUZ = ("format=yuv420p,split[a][b];"
       "[b]lutyuv=y='clip((val-165)*3,0,255)':u=128:v=128,gblur=sigma=30[m];"
       "[a][m]blend=c0_expr='A*(1-0.30*B/255)':c1_expr='A':c2_expr='A',"
       "eq=contrast=1.05:saturation=1.08")
AUDIO_LEVE = "highpass=f=75:poles=2,arnndn=m=cb.rnnn:mix=0.85,afftdn=nr=8:nf=-45:tn=1,loudnorm=I=-14:TP=-1.5:LRA=7,aresample=48000,alimiter=limit=0.70:attack=5:release=80:level=disabled"  # loudnorm sozinho deixou pico +1 dBFS


def ff(args, cwd):
    r = subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error"] + args, cwd=cwd, capture_output=True, text=True)
    if r.returncode: sys.exit("ffmpeg: " + r.stderr[-800:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada"); ap.add_argument("saida")
    ap.add_argument("--trecho", nargs=2, type=float); ap.add_argument("--lado-a-lado", action="store_true")
    ap.add_argument("--suavizacao", type=int, default=90, help="quadros (90 = 3 s a 30 fps)")
    a = ap.parse_args()
    ent, sai = os.path.abspath(a.entrada), os.path.abspath(a.saida)
    cut = ["-ss", str(a.trecho[0]), "-t", str(a.trecho[1])] if a.trecho else []
    with tempfile.TemporaryDirectory() as t:
        shutil.copy(RNN, os.path.join(t, "cb.rnnn"))
        ff(cut + ["-i", ent, "-vf", "fps=30", "-c:v", "libx264", "-crf", "12", "-preset", "veryfast",
                  "-c:a", "pcm_s16le", "base.mkv"], t)
        ff(["-i", "base.mkv", "-vn", "-af", AUDIO_LEVE, "-ar", "48000", "-c:a", "pcm_s24le", "voz.wav"], t)
        ff(["-i", "base.mkv", "-vf", "vidstabdetect=shakiness=10:accuracy=15:stepsize=4:mincontrast=0.2:result=t.trf",
            "-f", "null", "-"], t)
        est = f"vidstabtransform=input=t.trf:smoothing={a.suavizacao}:optzoom=1:crop=black:interpol=bicubic,unsharp=5:5:0.5"
        if a.lado_a_lado:
            fc = f"[0:v]split[o][p];[p]{est},{LUZ}[d];[d]scale=540:960[d2];[o]scale=540:960[o2];[o2][d2]hstack[v]"
            crf = "20"
        else:
            fc = f"[0:v]{est},{LUZ}[v]"; crf = "18"
        ff(["-i", "base.mkv", "-i", "voz.wav", "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
            "-c:v", "libx264", "-crf", crf, "-preset", "medium", "-pix_fmt", "yuv420p", "-r", "30",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", sai], t)


if __name__ == "__main__":
    main()
