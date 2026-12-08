"""Shorts 9:16 a partir de um video JA FINALIZADO (export 16:9 com B-roll, telas e PiP queimados), sem os arquivos do
projeto (sem webcam separada, timeline ou clipes). Reaproveita legenda, titulo 3D, capa e loudnorm do gerar_shorts.py.

Layout:
  0 a 2,8 s       titulo do gancho (texto 3D) sobre a webcam cheia (recorte 9:16 no rosto)
  webcam cheia    recorte 9:16 no rosto, legenda palavra a palavra em ambar
  B-roll/tela     o quadro 16:9 inteiro (1080x608) no centro, sobre o proprio quadro ampliado e desfocado; legenda embaixo
Cada amostra (0,25 s) e classificada como webcam cheia se houver rosto grande (largura >= FACE_MIN da largura do video);
as fronteiras sao refinadas quadro a quadro pela maior diferenca entre quadros vizinhos.

Uso (da raiz do repositorio):
  python vinicius_tec/recursos/scripts_tratamento_video/gerar_shorts_finalizado.py vinicius_tec/<projeto>
      [--videos v1,v3] [--ids v1s01] [--etapas prep,capa,video,folha]
Entrada: <projeto>/a_aprovar/6_shorts/shorts.json
  {"videos": {"v1": {"arquivo": "video/original/x.mp4", "palavras": "fontes/v1/palavras.json",
                     "correcoes": {...}, "shorts": [{"id": "v1s01", "inicio", "fim", "linha1", "linha2"[, "t_capa"][, "broll3d": [{"arquivo", "a", "dur"}]]}]}}}
Saida: <projeto>/a_aprovar/6_shorts/short_<id>.mp4, capa_<id>.jpg, folha_<vN>.png; temporarios em _tmp/<vN>/.
"""
import argparse
import json
import os
import re
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gerar_shorts as gs  # noqa: E402

FACE_MIN = 0.075     # rosto >= 7,5% da largura do quadro = webcam cheia (PiP de tela fica bem abaixo)
PASSO = 0.25
MIN_TRECHO = 0.6     # trecho de rotulo mais curto que isso e absorvido pelo vizinho
PAINEL_H = 608
PAINEL_Y = (gs.H - PAINEL_H) // 2
BROLL3D = {}         # id: [{"arquivo": rel. ao projeto, "a": s no Short, "dur": s}]


def classificar(ini, fim):
    """Rotulos por amostra e info do rosto (so das amostras de webcam cheia)."""
    cap = cv2.VideoCapture(gs.VIDEO)
    det = cv2.FaceDetectorYN.create(gs.MODELO_FACE, "", (640, 360), 0.6)
    amostras, t = [], ini
    while t < fim:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        cam, rosto = False, None
        if ok:
            _, f = det.detect(cv2.resize(fr, (640, 360)))
            if f is not None and len(f):
                b = max(f, key=lambda r: r[2])
                if b[2] / 640 >= FACE_MIN and 0.3 <= (b[0] + b[2] / 2) / 640 <= 0.7:
                    cam = True
                    x, y, w, h = [v * gs.SRC_W / 640 for v in b[:4]]
                    rosto = (t, x + w / 2, y + h / 2, w, h, float(b[-1]))
        amostras.append((t, cam, rosto))
        t += PASSO
    # suaviza: trechos curtos viram o rotulo do vizinho
    rot = [a[1] for a in amostras]
    n_min = max(1, int(round(MIN_TRECHO / PASSO)))
    i = 0
    while i < len(rot):
        j = i
        while j < len(rot) and rot[j] == rot[i]:
            j += 1
        if j - i < n_min and (i > 0 or j < len(rot)):
            viz = rot[i - 1] if i > 0 else rot[j]
            for k in range(i, j):
                rot[k] = viz
        i = j
    # faixas de painel em segundos relativos ao inicio, com fronteira refinada no corte de cena
    faixas, atual = [], None
    for k, (t, _, _) in enumerate(amostras):
        if not rot[k] and atual is None:
            atual = [t - ini, None, k]
        if rot[k] and atual is not None:
            atual[1] = t - ini
            faixas.append(atual)
            atual = None
    if atual is not None:
        atual[1] = fim - ini
        faixas.append(atual)
    faixas = [(refinar(cap, ini, a, True), refinar(cap, ini, b, False) if b < fim - ini - 0.01 else b)
              for a, b, _ in faixas]
    cap.release()
    rostos = [a[2] for k, a in enumerate(amostras) if rot[k] and a[2]]
    if rostos:
        r = np.array(rostos)
        cx, cy = float(np.median(r[:, 1])), float(np.median(r[:, 2]))
        dist = np.hypot(r[:, 1] - cx, r[:, 2] - cy)
        cand = r[dist < 30] if (dist < 30).any() else r
        cand = cand[cand[:, 0] >= ini + 0.5] if (cand[:, 0] >= ini + 0.5).any() else cand
        best = cand[np.argmax(cand[:, 5])]
        info = {"cx": cx, "cy": cy, "fw": float(np.median(r[:, 3])), "fh": float(np.median(r[:, 4])),
                "t_capa": float(best[0]), "n": len(rostos)}
    else:
        info = {"cx": gs.SRC_W / 2, "cy": gs.SRC_H * 0.42, "fw": 160, "fh": 200, "t_capa": ini + 2, "n": 0}
    return info, [(round(a, 3), round(b, 3)) for a, b in faixas if b - a > 0.05]


