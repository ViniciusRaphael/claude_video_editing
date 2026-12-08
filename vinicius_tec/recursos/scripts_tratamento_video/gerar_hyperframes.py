# Uso: python gerar_hyperframes.py <pasta_do_projeto> [--saida <pasta>] [--inicio S --fim S] [--sem-midia]
# Gera uma composicao HyperFrames (HTML com data-attributes, GSAP) a partir do timeline.json de um video:
#   index.html                 raiz, faixas separadas: video base (trilha 0), B-roll Pexels (trilha 1), B-roll slides/animacoes
#                              (trilha 2), mix de audio (trilha 3), sobreposicoes com fundo transparente (trilha 6, ex.: inscricao), voz/musica/efeitos isolados (trilhas 7 a 9)
#                              e legenda queimada (trilha 10, so com timeline.legenda.queimar = true; acima de todas: z-index 30; estilo de queimar_legenda.py)
#   compositions/<id>.html     uma sub-composicao por cena: "frase" em HTML/GSAP; os demais modelos (etapas, codigo, blocos,
#                              churn, contador) reusam o motor viewer/cenas.js (SVG redesenhado a cada quadro via modifiers do GSAP)
#   media/stock/<id>.mp4       cenas de video livre (modelo "video"), ja com o texto aplicado
#   media/                     trecho (ou o todo) do video mudo e do mix; faixas separadas (voz, musica, efeitos) audiveis; o mix fica em silencio (--som-mix inverte)
#   fonts/, lib/gsap.min.js    fontes Inter, Cascadia Code (identidade), Roboto (compat.) e GSAP locais (sem depender de CDN na renderizacao)
# Com --inicio/--fim, gera so as cenas inteiras dentro da janela, com os tempos deslocados (util para pilotos).
# Os tempos das palavras ("quando") vem de broll_revisao/v3/palavras.json, como no visualizador atual.
import argparse, html, json, os, re, shutil, subprocess, sys, unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from layout_webcam import anotar, centro_rosto, emendas, geometria_cam, pos_x_split, posicoes_transparentes, transicoes, transparente  # noqa: E402
RAIZ = os.path.dirname(os.path.dirname(AQUI))  # .../vinicius_tec

TEMAS = {  # valores de recursos/identidade/paleta.json (igual a viewer/cenas.js): B = claro, C = escuro, A = circuito (paleta: "circuito")
    "claro": dict(bg="#F8FAFC", texto="#0F172A", suave="#64748B", rot="#0D9488", dest="#F97316"),
    "escuro": dict(bg="#0D1117", texto="#C9D1D9", suave="#8B949E", rot="#3FB950", dest="#58A6FF"),
    "circuito_claro": dict(bg="#F5F7FF", texto="#0B1020", suave="#475569", rot="#0891B2", dest="#7C3AED"),
    "circuito_escuro": dict(bg="#0B1020", texto="#E2E8F0", suave="#94A3B8", rot="#22D3EE", dest="#A78BFA"),
}

def classe_tema(c, paleta_proj):
    """Mesma regra do cenas.js: 'verde' = alias de 'escuro'; paleta A so com paleta: "circuito" (cena ou projeto)."""
    k = c.get("tema", "escuro")
    k = "escuro" if k == "verde" else k
    return ("circuito_" + k) if (c.get("paleta") or paleta_proj) == "circuito" else k

def norm(s):
    s = unicodedata.normalize("NFD", str(s).lower())
    return "".join(c for c in s if c.isalnum() and ord(c) < 128)

def tempo(item, palavras, q):
    """Mesma regra do cenas.js: primeira palavra que contem q, a partir de 0,6 s antes da cena."""
    if isinstance(q, (int, float)):
        return item["inicio"] + q
    a = norm(q)
    for p in palavras:
        if p["t"] >= item["inicio"] - 0.6 and a in norm(p["w"]):
            return p["t"]
    return item["inicio"] + 0.4

TRILHA_LEGENDA = 10  # livre: 7 a 9 sao voz/musica/efeitos

