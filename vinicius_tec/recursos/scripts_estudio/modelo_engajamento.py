#!/usr/bin/env python
"""Modelo de engajamento treinado no corpus do nicho (dados_nicho/, gerado por coletar_nicho.py). Offline.

  treinar                                  ajusta e valida (CV agrupada por canal); salva modelo.json
  pontuar --titulo "..." [--thumb img] [--duracao seg]
                                           nota 0-100 = percentil da previsão no corpus + o que mais pesa

Alvo: log(views / mediana dos outros uploads do canal). A nota diz "quão acima da média do próprio canal
esse empacotamento costuma ficar no nicho". Correlação, não causa; o rho da validação cruzada diz quanto confiar.
"""
import argparse, json, os, re, sys, unicodedata
import numpy as np

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dados_nicho")
PODER = ["como", "por que", "melhor", "pior", "erro", "segredo", "nunca", "verdade", "testei", "sem", "vs", "grátis",
         "gratis", "guia", "passo a passo", "agora", "novo", "fácil", "facil", "rápido", "rapido"]


def _n(s): return unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()


def f_titulo(t, dur=None):
    tn = _n(t); pal = re.findall(r"\w+", t); letras = [c for c in t if c.isalpha()]
    d = {
        "t_chars": len(t), "t_palavras": len(pal),
        "t_digito": float(bool(re.search(r"\d", t))), "t_ano": float(bool(re.search(r"20[2-3]\d", t))),
        "t_interrog": float("?" in t), "t_dois_pontos": float(bool(re.search(r"[:|]", t))),
        "t_parenteses": float(bool(re.search(r"[(\[]", t))),
        "t_caixa_alta": sum(c.isupper() for c in letras) / max(1, len(letras)),
        "t_poder": sum(bool(re.search(r"\b" + re.escape(_n(p)) + r"\b", tn)) for p in PODER),
        "t_ia": float(bool(re.search(r"\b(ia|ai|chatgpt|gpt|claude|gemini|agentes?)\b", tn))),
        "t_exclam": float("!" in t), "t_voce": float(bool(re.search(r"\b(voce|seu|sua|seus|suas)\b", tn))),
        "t_pt": float(bool(re.search(r"\b(o|a|de|que|para|como|com|em)\b", tn))),
        "dur_min": (dur or 0) / 60.0,
    }
    return d