def _rosto_cam(cap, det, t):
    """(conf, info) se o quadro em t for webcam cheia, senao None."""
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, fr = cap.read()
    if not ok:
        return None
    _, f = det.detect(cv2.resize(fr, (640, 360)))
    if f is None or not len(f):
        return None
    b = max(f, key=lambda r: r[2])
    if b[2] / 640 < FACE_MIN or not 0.3 <= (b[0] + b[2] / 2) / 640 <= 0.7:
        return None
    x, y, w, h = [float(v) * gs.SRC_W / 640 for v in b[:4]]
    return float(b[-1]), {"cx": x + w / 2, "cy": y + h / 2, "fw": w, "fh": h, "t_capa": round(t, 2), "n": 0}


def rosto_mais_proximo(t0, alcance=400, passo=2.0):
    """Short sem webcam cheia: melhor quadro de webcam cheia (maior confianca em +-1,5 s) mais proximo de t0."""
    cap = cv2.VideoCapture(gs.VIDEO)
    det = cv2.FaceDetectorYN.create(gs.MODELO_FACE, "", (640, 360), 0.6)
    dur = cap.get(cv2.CAP_PROP_FRAME_COUNT) / (cap.get(cv2.CAP_PROP_FPS) or 30)
    k = 0
    while k * passo <= alcance:
        for t in ([t0] if k == 0 else [t0 - k * passo, t0 + k * passo]):
            if 0 <= t < dur and _rosto_cam(cap, det, t):
                viz = [_rosto_cam(cap, det, t + d / 4) for d in range(-6, 7)]
                viz = [v for v in viz if v]
                cap.release()
                return max(viz, key=lambda v: v[0])[1]
        k += 1
    cap.release()
    return None


def refinar(cap, ini, t_rel, entrada):
    """Corte de cena exato perto de t_rel (+-PASSO): quadro com a maior diferenca para o anterior."""
    a = max(0.0, ini + t_rel - PASSO - 0.05)
    cap.set(cv2.CAP_PROP_POS_MSEC, a * 1000)
    ant, melhor, t_melhor = None, -1, ini + t_rel
    for _ in range(int((2 * PASSO + 0.1) * 30) + 2):
        ok, fr = cap.read()
        if not ok:
            break
        tq = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000
        g = cv2.resize(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), (160, 90)).astype(np.int16)
        if ant is not None:
            d = float(np.abs(g - ant).mean())
            if d > melhor:
                melhor, t_melhor = d, tq
        ant = g
    # tq e o tempo do quadro seguinte ao lido; o corte comeca no quadro lido
    return max(0.0, round(t_melhor - ini - 1 / 30, 3)) if melhor > 12 else round(t_rel, 3)


