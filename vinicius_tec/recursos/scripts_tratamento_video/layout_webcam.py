# Layouts com a webcam (desde 28/11/2026, estudo video_estudo/nota_estudo_edicao_tristen_obrien.md; ampliados em 29/11/2026).
# Campo "layout" em cada item de B-roll do timeline.json:
#   "cheio" (padrao) = cena em tela cheia, sem webcam
#   "split"          = webcam recortada (768x1080) nos 40% da esquerda; a cena (viewer/cenas.js) desenha o conteudo no painel direito
#   "split_dir"      = igual ao split, com a webcam nos 40% da DIREITA (x=1152) e o conteudo no painel esquerdo (29/11/2026)
#   "pip"            = webcam 432x244 (medidas pares por causa do 4:2:0), borda branca de 3 px, cantos raio 14; posicao em "pip_pos":
#                      inf_esq (padrao, x=40 y=796) | inf_dir (x=1448 y=796) | sup_dir (x=1448 y=40) | sup_esq (x=40 y=40)
#   "cartao_cam"     = webcam num cartao grande 1104x620 (57,5% da largura; borda creme 8 px, cantos raio 28, sombra desenhada pela cena),
#                      lado "esq" (x=80) ou "dir" (x=736), y=230; entra deslizando 90 px em 0,5 s (ease cubico, igual no draft e no export)
#   "texto_lateral"  = sobreposicao com fundo transparente sobre a webcam cheia (sai em .mov com alfa, como a "inscricao"); sem recorte.
#                      O mesmo vale para cena.fundo = "transparente" (ou item.sobreposicao) em qualquer modelo animado (29/11/2026).
# Transicao "faixa" (29/11/2026): item.transicao = "faixa" ou timeline.transicao_fundo = "faixa" (automatica na troca de cena.fundo entre
# cenas animadas encostadas; "transicao": "corte" desliga no item). A cena nova entra por uma faixa diagonal ambar (cenas.js, clipe com alfa)
# e a cena anterior fica parada no ultimo quadro por baixo durante FAIXA_S.
# Usado por montar_final.py (export), gerar_hyperframes.py (draft) e, espelhado, por render/renderizar_cenas.mjs. Medidas para 1920x1080.
import json, os

SPLIT_W = 768
PIP = {"x": 40, "y": 796, "w": 432, "h": 244, "borda": 3, "raio": 14}
PIP_POS = {"inf_esq": (40, 796), "inf_dir": (1448, 796), "sup_dir": (1448, 40), "sup_esq": (40, 40)}
CARTAO = {"w": 1104, "h": 620, "y": 230, "x_esq": 80, "x_dir": 736, "borda": 8, "raio": 28, "cor": "#F6F0E6", "desliza": 90, "dur": 0.5}
LAYOUTS_CAM = ("split", "split_dir", "pip", "cartao_cam")
FAIXA_S = 0.4


def centro_rosto(projeto):
    """Fracao horizontal do centro do rosto (fx do face_zoom_plano.json); 0.5 se nao houver plano."""
    arq = os.path.join(projeto, "video", "face_zoom_plano.json")
    try:
        return float(json.load(open(arq, encoding="utf-8")).get("fx", 0.5))
    except (OSError, ValueError):
        return 0.5


def x_recorte_split(projeto, largura=1920, rosto=None):
    """Coluna inicial do recorte de 768 px centrado no rosto, sem sair do quadro. rosto = medida da cena (rosto_cenas.py,
    01/12/2026: entrevista multicamera, o rosto muda a cada plano); sem ela, o fx global do face_zoom_plano.json."""
    fx = rosto["fx"] if rosto else centro_rosto(projeto)
    x = round(fx * largura - SPLIT_W / 2)
    return max(0, min(largura - SPLIT_W, x))


def pos_x_split(projeto, largura=1920, rosto=None):
    """object-position (em %) equivalente ao recorte, para o <video> do draft."""
    return 100.0 * x_recorte_split(projeto, largura, rosto) / (largura - SPLIT_W)


# Sobreposicoes interativas (01/12/2026, cortes de entrevistas): transparentes por natureza, posicionadas em relacao ao rosto medido
# na cena (rosto_cenas.py) e fora da faixa da legenda. Lista igual em viewer/cenas.js e render/renderizar_cenas.mjs.
INTERATIVOS = ("callout", "balao_chat", "adesivo", "notificacoes", "citacao", "numero_gigante", "marcador", "zoom_foco")


