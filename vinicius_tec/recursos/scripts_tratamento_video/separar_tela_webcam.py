# Uso: python separar_tela_webcam.py <pasta_do_projeto> [--forcar]
# Gravacoes lado a lado (desde o _modelo8, 27/11/2026): o OBS grava 3840x1080 com a TELA DO PC no bloco da
# ESQUERDA (0-1919) e a WEBCAM no bloco da DIREITA (1920-3839). Rode DEPOIS de cortar_silencios.py (assim tela e
# webcam ficam com os mesmos cortes e sincronizadas) e ANTES de transcrever, tratar voz e aplicar face zoom.
#   - video/<nome>.mp4 (3840x1080, ja sem silencios) vai para video/lado_a_lado.mp4 (guardado, nao apagar)
#   - video/<nome>.mp4 passa a ser so a WEBCAM 1920x1080 com o audio (o motor inteiro segue usando esse arquivo)
#   - video/tela.mp4 recebe so a TELA 1920x1080, sem audio, com a mesma duracao (para sobrepor quando houver tela)
# Se o video nao for lado a lado (largura != 2x a de um bloco 16:9), nao faz nada.
import argparse, json, os, shutil, subprocess, sys

def sonda(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-show_entries", "format=duration", "-of", "json", arq], capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    return d["streams"][0]["width"], d["streams"][0]["height"], float(d["format"]["duration"])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("projeto")
    ap.add_argument("--forcar", action="store_true", help="refaz mesmo se video/tela.mp4 ja existir")
    a = ap.parse_args()
    p = os.path.abspath(a.projeto)
    nome = os.path.basename(p)
    video = os.path.join(p, "video", nome + ".mp4")
    lado = os.path.join(p, "video", "lado_a_lado.mp4")
    tela = os.path.join(p, "video", "tela.mp4")
    if os.path.exists(tela) and not a.forcar:
        sys.exit("Ja separado: %s (use --forcar)" % tela)
    fonte = lado if os.path.exists(lado) else video
    w, h, dur = sonda(fonte)
    bloco = round(h * 16 / 9)
    if w != 2 * bloco:
        print("Nao e lado a lado (%dx%d): nada a fazer." % (w, h)); return
    if fonte == video:
        shutil.move(video, lado)
    filtro = "[0:v]split=2[e][d];[e]crop=%d:%d:0:0[tela];[d]crop=%d:%d:%d:0[cam]" % (bloco, h, bloco, h, bloco)
    enc = ["-c:v", "libx264", "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", lado, "-filter_complex", filtro,
                    "-map", "[cam]", "-map", "0:a?", *enc, "-c:a", "copy", video,
                    "-map", "[tela]", "-an", *enc, tela], check=True)
    for arq in (video, tela):
        ww, hh, dd = sonda(arq)
        print("%s: %dx%d, %.2f s (lado a lado %.2f s)" % (os.path.relpath(arq, p), ww, hh, dd, dur))

if __name__ == "__main__":
    main()