def f_thumb(path):
    import cv2
    img = cv2.imread(path)
    if img is None: return None
    img = cv2.resize(img, (320, 180), interpolation=cv2.INTER_AREA)
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(float); hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(float)
    b, gg, r = [img[..., i].astype(float) for i in range(3)]
    rg, yb = r - gg, 0.5 * (r + gg) - b
    colorful = np.sqrt(rg.std() ** 2 + yb.std() ** 2) + 0.3 * np.sqrt(rg.mean() ** 2 + yb.mean() ** 2)
    sm = cv2.resize(g, (168, 94), interpolation=cv2.INTER_AREA).astype("uint8")
    ed = cv2.Canny(sm, 60, 160).mean() / 255
    blur = cv2.GaussianBlur(g, (0, 0), 7); sal = cv2.GaussianBlur(np.abs(g - blur), (0, 0), 3); sal /= sal.max() + 1e-6
    ys, xs = np.mgrid[0:180, 0:320]
    cx = float((sal * xs).sum() / sal.sum()) / 320; cy = float((sal * ys).sum() / sal.sum()) / 180
    cores = hsv[..., 0][hsv[..., 1] > 60]
    return {
        "i_contraste": g.std() / 64, "i_lum": g.mean() / 255, "i_sat": hsv[..., 1].mean() / 255,
        "i_bordas": ed, "i_cx": cx, "i_cy": cy, "i_colorido": colorful / 100,
        "i_matizes": float(len(set((cores // 15).astype(int)))) if cores.size else 0.0,
        "i_dir_esq": float(g[:, 160:].mean() - g[:, :160].mean()) / 255,
        "i_centro_sal": float(sal[45:135, 80:240].mean()),
    }


def carregar():
    rows = [json.loads(l) for l in open(os.path.join(RAIZ, "corpus.jsonl"), encoding="utf-8")]
    por = {}
    for r in rows: por.setdefault(r["canal_id"], []).append(r)
    out = []
    for c, vs in por.items():
        if len(vs) < 6: continue
        for v in vs:
            outros = [x["views"] for x in vs if x["id"] != v["id"]]
            v["y"] = float(np.log((v["views"] + 1) / (np.median(outros) + 1)))
            out.append(v)
    return out


def ridge(X, y, lam):
    A = np.c_[X, np.ones(len(y))]; I = np.eye(A.shape[1]); I[-1, -1] = 0
    return np.linalg.solve(A.T @ A + lam * I, A.T @ y)


def treinar():
    from scipy.stats import spearmanr
    dados = carregar()
    for v in dados:
        v["f"] = f_titulo(v["titulo"], v.get("duracao"))
        p = os.path.join(RAIZ, "thumbs", v["id"] + ".jpg")
        ft = f_thumb(p) if os.path.exists(p) else None
        v["ft"] = ft
    res = {}
    for nome, filtro, usar_thumb in (("titulo", lambda v: True, False), ("titulo+thumb", lambda v: v["ft"] is not None, True)):
        D = [v for v in dados if filtro(v)]
        nomes = list(D[0]["f"].keys()) + (list(D[0]["ft"].keys()) if usar_thumb else [])
        X = np.array([[*v["f"].values(), *(v["ft"].values() if usar_thumb else [])] for v in D], float)
        y = np.array([v["y"] for v in D]); canais = np.array([v["canal_id"] for v in D])
        mu, sd = X.mean(0), X.std(0) + 1e-9; Z = (X - mu) / sd
        uc = np.unique(canais); rng = np.random.default_rng(0); rng.shuffle(uc); folds = np.array_split(uc, 5)
        melhor = None
        for lam in (1, 10, 50, 200, 1000):
            pred = np.zeros(len(y))
            for fo in folds:
                te = np.isin(canais, fo)
                w = ridge(Z[~te], y[~te], lam); pred[te] = np.c_[Z[te], np.ones(te.sum())] @ w
            rho = spearmanr(pred, y)[0]
            if melhor is None or rho > melhor[0]: melhor = (rho, lam)
        rho, lam = melhor
        w = ridge(Z, y, lam)
        # intervalo do rho por bootstrap de vídeos
        pred_in = np.c_[Z, np.ones(len(y))] @ w
        res[nome] = {"n": len(y), "canais": int(len(uc)), "rho_cv": round(float(rho), 3), "lambda": lam,
                     "mu": mu.tolist(), "sd": sd.tolist(), "w": w.tolist(), "nomes": nomes,
                     "pred_corpus": np.sort(pred_in).tolist()}
        print(f"[{nome}] n={len(y)} canais={len(uc)} Spearman CV (canais não vistos)={rho:.3f} lambda={lam}")
        top = sorted(zip(nomes, w[:-1]), key=lambda x: -abs(x[1]))[:8]
        print("   maiores pesos (padronizados):", ", ".join(f"{k}={v:+.2f}" for k, v in top))
    json.dump(res, open(os.path.join(RAIZ, "modelo.json"), "w"), ensure_ascii=False)


def pontuar(titulo, thumb=None, dur=None):
    m = json.load(open(os.path.join(RAIZ, "modelo.json")))
    nome = "titulo+thumb" if thumb else "titulo"; M = m[nome]
    f = f_titulo(titulo, dur); vals = list(f.values())
    if thumb: vals += list(f_thumb(thumb).values())
    z = (np.array(vals) - np.array(M["mu"])) / np.array(M["sd"]); w = np.array(M["w"])
    p = float(z @ w[:-1] + w[-1])
    pc = np.array(M["pred_corpus"]); pct = float((pc < p).mean() * 100)
    contrib = sorted(zip(M["nomes"], z * w[:-1], vals), key=lambda x: x[1])
    print(json.dumps({"modelo": nome, "nota_percentil": round(pct, 1), "previsao_log_razao": round(p, 3),
                      "razao_prevista_vs_media_canal": round(float(np.exp(p)), 2),
                      "confianca_rho_cv": M["rho_cv"], "n_treino": M["n"],
                      "puxam_para_baixo": [(k, round(float(c), 2)) for k, c, _ in contrib[:4] if c < 0],
                      "puxam_para_cima": [(k, round(float(c), 2)) for k, c, _ in contrib[::-1][:4] if c > 0]},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="c", required=True)
    sp.add_parser("treinar")
    p = sp.add_parser("pontuar"); p.add_argument("--titulo", required=True); p.add_argument("--thumb"); p.add_argument("--duracao", type=float)
    r = ap.parse_args()
    treinar() if r.c == "treinar" else pontuar(r.titulo, r.thumb, r.duracao)
