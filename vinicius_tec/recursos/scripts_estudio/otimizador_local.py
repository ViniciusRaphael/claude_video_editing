#!/usr/bin/env python
"""Otimizador local (substituto aberto do que o vidIQ oferece), 100% offline.

Subcomandos:
  titulo  "<título>" [--palavras k1,k2]        nota 0-100 + dicas
  thumb   <imagem> [--titulo "<texto>"]        nota 0-100 + dicas (1280x720, <=2 MB)
  palavras <transcricao.txt> [--n 15]          palavras-chave candidatas (TF-IDF simples + n-gramas)
  tudo    --titulo "..." --thumb img.jpg [--palavras ...]

AVISO: heurísticas baseadas em boas práticas públicas de CTR do YouTube. NÃO é o
modelo do vidIQ e não prevê desempenho real; serve para comparar variações
(A/B) e pegar erros óbvios. Pesos em PESOS_* para calibrar com dados do canal.
"""
import argparse, json, math, os, re, sys, unicodedata
from collections import Counter

STOP = set("""a o as os um uma uns umas de do da dos das em no na nos nas por para pra com sem sobre entre
e ou mas que se como mais menos muito muita já não sim é são foi ser ter tem tinha vai vou isso isto esse essa
esses essas aqui ali lá então tipo né também só até quando porque pelo pela seu sua meu minha você vocês eu nós ele ela
the of and to in is for on with a an""".split())

PODER = {"como", "por que", "porque", "segredo", "erro", "erros", "melhor", "pior", "guia", "passo a passo",
         "grátis", "gratis", "rápido", "rapido", "fácil", "facil", "nunca", "verdade", "novo", "agora",
         "testei", "descobri", "funciona", "sem", "vs", "x", "truque", "dicas", "ia", "2026", "2027"}
CLICKBAIT = {"chocante", "você não vai acreditar", "voce nao vai acreditar", "absurdo", "insano", "bomba", "inacreditável"}


def norm(s):
    return unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()


def clamp(x, lo=0, hi=100):
    return max(lo, min(hi, x))


def banda(v, a, b, c, d):
    """1.0 entre b..c, decai linear até 0 em a e d."""
    if v <= a or v >= d: return 0.0
    if b <= v <= c: return 1.0
    return (v - a) / (b - a) if v < b else (d - v) / (d - c)


# ---------------------------------------------------------------- título
PESOS_TITULO = {"comprimento": 25, "poder": 15, "numero": 10, "curiosidade": 15, "palavra_chave": 20,
                "clareza": 10, "penalidade": -25}


def score_titulo(t, palavras=()):
    dicas, det = [], {}
    n = len(t)
    det["comprimento"] = banda(n, 20, 40, 62, 90)
    if n > 70: dicas.append(f"Título com {n} caracteres: o YouTube corta ~60-70. Encurte.")
    elif n < 30: dicas.append(f"Título curto ({n}); adicione promessa/contexto.")
    tn = norm(t)
    ach = [p for p in PODER if re.search(r"\b" + re.escape(norm(p)) + r"\b", tn)]
    det["poder"] = min(1, len(ach) / 2)
    if not ach: dicas.append("Sem palavra de poder (como, erro, melhor, testei, sem...).")
    det["numero"] = 1.0 if re.search(r"\d", t) else 0.0
    if not det["numero"]: dicas.append("Número/ano concreto costuma aumentar o CTR.")
    cur = (("?" in t) + (":" in t or "|" in t or "-" in t) + bool(re.search(r"\b(sem|mas|porque|por que|nunca|ninguem)\b", tn)))
    det["curiosidade"] = min(1, cur / 2)
    if palavras:
        pk = [norm(p) for p in palavras]
        hit = [p for p in pk if p in tn]
        det["palavra_chave"] = len(hit) / len(pk)
        pos = min((tn.find(p) for p in hit), default=999)
        if hit and pos > 30: det["palavra_chave"] *= 0.7; dicas.append("Mova a palavra-chave principal para o início.")
        if not hit: dicas.append("Nenhuma palavra-chave alvo no título.")
    else:
        det["palavra_chave"] = 0.6
    pal = re.findall(r"\w+", t)
    det["clareza"] = banda(len(pal), 2, 4, 10, 16)
    pen = 0.0
    if sum(c.isupper() for c in t) > 0.4 * max(1, sum(c.isalpha() for c in t)) and n > 12:
        pen += 0.5; dicas.append("CAIXA ALTA em excesso.")
    if t.count("!") > 1 or "???" in t: pen += 0.3; dicas.append("Pontuação exagerada.")
    if any(norm(c) in tn for c in CLICKBAIT): pen += 0.6; dicas.append("Termo sensacionalista (regra do canal: SEO sem sensacionalismo).")
    det["penalidade"] = min(1, pen)
    s = sum(PESOS_TITULO[k] * det[k] for k in PESOS_TITULO)
    return round(clamp(s + 5), 1), det, dicas  # +5 de base