def topo_legenda(tl):
    """Topo (px) da faixa reservada a legenda queimada (~18% de baixo); 1080 = sem legenda queimada."""
    leg = tl.get("legenda") if isinstance(tl.get("legenda"), dict) else {}
    return round(1080 * (1 - float(leg.get("faixa_pct", 18)) / 100)) if leg.get("queimar") is True else 1080


def anotar(projeto, tl, itens=None):
    """Poe em cada cena que depende do rosto item["rosto"] (medido no intervalo da cena) e item["leg_y"] (topo da legenda).
    Altera so a copia em memoria do timeline (nunca grava o timeline.json).
    Medicao por cena em todas as cenas com rosto quando timeline.rosto_por_cena = true, ou por padrao quando o projeto nao tem
    video/face_zoom_plano.json (corte de entrevista); nos videos com a webcam fixa do Vinicius so as sobreposicoes interativas medem
    (as demais seguem com o fx global, sem mudar nada do que ja foi aprovado)."""
    from rosto_cenas import rostos
    por_cena = tl.get("rosto_por_cena", not os.path.isfile(os.path.join(projeto, "video", "face_zoom_plano.json")))
    ids = None if por_cena else {b["id"] for b in tl["broll"] if b.get("cena", {}).get("modelo") in INTERATIVOS}
    med = rostos(projeto, tl, ids=ids) if ids is None or ids else {}
    ly = topo_legenda(tl)
    for b in (itens if itens is not None else tl["broll"]):
        if b["id"] in med:
            b["rosto"] = med[b["id"]]
        if ly < 1080:
            b["leg_y"] = ly
    return med


def transparente(b):
    """Cena sem fundo sobre a webcam cheia: layout texto_lateral, cena.fundo = "transparente" ou sobreposicao (29/11/2026)."""
    return (b.get("layout") == "texto_lateral" or b.get("cena", {}).get("fundo") == "transparente" or bool(b.get("sobreposicao"))
            or b.get("cena", {}).get("modelo") in INTERATIVOS)


def geometria_cam(b):
    """Retangulo da webcam (x, y, w, h, borda, raio, cor da borda) para os layouts com recorte/reducao; None nos demais."""
    if transparente(b):
        return None
    lay = b.get("layout")
    if lay == "split":
        return dict(x=0, y=0, w=SPLIT_W, h=1080, borda=0, raio=0)
    if lay == "split_dir":
        return dict(x=1920 - SPLIT_W, y=0, w=SPLIT_W, h=1080, borda=0, raio=0)
    if lay == "pip":
        x, y = PIP_POS.get(b.get("pip_pos") or "inf_esq", PIP_POS["inf_esq"])
        return dict(x=x, y=y, w=PIP["w"], h=PIP["h"], borda=PIP["borda"], raio=PIP["raio"], cor="white")
    if lay == "cartao_cam":
        dir_ = b.get("lado") == "dir"
        return dict(x=CARTAO["x_dir"] if dir_ else CARTAO["x_esq"], y=CARTAO["y"], w=CARTAO["w"], h=CARTAO["h"],
                    borda=CARTAO["borda"], raio=CARTAO["raio"], cor=CARTAO["cor"],
                    desliza=(CARTAO["desliza"] if dir_ else -CARTAO["desliza"]), dur=CARTAO["dur"])
    return None


def mascara_arredondada(caminho, w, h, raio):
    """PNG em tons de cinza (branco = visivel) com cantos arredondados."""
    from PIL import Image, ImageDraw
    esc = 4  # desenha maior e reduz: borda suave
    m = Image.new("L", (w * esc, h * esc), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * esc - 1, h * esc - 1], radius=raio * esc, fill=255)
    m.resize((w, h), Image.LANCZOS).save(caminho)
    return caminho


def mascara_pip(caminho):
    """Mascara do PiP (compatibilidade)."""
    return mascara_arredondada(caminho, PIP["w"], PIP["h"], PIP["raio"])


def animada(b):
    """Cena desenhada pelo viewer/cenas.js (nao e video livre nem clipe 3D pre-renderizado)."""
    return b.get("cena", {}).get("modelo") != "video" and not str(b.get("clipe", "")).endswith("_3d.mp4")


