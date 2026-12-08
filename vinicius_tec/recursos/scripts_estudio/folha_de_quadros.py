"""Folha de quadros: uma única imagem com vários quadros de um ou mais vídeos/imagens (economiza leituras de imagem).

Uso:
  python folha_de_quadros.py <video.mp4> --tempos 10,60,300 [--saida folha.png] [--colunas 3] [--largura 640]
  python folha_de_quadros.py <video.mp4> --n 8                      # 8 quadros igualmente espaçados
  python folha_de_quadros.py img1.jpg img2.jpg img3.jpg [--colunas 3]   # junta imagens

Abra o PNG gerado com uma única leitura de imagem em vez de uma por quadro.
"""
import argparse
import os
import subprocess
import tempfile

from PIL import Image, ImageDraw


def duracao(p):
    o = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True).stdout.strip()
    return float(o)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entradas", nargs="+")
    ap.add_argument("--tempos", help="tempos em segundos, separados por vírgula")
    ap.add_argument("--n", type=int, help="número de quadros igualmente espaçados")
    ap.add_argument("--colunas", type=int, default=3)
    ap.add_argument("--largura", type=int, default=640)
    ap.add_argument("--saida", default=None)
    a = ap.parse_args()
    imgs, rotulos = [], []
    primeira = a.entradas[0]
    if primeira.lower().endswith((".mp4", ".mov", ".mkv")):
        d = duracao(primeira)
        tempos = [float(x) for x in a.tempos.split(",")] if a.tempos else \
            [d * (k + 0.5) / a.n for k in range(a.n or 6)]
        tmp = tempfile.mkdtemp()
        for k, t in enumerate(tempos):
            f = os.path.join(tmp, f"q{k}.png")
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(t), "-i", primeira, "-frames:v", "1",
                            "-vf", f"scale={a.largura}:-2", f], check=True)
            imgs.append(Image.open(f).convert("RGB"))
            rotulos.append(f"{t:.1f}s")
    else:
        for e in a.entradas:
            im = Image.open(e).convert("RGB")
            h = int(im.height * a.largura / im.width)
            imgs.append(im.resize((a.largura, h)))
            rotulos.append(os.path.basename(e))
    w, h = imgs[0].size
    cols = min(a.colunas, len(imgs))
    rows = (len(imgs) + cols - 1) // cols
    folha = Image.new("RGB", (cols * (w + 6), rows * (h + 6)), (128, 128, 128))
    for k, (im, r) in enumerate(zip(imgs, rotulos)):
        im = im.resize((w, h))
        ImageDraw.Draw(im).text((8, 6), r, fill=(255, 214, 10))
        folha.paste(im, ((k % cols) * (w + 6), (k // cols) * (h + 6)))
    saida = a.saida or os.path.join(tempfile.gettempdir(), "folha_de_quadros.png")
    folha.save(saida)
    print(saida, folha.size)


if __name__ == "__main__":
    main()
