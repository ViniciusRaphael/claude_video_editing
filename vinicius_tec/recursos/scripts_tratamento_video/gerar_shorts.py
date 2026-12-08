"""Gera Shorts 9:16 de qualquer projeto: titulo estilo capa sobre a webcam cheia (ate 2,8 s), depois B-roll 1080x608
no topo e webcam 1080x1312 embaixo (cenas com alfa: so o texto sobre a webcam cheia), legenda ASS palavra a palavra
em ambar, audio com fade de 80 ms e loudnorm em 2 passadas (-14 LUFS, TP -1,5), capa 3D e folha.

Uso (da raiz do repositorio):
  python vinicius_tec/recursos/scripts_tratamento_video/gerar_shorts.py vinicius_tec/<projeto>
      [--etapas prep,capa,video,folha] [--ids s01,s02] [--sem-broll] [--saida <pasta>]

Entradas do projeto:
  video/<nome da pasta>.mp4                  webcam (base)
  som_fundo/mix_final.m4a                    audio
  broll_revisao/v3/palavras.json             tempos das palavras (legenda)
  timeline.json + broll_revisao/v3/clipes/   B-roll do longo
  a_aprovar/6_shorts/shorts.json             trechos. Lista de {"id", "inicio", "fim", "linha1", "linha2"[, "t_capa"]}
      ou objeto {"shorts": [...], "correcoes": {"errado": "certo"}, "palavras": "<caminho relativo ao projeto>"}.
      t_capa (opcional, s na linha do tempo do longo) fixa o quadro da capa; sem ele, o rosto de maior confianca.
Temporarios em a_aprovar/6_shorts/_tmp/; saida padrao a_aprovar/6_shorts/.
"""
import argparse
import json
import os
import re
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
VT = os.path.dirname(os.path.dirname(AQUI))             # vinicius_tec
RAIZ = os.path.dirname(VT)                              # raiz do repositorio
FONTES = os.path.join(VT, "recursos", "fonts_identidade")
MODELO_FACE = os.path.join(VT, "recursos", "modelos_face", "face_detection_yunet_2023mar.onnx")

# definidos por configurar(projeto)
PROJ = SAIDA = TMP = VIDEO = MIX = PALAVRAS = TIMELINE = CLIPES = None
SRC_W = SRC_H = CROP_W = None
SHORTS = {}      # id: (inicio, fim, linha1 da chamada, linha2 em ambar)
T_CAPA = {}      # id: tempo fixo da capa (opcional)
CORRECOES = {}   # correcoes de palavras do Whisper na legenda

AMBAR = (251, 176, 36)
ASS_AMBAR = "&H0024B0FB&"
ASS_BRANCO = "&H00FFFFFF&"
W, H = 1080, 1920


def _probe():
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", VIDEO], capture_output=True, text=True).stdout.split()[0].split(",")
    return int(o[0]), int(o[1])


def resolver_projeto(arg):
    for base in (os.getcwd(), RAIZ):
        p = os.path.abspath(os.path.join(base, arg))
        if os.path.isdir(p):
            return p
    sys.exit(f"projeto nao encontrado: {arg}")


def configurar(proj):
    global PROJ, SAIDA, TMP, VIDEO, MIX, PALAVRAS, TIMELINE, CLIPES, SRC_W, SRC_H, CROP_W, SHORTS, T_CAPA, CORRECOES
    PROJ = proj
    nome = os.path.basename(os.path.normpath(proj))
    SAIDA = os.path.join(PROJ, "a_aprovar", "6_shorts")
    TMP = os.path.join(SAIDA, "_tmp")
    VIDEO = os.path.join(PROJ, "video", f"{nome}.mp4")   # webcam 1920x1080 (o video_zoom sai em 720p)
    MIX = os.path.join(PROJ, "som_fundo", "mix_final.m4a")
    PALAVRAS = os.path.join(PROJ, "broll_revisao", "v3", "palavras.json")
    TIMELINE = os.path.join(PROJ, "timeline.json")
    CLIPES = os.path.join(PROJ, "broll_revisao", "v3", "clipes")
    cfg_arq = os.path.join(SAIDA, "shorts.json")
    if not os.path.exists(cfg_arq):
        sys.exit(f"falta {cfg_arq}")
    cfg = json.load(open(cfg_arq, encoding="utf-8"))
    lista = cfg if isinstance(cfg, list) else cfg.get("shorts", [])
    if isinstance(cfg, dict):
        CORRECOES = cfg.get("correcoes", {})
        if cfg.get("palavras"):
            PALAVRAS = os.path.join(PROJ, cfg["palavras"])
    SHORTS = {s["id"]: (float(s["inicio"]), float(s["fim"]), s["linha1"], s["linha2"]) for s in lista}
    T_CAPA = {s["id"]: float(s["t_capa"]) for s in lista if s.get("t_capa") is not None}
    for arq in (VIDEO, MIX, PALAVRAS):
        if not os.path.exists(arq):
            sys.exit(f"falta {arq}")
    SRC_W, SRC_H = _probe()
    CROP_W = int(SRC_H * 9 / 16) // 2 * 2  # 1080 -> 606


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)


