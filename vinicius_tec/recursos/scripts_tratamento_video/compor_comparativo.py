"""Vídeo comparativo: original x tratado + B-roll, com dois modos.

Uso: python compor_comparativo.py <projeto> --inicio 622 --duracao 30 --original video/<nome>.mp4 --saida <arquivo.mp4> [--modo empilhado|divisor]

Modo `empilhado` (padrão): dois mini blocos 16:9 um em cima do outro, visíveis ao mesmo tempo.
  Em cima: ANTES (imagem e áudio originais, só com o corte de silêncios). Embaixo: DEPOIS (voz tratada,
  B-roll, música). Por padrão roda uma vez: o áudio e o destaque passam do original (bloco de cima) para o tratado (bloco
  de baixo) no meio do trecho. Com --passes 2 o trecho roda duas vezes, uma com cada áudio. Colunas laterais listam o que mudou.
Modo `divisor`: um único quadro com divisor que anda da direita para a esquerda (original -> tratado).

O trecho tratado vem de montar_final.py --teste (voz tratada, B-roll, música) e é reaproveitado se já existir.
Identidade visual: vinicius_tec/recursos/identidade/identidade_visual.md (Paleta A Circuito, Inter).
"""
import argparse
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
FONTES = os.path.join(RAIZ, "vinicius_tec", "recursos", "fonts_identidade")
W, H, FPS = 1920, 1080, 30
CIANO, ROXO, ENFASE = (34, 211, 238), (167, 139, 250), (251, 191, 36)
FUNDO, CARTAO, TEXTO, SEC = (11, 16, 32), (15, 22, 41), (226, 232, 240), (148, 163, 184)


def fonte(peso, tam):
    return ImageFont.truetype(os.path.join(FONTES, f"Inter-{peso}.ttf"), tam)


def abrir(video, inicio, duracao, w, h):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-ss", str(inicio), "-t", str(duracao), "-i", video,
           "-vf", f"scale={w}:{h}:flags=lanczos,fps={FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    return subprocess.Popen(cmd, stdout=subprocess.PIPE)


def ler(proc, w, h):
    buf = proc.stdout.read(w * h * 3)
    if len(buf) < w * h * 3:
        return None
    return np.frombuffer(buf, np.uint8).reshape(h, w, 3)


def chip(d, texto, x, y, cor, peso="Bold", tam=30, preenchido=False):
    f = fonte(peso, tam)
    b = d.textbbox((0, 0), texto, font=f)
    w, h = b[2] - b[0] + 40, b[3] - b[1] + 24
    d.rounded_rectangle([x, y, x + w, y + h], radius=14, fill=(cor if preenchido else CARTAO) + (255,),
                        outline=cor + (255,), width=3)
    d.text((x + 20, y + 9 - b[1]), texto, font=f, fill=(FUNDO if preenchido else TEXTO) + (255,))
    return w, h


def fundo_base():
    img = Image.new("RGB", (W, H), FUNDO)
    d = ImageDraw.Draw(img)
    for gx in range(0, W, 48):
        for gy in range(0, H, 48):
            d.ellipse([gx, gy, gx + 2, gy + 2], fill=(24, 32, 56))
    return img


# Layout do modo empilhado
PW, PH = 720, 405
PX = (W - PW) // 2
PY1, PY2 = 96, 96 + 405 + 96


