"""Face zoom: zoom direto (corte seco) no rosto, só nos trechos de câmera em tela cheia.

Uso: python face_zoom.py <projeto> [--entrada video/vagas.mp4] [--saida video/video_zoom.mp4]

Etapas:
1. Amostra 2 quadros/s (640x360) e detecta o rosto com YuNet (recursos/modelos_face/).
2. Classifica cada quadro: câmera em tela cheia = rosto grande (>= 3% da tela) e metade de
   baixo sem tela clara (fração de pixels > 200 abaixo de 40%). Tela compartilhada e
   layouts com inset ficam de fora, para o zoom nunca cortar a tela.
3. Segmentos de câmera com pelo menos 1,5 s; a cada 12 s, um zoom direto de 1,09x por 3 s,
   centrado na posição média do rosto.
4. Renderiza com zoompan a 30 fps. O zoompan emite a 25 fps, por isso o setpts 25/30;
   sem isso o vídeo fica 20% mais longo que o áudio (dessincronia).
Gera também <saida> sem áudio e um plano JSON com os trechos e eventos.
"""
import argparse
import json
import os
import subprocess

import cv2
import numpy as np

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
MODELO = os.path.join(RAIZ, "vinicius_tec", "recursos", "modelos_face", "face_detection_yunet_2023mar.onnx")
W, H, FPS_AMOSTRA = 640, 360, 2
AREA_MIN = 0.03        # rosto grande: fração da área da tela
BRANCO_MAX = 0.40      # metade de baixo com tela clara => tela compartilhada
MIN_SEG = 1.5          # s
INTERVALO = 12.0       # s entre zooms
DURACAO_ZOOM = 3.0     # s de cada zoom
FATOR = 0.09           # 1,09x (aumentado de 1,06x em 23/10/2026 a pedido do Vinicius)


def amostrar(video):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", video, "-vf", f"fps={FPS_AMOSTRA},scale={W}:{H}",
                          "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout
    n = len(raw) // (W * H * 3)
    return np.frombuffer(raw, np.uint8)[: n * W * H * 3].reshape(n, H, W, 3)


def classificar(frames):
    det = cv2.FaceDetectorYN.create(MODELO, "", (W, H), 0.6)
    camera, cx = [], []
    for fr in frames:
        _, faces = det.detect(fr)
        area, centro = 0.0, None
        if faces is not None and len(faces):
            f = max(faces, key=lambda r: r[2] * r[3])
            area = float(f[2] * f[3]) / (W * H)
            centro = float((f[0] + f[2] / 2) / W)
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        branco_baixo = float((g[H // 2:] > 200).mean())
        ok = area >= AREA_MIN and branco_baixo < BRANCO_MAX
        camera.append(ok)
        if ok and centro is not None:
            cx.append(centro)
    return np.array(camera), (float(np.median(cx)) if cx else 0.5)


def segmentos(camera):
    segs, ini = [], None
    marcados = list(camera) + [False]
    for i, c in enumerate(marcados):
        if c and ini is None:
            ini = i
        if not c and ini is not None:
            if (i - ini) / FPS_AMOSTRA >= MIN_SEG:
                segs.append((round(ini / FPS_AMOSTRA, 2), round(i / FPS_AMOSTRA, 2)))
            ini = None
    return segs


def eventos(segs):
    ev = []
    for a, b in segs:
        t = a + 3.0
        while t + DURACAO_ZOOM <= b:
            ev.append(round(t, 2))
            t += INTERVALO
    return ev


def renderizar(entrada, saida, ev, fx):
    # saida na resolucao da entrada (antes era fixo 1280x720 e o export 1080p ficava ampliado)
    wh = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                         "-of", "csv=p=0:s=x", entrada], capture_output=True, text=True, check=True).stdout.strip()
    termos = [f"between(on/30,{a},{round(a + DURACAO_ZOOM, 2)})" for a in ev]
    z = f"1+{FATOR}*(" + "+".join(termos) + ")" if termos else "1"
    vf = (f"fps=30,zoompan=z='{z}':x='(iw-iw/zoom)*{round(fx, 3)}':y='(ih-ih/zoom)*0.3':d=1:s={wh},"
          f"setpts=PTS*25/30")
    subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-i", entrada, "-an", "-vf", vf,
                    "-r", "30", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", saida],
                   check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("projeto")
    ap.add_argument("--entrada", default="video/vagas_no_exterior.mp4")
    ap.add_argument("--saida", default="video/video_zoom.mp4")
    a = ap.parse_args()
    pasta = os.path.abspath(a.projeto)
    entrada = os.path.join(pasta, a.entrada)
    saida = os.path.join(pasta, a.saida)
    frames = amostrar(entrada)
    camera, fx = classificar(frames)
    segs = segmentos(camera)
    ev = eventos(segs)
    cobertura = 100 * sum(b - s for s, b in segs) / (len(camera) / FPS_AMOSTRA)
    plano = {"entrada": a.entrada, "saida": a.saida, "fx": round(fx, 3), "segmentos_camera": segs,
             "eventos": ev, "cobertura_camera_pct": round(cobertura, 1)}
    json.dump(plano, open(os.path.join(pasta, "video", "face_zoom_plano.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    renderizar(entrada, saida, ev, fx)
    print(f"segmentos de câmera: {len(segs)} | zooms: {len(ev)} | cobertura {cobertura:.1f}% | saída {a.saida}")


if __name__ == "__main__":
    main()