def ler_srt(caminho):
    """Blocos (inicio, fim, texto com \n) de um .srt."""
    ts = lambda h, m, s_, ms: int(h) * 3600 + int(m) * 60 + int(s_) + int(ms) / 1000
    blocos = []
    for bloco in re.split(r"\n\s*\n", open(caminho, encoding="utf-8-sig").read().replace("\r\n", "\n").strip()):
        linhas = bloco.strip().split("\n")
        for i, l in enumerate(linhas):
            m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", l)
            if m:
                texto = "\n".join(x.strip() for x in linhas[i + 1:] if x.strip())
                if texto:
                    blocos.append((ts(*m.groups()[:4]), ts(*m.groups()[4:]), texto))
                break
    return blocos

def css():
    linhas = ["""
@font-face { font-family: "Roboto"; font-weight: 400; src: url("fonts/Roboto-Regular.ttf"); }
@font-face { font-family: "Roboto"; font-weight: 500; src: url("fonts/Roboto-Medium.ttf"); }
@font-face { font-family: "Roboto"; font-weight: 600; src: url("fonts/Roboto-SemiBold.ttf"); }
@font-face { font-family: "Roboto"; font-weight: 700; src: url("fonts/Roboto-Bold.ttf"); }
@font-face { font-family: "Roboto"; font-weight: 800; src: url("fonts/Roboto-ExtraBold.ttf"); }
@font-face { font-family: "Inter"; font-weight: 400; src: url("fonts/Inter-Regular.ttf"); }
@font-face { font-family: "Inter"; font-weight: 500; src: url("fonts/Inter-Medium.ttf"); }
@font-face { font-family: "Inter"; font-weight: 600; src: url("fonts/Inter-SemiBold.ttf"); }
@font-face { font-family: "Inter"; font-weight: 700; src: url("fonts/Inter-Bold.ttf"); }
@font-face { font-family: "Inter"; font-weight: 800; src: url("fonts/Inter-ExtraBold.ttf"); }
@font-face { font-family: "Inter"; font-weight: 900; src: url("fonts/Inter-Black.ttf"); }
@font-face { font-family: "Cascadia Code"; font-weight: 200 700; src: url("fonts/CascadiaCode.ttf"); }
* { margin: 0; padding: 0; box-sizing: border-box; }
html, body { width: 1920px; height: 1080px; overflow: hidden; background: #000; font-family: "Inter", "Segoe UI", Arial, sans-serif; }
#raiz { position: relative; width: 1920px; height: 1080px; overflow: hidden; }
#video-base { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; object-fit: cover; z-index: 0; }
[id^="host-"] { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; overflow: hidden; z-index: 10; }
video[id^="host-"] { object-fit: cover; }
.clip.sobreposicao { z-index: 20; background: transparent; }
/* Layouts com a webcam (item.layout, desde 28/11/2026): a cena reserva o espaco (viewer/cenas.js) e a webcam entra por cima (trilha 5). */
.cam { position: absolute; object-fit: cover; z-index: 15; }
.cam-split { left: 0; top: 0; width: 768px; height: 1080px; }
.cam-pip { left: 40px; top: 796px; width: 432px; height: 244px; border: 3px solid #fff; border-radius: 14px; box-shadow: 0 12px 32px rgba(0,0,0,.35); }
/* 29/11/2026: split_dir (webcam a direita), pip nos 4 cantos (left/top no style), cartao_cam (borda creme; a sombra vem do SVG da cena) */
.cam-split_dir { left: 1152px; top: 0; width: 768px; height: 1080px; }
.cam-cartao_cam { width: 1104px; height: 620px; border: 8px solid #F6F0E6; border-radius: 28px; }
/* Legenda queimada (trilha 10): mesmo estilo do export (queimar_legenda.py): Inter Bold 54 px, branca, contorno ~4 px escuro e sombra, base a 64 px, margens 160 px */
.legenda { position: absolute; left: 160px; right: 160px; bottom: 64px; z-index: 30; text-align: center; white-space: pre-line; pointer-events: none;
  font-family: "Inter", sans-serif; font-weight: 700; font-size: 54px; line-height: 1.22; color: #fff;
  -webkit-text-stroke: 8px #101010; paint-order: stroke fill; text-shadow: 0 2.5px 2.5px rgba(0,0,0,.6); }
.cena { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; overflow: hidden; z-index: 10; }
.cena .rotulo { position: absolute; left: 140px; white-space: nowrap; font-size: 32px; font-weight: 700; letter-spacing: 7px; line-height: 32px; text-transform: uppercase; }
.cena .linha { position: absolute; left: 140px; white-space: pre; letter-spacing: -2px; }
.cena .pilula { position: absolute; left: 140px; border-radius: 9999px; border: 2.5px solid; text-align: center; font-weight: 600; white-space: nowrap; }
"""]
    for nome, t in TEMAS.items():
        linhas.append(f"""
.cena.{nome} {{ background: {t['bg']}; }}
.cena.{nome} .rotulo {{ color: {t['rot']}; }}
.cena.{nome} .linha {{ color: {t['texto']}; font-weight: 700; }}
.cena.{nome} .linha.destaque {{ font-weight: 800; }}
.cena.{nome} .linha b {{ font-weight: inherit; color: {t['dest']}; }}
.cena.{nome} .pilula {{ color: {t['dest']}; border-color: {t['dest']}; }}
""")
    return "".join(linhas)

