# -*- coding: utf-8 -*-
"""Miniaturas A/B/C dos dois vídeos mais recentes (1280x720), com elementos de motion graphics.
A = Grafite e Aço (F5) · B = manchete editorial clara (F4) · C = pôster petróleo com recorte (F9).
Uso: python -X utf8 compor_thumbs.py"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

AQUI = Path(__file__).parent
FD = (Path(__file__).resolve().parents[3] / "fonts_identidade").as_posix() + "/"
W, H = 1280, 720
NOITE, ACO, ACO_E, BRANCO, PAPEL, CINZA = (11, 15, 20), (95, 163, 214), (43, 106, 155), (244, 247, 250), (238, 241, 245), (138, 151, 168)
PETROLEO, MENTA = (6, 48, 56), (72, 224, 186)

def F(peso, t): return ImageFont.truetype(FD + (f"Inter-{peso}.ttf" if peso != "mono" else "CascadiaCode.ttf"), t)

def fundo(cor, brilho, cx, cy, forca):
    yy, xx = np.mgrid[0:H, 0:W]
    g = np.exp(-(((xx - cx) / 600) ** 2 + ((yy - cy) / 480) ** 2) * 1.3)[..., None] * forca
    a = np.array(cor, np.float32) * (1 - g) + np.array(brilho, np.float32) * g
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")

def camada(): return Image.new("RGBA", (W, H), (0, 0, 0, 0))

def grade(img, cor, alfa=22, passo=64):
    c = camada(); d = ImageDraw.Draw(c)
    for x in range(0, W, passo): d.line([(x, 0), (x, H)], fill=cor + (alfa,), width=1)
    for y in range(0, H, passo): d.line([(0, y), (W, y)], fill=cor + (alfa,), width=1)
    img.alpha_composite(c)

def orbitas(img, cx, cy, cor, raios=(270, 350, 440)):
    """Arcos e pontos em movimento atrás da pessoa."""
    c = camada(); d = ImageDraw.Draw(c)
    for i, r in enumerate(raios):
        ini = 150 + i * 47
        for k in range(24):  # rastro que ganha força na ponta
            d.arc([cx - r, cy - r, cx + r, cy + r], ini + k * 7, ini + k * 7 + 7.6, fill=cor + (int(8 + k * 8),), width=3 + i)
        ang = np.radians(ini + 24 * 7)
        px, py = cx + r * np.cos(ang), cy + r * np.sin(ang)
        d.ellipse([px - 11, py - 11, px + 11, py + 11], fill=cor + (255,))
    img.alpha_composite(c.filter(ImageFilter.GaussianBlur(14)))
    img.alpha_composite(c)

def pessoa(img, nome, hx, hy, esc, tx, ty, contorno=None, brilho=None, flip=False):
    """Posiciona o recorte pelo centro do rosto (hx,hy na origem) em (tx,ty)."""
    p = Image.open(AQUI / "recortes" / f"{nome}.png").convert("RGBA")
    rgb = np.asarray(p).astype(np.float32)
    c = rgb[..., :3]
    c = (c - 128) * 1.08 + 134
    cinza = c.mean(2, keepdims=True)
    rgb[..., :3] = (cinza + (c - cinza) * 1.08).clip(0, 255)
    p = Image.fromarray(rgb.astype(np.uint8), "RGBA").resize((int(p.width * esc), int(p.height * esc)), Image.LANCZOS)
    l = camada(); l.paste(p, (int(tx - hx * esc), int(ty - hy * esc)), p)
    a = l.getchannel("A")
    if brilho:
        g = Image.new("RGBA", (W, H), brilho + (0,)); g.putalpha(a.filter(ImageFilter.GaussianBlur(34)).point(lambda v: int(v * 0.75))); img.alpha_composite(g)
    if contorno:
        k = Image.new("RGBA", (W, H), contorno + (0,)); k.putalpha(a.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(1))); img.alpha_composite(k)
    img.alpha_composite(l)

def cartao(img, w, h, x, y, ang, pinta, cor=BRANCO, raio=22, sombra=120, rastro=None):
    """Cartão flutuante inclinado, com sombra e riscos de movimento."""
    m = 50
    c = Image.new("RGBA", (w + 2 * m, h + 2 * m), (0, 0, 0, 0))
    s = c.copy(); ImageDraw.Draw(s).rounded_rectangle([m, m + 18, m + w, m + h + 18], raio, fill=(0, 0, 0, sombra))
    c.alpha_composite(s.filter(ImageFilter.GaussianBlur(18)))
    face = Image.new("RGBA", c.size, (0, 0, 0, 0)); d = ImageDraw.Draw(face)
    d.rounded_rectangle([m, m, m + w, m + h], raio, fill=cor + (255,))
    pinta(d, m, m)
    c.alpha_composite(face)
    c = c.rotate(ang, resample=Image.BICUBIC, expand=True)
    if rastro:
        l = camada(); d = ImageDraw.Draw(l)
        for i, comp in enumerate((90, 140, 70)):
            yl = y + h * (0.25 + 0.25 * i)
            d.line([(x - 18 - comp, yl), (x - 18, yl)], fill=rastro + (170 - 30 * i,), width=6)
        img.alpha_composite(l)
    l = camada(); l.paste(c, (x - m, y - m), c); img.alpha_composite(l)

def linha(img, x, y, texto, peso, tam, cor, largura=None, sombra=True, track=-0.025):
    """Texto na linha de base y; reduz o corpo até caber na largura."""
    def larg(f): return sum(f.getlength(ch) + track * f.size for ch in texto)
    f = F(peso, tam)
    while largura and larg(f) > largura:
        tam -= 2; f = F(peso, tam)
    def pinta(d, dx, dy, fill):
        px = x + dx
        for ch in texto:
            d.text((px, y + dy), ch, font=f, fill=fill, anchor="ls"); px += f.getlength(ch) + track * f.size
    if sombra:
        s = camada(); pinta(ImageDraw.Draw(s), 0, 8, (0, 0, 0, 170)); img.alpha_composite(s.filter(ImageFilter.GaussianBlur(10)))
    pinta(ImageDraw.Draw(img), 0, 0, cor)
    return larg(f)

def faixa(img, x, y, texto, tam, cor_faixa, cor_txt, largura):
    f = F("Black", tam)
    while f.getlength(texto) > largura - 48:
        tam -= 2; f = F("Black", tam)
    w = f.getlength(texto) + 48
    ImageDraw.Draw(img).rectangle([x, y, x + w, y + tam * 1.22], fill=cor_faixa)
    ImageDraw.Draw(img).text((x + 24, y + tam * 0.61), texto, font=f, fill=cor_txt, anchor="lm")

def rotulo(img, texto, cor):
    linha(img, 66, 88, texto, "mono", 30, cor, sombra=False, track=0.18)

def balao(texto, cor_txt, tam=30):
    def p(d, x, y):
        d.text((x + 26, y + 40), texto, font=F("Bold", tam), fill=cor_txt, anchor="lm")
    return p

def salvar(img, nome):
    img.convert("RGB").save(AQUI / f"{nome}.jpg", quality=92)

# ---------- posições do rosto na origem (1920x1080) ----------
V1A, V1B, V2A = ("v1a", 905, 500), ("v1b", 890, 500), ("v2a", 962, 480)

# ================= VÍDEO 1: IA como feedback =================
def lista_feedback(d, x, y):
    d.text((x + 26, y + 38), "feedback da IA", font=F("mono", 27), fill=ACO_E, anchor="lm")
    for i, (w1, ok) in enumerate(((210, True), (250, False), (170, False))):
        cy = y + 92 + i * 48
        d.ellipse([x + 26, cy - 16, x + 58, cy + 16], fill=ACO_E if ok else NOITE)
        if ok: d.line([(x + 34, cy), (x + 40, cy + 7), (x + 51, cy - 7)], fill=BRANCO, width=5)
        else:
            d.line([(x + 42, cy - 9), (x + 42, cy + 2)], fill=BRANCO, width=5); d.ellipse([x + 39, cy + 6, x + 45, cy + 12], fill=BRANCO)
        d.rounded_rectangle([x + 76, cy - 8, x + 76 + w1, cy + 8], 8, fill=(190, 200, 212))

img = fundo(NOITE, ACO, 960, 300, 0.42); grade(img, ACO)
orbitas(img, 950, 340, ACO)
pessoa(img, *V1A, 1.18, 960, 320, brilho=ACO)
rotulo(img, "IA + CARREIRA", ACO)
linha(img, 62, 246, "PEDI", "Black", 156, BRANCO, 640)
linha(img, 62, 386, "FEEDBACK", "Black", 138, BRANCO, 640)
linha(img, 62, 504, "À IA", "Black", 128, ACO, 640)
cartao(img, 380, 232, 400, 448, 5, lista_feedback, rastro=ACO)
salvar(img, "v1_A_grafite")

def lupa(d, x, y):
    d.text((x + 30, y + 40), "seu perfil", font=F("mono", 27), fill=ACO_E, anchor="lm")
    for i, h in enumerate((120, 150, 46, 135)):
        bx = x + 34 + i * 78
        d.rounded_rectangle([bx, y + 230 - h, bx + 52, y + 230], 8, fill=ACO_E if i == 2 else (196, 206, 218))
    d.ellipse([x + 155, y + 130, x + 285, y + 260], outline=NOITE, width=14)
    d.line([(x + 266, y + 244), (x + 322, y + 292)], fill=NOITE, width=22)

img = fundo(PAPEL, ACO, 980, 330, 0.30)
d = ImageDraw.Draw(img); d.rectangle([760, 0, W, H], fill=ACO_E)
orbitas(img, 1010, 330, BRANCO, (260, 340))
pessoa(img, *V1B, 1.2, 1010, 322, contorno=BRANCO)
linha(img, 64, 170, "ACHE SEUS", "Black", 112, NOITE, 660, sombra=False)
faixa(img, 60, 196, "PONTOS FRACOS", 96, NOITE, BRANCO, 700)
cartao(img, 380, 270, 150, 386, -4, lupa, rastro=ACO_E)
salvar(img, "v1_B_manchete")

img = fundo(PETROLEO, MENTA, 300, 380, 0.22); grade(img, MENTA, 18)
orbitas(img, 360, 380, MENTA)
pessoa(img, *V1A, 1.22, 305, 330, contorno=BRANCO, brilho=MENTA)
linha(img, 640, 330, "ELA FOI", "Black", 142, BRANCO, 590)
linha(img, 640, 474, "SINCERA", "Black", 142, MENTA, 590)
cartao(img, 470, 80, 650, 62, 3, balao("Onde eu posso melhorar?", NOITE), rastro=MENTA)
def digitando(d, x, y):
    for i in range(3):
        d.ellipse([x + 34 + i * 46, y + 28, x + 64 + i * 46, y + 58], fill=(NOITE[0], NOITE[1], NOITE[2], 255 - i * 70))
cartao(img, 190, 86, 660, 540, -4, digitando, cor=MENTA)
salvar(img, "v1_C_petroleo")

# ================= VÍDEO 2: empregos em tech =================
def codigo(d, x, y):
    for i, c in enumerate((CINZA, ACO, BRANCO)):
        d.ellipse([x + 22 + i * 30, y + 20, x + 38 + i * 30, y + 36], fill=c)
    for i, (t, c) in enumerate((("SELECT vaga", ACO), ("FROM mercado", BRANCO), ("WHERE ia = TRUE;", CINZA))):
        d.text((x + 28, y + 84 + i * 46), t, font=F("mono", 30), fill=c, anchor="lm")

img = fundo(NOITE, ACO, 960, 300, 0.42); grade(img, ACO)
orbitas(img, 955, 340, ACO)
pessoa(img, *V2A, 1.2, 965, 316, brilho=ACO)
rotulo(img, "IA + TECNOLOGIA", ACO)
linha(img, 62, 232, "CÓDIGO", "Black", 150, BRANCO, 660)
linha(img, 64, 330, "VIROU", "ExtraBold", 98, BRANCO, 660)
linha(img, 62, 462, "COMMODITY", "Black", 130, ACO, 660)
cartao(img, 380, 220, 270, 480, 4, codigo, cor=(24, 33, 45), sombra=170, rastro=ACO)
salvar(img, "v2_A_grafite")

def cargo(texto, sub, ct, cs):
    def p(d, x, y):
        d.text((x + 24, y + 32), sub, font=F("mono", 22), fill=cs, anchor="lm")
        d.text((x + 24, y + 80), texto, font=F("Bold", 34), fill=ct, anchor="lm")
    return p

img = fundo(PAPEL, ACO, 980, 330, 0.30)
d = ImageDraw.Draw(img); d.rectangle([760, 0, W, H], fill=ACO_E)
orbitas(img, 1015, 330, BRANCO, (260, 340))
pessoa(img, *V2A, 1.22, 1012, 318, contorno=BRANCO)
linha(img, 64, 188, "SEU CARGO", "Black", 118, NOITE, 660, sombra=False)
faixa(img, 60, 216, "VAI MUDAR?", 118, NOITE, BRANCO, 700)
cartao(img, 350, 116, 60, 440, -5, cargo("Analista de dados", "antes", NOITE, CINZA), cor=BRANCO)
cartao(img, 370, 116, 396, 548, 4, cargo("Analytics Engineer", "depois", BRANCO, (200, 222, 240)), cor=ACO_E)
seta = camada(); d = ImageDraw.Draw(seta)
d.arc([300, 436, 580, 640], 262, 345, fill=NOITE, width=12)
d.polygon([(588, 540), (548, 506), (594, 488)], fill=NOITE)
img.alpha_composite(seta)
salvar(img, "v2_B_manchete")

img = fundo(PETROLEO, MENTA, 300, 380, 0.22); grade(img, MENTA, 18)
orbitas(img, 360, 380, MENTA)
pessoa(img, *V2A, 1.28, 345, 326, contorno=BRANCO, brilho=MENTA)
linha(img, 650, 262, "SOME OU", "Black", 128, BRANCO, 580)
linha(img, 650, 428, "MUDA?", "Black", 178, MENTA, 580)
cartao(img, 330, 80, 690, 66, 3, balao("meu emprego em TI", NOITE), rastro=MENTA)
def anos(d, x, y):
    d.text((x + 195, y + 45), "15 anos de mercado", font=F("Bold", 32), fill=NOITE, anchor="mm")
cartao(img, 390, 90, 668, 500, -3, anos, cor=MENTA)
salvar(img, "v2_C_petroleo")

# ---------- folha de conferência ----------
nomes = [f"v{v}_{o}" for v in (1, 2) for o in ("A_grafite", "B_manchete", "C_petroleo")]
folha = Image.new("RGB", (1560, 960), (32, 32, 32))
for i, n in enumerate(nomes):
    im = Image.open(AQUI / f"{n}.jpg")
    folha.paste(im.resize((512, 288), Image.LANCZOS), ((i % 3) * 524, (i // 3) * 300))
    folha.paste(im.resize((168, 94), Image.LANCZOS), (i * 180, 620))
folha.crop((0, 0, 1560, 720)).save(AQUI / "folha.jpg", quality=90)
print("ok", max((AQUI / f"{n}.jpg").stat().st_size for n in nomes) // 1024, "KB maior arquivo")