# ---------------------------------------------------------------- thumbnail
def score_thumb(path, titulo=None):
    import numpy as np, cv2
    dicas, det = [], {}
    img = cv2.imread(path)
    if img is None: raise SystemExit("imagem ilegível")
    h, w = img.shape[:2]
    det["tamanho_kb"] = round(os.path.getsize(path) / 1024)
    ok_fmt = (w, h) == (1280, 720) and os.path.getsize(path) <= 2 * 1024 * 1024
    if not ok_fmt: dicas.append(f"Formato {w}x{h}/{det['tamanho_kb']} KB: use 1280x720 e <= 2 MB.")
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(float)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(float)
    # contraste global e luminosidade
    contr = g.std() / 64
    det["contraste"] = round(float(contr), 2)
    c_s = min(1, contr / 0.9)
    if c_s < 0.6: dicas.append("Contraste global baixo: aumente separação figura/fundo.")
    lum = g.mean() / 255
    l_s = banda(lum, 0.1, 0.25, 0.65, 0.92)
    if l_s < .7: dicas.append(f"Luminosidade média {lum:.2f} fora da faixa ideal (0.25-0.65).")
    sat = hsv[..., 1].mean() / 255
    s_s = banda(sat, 0.05, 0.2, 0.6, 0.9)
    # legibilidade em miniatura (168x94 ~ tamanho da sugestão no feed)
    sm = cv2.resize(g, (168, 94), interpolation=cv2.INTER_AREA)
    edges = cv2.Canny(sm.astype("uint8"), 60, 160)
    dens = edges.mean() / 255
    det["bordas_168px"] = round(float(dens), 3)
    d_s = banda(dens, 0.005, 0.03, 0.12, 0.3)
    if dens > 0.12: dicas.append("Muito detalhe: some na miniatura pequena (168 px). Simplifique.")
    if dens < 0.03: dicas.append("Pouco elemento visível em tamanho pequeno.")
    # foco: saliência por contraste local (centro-periferia) e regra dos terços
    blur = cv2.GaussianBlur(g, (0, 0), 25)
    sal = cv2.GaussianBlur(np.abs(g - blur), (0, 0), 10)
    sal /= sal.max() + 1e-6
    ys, xs = np.mgrid[0:h, 0:w]
    cx = float((sal * xs).sum() / sal.sum()) / w
    cy = float((sal * ys).sum() / sal.sum()) / h
    det["centro_saliencia"] = (round(cx, 2), round(cy, 2))
    f_s = 1 - min(1, abs(cx - 0.5) * 0.4 + abs(cy - 0.5) * 0.4 + (0.3 if sal.std() < 0.12 else 0))
    # rosto (Haar) como proxy de conexão humana
    fs = None
    if hasattr(cv2, "CascadeClassifier"):  # OpenCV 4.x; o 5.x removeu (precisaria do modelo YuNet, download)
        face = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        fs = face.detectMultiScale(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), 1.1, 5, minSize=(80, 80))
        det["rostos"] = len(fs)
    else:
        det["rostos"] = "n/d"
        dicas.append("Detecção de rosto indisponível (OpenCV 5); peso neutro.")
    if fs is None:
        fc = 0.6
    elif len(fs):
        area = max(fw * fh for _, _, fw, fh in fs) / (w * h)
        fc = banda(area, 0.01, 0.06, 0.28, 0.6)
        if area < 0.05: dicas.append("Rosto pequeno: amplie o apresentador.")
    else:
        fc = 0.45
        dicas.append("Sem rosto frontal detectado (ok se for recorte de perfil; confira).")
    # texto: região de alto contraste, estimativa via MSER-free: bordas fortes agrupadas
    big = cv2.Canny(g.astype("uint8"), 100, 200)
    big = cv2.dilate(big, np.ones((9, 25), np.uint8))
    n, _, st, _ = cv2.connectedComponentsWithStats(big)
    blocos = [s for s in st[1:] if s[4] > 0.01 * w * h and s[3] < 0.5 * h]
    det["blocos_texto_prov"] = len(blocos)
    t_s = 1.0
    if titulo:
        pal = len(re.findall(r"\w+", titulo))
        if pal > 6: t_s = 0.6; dicas.append("Texto da miniatura longo; use 3-5 palavras grandes.")
    cores = hsv[..., 0][hsv[..., 1] > 60]
    ncor = len(set((cores // 15).astype(int))) if cores.size else 0
    det["matizes"] = int(ncor)
    k_s = 1.0 if ncor <= 4 else 0.7 if ncor <= 6 else 0.4
    if ncor > 6: dicas.append("Paleta dispersa (>6 matizes); limite a 2-3 cores.")
    s = 100 * (0.2 * c_s + 0.1 * l_s + 0.1 * s_s + 0.2 * d_s + 0.1 * f_s + 0.15 * fc + 0.05 * t_s + 0.1 * k_s)
    if not ok_fmt: s -= 10
    return round(clamp(s), 1), det, dicas


# ---------------------------------------------------------------- palavras-chave
def palavras_chave(txt, n=15):
    toks = [w for w in re.findall(r"[a-zà-ú0-9]+", txt.lower()) if len(w) > 2]
    uni = [w for w in toks if w not in STOP]
    c = Counter(uni)
    bi = Counter(f"{a} {b}" for a, b in zip(toks, toks[1:]) if a not in STOP and b not in STOP)
    tri = Counter(f"{a} {b} {c_}" for a, b, c_ in zip(toks, toks[1:], toks[2:]) if a not in STOP and c_ not in STOP)
    tot = len(toks) or 1
    cand = {}
    for k, v in c.items():
        if v >= 3: cand[k] = v * (1 + math.log(len(k)))
    for k, v in bi.items():
        if v >= 2: cand[k] = v * 3.0
    for k, v in tri.items():
        if v >= 2: cand[k] = v * 4.0
    out, vistos = [], []
    for k, v in sorted(cand.items(), key=lambda x: -x[1]):
        if any(k in o or o in k for o in vistos): continue
        out.append((k, round(v, 1))); vistos.append(k)
        if len(out) >= n: break
    return out


# ---------------------------------------------------------------- gancho e ritmo (SRT local)
def ler_srt(path):
    txt = open(path, encoding="utf-8").read().replace("\r", "")
    out = []
    for bl in re.split(r"\n\n+", txt.strip()):
        m = re.search(r"(\d+):(\d+):(\d+),(\d+) --> (\d+):(\d+):(\d+),(\d+)\n(.*)", bl, re.S)
        if m:
            g = list(map(int, m.groups()[:8]))
            out.append((g[0]*3600+g[1]*60+g[2]+g[3]/1000, g[4]*3600+g[5]*60+g[6]+g[7]/1000,
                        " ".join(m.group(9).split())))
    return out


SAUDACAO = re.compile(r"\b(valeu|fala|e a[ií]|ol[aá]|bem[- ]vindos?|tudo bem|oi pessoal|salve|beleza)\b")
PROMESSA = re.compile(r"\b(vou (te )?(mostrar|ensinar)|nesse v[ií]deo|neste v[ií]deo|hoje|voc[eê] vai|aprender|descobrir|como)\b")


def score_gancho(srt):
    segs = ler_srt(srt)
    dicas, det = [], {}
    ini = [t for a, b, t in segs if a < 5.0]
    txt5 = " ".join(ini).lower()
    det["texto_0_5s"] = txt5[:140]
    s = 50
    if SAUDACAO.search(txt5):
        s -= 20; dicas.append("Abre com saudação nos primeiros 5 s: comece pela promessa/resultado e cumprimente depois.")
    if PROMESSA.search(txt5): s += 20
    else: dicas.append("Sem promessa/benefício claro nos primeiros 5 s.")
    if re.search(r"\d", txt5) or "?" in txt5: s += 10
    pal5 = len(txt5.split())
    det["palavras_0_5s"] = pal5
    if pal5 < 8: dicas.append("Início lento (poucas palavras em 5 s).")
    # ritmo geral
    dur = segs[-1][1] if segs else 0
    palavras = sum(len(t.split()) for _, _, t in segs)
    det["palavras_por_min"] = round(palavras / (dur / 60)) if dur else 0
    # lacunas e trechos longos sem mudança (proxy de monotonia: legenda com pausa > 1,5 s)
    gaps = [(b2 - a1, a1) for (a1, b1, _), (b2, _, _) in zip(segs, segs[1:])]
    gaps = [(segs[i+1][0] - segs[i][1], segs[i][1]) for i in range(len(segs)-1)]
    longos = [(round(g, 1), round(t)) for g, t in gaps if g > 1.5]
    det["pausas_maiores_1_5s"] = longos[:10]
    if det["palavras_por_min"] and det["palavras_por_min"] < 110: dicas.append("Fala lenta (<110 palavras/min): considere cortar pausas/enrolação.")
    # repetição de abertura de frases e muletas
    mut = Counter(w for _, _, t in segs for w in re.findall(r"\b(tipo|né|então|assim|basicamente|enfim)\b", t.lower()))
    det["muletas"] = dict(mut)
    if sum(mut.values()) > 0.01 * max(1, palavras): dicas.append(f"Muletas frequentes: {dict(mut)}.")
    # pedido de inscrição: nunca no início (primeiros 15 s) nem ausente
    ins = [round(a) for a, _, t in segs if re.search(r"inscre|sino", t.lower())]
    det["pedido_inscricao_s"] = ins[:5]
    if ins and ins[0] < 15: dicas.append("Pedido de inscrição muito cedo (<15 s): antes entregue valor.")
    if not ins: dicas.append("Sem pedido de inscrição na fala.")
    return clamp(s), det, dicas


# ---------------------------------------------------------------- ranking de variantes (A/B local)
def ranking(titulos, palavras):
    r = [(score_titulo(t, palavras)[0], t) for t in titulos]
    return sorted(r, reverse=True)


# ---------------------------------------------------------------- preview de feed
def preview(thumb, titulo, pasta_refs, saida, canal="Vinicius Tec"):
    from PIL import Image, ImageDraw, ImageFont
    import glob, random
    refs = sorted(glob.glob(os.path.join(pasta_refs, "**", "*.jp*g"), recursive=True) +
                  glob.glob(os.path.join(pasta_refs, "**", "*.png"), recursive=True))
    random.Random(7).shuffle(refs)
    W, H, tw, th = 1280, 720, 300, 169
    pos = refs[:5] + [thumb]; random.Random(3).shuffle(pos)
    fonte = None
    for f in ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"):
        if os.path.exists(f): fonte = f; break
    F = lambda n: ImageFont.truetype(fonte, n) if fonte else ImageFont.load_default()
    for modo, bg, fg in (("claro", (255, 255, 255), (15, 15, 15)), ("escuro", (15, 15, 15), (240, 240, 240))):
        im = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(im)
        for i, pth in enumerate(pos):
            x, y = 30 + (i % 3) * 410, 30 + (i // 3) * 330
            t = Image.open(pth).convert("RGB").resize((tw + 70, th + 40))
            im.paste(t.crop((0, 0, 370, 209)), (x, y))
            tt = titulo if pth == thumb else os.path.splitext(os.path.basename(pth))[0][:60]
            d.text((x, y + 215), tt[:58], font=F(18), fill=fg)
            d.text((x, y + 242), canal if pth == thumb else "Canal de referência", font=F(14), fill=(130, 130, 130))
            if pth == thumb: d.rectangle([x - 3, y - 3, x + 372, y + 211], outline=(255, 60, 60), width=3)
        im.save(saida.replace(".png", f"_{modo}.png"))
    return saida.replace(".png", "_claro.png"), saida.replace(".png", "_escuro.png")


# ---------------------------------------------------------------- calibração manual (CSV exportado do Studio ou digitado)
def calibrar(csvpath, saida_json):
    """CSV com colunas: titulo,ctr  (ctr em %, copie do YouTube Studio; sem API).
    Ajusta pesos por regressão ridge sobre as características do título."""
    import csv, numpy as np
    linhas = list(csv.DictReader(open(csvpath, encoding="utf-8-sig")))
    X, y = [], []
    chaves = [k for k in PESOS_TITULO if k != "palavra_chave"]
    for l in linhas:
        _, det, _ = score_titulo(l["titulo"])
        X.append([det[k] for k in chaves]); y.append(float(str(l["ctr"]).replace(",", ".").replace("%", "")))
    X, y = np.array(X), np.array(y)
    if len(y) < 8: raise SystemExit(f"Só {len(y)} vídeos: use >= 8 (ideal 20+) para não ajustar ruído.")
    A = np.c_[X, np.ones(len(y))]
    w = np.linalg.solve(A.T @ A + 1.0 * np.eye(A.shape[1]), A.T @ y)
    pred = A @ w
    r = float(np.corrcoef(pred, y)[0, 1]) if y.std() > 0 else 0.0
    res = {"n": len(y), "correlacao": round(r, 2), "pesos": dict(zip(chaves + ["base"], map(lambda v: round(float(v), 3), w)))}
    json.dump(res, open(saida_json, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("titulo"); a.add_argument("t"); a.add_argument("--palavras", default="")
    b = sp.add_parser("thumb"); b.add_argument("img"); b.add_argument("--titulo")
    c = sp.add_parser("palavras"); c.add_argument("arq"); c.add_argument("--n", type=int, default=15)
    d = sp.add_parser("tudo"); d.add_argument("--titulo", required=True); d.add_argument("--thumb", required=True)
    d.add_argument("--palavras", default="")
    e = sp.add_parser("gancho"); e.add_argument("srt")
    f = sp.add_parser("ranking"); f.add_argument("titulos", nargs="+"); f.add_argument("--palavras", default="")
    g = sp.add_parser("preview"); g.add_argument("thumb"); g.add_argument("--titulo", required=True)
    g.add_argument("--refs", default="vinicius_tec/recursos/documentos/thumbnails_referencias"); g.add_argument("--saida", default="preview_feed.png")
    h = sp.add_parser("calibrar"); h.add_argument("csv"); h.add_argument("--saida", default="pesos_calibrados.json")
    r = ap.parse_args()
    pk = [p.strip() for p in getattr(r, "palavras", "").split(",") if p.strip()] if hasattr(r, "palavras") and isinstance(r.palavras, str) else []
    out = {}
    if r.cmd in ("titulo", "tudo"):
        s, det, dicas = score_titulo(r.t if r.cmd == "titulo" else r.titulo, pk)
        out["titulo"] = {"nota": s, "detalhe": det, "dicas": dicas}
    if r.cmd in ("thumb", "tudo"):
        s, det, dicas = score_thumb(r.img if r.cmd == "thumb" else r.thumb, r.titulo if r.cmd == "thumb" else r.titulo)
        out["thumb"] = {"nota": s, "detalhe": det, "dicas": dicas}
    if r.cmd == "gancho":
        sc, det, dicas = score_gancho(r.srt); out["gancho"] = {"nota": sc, "detalhe": det, "dicas": dicas}
    if r.cmd == "ranking":
        out["ranking"] = ranking(r.titulos, pk)
    if r.cmd == "preview":
        out["preview"] = preview(r.thumb, r.titulo, r.refs, r.saida)
    if r.cmd == "calibrar":
        out["calibracao"] = calibrar(r.csv, r.saida)
    if r.cmd == "palavras":
        out["palavras"] = palavras_chave(open(r.arq, encoding="utf-8").read(), r.n)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