def cena_frase(item, palavras, paleta_proj=None):
    """Mesma geometria de cenas.js (frase): rotulo y=140 / 32 px; linhas Inter 800/700 a 140 px da borda, tam x1,15, letter-spacing -2."""
    c, ini, dur, cid = item["cena"], item["inicio"], item["duracao"], item["id"]
    n = len(c["linhas"])
    passo = c.get("passo") or (150 if n >= 4 else 170)
    centro = 580 if n >= 4 else 540
    LARG = 1640
    marcas, tween, corpo = [], [], []
    for i, ln in enumerate(c["linhas"]):
        t = max(0.0, tempo(item, palavras, ln["quando"]) - ini)
        tam = min(round((ln.get("tam", 112)) * 1.15), LARG / (len(ln["texto"]) * 0.58))
        y = centro + (i - (n - 1) / 2) * passo  # linha de base do SVG
        if ln.get("estilo") == "chip":
            t2 = tam * 0.6
            w, h = len(ln["texto"]) * t2 * 0.58 + t2 * 1.9, t2 * 2
            cy = y - tam * 0.3
            corpo.append(f'      <div class="pilula" id="{cid}-l{i}" style="top:{cy - h / 2:.1f}px; width:{w:.1f}px; height:{h:.1f}px; line-height:{h - 5:.1f}px; font-size:{t2:.2f}px">{html.escape(ln["texto"])}</div>')
        else:
            dest = ln.get("estilo") == "destaque"
            pal = ln["texto"].split(" ")
            if not dest: txt = html.escape(ln["texto"])
            elif len(pal) <= 2: txt = f'<b>{html.escape(ln["texto"])}</b>'
            else: txt = html.escape(" ".join(pal[:-1]) + " ") + f'<b>{html.escape(pal[-1])}</b>'
            # linha de base: line-height = tam => base a 0,864 tam do topo (ascent/descent do Inter)
            corpo.append(f'      <div class="{"linha destaque" if dest else "linha"}" id="{cid}-l{i}" style="top:{y - 0.864 * tam:.1f}px; font-size:{tam:.2f}px; line-height:{tam:.2f}px">{txt}</div>')
        tween.append(f'tl.fromTo("#{cid}-l{i}", {{ opacity: 0, y: 40 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "back.out(1.7)" }}, {t:.2f});')
        marcas.append(f"{ln['quando']} em {t:.1f}s")
    tema = classe_tema(c, paleta_proj)
    rot = html.escape(str(c.get("rotulo", "")))
    return f"""<!doctype html>
<html lang="pt-BR">
<body>
  <!-- {html.escape(item["nome"])} | modelo frase | tema {tema} | palavras: {html.escape("; ".join(marcas))} -->
  <div class="cena {tema}" id="{cid}" data-composition-id="{cid}" data-width="1920" data-height="1080">
    <div class="rotulo" id="{cid}-rot" style="top:{140 - 0.864 * 32:.1f}px">{rot}</div>
{chr(10).join(corpo)}
    <script>
      const tl = gsap.timeline({{ paused: true }});
      tl.fromTo("#{cid}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.25 }}, 0);
      tl.fromTo("#{cid}-rot", {{ opacity: 0, x: -30 }}, {{ opacity: 1, x: 0, duration: 0.4, ease: "back.out(1.7)" }}, 0);
      {chr(10).join("      " + l for l in tween).lstrip()}
      tl.to("#{cid}", {{ opacity: 0, duration: 0.25 }}, {max(dur - 0.25, 0):.2f});
      window.__timelines = window.__timelines || {{}};
      window.__timelines["{cid}"] = tl;
    </script>
  </div>
</body>
</html>
"""