def transicoes(tl):
    """(ids que entram com a faixa, {id anterior: segundos a estender parado}). Mesma regra em renderizar_cenas.mjs."""
    itens = sorted((b for b in tl["broll"] if not transparente(b)),
                   key=lambda b: b["inicio"])
    auto = tl.get("transicao_fundo") == "faixa" and tl.get("paleta") == "gradiente"
    entra, estende, ant = set(), {}, None
    for b in itens:
        encosta = ant is not None and -0.05 <= b["inicio"] - (ant["inicio"] + ant["duracao"]) < 0.1
        tr = b.get("transicao")
        auto_ok = (auto and tr != "corte" and encosta and animada(ant)
                   and (ant["cena"].get("fundo") or "roxo") != (b["cena"].get("fundo") or "roxo"))
        if animada(b) and (tr == "faixa" or auto_ok):
            entra.add(b["id"])
            if encosta and animada(ant):
                estende[ant["id"]] = FAIXA_S
        ant = b
    return entra, estende


def com_alfa(b, entra=()):
    """Clipe sai em .mov ProRes 4444 com alfa: sobreposicao, texto_lateral ou entrada com faixa."""
    return transparente(b) or b["id"] in entra


# Emendas secas (29/11/2026, feedback do draft 4): entre cenas que cobrem a tela (animadas, 3D e videos livres; as transparentes
# ficam sobre a camera e mantem o fade) com intervalo <= EMENDA_S nao ha fade de saida na anterior nem de entrada na seguinte, e a
# seguinte comeca exatamente no fim da anterior (o intervalo e coberto antecipando a seguinte: sem quadro da camera na emenda).
EMENDA_S = 1.0


def emendas(tl, folga=EMENDA_S):
    """(ids com entrada seca, ids com saida seca, {id: segundos antecipados}). Mesma regra em renderizar_cenas.mjs (so os fades)."""
    itens = sorted((b for b in tl["broll"] if not transparente(b)), key=lambda b: b["inicio"])
    entra, sai, antecipa = set(), set(), {}
    for a, b in zip(itens, itens[1:]):
        gap = round(b["inicio"] - (a["inicio"] + a["duracao"]), 3)
        if -0.05 <= gap <= folga:
            sai.add(a["id"]); entra.add(b["id"])
            if gap > 0:
                antecipa[b["id"]] = gap
    return entra, sai, antecipa


# Posicao do texto nas cenas transparentes (item.pos): sem pos, alterna nesta ordem, sempre fora do rosto. Igual em cenas.js/mjs.
POS_CICLO = ["dir", "esq", "inf_dir", "sup_esq", "inf_esq", "sup_dir"]


CAIXA_POS = {  # igual a CAIXA_POS de viewer/cenas.js (x, y, w, h)
    "dir": (1320, 150, 540, 780), "esq": (60, 150, 540, 780), "sup": (140, 20, 1640, 200), "inf": (140, 880, 1640, 190),
    "sup_esq": (60, 40, 560, 520), "sup_dir": (1300, 40, 560, 520), "inf_esq": (60, 520, 560, 520), "inf_dir": (1300, 520, 560, 520)}


def _livre(pos, r, leg_y):
    """A caixa da posicao nao cobre o rosto medido da cena e (com legenda queimada) nao fica quase toda na faixa dela."""
    x, y, w, h = CAIXA_POS[pos]
    if leg_y < 1080 and y + 120 > leg_y:
        return False
    if not r:
        return True
    return x + w < r["x0"] * 1920 - 20 or x > r["x1"] * 1920 + 20 or y + h < r["y0"] * 1080 or y > r["y1"] * 1080


def posicoes_transparentes(tl):
    """Posicao do texto das cenas transparentes (so o modelo generico textoSobre): item.pos manda; sem pos, alterna no POS_CICLO
    pulando as posicoes que cobririam o rosto medido da cena (item["rosto"], 01/12/2026) ou ficariam na faixa da legenda."""
    itens = sorted((b for b in tl["broll"] if transparente(b) and b.get("cena", {}).get("modelo") not in ("inscricao",) + INTERATIVOS),
                   key=lambda b: b["inicio"])
    res, k = {}, 0
    for b in itens:
        if b.get("pos"):
            res[b["id"]] = b["pos"]; k += 1; continue
        for j in range(len(POS_CICLO)):
            p = POS_CICLO[(k + j) % len(POS_CICLO)]
            if _livre(p, b.get("rosto"), b.get("leg_y", 1080)):
                break
        else:
            p = POS_CICLO[k % len(POS_CICLO)]
        res[b["id"]] = p; k += 1
    return res