# ---------------- rosto / recorte ----------------
def detectar_rosto(ini, fim):
    cap = cv2.VideoCapture(VIDEO)
    det = cv2.FaceDetectorYN.create(MODELO_FACE, "", (640, 360), 0.6)
    amostras = []
    t = ini + 0.3
    while t < fim - 0.2:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        if ok:
            _, f = det.detect(cv2.resize(fr, (640, 360)))
            if f is not None and len(f):
                b = max(f, key=lambda r: r[-1])
                x, y, w, h = [v * SRC_W / 640 for v in b[:4]]
                amostras.append((t, x + w / 2, y + h / 2, w, h, float(b[-1])))
        t += 0.5
    cap.release()
    if not amostras:
        return {"cx": SRC_W / 2, "cy": SRC_H * 0.42, "fw": 250, "fh": 300, "t_capa": ini + 2, "n": 0}
    a = np.array(amostras)
    cx, cy = float(np.median(a[:, 1])), float(np.median(a[:, 2]))
    # capa: amostra de maior confianca perto da mediana (rosto bem enquadrado)
    dist = np.hypot(a[:, 1] - cx, a[:, 2] - cy)
    cand = a[dist < 40] if (dist < 40).any() else a
    best = cand[np.argmax(cand[:, 5])]
    return {"cx": cx, "cy": cy, "fw": float(np.median(a[:, 3])), "fh": float(np.median(a[:, 4])),
            "t_capa": float(best[0]), "n": len(amostras)}


def crop_x(cx):
    x = int(round(cx - CROP_W / 2))
    x = max(0, min(SRC_W - CROP_W, x))
    return x - (x % 2)


# ---------------- legenda ----------------
def palavras_do_trecho(ini, fim):
    dados = json.load(open(PALAVRAS, encoding="utf-8"))
    # segmentos do Whisper se sobrepoem (palavras duplicadas): o segmento mais novo substitui o trecho sobreposto
    todas = []
    for seg in sorted(dados, key=lambda s: s["inicio"]):
        ini_seg = min(p["t"] for p in seg["palavras"]) if seg["palavras"] else seg["inicio"]
        todas = [p for p in todas if p["t"] < ini_seg - 0.05]
        todas.extend(seg["palavras"])
    out = []
    for _ in [0]:
        for p in todas:
            if p["t"] >= ini - 0.05 and p["fim"] <= fim + 0.15:
                w = p["w"].strip()
                core = re.sub(r"[^\wÀ-ÿ]", "", w)
                if core in CORRECOES:
                    w = w.replace(core, CORRECOES[core])
                out.append({"t": p["t"] - ini, "fim": p["fim"] - ini, "w": w})
    out.sort(key=lambda p: p["t"])
    return out


def agrupar(ps):
    grupos, g = [], []
    for i, p in enumerate(ps):
        if g:
            prev = g[-1]
            chars = sum(len(x["w"]) + 1 for x in g) + len(p["w"])
            limite = 4 if chars <= 14 else 3
            if (len(g) >= limite or chars > 17 or re.search(r"[.?!]$", prev["w"])
                    or p["t"] - prev["fim"] > 0.4):
                grupos.append(g)
                g = []
        g.append(p)
    if g:
        grupos.append(g)
    return grupos


def limpa(w):
    return re.sub(r"[,.;:]+$", "", w).replace("{", "").replace("}", "")


def ts(s):
    s = max(0.0, s)
    h = int(s // 3600); m = int(s % 3600 // 60); sec = s % 60
    return f"{h}:{m:02d}:{sec:05.2f}"


def gerar_ass(sid, ps, dur, faixas_painel=(), fim_titulo=2.8, sufixo="", titulo_ass=True):
    """faixas_painel: [(a, b)] em que o B-roll ocupa a metade de cima; ali a legenda desce (estilo LegB)."""
    _, _, l1, l2 = SHORTS[sid]
    cab = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Leg,Inter,86,{ASS_BRANCO},{ASS_BRANCO},&H00101010&,&H90000000&,-1,0,0,0,100,100,0,0,1,7,4,2,60,60,440,1
Style: LegB,Inter,80,{ASS_BRANCO},{ASS_BRANCO},&H00101010&,&H90000000&,-1,0,0,0,100,100,0,0,1,7,4,2,60,60,{LEGB_MARGEM},1
Style: Tit,Inter,92,{ASS_BRANCO},{ASS_BRANCO},&H00101010&,&HA0000000&,-1,0,0,0,100,100,1,0,1,8,5,8,50,50,230,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    # titulo do gancho: 0 a 2,8 s, entra com leve escala (pop) e sai com fade
    if titulo_ass:
      ev.append(f"Dialogue: 1,{ts(0)},{ts(fim_titulo)},Tit,,0,0,0,,{{\\fad(120,{min(300, int(fim_titulo * 250))})\\fscx88\\fscy88\\t(0,180,\\fscx100\\fscy100)}}"
              f"{l1}\\N{{\\c{ASS_AMBAR}}}{l2}")
    grupos = agrupar(ps)
    for gi, g in enumerate(grupos):
        g_ini = g[0]["t"]
        prox = grupos[gi + 1][0]["t"] if gi + 1 < len(grupos) else dur
        g_fim = min(prox, g[-1]["fim"] + 0.5, dur)
        for wi, p in enumerate(g):
            a = p["t"] if wi else g_ini
            b = g[wi + 1]["t"] if wi + 1 < len(g) else g_fim
            if b - a < 0.02:
                continue
            partes = []
            for k, q in enumerate(g):
                txt = limpa(q["w"])
                if k == wi:
                    partes.append(f"{{\\c{ASS_AMBAR}}}{txt}{{\\c{ASS_BRANCO}}}")
                else:
                    partes.append(txt)
            pop = "{\\fscx92\\fscy92\\t(0,90,\\fscx100\\fscy100)}" if wi == 0 else ""
            estilo = "LegB" if any(fa - 0.01 <= a < fb for fa, fb in faixas_painel) else "Leg"
            ev.append(f"Dialogue: 0,{ts(a)},{ts(b)},{estilo},,0,0,0,,{pop}{' '.join(partes)}")
    caminho = os.path.join(TMP, f"{sid}{sufixo}.ass")
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(cab + "\n".join(ev) + "\n")
    with open(os.path.join(TMP, f"{sid}_texto.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(" ".join(limpa(q["w"]) for q in g) for g in grupos))
    return caminho


# ---------------- audio ----------------
def medir_loudnorm(sid, ini, dur):
    af = (f"afade=t=in:d=0.08,afade=t=out:st={dur - 0.08:.3f}:d=0.08,"
          "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json")
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-ss", f"{ini:.3f}", "-t", f"{dur:.3f}", "-i", MIX,
             "-af", af, "-f", "null", "-"])
    js = json.loads(r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1])
    return js