def cena_svg(item, paleta_proj=None):
    """Modelos que nao tem versao HTML: o SVG de viewer/cenas.js e redesenhado a cada quadro (funcao pura do tempo)."""
    cid, dur = item["id"], item["duracao"]
    dados = json.dumps({k: item[k] for k in ("id", "inicio", "duracao", "nome", "cena", "layout", "paleta", "pip_pos", "lado", "transicao", "saida", "entrada_seca", "saida_seca", "pos", "rosto", "leg_y")
                        if k in item}, ensure_ascii=False)
    ant = item.get("_antecipa", 0)  # emenda seca: o host comeca no fim da cena anterior (t < inicio mostra o 1o estado)
    dur = dur + item.get("_estende", 0) + ant  # a proxima cena entra pela faixa: esta continua desenhada (parada) por baixo
    return f"""<!doctype html>
<html lang="pt-BR">
<body>
  <!-- {html.escape(item["nome"])} | modelo {item["cena"]["modelo"]} (motor cenas.js) -->
  <div class="cena" id="{cid}" data-composition-id="{cid}" data-width="1920" data-height="1080">
    <svg id="{cid}-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" width="1920" height="1080" style="position:absolute;left:0;top:0"></svg>
    <script>
      const item = {dados};
      const alvo = document.getElementById("{cid}-svg");
      const tl = gsap.timeline({{ paused: true }});
      const rel = {{ t: 0 }};
      tl.to(rel, {{ t: {dur:.3f}, duration: {dur:.3f}, ease: "none",
        modifiers: {{ t: (v) => {{ alvo.innerHTML = window.Cenas.render(item, item.inicio - {ant:.3f} + v, window.__PAL, {json.dumps(paleta_proj)}); return v; }} }} }}, 0);
      window.__timelines = window.__timelines || {{}};
      window.__timelines["{cid}"] = tl;
    </script>
  </div>
</body>
</html>
"""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("projeto"); ap.add_argument("--saida")
    ap.add_argument("--inicio", type=float, default=0.0); ap.add_argument("--fim", type=float)
    ap.add_argument("--sem-midia", action="store_true")
    ap.add_argument("--som-mix", action="store_true", help="deixa o mix final audivel e as faixas separadas em silencio (padrao: faixas separadas audiveis e mix em silencio)")
    a = ap.parse_args()
    p = os.path.abspath(a.projeto)
    nome = os.path.basename(p)
    saida = os.path.abspath(a.saida or os.path.join(RAIZ, "hyperframes", nome))
    tl = json.load(open(os.path.join(p, "timeline.json"), encoding="utf-8"))
    janelas = json.load(open(os.path.join(p, tl["palavras"]), encoding="utf-8"))
    anotar(p, tl)  # rosto medido no intervalo de cada cena (rosto_cenas.py) e topo da faixa da legenda (01/12/2026)
    palavras = sorted((w for j in janelas for w in j["palavras"]), key=lambda w: w["t"])
    mix = next(x for x in tl["audio"] if x["id"] == "mix")
    video_mudo, mix_arq = os.path.join(p, tl["video"]), os.path.join(p, mix["arquivo"])
    dur_total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", video_mudo],
                                     capture_output=True, text=True, check=True).stdout)
    ini = a.inicio
    fim = a.fim if a.fim is not None else dur_total
    dur = fim - ini

    for pasta in ("compositions", "media", "fonts", "lib"):
        os.makedirs(os.path.join(saida, pasta), exist_ok=True)
    for peso in ("Regular", "Medium", "SemiBold", "Bold", "ExtraBold"):
        shutil.copy2(os.path.join(RAIZ, "recursos", "font_roboto", f"Roboto-{peso}.ttf"), os.path.join(saida, "fonts"))
        shutil.copy2(os.path.join(RAIZ, "recursos", "fonts_identidade", f"Inter-{peso}.ttf"), os.path.join(saida, "fonts"))
    shutil.copy2(os.path.join(RAIZ, "recursos", "fonts_identidade", "Inter-Black.ttf"), os.path.join(saida, "fonts"))
    shutil.copy2(os.path.join(RAIZ, "recursos", "fonts_identidade", "CascadiaCode.ttf"), os.path.join(saida, "fonts"))
    gsap = os.path.join(RAIZ, "hyperframes", "_lib", "gsap.min.js")
    if not os.path.isfile(gsap):
        sys.exit("Falta " + gsap + " (baixe gsap@3.14.2/dist/gsap.min.js do jsdelivr).")
    shutil.copy2(gsap, os.path.join(saida, "lib", "gsap.min.js"))

    if not a.sem_midia:
        recorte = ["-ss", f"{ini:.3f}", "-t", f"{dur:.3f}"] if (a.inicio or a.fim is not None) else []
        if recorte:  # trecho: recodifica para o corte ser exato
            subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", *recorte, "-i", video_mudo, "-an", "-c:v", "libx264", "-crf", "16", "-preset", "fast",
                            "-pix_fmt", "yuv420p", os.path.join(saida, "media", "video_base.mp4")], check=True)
            subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", *recorte, "-i", mix_arq, "-c:a", "aac", "-b:a", "256k",
                            os.path.join(saida, "media", "mix.m4a")], check=True)
        else:  # video inteiro: copia os arquivos sem recodificar (sem perda)
            shutil.copy2(video_mudo, os.path.join(saida, "media", "video_base.mp4"))
            shutil.copy2(mix_arq, os.path.join(saida, "media", "mix.m4a"))

    shutil.copy2(os.path.join(RAIZ, "viewer", "cenas.js"), os.path.join(saida, "lib", "cenas.js"))
    # faixas separadas (so para ver/ouvir isoladas na timeline; o "mix" e o som oficial)
    faixas_extra = []
    VOL = {"voz": 1.0, "musica": 0.4, "efeitos": 0.35}  # musica -8 dB e efeitos -9 dB como no mix (sem o ducking da musica)
    if not a.sem_midia:
        for fid, nome_f, tipo in (("voz", "Voz tratada", "voz"), ("musica", "Música de fundo", "musica"), ("efeitos", "Efeitos sonoros", "efeitos")):
            item_a = next((x for x in tl["audio"] if x["id"] == fid), None)
            if not item_a or not item_a.get("arquivo") or not os.path.isfile(os.path.join(p, item_a["arquivo"])):
                continue
            origem = os.path.join(p, item_a["arquivo"])
            destino = os.path.join(saida, "media", fid + os.path.splitext(origem)[1])
            recorte_f = ["-ss", f"{ini:.3f}", "-t", f"{dur:.3f}"] if (a.inicio or a.fim is not None) else []
            if recorte_f:
                subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", *recorte_f, "-i", origem, "-c:a", "aac", "-b:a", "192k",
                                os.path.splitext(destino)[0] + ".m4a"], check=True)
                destino = os.path.splitext(destino)[0] + ".m4a"
            else:
                shutil.copy2(origem, destino)
            faixas_extra.append((fid, nome_f, os.path.basename(destino), 0 if a.som_mix else VOL[fid]))
    faixas_html = "\n".join(
        f'    <audio id="{fid}" src="media/{arq}" data-start="0" data-duration="{dur:.2f}" data-track-index="{7 + k}" data-volume="{vol}"></audio>  <!-- {nome_f} -->'
        for k, (fid, nome_f, arq, vol) in enumerate(faixas_extra))
    vol_mix = 1 if (a.som_mix or not faixas_extra) else 0
    legendas, anim_leg = [], []  # legenda queimada (so com timeline.legenda.queimar = true)
    leg = tl.get("legenda") if isinstance(tl.get("legenda"), dict) else {}
    if leg.get("queimar") is True and leg.get("arquivo"):
        n = 0
        for li, lf, texto in ler_srt(os.path.join(p, leg["arquivo"])):
            s0, s1 = max(li, ini) - ini, min(lf, fim) - ini  # janela --inicio/--fim: desloca e recorta
            if s1 - s0 < 0.05:
                continue
            n += 1; lid = f"leg-{n}"
            legendas.append(f'    <div id="{lid}" class="clip legenda" data-start="{s0:.3f}" data-duration="{s1 - s0:.3f}" data-track-index="{TRILHA_LEGENDA}">{html.escape(texto)}</div>')
            fd = min(0.08, (s1 - s0) / 2)  # fade 80 ms
            anim_leg.append(f'tl.fromTo("#{lid}", {{ opacity: 0 }}, {{ opacity: 1, duration: {fd:.3f}, ease: "none" }}, {s0:.3f}); '
                            f'tl.to("#{lid}", {{ opacity: 0, duration: {fd:.3f}, ease: "none" }}, {s1 - fd:.3f});')
    pal_js = json.dumps([dict(w, t=round(w["t"] - ini, 2)) for w in palavras], ensure_ascii=False)
    hosts, usadas, puladas = [], [], []
    entra, estende = transicoes(tl)  # transicao "faixa" (29/11/2026), mesma regra do export
    seca_in, seca_out, antecipa = emendas(tl)  # emendas secas (29/11/2026): sem fade e sem intervalo entre cenas encostadas (<= 1 s)
    posicoes = posicoes_transparentes(tl)  # posicao do texto nas cenas transparentes (alterna; item.pos manda)
    r2 = lambda x: f"{round(x + 1e-9, 2):.2f}"
    anim_cam = []  # deslize de entrada do cartao_cam (mesmo ease cubico do export: power3.out)
    for b in tl["broll"]:
        if not (b["inicio"] >= ini and b["inicio"] + b["duracao"] <= fim):
            continue
        item = dict(b); item["inicio"] = b["inicio"] - ini
        ant = antecipa.get(b["id"], 0)
        h0 = round(item["inicio"] - ant, 2)  # inicio do host (2 casas); o fim e arredondado igual ao inicio da proxima: emenda exata
        hd = lambda extra=0: r2(round(item["inicio"] + b["duracao"] + extra, 2) - h0)
        if b["id"] in seca_in: item["entrada_seca"] = True
        if b["id"] in seca_out: item["saida_seca"] = True
        if b["id"] in posicoes: item["pos"] = posicoes[b["id"]]
        if ant: item["_antecipa"] = ant
        pal = [dict(w, t=w["t"] - ini) for w in palavras]
        if b["cena"]["modelo"] == "video":
            os.makedirs(os.path.join(saida, "media", "stock"), exist_ok=True)
            shutil.copy2(os.path.join(p, b["clipe"]), os.path.join(saida, "media", "stock", b["id"] + ".mp4"))
            hosts.append(f'    <video id="host-{b["id"]}" class="clip" src="media/stock/{b["id"]}.mp4" muted playsinline\n'
                         f'           data-start="{h0:.2f}" data-duration="{hd()}" data-track-index="1"></video>  <!-- {html.escape(b["nome"])} (video livre) -->')
            usadas.append(b["id"]); continue
        if str(b.get("clipe", "")).endswith("_3d.mp4") and os.path.isfile(os.path.join(p, b["clipe"])):  # cena 3D (Motion Reel) pre-renderizada, tela cheia
            os.makedirs(os.path.join(saida, "media", "3d"), exist_ok=True)
            shutil.copy2(os.path.join(p, b["clipe"]), os.path.join(saida, "media", "3d", b["id"] + ".mp4"))
            hosts.append(f'    <video id="host-{b["id"]}" class="clip" src="media/3d/{b["id"]}.mp4" muted playsinline\n'
                         f'           data-start="{h0:.2f}" data-duration="{hd()}" data-track-index="2"></video>  <!-- {html.escape(b["nome"])} (3D Motion Reel) -->')
            usadas.append(b["id"]); continue
        if b["id"] in entra:
            item["transicao"] = "faixa"
        ext = estende.get(b["id"], 0)
        if ext:
            item["saida"], item["_estende"] = "faixa", ext
        if b["cena"]["modelo"] == "frase" and (b["cena"].get("paleta") or tl.get("paleta")) != "gradiente" and not item.get("transicao") and not ext:
            open(os.path.join(saida, "compositions", b["id"] + ".html"), "w", encoding="utf-8").write(cena_frase(item, pal, tl.get("paleta")))
        else:
            open(os.path.join(saida, "compositions", b["id"] + ".html"), "w", encoding="utf-8").write(cena_svg(item, tl.get("paleta")))
        sob = transparente(b)  # sobreposicao, texto_lateral ou cena.fundo "transparente": sem fundo, sobre a webcam cheia (trilha 6)
        hosts.append(f'    <div class="clip{" sobreposicao" if sob else ""}" id="host-{b["id"]}" data-composition-id="{b["id"]}" data-composition-src="compositions/{b["id"]}.html"\n'
                     f'         data-start="{h0:.2f}" data-duration="{hd(ext)}" data-track-index="{6 if sob else 2}"></div>  <!-- {html.escape(b["nome"])}{" (sobreposicao, fundo transparente)" if sob else ""}{" (entra com faixa)" if item.get("transicao") == "faixa" else ""} -->')
        g = geometria_cam(b)
        if g:  # webcam por cima da cena, no mesmo trecho do video base
            atraso = 0.3 if b["id"] in entra else 0  # entrada com faixa: a webcam aparece depois que a faixa passa
            if b["layout"] in ("split", "split_dir"):
                pos = f' style="object-position: {pos_x_split(p, rosto=b.get("rosto")):.1f}% 50%"'
            else:
                pos = f' style="left: {g["x"]}px; top: {g["y"]}px"'
            if g.get("desliza"):
                anim_cam.append(f'tl.fromTo("#cam-{b["id"]}", {{ x: {g["desliza"]} }}, {{ x: 0, duration: {g["dur"]}, ease: "power3.out" }}, {item["inicio"]:.2f});')
            hosts.append(f'    <video id="cam-{b["id"]}" class="clip cam cam-{b["layout"]}"{pos} src="media/video_base.mp4" muted playsinline\n'
                         f'           data-start="{h0 + atraso:.2f}" data-duration="{r2(float(hd(ext)) - atraso)}" data-media-start="{h0 + atraso:.2f}" data-track-index="5"></video>  <!-- webcam ({b["layout"]}) de {b["id"]} -->')
        if b["cena"]["modelo"] == "zoom_foco":  # punch-in no video base, centrado no rosto da cena (mesma curva do montar_final.py)
            r, z = b.get("rosto") or {}, float(b["cena"].get("zoom", 1.25))
            o = f'{100 * r.get("fx", 0.5):.1f}% {100 * r.get("fy", 0.35):.1f}%'
            anim_cam.append(f'tl.fromTo("#video-base", {{ scale: 1, transformOrigin: "{o}" }}, {{ scale: {z}, duration: 0.45, ease: "power3.out" }}, {item["inicio"]:.2f}); '
                            f'tl.to("#video-base", {{ scale: 1, duration: 0.35, ease: "power2.inOut" }}, {item["inicio"] + b["duracao"] - 0.35:.2f});')
        usadas.append(b["id"])

    open(os.path.join(saida, "index.html"), "w", encoding="utf-8").write(f"""<!doctype html>
<html lang="pt-BR">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <title>{html.escape(tl.get("titulo", nome))}</title>
    <script src="lib/gsap.min.js"></script>
    <script>window.__PAL = {pal_js}; window.__FX = {centro_rosto(p):.4f};</script>
    <script src="lib/cenas.js"></script>
    <style>{css()}</style>
  </head>
  <body>
    <!-- Estrutura (faixas separadas para feedback e edicao pontual): trilha 0 = video base (webcam com face zoom) | trilha 1 = B-roll de videos livres (Pexels) | trilha 2 = B-roll de slides/animacoes (uma sub-composicao por cena) | trilha 3 = audio (mix final) | trilha 5 = webcam nos layouts split/split_dir/pip/cartao_cam | trilha 6 = sobreposicoes (fundo transparente, ex.: inscricao) | trilhas 7 a 9 = voz, musica e efeitos separados (audiveis; o mix fica em silencio, salvo --som-mix) | trilha 10 = legenda queimada (so com legenda.queimar) -->
    <div id="raiz" data-composition-id="main" data-start="0" data-duration="{dur:.2f}" data-width="1920" data-height="1080">
    <video id="video-base" class="clip" src="media/video_base.mp4" muted playsinline
           data-start="0" data-duration="{dur:.2f}" data-track-index="0"></video>
{chr(10).join(hosts)}
    <audio id="mix" src="media/mix.m4a" data-start="0" data-duration="{dur:.2f}" data-track-index="3" data-volume="{vol_mix}"></audio>
{faixas_html}
{chr(10).join(legendas)}
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = tl;
{chr(10).join("      " + x for x in anim_cam + anim_leg)}
      tl.seek(0);
    </script>
  </body>
</html>
""")
    print("composicao em", saida)
    print("cenas:", ", ".join(usadas) or "nenhuma", "| duracao %.1f s (de %.1f a %.1f)" % (dur, ini, fim))
    if legendas:
        print("legenda queimada: %d blocos na trilha %d" % (len(legendas), TRILHA_LEGENDA))
    if puladas:
        print("puladas (modelo ainda nao portado):", ", ".join(puladas))

if __name__ == "__main__":
    main()
