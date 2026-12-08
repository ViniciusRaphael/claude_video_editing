# -*- coding: utf-8 -*-
"""Identidade das miniaturas (aprovada em 07/12/2026): molde fixo, cor em rodízio limão -> ciano -> rosa.
Uso: python -X utf8 compor_identidade.py <pasta_dos_quadros> (a pasta só é usada se faltar o recorte)."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

AQUI = Path(__file__).parent
SAIDA = AQUI / "identidade"; SAIDA.mkdir(exist_ok=True)
FD = str(Path(__file__).resolve().parents[3] / "fonts_identidade" / "Inter-Black.ttf")
W, H = 1280, 720
FUNDO, BRANCO, PRETO = (10, 12, 14), (248, 250, 250), (8, 10, 12)
CORES = {"limao": (198, 255, 46), "ciano": (34, 215, 255), "rosa": (255, 77, 141)}

recorte_serio = AQUI / "recortes" / "v2c.png"
if not recorte_serio.exists():
    from rembg import remove, new_session
    remove(Image.open(Path(sys.argv[1]) / "f8" / "200.jpg").convert("RGB"), session=new_session("u2net_human_seg"), post_process_mask=True).save(recorte_serio)

def camada(): return Image.new("RGBA", (W, H), (0, 0, 0, 0))

def recorte(nome, hx, hy):
    """Recorte com contraste e a cadeira vermelha dessaturada."""
    a = np.asarray(Image.open(AQUI / "recortes" / f"{nome}.png").convert("RGBA")).astype(np.float32)
    c = a[..., :3]
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    verm = np.clip((r / (g + 8) - 1.75) / 0.35, 0, 1) * np.clip((r / (b + 8) - 1.5) / 0.3, 0, 1)
    verm = np.asarray(Image.fromarray((verm * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32)[..., None] / 255
    oy, ox = np.mgrid[0:c.shape[0], 0:c.shape[1]]  # rosto fica fora, para não acinzentar a boca
    verm = verm * np.clip((np.sqrt(((ox - hx) / 165) ** 2 + ((oy - hy - 30) / 250) ** 2) - 1) / 0.12, 0, 1)[..., None]
    cinza = (c @ np.array([0.30, 0.45, 0.25], np.float32))[..., None] * 0.8
    c = c * (1 - verm) + cinza * verm
    a[..., :3] = ((c - 128) * 1.1 + 135).clip(0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")

def compor(nome, cor, foto, hx, hy, l1, l2, destaque, icone):
    yy, xx = np.mgrid[0:H, 0:W]
    g = np.exp(-(((xx - 990) / 430) ** 2 + ((yy - 330) / 430) ** 2) * 1.4)[..., None] * 0.34
    img = Image.fromarray((np.array(FUNDO) * (1 - g) + np.array(cor) * g).astype(np.uint8)).convert("RGBA")
    p = recorte(foto, hx, hy); e = 1.24
    p = p.resize((int(p.width * e), int(p.height * e)), Image.LANCZOS)
    l = camada(); l.paste(p, (int(990 - hx * e), int(322 - hy * e)), p)
    k = Image.new("RGBA", (W, H), cor + (0,)); k.putalpha(l.getchannel("A").filter(ImageFilter.MaxFilter(19)).filter(ImageFilter.GaussianBlur(1)))
    img.alpha_composite(k); img.alpha_composite(l)
    d = ImageDraw.Draw(img)

    def fonte(t, tam, largura):
        f = ImageFont.truetype(FD, tam)
        while f.getlength(t) > largura:
            tam -= 2; f = ImageFont.truetype(FD, tam)
        return f

    def texto(y, t, tam):
        f = fonte(t, tam, 650)
        s = camada(); ImageDraw.Draw(s).text((56, y + 8), t, font=f, fill=(0, 0, 0, 220), anchor="ls")
        img.alpha_composite(s.filter(ImageFilter.GaussianBlur(10)))
        ImageDraw.Draw(img).text((56, y), t, font=f, fill=BRANCO, anchor="ls")

    texto(190, l1, 156); texto(334, l2, 156)
    f = fonte(destaque, 150, 620)
    larg = f.getlength(destaque) + 56
    d = ImageDraw.Draw(img)
    d.rectangle([46, 374, 46 + larg, 540], fill=cor)
    d.text((46 + larg / 2, 457), destaque, font=f, fill=PRETO, anchor="mm")
    icone(d, cor)
    img.convert("RGB").save(SAIDA / f"{nome}.jpg", quality=92)

def icone_codigo(d, cor):
    d.line([(125, 585), (70, 630), (125, 675)], fill=cor, width=22, joint="curve")
    d.line([(215, 575), (170, 685)], fill=cor, width=22)
    d.line([(260, 585), (315, 630), (260, 675)], fill=cor, width=22, joint="curve")

def icone_balao(d, cor):
    d.rounded_rectangle([60, 570, 250, 668], 34, fill=cor)
    d.polygon([(96, 660), (86, 702), (140, 662)], fill=cor)
    for i in range(3):
        d.ellipse([92 + i * 48, 605, 118 + i * 48, 631], fill=PRETO)

def icone_lupa(d, cor):
    d.ellipse([66, 566, 166, 666], outline=cor, width=20)
    d.line([(150, 650), (208, 704)], fill=cor, width=28)

def icone_troca(d, cor):
    d.line([(66, 602), (230, 602)], fill=cor, width=20)
    d.polygon([(224, 570), (280, 602), (224, 634)], fill=cor)
    d.line([(106, 668), (270, 668)], fill=cor, width=20)
    d.polygon([(112, 636), (56, 668), (112, 700)], fill=cor)

V1, V2 = CORES["limao"], CORES["ciano"]  # próximo vídeo: rosa
compor("v1_A", V1, "v1a", 905, 500, "PEDIR", "FEEDBACK", "À IA", icone_balao)
compor("v1_B", V1, "v1b", 890, 500, "ACHE SEUS", "PONTOS", "FRACOS", icone_lupa)
compor("v2_A", V2, "v2c", 925, 490, "CÓDIGO", "VIROU", "COMMODITY", icone_codigo)
compor("v2_B", V2, "v2c", 925, 490, "SEU", "CARGO", "VAI MUDAR?", icone_troca)

folha = Image.new("RGB", (1036, 700), (32, 32, 32))
for i, n in enumerate(("v1_A", "v1_B", "v2_A", "v2_B")):
    im = Image.open(SAIDA / f"{n}.jpg")
    folha.paste(im.resize((512, 288), Image.LANCZOS), ((i % 2) * 524, (i // 2) * 300))
    folha.paste(im.resize((168, 94), Image.LANCZOS), (i * 180, 604))
folha.save(SAIDA / "folha_final.jpg", quality=90)
print("ok")