def medir_final(arq):
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", arq, "-af", "ebur128=peak=true", "-f", "null", "-"])
    tail = r.stderr[r.stderr.rfind("Summary"):]
    i = re.search(r"I:\s+(-?[\d.]+) LUFS", tail)
    tp = re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail)
    return float(i.group(1)), float(tp.group(1))


# ---------------- B-roll (cenas do longo aprovado, timeline.json) ----------------
# Layout 9:16 aprovado: B-roll 16:9 (1080x608) na metade de cima, logo abaixo do titulo do gancho, sobre o proprio
# clipe desfocado; webcam recortada embaixo (rosto inteiro); legenda desce (LegB). Cenas com alfa (.mov: texto_lateral,
# sobreposicao, fundo transparente): so o texto (caixa do alfa) reescalado acima da cabeca, sobre a webcam cheia.
PAINEL_Y, PAINEL_H = 0, 608             # B-roll 1080x608 no topo (29/11/2026: sem espaco reservado ao titulo; o titulo so aparece antes do B-roll)
CAM_Y = PAINEL_Y + PAINEL_H             # 608: webcam de 608 a 1920 (1080x1312)
CAM_H = H - CAM_Y
LEGB_MARGEM = 80                        # legenda na fase com B-roll: rodape, sobre o peito, fora do rosto
TOL_DUR = 0.1                           # clipe 2D/3D so entra se a duracao bater com a cena (render pronto)
TRANSP_LAYOUTS = {"texto_lateral", "sobreposicao"}
# cartao_cam: o cartao da webcam vazio fica estranho recortado -> usa so o lado do texto (janela 16:9) ampliado.
# split/split_dir/pip: a area da webcam do clipe e so o fundo em gradiente (conferido no quadro) -> clipe inteiro.
SO_LADO = {"cartao_cam"}


def _probe_clipe(arq):
    r = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=pix_fmt:format=duration",
             "-of", "default=nw=1", arq])
    if r.returncode:
        return None
    d = dict(l.split("=", 1) for l in r.stdout.split() if "=" in l)
    try:
        return {"dur": float(d["duration"]), "alfa": "a" in d.get("pix_fmt", "").replace("yuv", "").replace("gray", "")}
    except (KeyError, ValueError):
        return None


def cenas_do_short(sid):
    """Cenas da timeline que tocam o Short, com o clipe resolvido e checado. Devolve (usadas, puladas)."""
    ini, fim, _, _ = SHORTS[sid]
    tl = json.load(open(TIMELINE, encoding="utf-8"))
    usadas, puladas = [], []
    for c in tl.get("broll", []):
        c_ini, c_fim = c["inicio"], c["inicio"] + c["duracao"]
        a, b = max(c_ini, ini), min(c_fim, fim)
        if b - a < 0.5:
            continue
        cid, layout = c["id"], c.get("layout") or ""
        stock = c.get("origem", "").lower().startswith("v") or "stock" in (c.get("clipe") or "")
        if c.get("clipe"):
            cands = [os.path.join(PROJ, c["clipe"])]
        else:
            cands = [os.path.join(CLIPES, f"{cid}_{cid}.{e}") for e in ("mov", "mp4")]
        existentes = [x for x in cands if os.path.exists(x)]   # mais recente: um .mov/.mp4 velho de render anterior nao vence
        arq = max(existentes, key=os.path.getmtime) if existentes else None
        reg = {"id": cid, "a": round(a - ini, 3), "b": round(b - ini, 3), "off": round(a - c_ini, 3),
               "layout": layout or ("stock" if stock else "?"), "arq": arq}
        pb = _probe_clipe(arq) if arq else None
        if not pb:
            puladas.append({**reg, "motivo": "clipe ausente ou ilegivel (render em andamento?)"}); continue
        ok = pb["dur"] >= c["duracao"] - TOL_DUR if stock else abs(pb["dur"] - c["duracao"]) <= TOL_DUR
        if not ok:
            puladas.append({**reg, "motivo": f"duracao do clipe {pb['dur']:.2f}s x cena {c['duracao']:.2f}s"}); continue
        transp = pb["alfa"] and (layout in TRANSP_LAYOUTS or c.get("fundo") == "transparente" or not layout)
        reg["modo"] = "texto" if transp else ("lado" if layout in SO_LADO else "painel")
        reg["lado_cam"] = c.get("lado", "esq")
        usadas.append(reg)
    return usadas, puladas


