"""Rosto por cena (01/12/2026, cortes de entrevistas multicamera): mede onde estao os rostos NO INTERVALO de cada cena, em vez do
centro global do face_zoom_plano.json (que so vale para a webcam fixa do Vinicius).

Uso: python rosto_cenas.py <projeto> [ids...] [--forcar]
     (gerar_hyperframes.py, montar_final.py e render/renderizar_cenas.mjs chamam sozinhos; o resultado fica em cache)

Para cada cena que depende do rosto (layouts com a webcam, cenas transparentes e sobreposicoes interativas):
1. amostra 3 quadros/s do video base (640x360) no intervalo da cena e detecta os rostos com YuNet (recursos/modelos_face/);
2. troca de camera = diferenca media de cinza > 18 entre amostras seguidas; o plano mais longo e o "plano dominante";
3. grava em video/rostos_cenas.json, por id (fracoes do quadro 0-1):
   fx, fy        centro mediano do maior rosto no plano dominante (ancora do callout, centro do recorte do split, foco do zoom_foco)
   fw, fh        largura/altura medianas desse rosto
   x0 y0 x1 y1   caixa que cobre TODOS os rostos de TODOS os planos da cena (percentis 5/95) = area proibida para o B-roll
   pessoas       ate 2 rostos do plano dominante [{fx, fy, fw, fh}] da esquerda para a direita (plano aberto com 2 pessoas)
   trocas        trocas de camera dentro da cena (0 = plano unico; callout/zoom_foco ficam melhores com 0)
Sem rosto detectado: usa o fx global (face_zoom_plano.json) com uma caixa padrao. Cache invalida se mudar inicio, duracao ou o video.
"""
import json, os, subprocess, sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", "..", ".."))
MODELO = os.path.join(RAIZ, "vinicius_tec", "recursos", "modelos_face", "face_detection_yunet_2023mar.onnx")
W, H, FPS = 640, 360, 3
AREA_MIN = 0.0006      # rosto pequeno de plano aberto (~16x14 px em 640x360) ainda conta
LIMIAR_TROCA = 18.0    # diferenca media de cinza (0-255) entre amostras = troca de camera
ARQ = os.path.join("video", "rostos_cenas.json")
MODELOS_INTERATIVOS = ("callout", "balao_chat", "adesivo", "notificacoes", "citacao", "numero_gigante", "marcador", "zoom_foco")


def precisa(b):
    """Cena cuja geometria depende do rosto: layout com a webcam, transparente ou sobreposicao interativa."""
    c = b.get("cena", {})
    return (b.get("layout") in ("split", "split_dir", "pip", "cartao_cam", "texto_lateral") or c.get("fundo") == "transparente"
            or bool(b.get("sobreposicao")) or c.get("modelo") in MODELOS_INTERATIVOS) and c.get("modelo") != "inscricao"


def fx_global(projeto):
    try:
        return float(json.load(open(os.path.join(projeto, "video", "face_zoom_plano.json"), encoding="utf-8")).get("fx", 0.5))
    except (OSError, ValueError):
        return 0.5


def padrao(projeto):
    fx = fx_global(projeto)
    return dict(fx=fx, fy=0.32, fw=0.12, fh=0.22, x0=max(0, fx - 0.13), y0=0.12, x1=min(1, fx + 0.13), y1=0.56,
                pessoas=[dict(fx=fx, fy=0.32, fw=0.12, fh=0.22)], trocas=0, medido=False)


def _quadros(video, ini, dur):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", "%.3f" % ini, "-t", "%.3f" % max(dur, 0.4), "-i", video,
                          "-vf", f"fps={FPS},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                         capture_output=True, check=True).stdout
    n = len(raw) // (W * H * 3)
    return np.frombuffer(raw, np.uint8)[: n * W * H * 3].reshape(n, H, W, 3)