def _nucleo(w):
    return re.sub(r"[^\wÀ-ÿ]", "", w).lower()


def palavras_corrigidas(ini, fim):
    """palavras_do_trecho + correcoes de expressao (chave com espaco): a sequencia vira uma palavra so."""
    ps = gs.palavras_do_trecho(ini, fim)
    for errado, certo in gs.CORRECOES.items():
        alvo = [_nucleo(x) for x in errado.split()]
        if len(alvo) < 2:
            continue
        i = 0
        while i + len(alvo) <= len(ps):
            if [_nucleo(p["w"]) for p in ps[i:i + len(alvo)]] == alvo:
                pont = re.search(r"[,.;:?!]+$", ps[i + len(alvo) - 1]["w"])
                ps[i:i + len(alvo)] = [{"t": ps[i]["t"], "fim": ps[i + len(alvo) - 1]["fim"],
                                        "w": certo + (pont.group(0) if pont else "")}]
            i += 1
    return ps


def grafo(info, faixas):
    x = gs.crop_x(info["cx"])
    W, H = gs.W, gs.H
    f = [f"[0:v]fps=30,split=2[w1][w2]",
         f"[w1]crop={gs.CROP_W}:{gs.SRC_H}:{x}:0,scale={W}:{H}:flags=lanczos,setsar=1[cam0]"]
    if faixas and faixas[0][0] < 0.05 and faixas[0][1] <= 2.8:
        # resto de slide do assunto anterior sob o titulo: congela o 1o quadro de webcam cheia
        b = faixas[0][1]
        faixas = faixas[1:]
        f[1] = f[1].replace("[cam0]", ",split=2[cam1][cz]")
        f += [f"[cz]trim=start={b + 0.1:.3f},setpts=PTS-STARTPTS,trim=end_frame=1,loop=loop=-1:size=1,"
              f"trim=duration={b:.3f},setpts=PTS-STARTPTS[fz]",
              f"[cam1][fz]overlay=0:0:eof_action=pass[cam]"]
    else:
        f[1] = f[1].replace("[cam0]", "[cam]")
    if not faixas:
        f.append("[w2]nullsink")
        return ";".join(f), "cam"
    f += [f"[w2]split=2[p1][p2]",
          f"[p1]scale=-2:{H},crop={W}:{H},boxblur=50:3,eq=brightness=-0.30:saturation=0.7,setsar=1[bg]",
          f"[p2]scale={W}:{PAINEL_H}:flags=lanczos,setsar=1[pn]",
          f"[bg][pn]overlay=0:{PAINEL_Y}[painel]"]
    en = "+".join(f"between(t,{a:.3f},{b - 0.001:.3f})" for a, b in faixas)
    f.append(f"[cam][painel]overlay=0:0:enable='{en}'[vb]")
    return ";".join(f), "vb"


