"""Recorte limpo da pessoa para miniaturas.
Uso: .venv\Scripts\python.exe preparar_pessoa.py <quadro.png|jpg> <saida.png> [--clarear 0.8] [--sem-encosto]
rembg u2net + alpha matting, maior componente, buracos preenchidos, feather ~2 px,
descontaminacao de cor nas bordas. --clarear G: gamma (<1 clareia). --sem-encosto: apaga de forma suave
o escuro do encosto da cadeira nas laterais do tronco. Imprime a bbox (x0,y0,x1,y1)."""
import argparse
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi


def principal(a, lim=0.5):
    m = a > lim
    lab, n = ndi.label(m)
    if n > 1:
        tam = ndi.sum(m, lab, range(1, n + 1))
        m = lab == (1 + int(np.argmax(tam)))
    return ndi.binary_fill_holes(m)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada"); ap.add_argument("saida")
    ap.add_argument("--clarear", type=float, default=1.0)
    ap.add_argument("--sem-encosto", action="store_true")
    ap.add_argument("--feather", type=float, default=2.0)
    o = ap.parse_args()
    from rembg import remove, new_session
    im = Image.open(o.entrada).convert("RGB")
    out = remove(im, session=new_session("u2net"), alpha_matting=True,
                 alpha_matting_foreground_threshold=240, alpha_matting_background_threshold=15,
                 alpha_matting_erode_size=8)
    rgba = np.array(out).astype(np.float32)
    a = rgba[..., 3] / 255.0
    m = principal(a)
    a = np.where(m, np.maximum(a, 0.0), 0.0)
    a = np.where(ndi.binary_dilation(m, iterations=1), a, 0)
    a = np.where(m & (a < 0.98) & (ndi.binary_erosion(m, iterations=3)), 1.0, a)  # miolo opaco (buracos)
    rgb = rgba[..., :3]
    if o.sem_encosto:
        luma = rgb @ np.array([.299, .587, .114])
        ys, xs = np.nonzero(m)
        cx = np.median(xs); larg = xs.max() - xs.min()
        topo = ys.min(); altura = ys.max() - ys.min()
        yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
        lateral = (np.abs(xx - cx) > 0.30 * larg) & (yy > topo + 0.30 * altura)
        t = np.clip((luma - 35) / 40, 0, 1); t = t * t * (3 - 2 * t)
        a = np.where(lateral, a * t, a)
        a = ndi.gaussian_filter(a, 1.5)
        m2 = principal(a, 0.3)
        a = np.where(m2, a, 0)
    # descontaminacao: bordas recebem a cor do interior mais proximo
    nucleo = ndi.binary_erosion(a > 0.98, iterations=3)
    idx = ndi.distance_transform_edt(~nucleo, return_distances=False, return_indices=True)
    borda = (a > 0) & ~nucleo
    rgb = np.where(borda[..., None], rgb[idx[0], idx[1]] * 0.85 + rgb * 0.15, rgb)
    # feather
    a = np.array(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(o.feather / 2))) / 255.0
    if o.clarear != 1.0:
        rgb = 255 * (np.clip(rgb, 0, 255) / 255) ** o.clarear
    res = np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8)
    img = Image.fromarray(res, "RGBA"); img.save(o.saida)
    print("bbox", img.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox(), img.size)


if __name__ == "__main__":
    main()