def camada_empilhado(ativo):
    """Camada RGBA com rótulos, bordas e colunas laterais. ativo: 0 = ANTES (áudio original), 1 = DEPOIS."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, (y, nome) in enumerate(((PY1, "ANTES"), (PY2, "DEPOIS"))):
        cor = CIANO if i == ativo else SEC
        d.rounded_rectangle([PX - 6, y - 6, PX + PW + 6, y + PH + 6], radius=12, outline=cor + (255,),
                            width=6 if i == ativo else 2)
        chip(d, nome, PX, y - 62, CIANO if i == 1 else ROXO, preenchido=(i == ativo))
        if i == ativo:
            chip(d, "ÁUDIO ORIGINAL" if i == 0 else "ÁUDIO TRATADO", PX + PW, y - 62, ENFASE) if False else None
    # indicador de áudio ao lado do bloco ativo
    y = PY1 if ativo == 0 else PY2
    rot = "▶  ÁUDIO ORIGINAL" if ativo == 0 else "▶  ÁUDIO TRATADO"
    f = fonte("Bold", 30)
    b = d.textbbox((0, 0), rot, font=f)
    w = b[2] - b[0] + 40
    chip(d, rot, PX + PW - w, y - 62, ENFASE)
    # colunas laterais
    itens_antes = ["Voz sem tratamento", "Imagem original", "Sem B-roll", "Sem trilha de fundo"]
    itens_depois = ["Voz tratada e nivelada", "B-roll animado na identidade", "Dataviz dos números", "Música com ducking"]
    for col_x, titulo, itens, cor in ((60, "ANTES", itens_antes, ROXO), (PX + PW + 60, "DEPOIS", itens_depois, CIANO)):
        yy = PY1 if titulo == "ANTES" else PY2
        d.text((col_x, yy), titulo, font=fonte("ExtraBold", 54), fill=cor + (255,))
        for k, t in enumerate(itens):
            d.text((col_x, yy + 92 + k * 54), "•  " + t, font=fonte("Medium", 28), fill=TEXTO + (255,))
    return np.array(img)


def montar_empilhado(a, orig, trat, video_tmp):
    base = np.array(fundo_base())
    camadas = [camada_empilhado(0), camada_empilhado(1)]
    alfas = [c[:, :, 3:4].astype(np.float32) / 255.0 for c in camadas]
    enc = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "17", "-preset", "medium",
                            "-pix_fmt", "yuv420p", video_tmp], stdin=subprocess.PIPE)
    n = int(a.duracao * FPS)
    meio = a.duracao / 2
    for passada in range(a.passes):
        p_o, p_t = abrir(orig, a.inicio, a.duracao, PW, PH), abrir(trat, 0, a.duracao, PW, PH)
        for i in range(n):
            fo, ft = ler(p_o, PW, PH), ler(p_t, PW, PH)
            if fo is None or ft is None:
                break
            # 1 passe: o áudio e o destaque mudam do original para o tratado no meio do trecho.
            # 2 passes: 1ª passada com áudio original, 2ª com áudio tratado.
            ativo = (0 if i / FPS < meio else 1) if a.passes == 1 else passada
            quadro = base.copy()
            quadro[PY1:PY1 + PH, PX:PX + PW] = fo
            quadro[PY2:PY2 + PH, PX:PX + PW] = ft
            cam, alfa = camadas[ativo], alfas[ativo]
            quadro = (quadro.astype(np.float32) * (1 - alfa) + cam[:, :, :3].astype(np.float32) * alfa).astype(np.uint8)
            enc.stdin.write(quadro.tobytes())
        p_o.kill()
        p_t.kill()
    enc.stdin.close()
    enc.wait()
    entradas = ["-ss", str(a.inicio), "-t", str(a.duracao), "-i", orig, "-i", trat]
    if a.passes == 2:
        return ("[1:a][2:a]concat=n=2:v=0:a=1[a]", entradas)
    gO = f"if(lt(t,{meio - 0.5}),1,if(gt(t,{meio + 0.5}),0,{meio + 0.5}-t))"
    gT = f"if(lt(t,{meio - 0.5}),0,if(gt(t,{meio + 0.5}),1,t-{meio - 0.5}))"
    return (f"[1:a]volume='{gO}':eval=frame[ao];[2:a]volume='{gT}':eval=frame[at];[ao][at]amix=inputs=2:normalize=0[a]", entradas)


def montar_divisor(a, orig, trat, video_tmp):
    enc = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "17", "-preset", "medium",
                            "-pix_fmt", "yuv420p", video_tmp], stdin=subprocess.PIPE)
    rot = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(rot)
    chip(d, "ORIGINAL", 48, 44, CIANO)
    f = fonte("Bold", 30)
    b = d.textbbox((0, 0), "TRATADO + B-ROLL", font=f)
    chip(d, "TRATADO + B-ROLL", W - 48 - (b[2] - b[0] + 40), 44, CIANO)
    rot = np.array(rot)
    alfa = rot[:, :, 3:4].astype(np.float32) / 255.0
    p_o, p_t = abrir(orig, a.inicio, a.duracao, W, H), abrir(trat, 0, a.duracao, W, H)
    ini, fim = a.espera, a.duracao - a.espera
    n = int(a.duracao * FPS)
    for i in range(n):
        fo, ft = ler(p_o, W, H), ler(p_t, W, H)
        if fo is None or ft is None:
            break
        t = i / FPS
        p = 0.0 if t <= ini else (1.0 if t >= fim else (lambda q: q * q * (3 - 2 * q))((t - ini) / (fim - ini)))
        x = int((W - 20) - p * (W - 40))
        out = fo.copy()
        out[:, x:] = ft[:, x:]
        out = (out.astype(np.float32) * (1 - alfa) + rot[:, :, :3].astype(np.float32) * alfa).astype(np.uint8)
        out[:, max(0, x - 2):x + 2] = CIANO
        enc.stdin.write(out.tobytes())
    enc.stdin.close()
    enc.wait()
    meio = ini + (fim - ini) * 0.5
    gO = f"if(lt(t,{meio - 0.5}),1,if(gt(t,{meio + 0.5}),0,{meio + 0.5}-t))"
    gT = f"if(lt(t,{meio - 0.5}),0,if(gt(t,{meio + 0.5}),1,t-{meio - 0.5}))"
    return (f"[1:a]volume='{gO}':eval=frame[ao];[2:a]volume='{gT}':eval=frame[at];[ao][at]amix=inputs=2:normalize=0[a]",
            ["-ss", str(a.inicio), "-t", str(a.duracao), "-i", orig, "-i", trat])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("projeto")
    ap.add_argument("--inicio", type=float, required=True)
    ap.add_argument("--duracao", type=float, default=30.0)
    ap.add_argument("--original", required=True, help="vídeo (com áudio) já sem silêncios, relativo ao projeto")
    ap.add_argument("--saida", required=True)
    ap.add_argument("--modo", choices=["empilhado", "divisor"], default="empilhado")
    ap.add_argument("--passes", type=int, choices=[1, 2], default=1, help="modo empilhado: 1 = um só passe (áudio muda para o tratado no meio); 2 = repete o trecho com o áudio tratado")
    ap.add_argument("--espera", type=float, default=3.0, help="modo divisor: s parado no início e no fim")
    a = ap.parse_args()
    pasta = os.path.abspath(a.projeto)
    temp = os.path.join(pasta, "output", "_dados")
    os.makedirs(temp, exist_ok=True)
    trat = os.path.join(temp, f"trecho_tratado_{int(a.inicio)}.mp4")
    if not os.path.isfile(trat):
        subprocess.run([os.path.join(RAIZ, ".venv", "Scripts", "python.exe"),
                        os.path.join(RAIZ, "vinicius_tec", "recursos", "scripts_tratamento_video", "montar_final.py"),
                        pasta, "--saida", trat, "--teste", str(a.inicio), str(a.duracao)], check=True)
    orig = os.path.join(pasta, a.original)
    video_tmp = os.path.join(temp, "comparativo_sem_audio.mp4")
    filtro, entradas = (montar_empilhado if a.modo == "empilhado" else montar_divisor)(a, orig, trat, video_tmp)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", video_tmp, *entradas,
                    "-filter_complex", filtro, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                    "-shortest", os.path.abspath(a.saida)], check=True)
    print("ok:", a.saida)


if __name__ == "__main__":
    main()