def render(sid, info, faixas, saida):
    ini, fim, _, _ = gs.SHORTS[sid]
    dur = round(fim - ini, 3)
    g, ult = grafo(info, faixas)
    cenas3d = BROLL3D.get(sid, [])
    for i, c in enumerate(cenas3d):   # clipe 3D 16:9 no painel central, sobre ele mesmo desfocado (entradas 3..)
        k, a, b = 3 + i, float(c["a"]), float(c["a"]) + float(c["dur"])
        pts = f"setpts=PTS-STARTPTS+{a:.3f}/TB"
        g += (f";[{k}:v]fps=30,setsar=1,split=2[d{i}a][d{i}b]"
              f";[d{i}a]scale=-2:{gs.H},crop={gs.W}:{gs.H},boxblur=50:3,eq=brightness=-0.30:saturation=0.7,setsar=1[d{i}g]"
              f";[d{i}b]scale={gs.W}:{PAINEL_H}:flags=lanczos,setsar=1[d{i}p]"
              f";[d{i}g][d{i}p]overlay=0:{PAINEL_Y},{pts}[d{i}]"
              f";[{ult}][d{i}]overlay=0:0:eof_action=pass:enable='between(t,{a:.3f},{b - 0.001:.3f})'[e{i}]")
        ult = f"e{i}"
    tit_png, deg_png, tit_cy = gs.titulo_png(sid)
    sai = 2.8 - 0.15
    g += (f";[1:v]format=rgba,scale=w='trunc(iw*min(1,0.86+0.14*t/0.18)/2)*2':h=-2:eval=frame,"
          f"fade=t=out:st={sai:.3f}:d=0.15:alpha=1[tit]"
          f";[2:v]format=rgba,fade=t=out:st={sai:.3f}:d=0.15:alpha=1[deg]"
          f";[{ult}][deg]overlay=0:0:eof_action=pass[vd];[vd][tit]overlay=x=(W-w)/2:y={tit_cy}-h/2:eof_action=pass[vt]")
    gs.gerar_ass(sid, palavras_corrigidas(ini, fim), dur, (), 2.8, "", titulo_ass=False)
    fontes_rel = os.path.relpath(gs.FONTES, gs.TMP).replace("\\", "/")
    m = gs.medir_loudnorm(sid, ini, dur)
    af = (f"afade=t=in:d=0.08,afade=t=out:st={dur - 0.08:.3f}:d=0.08,"
          f"loudnorm=I=-14:TP=-2.0:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,"
          "aresample=48000")
    out = os.path.join(saida, f"short_{sid}.mp4")
    cmd = ["ffmpeg", "-hide_banner", "-y", "-loglevel", "error",
           "-ss", f"{ini:.3f}", "-t", f"{dur:.3f}", "-i", gs.VIDEO,
           "-loop", "1", "-framerate", "30", "-t", "2.8", "-i", tit_png,
           "-loop", "1", "-framerate", "30", "-t", "2.8", "-i", deg_png,
           *[x for c in cenas3d for x in ("-t", f"{float(c['dur']):.3f}", "-i", os.path.join(gs.PROJ, c["arquivo"]))],
           "-filter_complex", f"{g};[vt]ass={sid}.ass:fontsdir={fontes_rel}[vout]", "-map", "[vout]",
           "-map", "0:a:0", "-af", af,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-threads", "4",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-t", f"{dur:.3f}", out]
    r = gs.run(cmd, cwd=gs.TMP)
    if r.returncode:
        print(r.stderr[-2000:])
        sys.exit(1)
    lufs, tp = gs.medir_final(out)
    d = float(gs.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out]).stdout)
    return {"dur": round(d, 2), "lufs": lufs, "tp": tp, "crop_x": gs.crop_x(info["cx"]),
            "painel": faixas, "3d": [(c["a"], c["dur"], c["arquivo"]) for c in cenas3d]}