def bbox_alfa(arq, off, dur):
    """Caixa (x, y, w, h em 1920x1080) da uniao do alfa em 6 quadros do trecho usado."""
    x0, y0, x1, y1 = 1920, 1080, 0, 0
    for k in range(6):
        t = off + dur * (k + 0.5) / 6
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", arq, "-frames:v", "1", "-vf",
                            "scale=480:270,format=rgba", "-f", "rawvideo", "-"], capture_output=True)
        if len(r.stdout) != 480 * 270 * 4:
            continue
        al = np.frombuffer(r.stdout, np.uint8).reshape(270, 480, 4)[..., 3]
        ys, xs = np.nonzero(al > 24)
        if len(xs):
            x0, y0 = min(x0, xs.min() * 4), min(y0, ys.min() * 4)
            x1, y1 = max(x1, xs.max() * 4 + 4), max(y1, ys.max() * 4 + 4)
    if x1 <= x0:
        return None
    p = 16
    x0, y0, x1, y1 = max(0, x0 - p), max(0, y0 - p), min(1920, x1 + p), min(1080, y1 + p)
    return tuple(int(v) for v in (x0 // 2 * 2, y0 // 2 * 2, (x1 - x0) // 2 * 2, (y1 - y0) // 2 * 2))


def inicio_opaco(arq, off, max_s=1.2):
    """Segundos a pular no inicio do .mov ate o alfa ficar opaco (evita texto fantasma do fade de entrada)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{off:.3f}", "-t", f"{max_s}", "-i", arq, "-vf",
                        "fps=30,scale=240:135,format=rgba", "-f", "rawvideo", "-"], capture_output=True)
    n = len(r.stdout) // (240 * 135 * 4)
    if not n:
        return 0.0
    al = np.frombuffer(r.stdout[:n * 240 * 135 * 4], np.uint8).reshape(n, 135, 240, 4)[..., 3]
    for k in range(n):
        if al[k].max() >= 240 and (al[k] > 24).sum() >= 40:
            return k / 30
    return 0.0


def recorte_cam_baixo(info):
    """Janela da webcam (fonte) para a faixa de baixo 1080x842: rosto inteiro, ~43% da altura."""
    ch = min(SRC_H, int(info["fh"] * 3.0)) // 2 * 2   # faixa alta (1312): mostra rosto e ombros
    cw = min(SRC_W, int(ch * W / CAM_H)) // 2 * 2
    cx0 = int(max(0, min(SRC_W - cw, info["cx"] - cw / 2))) // 2 * 2
    cy0 = int(max(0, min(SRC_H - ch, info["cy"] - 0.42 * ch))) // 2 * 2
    return cw, ch, cx0, cy0


def grafo_broll(info, cenas):
    """filter_complex: [0:v]=webcam, [2..]=clipes. Saida [vb] (antes da legenda)."""
    x = crop_x(info["cx"])
    cw, ch, cx0, cy0 = recorte_cam_baixo(info)
    paineis = [c for c in cenas if c["modo"] in ("painel", "lado")]
    f = [f"[0:v]fps=30,split=2[w1][w2]",
         f"[w1]crop={CROP_W}:{SRC_H}:{x}:0,scale={W}:{H}:flags=lanczos,setsar=1[v0]",
         f"[w2]crop={cw}:{ch}:{cx0}:{cy0},scale={W}:{CAM_H}:flags=lanczos,setsar=1[cam]"]
    atual, n = "v0", 0
    rosto_topo = (info["cy"] - info["fh"] * 0.5) * H / SRC_H     # topo do rosto (testa) na webcam cheia vertical
    for i, c in enumerate(cenas):
        k, a, b = i + 2, c["a"], c["b"]
        pts = f"setpts=PTS-STARTPTS+{a:.3f}/TB"
        if c["modo"] == "texto":
            bx, by, bw, bh = c["bbox"]
            caixa_h = max(200, min(600, int(rosto_topo) - 20 - 90))   # de y=90 ate 20 px acima da testa
            esc = min(940 / bw, caixa_h / bh, 3.0)
            ow, oh = int(bw * esc) // 2 * 2, int(bh * esc) // 2 * 2
            oy = 90 + (caixa_h - oh) // 2
            f.append(f"[{k}:v]fps=30,format=rgba,crop={bw}:{bh}:{bx}:{by},scale={ow}:{oh}:flags=lanczos,{pts}[l{i}]")
            f.append(f"[{atual}][l{i}]overlay=x={(W - ow) // 2}:y={oy}:eof_action=pass:"
                     f"enable='between(t,{a:.3f},{b - 0.001:.3f})'[o{i}]")
        else:
            if c["modo"] == "lado":   # janela 16:9 do lado do texto (oposto ao cartao da webcam)
                jw, jh = 1056, 594
                jx = 1920 - jw if c["lado_cam"] == "esq" else 0
                quadro = f"crop={jw}:{jh}:{jx}:{(1080 - jh) // 2},"
            else:
                quadro = ""
            f.append(f"[{k}:v]fps=30,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,split=2[c{i}a][c{i}b]")
            # faixa solida acima/atras do painel: media da 1a linha de pixels do quadro (acompanha o fundo do clipe)
            f.append(f"[c{i}a]crop=1920:2:0:0,scale=1:1:flags=area,scale={W}:{CAM_Y}:flags=neighbor,setsar=1[g{i}]")
            f.append(f"[c{i}b]{quadro}scale={W}:{PAINEL_H}:flags=lanczos[p{i}]")
            f.append(f"[g{i}][p{i}]overlay=0:{PAINEL_Y},{pts}[l{i}]")
            f.append(f"[{atual}][l{i}]overlay=0:0:eof_action=pass:enable='between(t,{a:.3f},{b - 0.001:.3f})'[o{i}]")
        atual = f"o{i}"
        n += 1
    if paineis:
        en = "+".join(f"between(t,{c['a']:.3f},{c['b'] - 0.001:.3f})" for c in paineis)
        f.append(f"[{atual}][cam]overlay=0:{CAM_Y}:enable='{en}'[vb]")
    else:
        f.append(f"[{atual}]null[vb]")
        f.append("[cam]nullsink")
    return ";".join(f), [(c["a"], c["b"]) for c in paineis]


TIT_TOPO, TIT_ALT_MAX = 70, 330   # bloco 3D (2 linhas + traco ambar) termina em ~445 < PAINEL_Y (470)
DEG_FIM = 470                    # degrade escuro do topo (so na fase do titulo)


def titulo_png(sid):
    """Titulo do gancho com o visual da capa (texto 3D branco+ambar e traco ambar) em PNG com alfa, recortado,
    e o degrade escuro do topo em outro PNG 1080x1920. Devolve (titulo, degrade, centro_y do titulo)."""
    _, _, l1, l2 = SHORTS[sid]
    base = Image.new("RGBA", (W, DEG_FIM + 120), (0, 0, 0, 0))
    base, fim_txt = texto_3d(base, [l1, l2], [(255, 255, 255), AMBAR], TIT_TOPO, altura_max=TIT_ALT_MAX)
    ImageDraw.Draw(base).rounded_rectangle([W // 2 - 90, fim_txt + 22, W // 2 + 90, fim_txt + 36], 7, fill=AMBAR + (255,))
    bb = base.getbbox()
    tit = os.path.join(TMP, f"{sid}_titulo.png")
    base.crop(bb).save(tit)
    da = np.zeros((H, W), np.uint8)
    for yv in range(DEG_FIM):
        da[yv, :] = int(min(1.0, (DEG_FIM - yv) / 220) * 215)
    deg = Image.new("RGBA", (W, H), (8, 10, 18, 0))
    deg.putalpha(Image.fromarray(da))
    degp = os.path.join(TMP, "degrade_topo.png")
    deg.save(degp)
    return tit, degp, (bb[1] + bb[3]) // 2


# ---------------- video ----------------
def render_video(sid, info, saida, broll=False):
    ini, fim, _, _ = SHORTS[sid]
    dur = round(fim - ini, 3)
    ps = palavras_do_trecho(ini, fim)
    cenas, puladas, faixas, fim_tit = [], [], [], 2.8
    if broll:
        cenas, puladas = cenas_do_short(sid)
        for c in cenas:
            if c["modo"] == "texto":
                pula = inicio_opaco(c["arq"], c["off"])
                if 0 < pula < c["b"] - c["a"] - 0.5:
                    c["a"], c["off"], c["pulou_fade"] = round(c["a"] + pula, 3), round(c["off"] + pula, 3), pula
                c["bbox"] = bbox_alfa(c["arq"], c["off"], c["b"] - c["a"])
                if not c["bbox"]:
                    puladas.append({**c, "motivo": "alfa vazio"})
        cenas = [c for c in cenas if c["modo"] != "texto" or c.get("bbox")]
        # texto com alfa que cruza o titulo do gancho (ate 2,8 s) entra depois dele; se sobrar < 2 s na tela, pula
        # (o titulo fica inteiro e nao divide a tela com outro texto; 29/11/2026)
        for c in cenas:
            if c["modo"] == "texto" and c["a"] < 2.8:
                d = 2.8 - c["a"]
                c["a"], c["off"] = 2.8, round(c["off"] + d, 3)
        # painel/lado tambem so entra quando o titulo sai: o Short comeca com titulo + webcam cheia (29/11/2026)
        for c in cenas:
            if c["modo"] != "texto" and c["a"] < fim_tit:
                d = fim_tit - c["a"]
                c["a"], c["off"] = fim_tit, round(c["off"] + d, 3)
        curtas = [c for c in cenas if (c["modo"] == "texto" and c["b"] - c["a"] < 2.0) or c["b"] - c["a"] < 1.0]
        puladas += [{**c, "motivo": "curta demais depois do titulo"} for c in curtas]
        cenas = [c for c in cenas if c not in curtas]
    fontes_rel = os.path.relpath(FONTES, TMP).replace("\\", "/")
    x = crop_x(info["cx"])
    if broll:   # sempre filter_complex: titulo 3D da capa em PNG (mesmo sem cenas prontas)
        grafo, faixas = grafo_broll(info, cenas)
        tit_png, deg_png, tit_cy = titulo_png(sid)
        kt = 2 + len(cenas)
        sai = max(0.0, fim_tit - 0.15)
        grafo += (f";[{kt}:v]format=rgba,scale=w='trunc(iw*min(1,0.86+0.14*t/0.18)/2)*2':h=-2:eval=frame,"
                  f"fade=t=out:st={sai:.3f}:d=0.15:alpha=1[tit]"
                  f";[{kt + 1}:v]format=rgba,fade=t=out:st={sai:.3f}:d=0.15:alpha=1[deg]"
                  f";[vb][deg]overlay=0:0:eof_action=pass[vd];[vd][tit]overlay=x=(W-w)/2:y={tit_cy}-h/2:eof_action=pass[vt]")
    sufixo = "_broll" if broll else ""
    gerar_ass(sid, ps, dur, faixas, fim_tit, sufixo, titulo_ass=not broll)
    m = medir_loudnorm(sid, ini, dur)
    af = (f"afade=t=in:d=0.08,afade=t=out:st={dur - 0.08:.3f}:d=0.08,"
          f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,"
          "aresample=48000")
    ass = f"ass={sid}{sufixo}.ass:fontsdir={fontes_rel}"
    entradas = ["-ss", f"{ini:.3f}", "-t", f"{dur:.3f}", "-i", VIDEO,
                "-ss", f"{ini:.3f}", "-t", f"{dur:.3f}", "-i", MIX]
    if broll:
        for c in cenas:
            entradas += ["-ss", f"{c['off']:.3f}", "-t", f"{c['b'] - c['a']:.3f}", "-i", c["arq"]]
        for png in (tit_png, deg_png):
            entradas += ["-loop", "1", "-framerate", "30", "-t", f"{fim_tit:.3f}", "-i", png]
        video = ["-filter_complex", f"{grafo};[vt]{ass}[vout]", "-map", "[vout]"]
    else:
        video = ["-map", "0:v:0", "-vf", f"crop={CROP_W}:{SRC_H}:{x}:0,scale={W}:{H}:flags=lanczos,setsar=1,fps=30,{ass}"]
    out = os.path.join(saida, f"short_{sid}.mp4")
    cmd = ["ffmpeg", "-hide_banner", "-y", "-loglevel", "error", *entradas,
           *video, "-map", "1:a:0", "-af", af,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-threads", "4",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-t", f"{dur:.3f}", out]
    r = run(cmd, cwd=TMP)
    if r.returncode:
        print(r.stderr[-2000:]); sys.exit(1)
    lufs, tp = medir_final(out)
    d = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out]).stdout)
    res = {"dur": d, "lufs": lufs, "tp": tp, "crop_x": x}
    if broll:
        res["broll"] = [{k: c.get(k) for k in ("id", "a", "b", "modo", "layout", "pulou_fade", "bbox")} for c in cenas]
        res["broll_pulado"] = [{"id": c["id"], "a": c["a"], "b": c["b"], "motivo": c["motivo"]} for c in puladas]
        res["fim_titulo"] = fim_tit
    return res


# ---------------- capa ----------------
def fonte(sz):
    return ImageFont.truetype(os.path.join(FONTES, "Inter-Black.ttf"), sz)


def texto_3d(base, linhas, cores, topo, largura_max=960, altura_max=9999):
    """Texto extrudado em camadas (profundidade para baixo-direita) + sombra difusa + bisel claro no topo."""
    sz = 170
    while True:
        f = fonte(sz)
        larg = max(f.getbbox(l)[2] - f.getbbox(l)[0] for l in linhas)
        if (larg <= largura_max and sz * 1.08 * len(linhas) <= altura_max) or sz <= 70:
            break
        sz -= 4
    prof = max(10, sz // 9)
    alt_linha = int(sz * 1.08)
    sombra = Image.new("RGBA", base.size, (0, 0, 0, 0))
    camada = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ds, dc = ImageDraw.Draw(sombra), ImageDraw.Draw(camada)
    for i, (l, cor) in enumerate(zip(linhas, cores)):
        bb = f.getbbox(l)
        x = (W - (bb[2] - bb[0])) // 2 - bb[0]
        y = topo + i * alt_linha - bb[1]
        ds.text((x + prof + 10, y + prof + 14), l, font=f, fill=(0, 0, 0, 230))
        escuro = tuple(int(c * 0.35) for c in cor)
        medio = tuple(int(c * 0.62) for c in cor)
        for k in range(prof, 0, -1):  # extrusao: do fundo (escuro) para perto da face (medio)
            a = k / prof
            c = tuple(int(escuro[j] * a + medio[j] * (1 - a)) for j in range(3))
            dc.text((x + k, y + k), l, font=f, fill=c + (255,), stroke_width=2, stroke_fill=c + (255,))
        dc.text((x, y), l, font=f, fill=cor + (255,), stroke_width=3, stroke_fill=(20, 20, 24, 255))
        # bisel: brilho fino na parte de cima da face
        mask = Image.new("L", base.size, 0)
        ImageDraw.Draw(mask).text((x, y), l, font=f, fill=255)
        desl = Image.new("L", base.size, 0)
        ImageDraw.Draw(desl).text((x, y + 4), l, font=f, fill=255)
        brilho = Image.fromarray(np.clip(np.asarray(mask, np.int16) - np.asarray(desl, np.int16), 0, 255).astype(np.uint8))
        luz = Image.new("RGBA", base.size, (255, 255, 255, 0))
        luz.putalpha(brilho.point(lambda v: int(v * 0.55)))
        camada = Image.alpha_composite(camada, luz)
        dc = ImageDraw.Draw(camada)
    sombra = sombra.filter(ImageFilter.GaussianBlur(14))
    base = Image.alpha_composite(base, sombra)
    return Image.alpha_composite(base, camada), topo + len(linhas) * alt_linha


def gerar_capa(sid, info, saida):
    ini, fim, l1, l2 = SHORTS[sid]
    png = os.path.join(TMP, f"{sid}_quadro.png")
    x = crop_x(info["cx"])
    run(["ffmpeg", "-hide_banner", "-y", "-loglevel", "error", "-ss", f"{info['t_capa']:.3f}", "-i", VIDEO,
         "-frames:v", "1", "-vf", f"crop={CROP_W}:{SRC_H}:{x}:0,scale={W}:{H}:flags=lanczos", png])
    img = Image.open(png).convert("RGB")
    arr = np.asarray(img).astype(np.float32)
    # escurece o fundo e preserva o rosto (mascara radial no rosto)
    esc = H / SRC_H
    fx, fy = (info["cx"] - x) * (W / CROP_W), info["cy"] * esc
    raio = info["fh"] * esc * 1.25
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot((xx - fx) / 1.0, (yy - fy) / 1.25) / raio
    k = np.clip(1.35 - d * 0.75, 0.22, 1.0)[..., None]
    arr = arr * k
    arr = arr * np.array([0.92, 0.94, 1.0])  # leve tom frio (fundo escuro da Paleta D)
    base = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    # grade sutil (estilo da miniatura _modelo8 v8A), mais forte nas bordas
    grade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(grade)
    for gx in range(0, W, 72):
        g.line([(gx, 0), (gx, H)], fill=(255, 255, 255, 30), width=2)
    for gy in range(0, H, 72):
        g.line([(0, gy), (W, gy)], fill=(255, 255, 255, 30), width=2)
    fora = Image.fromarray((np.clip(d - 0.7, 0, 1) * 255).astype(np.uint8))
    grade.putalpha(Image.fromarray(np.minimum(np.asarray(grade.split()[3]), np.asarray(fora))))
    base = Image.alpha_composite(base, grade)
    # degradê escuro na metade de baixo para o texto
    deg = Image.new("RGBA", (W, H), (8, 10, 18, 0))
    da = np.zeros((H, W), np.uint8)
    cabeca_topo = int(fy - info["fh"] * esc * 0.85)
    topo = 150
    for yv in range(0, min(H, cabeca_topo + 200)):
        da[yv, :] = int(min(1, (cabeca_topo + 200 - yv) / 320) * 225)
    deg.putalpha(Image.fromarray(da))
    base = Image.alpha_composite(base, deg)
    base, fim_txt = texto_3d(base, [l1, l2], [(255, 255, 255), AMBAR], topo, altura_max=max(220, cabeca_topo - 40 - topo))
    # barra ambar de acento abaixo do texto
    ImageDraw.Draw(base).rounded_rectangle([W // 2 - 90, fim_txt + 30, W // 2 + 90, fim_txt + 44], 7, fill=AMBAR + (255,))
    out = os.path.join(saida, f"capa_{sid}.jpg")
    q = 92
    while True:
        base.convert("RGB").save(out, "JPEG", quality=q, optimize=True)
        if os.path.getsize(out) <= 2 * 1024 * 1024 or q <= 60:
            break
        q -= 5
    return {"t_capa": info["t_capa"], "kb": os.path.getsize(out) // 1024, "texto_topo": topo, "texto_fim": fim_txt}


# ---------------- folha ----------------
def gerar_folha(ids, saida):
    cel_w, cel_h = 360, 640
    folha = Image.new("RGB", (cel_w * len(ids), cel_h * 2 + 40), (14, 16, 22))
    d = ImageDraw.Draw(folha)
    for i, sid in enumerate(ids):
        mp4 = os.path.join(saida, f"short_{sid}.mp4")
        png = os.path.join(TMP, f"{sid}_folha.png")
        run(["ffmpeg", "-hide_banner", "-y", "-loglevel", "error", "-ss", "1.6", "-i", mp4, "-frames:v", "1", png])
        for r, arq in enumerate([png, os.path.join(saida, f"capa_{sid}.jpg")]):
            if os.path.exists(arq):
                folha.paste(Image.open(arq).convert("RGB").resize((cel_w, cel_h)), (i * cel_w, r * (cel_h + 40)))
        d.text((i * cel_w + 8, cel_h + 8), f"{sid}: quadro 1,6 s / capa", fill=(251, 176, 36),
               font=ImageFont.truetype(os.path.join(FONTES, "Inter-Bold.ttf"), 20))
    out = os.path.join(saida, "folha_shorts.png")
    folha.save(out)
    return out


def gerar_folha_broll(ids, saida):
    """4 quadros por Short: titulo (1,6 s), emenda (logo apos o 1o corte do B-roll), meio da 1a cena, fim do Short."""
    cel_w, cel_h, fonte_l = 270, 480, ImageFont.truetype(os.path.join(FONTES, "Inter-Bold.ttf"), 18)
    folha = Image.new("RGB", (cel_w * 4, (cel_h + 34) * len(ids)), (14, 16, 22))
    d = ImageDraw.Draw(folha)
    for r, sid in enumerate(ids):
        ini, fim, _, _ = SHORTS[sid]
        dur = fim - ini
        cenas = cenas_do_short(sid)[0]
        tempos = [(1.0, "titulo")]
        if cenas:
            c = cenas[0]
            emenda = c["a"] + 0.15 if c["a"] > 0.2 else c["b"] + 0.15
            tempos += [(emenda, f"emenda {c['id']}")]
            tempos += [((c["a"] + c["b"]) / 2, f"meio {c['id']} ({c['modo']})") for c in cenas[:2]]
        tempos += [(dur - 2.0, "fim")]
        tempos = (tempos + [(dur / 2, "meio")])[:4]
        mp4 = os.path.join(saida, f"short_{sid}.mp4")
        for i, (t, rot) in enumerate(tempos):
            png = os.path.join(TMP, f"{sid}_fb{i}.png")
            run(["ffmpeg", "-hide_banner", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", mp4, "-frames:v", "1", png])
            if os.path.exists(png):
                folha.paste(Image.open(png).convert("RGB").resize((cel_w, cel_h)), (i * cel_w, r * (cel_h + 34)))
            d.text((i * cel_w + 6, r * (cel_h + 34) + cel_h + 6), f"{sid} {t:.2f}s {rot}", fill=AMBAR, font=fonte_l)
    out = os.path.join(saida, "folha_broll.png")
    folha.save(out)
    return out


def main():
    ap = argparse.ArgumentParser(description="Shorts 9:16 de um projeto (trechos em a_aprovar/6_shorts/shorts.json)")
    ap.add_argument("projeto", help="vinicius_tec/<projeto>")
    ap.add_argument("--ids", default="", help="ex.: s01,s03 (padrao: todos do shorts.json)")
    ap.add_argument("--etapas", default="prep,capa,video,folha")
    ap.add_argument("--sem-broll", dest="broll", action="store_false", help="so webcam (versao antiga)")
    ap.add_argument("--saida", default=None, help="pasta dos short_sXX.mp4 e capas (padrao a_aprovar/6_shorts)")
    a = ap.parse_args()
    configurar(resolver_projeto(a.projeto))
    saida = os.path.abspath(a.saida) if a.saida else SAIDA
    os.makedirs(saida, exist_ok=True)
    ids = [x.strip() for x in a.ids.split(",") if x.strip()] or list(SHORTS)
    faltam = [x for x in ids if x not in SHORTS]
    if faltam:
        sys.exit(f"ids fora do shorts.json: {faltam}")
    etapas = a.etapas.split(",")
    os.makedirs(TMP, exist_ok=True)
    cache = os.path.join(TMP, "rostos.json")
    rostos = json.load(open(cache)) if os.path.exists(cache) else {}
    rel = {}
    for sid in ids:
        ini, fim, _, _ = SHORTS[sid]
        if sid not in rostos or "prep" in etapas:
            rostos[sid] = detectar_rosto(ini, fim)
            json.dump(rostos, open(cache, "w"), indent=1)
        info = dict(rostos[sid])
        if sid in T_CAPA:
            info["t_capa"] = T_CAPA[sid]
        rel[sid] = {"rosto": {k: round(v, 1) for k, v in info.items()}}
        if "capa" in etapas:
            rel[sid]["capa"] = gerar_capa(sid, info, saida)
        if "texto" in etapas:
            gerar_ass(sid, palavras_do_trecho(ini, fim), round(fim - ini, 3))
        if "video" in etapas:
            rel[sid]["video"] = render_video(sid, info, saida, a.broll)
        print(sid, json.dumps(rel[sid], ensure_ascii=False), flush=True)
    if "folha" in etapas:
        print("folha:", gerar_folha_broll(ids, saida) if a.broll else gerar_folha(ids, saida))
    rp = os.path.join(TMP if saida == SAIDA else saida, "relatorio.json")
    antigo = json.load(open(rp, encoding="utf-8")) if os.path.exists(rp) else {}
    for k, v in rel.items():
        antigo.setdefault(k, {}).update(v)
    json.dump(antigo, open(rp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