def medir(video, ini, dur, det):
    import cv2
    fr = _quadros(video, ini, dur)
    if not len(fr):
        return None
    cinza = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.int16) for f in fr]
    plano, planos = [0], []
    for k in range(1, len(fr)):
        if float(np.abs(cinza[k] - cinza[k - 1]).mean()) > LIMIAR_TROCA:
            planos.append(plano); plano = []
        plano.append(k)
    planos.append(plano)
    faces = []
    for f in fr:
        _, r = det.detect(f)
        faces.append([x for x in (r if r is not None else []) if x[2] * x[3] / (W * H) >= AREA_MIN])
    caixas = [(x[0] / W, x[1] / H, (x[0] + x[2]) / W, (x[1] + x[3]) / H) for fs in faces for x in fs]
    if not caixas:
        return None
    cx = np.array(caixas)
    dom = max(planos, key=len)
    maiores = [max(faces[k], key=lambda x: x[2] * x[3]) for k in dom if faces[k]] or [max(fs, key=lambda x: x[2] * x[3]) for fs in faces if fs]
    m = np.median(np.array([[(x[0] + x[2] / 2) / W, (x[1] + x[3] / 2) / H, x[2] / W, x[3] / H] for x in maiores]), axis=0)
    # pessoas do plano dominante: quadro do plano com mais rostos, ate 2, da esquerda para a direita
    k2 = max(dom, key=lambda k: len(faces[k]))
    pes = sorted(sorted(faces[k2], key=lambda x: -x[2] * x[3])[:2], key=lambda x: x[0])
    r3 = lambda v: round(float(v), 4)
    return dict(fx=r3(m[0]), fy=r3(m[1]), fw=r3(m[2]), fh=r3(m[3]),
                x0=r3(max(0, np.percentile(cx[:, 0], 5))), y0=r3(max(0, np.percentile(cx[:, 1], 5))),
                x1=r3(min(1, np.percentile(cx[:, 2], 95))), y1=r3(min(1, np.percentile(cx[:, 3], 95))),
                pessoas=[dict(fx=r3((x[0] + x[2] / 2) / W), fy=r3((x[1] + x[3] / 2) / H), fw=r3(x[2] / W), fh=r3(x[3] / H)) for x in pes],
                trocas=len(planos) - 1, medido=True)


def rostos(projeto, tl=None, ids=None, forcar=False, verbose=False):
    """{id: medida} para as cenas que dependem do rosto (usa e atualiza o cache video/rostos_cenas.json)."""
    tl = tl or json.load(open(os.path.join(projeto, "timeline.json"), encoding="utf-8"))
    video = os.path.join(projeto, tl["video"])
    st = os.stat(video)
    assin = "%d|%d" % (st.st_size, int(st.st_mtime))
    arq = os.path.join(projeto, ARQ)
    try:
        cache = json.load(open(arq, encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    det, mudou, res = None, False, {}
    for b in tl["broll"]:
        if not precisa(b) or (ids and b["id"] not in ids):
            continue
        chave = "%.3f|%.3f|%s" % (b["inicio"], b["duracao"], assin)
        c = cache.get(b["id"])
        if c and c.get("chave") == chave and not forcar:
            res[b["id"]] = c["rosto"]; continue
        if det is None:
            import cv2
            det = cv2.FaceDetectorYN.create(MODELO, "", (W, H), 0.6)
        r = medir(video, b["inicio"], b["duracao"], det) or padrao(projeto)
        cache[b["id"]] = {"chave": chave, "rosto": r}
        res[b["id"]] = r; mudou = True
        if verbose:
            print("%s %.1f-%.1f s: fx %.2f fy %.2f caixa x %.2f-%.2f y %.2f-%.2f, %d pessoa(s), %d troca(s)%s" % (
                b["id"], b["inicio"], b["inicio"] + b["duracao"], r["fx"], r["fy"], r["x0"], r["x1"], r["y0"], r["y1"],
                len(r["pessoas"]), r["trocas"], "" if r["medido"] else " (sem rosto: padrao)"))
    if mudou:
        os.makedirs(os.path.dirname(arq), exist_ok=True)
        json.dump(cache, open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return res


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    r = rostos(os.path.abspath(args[0]), ids=set(args[1:]) or None, forcar="--forcar" in sys.argv, verbose=True)
    print("%d cena(s) com rosto medido -> %s" % (len(r), os.path.join(args[0], ARQ)))