def folha(vid, ids, saida, rel):
    """Por Short: titulo (1,4 s), 1a faixa de painel (se houver), meio, fim; e a capa."""
    cw, ch = 216, 384
    fnt = ImageFont.truetype(os.path.join(gs.FONTES, "Inter-Bold.ttf"), 15)
    im = Image.new("RGB", (cw * 5, (ch + 28) * len(ids)), (14, 16, 22))
    d = ImageDraw.Draw(im)
    for r, sid in enumerate(ids):
        ini, fim, _, _ = gs.SHORTS[sid]
        dur = fim - ini
        fx = rel.get(sid, {}).get("painel", [])
        tempos = [(1.4, "titulo")] + ([((fx[0][0] + fx[0][1]) / 2, "painel")] if fx else [(dur * 0.3, "30%")])
        tempos += [(dur / 2, "meio"), (dur - 1.5, "fim")]
        mp4 = os.path.join(saida, f"short_{sid}.mp4")
        for i, (t, rot) in enumerate(tempos):
            png = os.path.join(gs.TMP, f"{sid}_f{i}.png")
            gs.run(["ffmpeg", "-hide_banner", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", mp4, "-frames:v", "1", png])
            if os.path.exists(png):
                im.paste(Image.open(png).convert("RGB").resize((cw, ch)), (i * cw, r * (ch + 28)))
            d.text((i * cw + 4, r * (ch + 28) + ch + 4), f"{sid} {t:.1f}s {rot}", fill=gs.AMBAR, font=fnt)
        capa = os.path.join(saida, f"capa_{sid}.jpg")
        if os.path.exists(capa):
            im.paste(Image.open(capa).convert("RGB").resize((cw, ch)), (4 * cw, r * (ch + 28)))
            d.text((4 * cw + 4, r * (ch + 28) + ch + 4), f"{sid} capa", fill=gs.AMBAR, font=fnt)
    out = os.path.join(saida, f"folha_{vid}.png")
    im.save(out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("projeto")
    ap.add_argument("--videos", default="")
    ap.add_argument("--ids", default="")
    ap.add_argument("--etapas", default="prep,capa,video,folha")
    a = ap.parse_args()
    proj = gs.resolver_projeto(a.projeto)
    saida = os.path.join(proj, "a_aprovar", "6_shorts")
    cfg = json.load(open(os.path.join(saida, "shorts.json"), encoding="utf-8"))["videos"]
    vids = [v for v in a.videos.split(",") if v] or list(cfg)
    so_ids = {x for x in a.ids.split(",") if x}
    etapas = a.etapas.split(",")
    for vid in vids:
        c = cfg[vid]
        gs.PROJ, gs.SAIDA = proj, saida
        gs.TMP = os.path.join(saida, "_tmp", vid)
        os.makedirs(gs.TMP, exist_ok=True)
        gs.VIDEO = gs.MIX = os.path.join(proj, c["arquivo"])
        gs.PALAVRAS = os.path.join(proj, c["palavras"])
        gs.CORRECOES = c.get("correcoes", {})
        gs.SHORTS = {s["id"]: (float(s["inicio"]), float(s["fim"]), s["linha1"], s["linha2"]) for s in c["shorts"]}
        BROLL3D.clear()
        BROLL3D.update({s["id"]: s["broll3d"] for s in c["shorts"] if s.get("broll3d")})
        tcapa = {s["id"]: float(s["t_capa"]) for s in c["shorts"] if s.get("t_capa") is not None}
        gs.SRC_W, gs.SRC_H = gs._probe()
        gs.CROP_W = int(gs.SRC_H * 9 / 16) // 2 * 2
        ids = [s for s in gs.SHORTS if not so_ids or s in so_ids]
        cache_p = os.path.join(gs.TMP, "classif.json")
        cache = json.load(open(cache_p)) if os.path.exists(cache_p) else {}
        rp = os.path.join(gs.TMP, "relatorio.json")
        rel = json.load(open(rp, encoding="utf-8")) if os.path.exists(rp) else {}
        for sid in ids:
            ini, fim, _, _ = gs.SHORTS[sid]
            chave = f"{ini:.3f}-{fim:.3f}"
            if "prep" in etapas or cache.get(sid, {}).get("chave") != chave:
                info, faixas = classificar(ini, fim)
                cache[sid] = {"chave": chave, "info": info, "faixas": faixas}
                json.dump(cache, open(cache_p, "w"), indent=1)
            info, faixas = dict(cache[sid]["info"]), [tuple(x) for x in cache[sid]["faixas"]]
            if sid in tcapa:
                info["t_capa"] = tcapa[sid]
            rel.setdefault(sid, {})["rosto"] = {k: round(v, 1) for k, v in info.items()}
            if "capa" in etapas:
                info_capa = info
                if info["n"] == 0 and sid not in tcapa:
                    info_capa = cache[sid].get("capa") or rosto_mais_proximo((ini + fim) / 2) or info
                    cache[sid]["capa"] = info_capa
                    json.dump(cache, open(cache_p, "w"), indent=1)
                rel[sid]["capa"] = gs.gerar_capa(sid, info_capa, saida)
            if "video" in etapas:
                rel[sid]["video"] = render(sid, info, faixas, saida)
                rel[sid]["painel"] = faixas
            print(sid, json.dumps(rel[sid].get("video", {}), ensure_ascii=False), flush=True)
        json.dump(rel, open(rp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        if "folha" in etapas:
            print("folha:", folha(vid, ids, saida, rel))


if __name__ == "__main__":
    main()
