# Une corte2.mp4 (palestra + audio bom do microfone) com a webcam da GoPro. Uso (da raiz): python vinicius_tec/_modelo11/montar_unificado.py
# v2 (feedback do draft 1): transicoes, repeticao dos 7 min removida, webcam em miniatura em parte das falas.
# Saidas: video/video_mudo.mp4, audio_voz/voz_original.wav, audio_voz/voz_tratada.wav/.m4a, video/montagem.json
import json, os, re, shutil, subprocess, sys, tempfile

P = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(P, "..", "recursos", "scripts_tratamento_video"))
from cortar_silencios import detectar, limiar_automatico, trechos_mantidos  # noqa: E402

ORIG = os.path.join(P, "video", "original")
BASE = os.path.join(ORIG, "corte2.mp4")
GP = {1: os.path.join(ORIG, "GX010212.MP4"), 2: os.path.join(ORIG, "GX020212.MP4")}
FPS = 30
# Todo trecho sai na MESMA faixa de cor (limitada, BT.709). Sem isso, a GoPro (faixa completa) e as passagens saiam diferentes.
PADRAO = "scale=out_range=tv:out_color_matrix=bt709,format=yuv420p"
# Imagem da palestra: o proprio corte original (sem a barra do player que aparece na gravacao ao retomar). Audio continua o do corte2.
LIMPO = os.path.join(P, "..", "cortes_finalizados", "_corte2_ia_palavras.mp4")
def no_limpo(t):  # tempo do corte2 -> tempo do corte original (atrasos medidos por correlacao de audio)
    return t - (22.531 if t < 250 else 112.452 if t < 480 else 205.518 if t < 592 else 259.056)

def COR(sid):  # opcao 2 aprovada; o azul compensa o balanco automatico de cada trecho (parede com R/B ~1,08)
    bb = {"chamada": 1.154, "fala1": 1.140, "fala2": 1.145, "final": 1.156, "exato": 1.140}.get(sid, 1.12)
    return ("colorchannelmixer=rr=0.955:gg=0.995:bb=%.3f,curves=master='0/0 0.04/0.03 0.25/0.29 0.45/0.55 0.60/0.74 0.80/0.90 1/1',eq=saturation=1.05" % bb)

# (id, tipo, inicio, fim no tempo do corte2, capitulo da GoPro, atraso da GoPro medido por correlacao)
PLANO = [
    ("intro",    "cam",   6.22,  22.35, 1, 1.718),
    ("chamada",  "cam", 963.30, 968.90, 2, 770.415),
    ("p1",       "base", 22.35, 202.90, 0, 0),
    ("fala1",    "cam", 204.15, 292.90, 1, 1.679),
    ("p2a",      "base", 292.90, 317.60, 0, 0),
    ("exato",    "pip",  317.60, 320.60, 1, 1.700),
    ("p2b",      "base", 320.60, 408.30, 0, 0),
    ("fala2",    "cam", 408.85, 425.05, 1, 1.655),
    ("fala2",    "cam", 436.35, 500.55, 1, 1.655),   # repeticao/gagueira (425,05-436,35) removida a pedido
    ("p3",       "base", 501.75, 564.80, 0, 0),
    ("fala3",    "cam", 566.15, 618.40, 1, 1.667),
    ("p4",       "base", 619.10, 862.20, 0, 0),
    ("final",    "cam", 864.20, 952.40, 2, 770.440),
]
# miniatura: fundo = quadro parado da palestra (tempo no corte2) e desenho
FUNDOS = {"fala1": (180.07, "canto_dir"), "fala2": (295.45, "cartao"), "fala3": (359.85, "canto_esq"), "final": (603.12, "canto_esq")}  # tempos no corte original
MINI_CROP = "crop=1280:720:400:130"  # so na miniatura: aproxima o rosto

def run(cmd, **kw):
    subprocess.run(cmd, check=True, stdin=subprocess.DEVNULL, **kw)

def q(t):
    return round(t * FPS) / FPS

def lufs(wav):
    r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", wav, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)[-1])

def trechos_mini():
    """Intervalos (tempo do corte2) em que a webcam vira miniatura, ancorados em frases medidas na montagem v1."""
    v1 = json.load(open(os.path.join(P, "video", "montagem_v1.json")))["pecas"]
    W = [w for j in json.load(open(os.path.join(P, "broll_revisao", "v3", "palavras_v1.json"), encoding="utf-8")) for w in j["palavras"]]
    def base(t):
        pc = [p for p in v1 if p["saida"] <= t + 1e-3][-1]
        return pc["ini"] + (t - pc["saida"])
    def fim_de(palavra, depois):
        w = next(w for w in W if w["t"] >= depois and re.sub(r"[^\wÀ-ÿ]", "", w["w"]).lower() == palavra)
        return base(w["fim"]) + 0.08
    return {"fala1": [(fim_de("enganada", 212), fim_de("atrás", 244)), (fim_de("consegue", 262), 999)],
            "fala2": [(436.35, fim_de("aquilo", 438)), (fim_de("obscuro", 470), 999)],
            "fala3": [(fim_de("eficiente", 574), fim_de("falando", 586))],
            "final": [(fim_de("arriscada", 868), fim_de("econômicos", 890))]}

def main():
    tmp = tempfile.mkdtemp(prefix="uni_", dir=os.path.join(P, "video"))
    base_wav = os.path.join(tmp, "base.wav")
    run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", BASE, "-vn", "-ac", "2", "-ar", "48000", base_wav])
    limiar, _ = limiar_automatico(base_wav)
    pausas = detectar(base_wav, limiar, 0.45)
    mini = trechos_mini()

    pecas = []
    for sid, tipo, a, b, cap, atraso in PLANO:
        if tipo == "cam":
            dentro = [(max(s, a) - a, min(e, b) - a) for s, e in pausas if e > a + 0.3 and s < b - 0.3]
            dentro = [(s, e) for s, e in dentro if e - s >= 0.45 and s > 0.1 and e < (b - a) - 0.1]
            sub = [(a + x, a + y) for x, y in trechos_mantidos(dentro, b - a, 0.22)]
        else:
            sub = [(a, b)]
        for x, y in sub:
            marcas = sorted({x, y, *(m for iv in mini.get(sid, []) for m in iv if x + 0.5 < m < y - 0.5)})
            for u, v in zip(marcas, marcas[1:]):
                meio = (u + v) / 2
                desenho = "mini" if any(i <= meio <= f for i, f in mini.get(sid, [])) else "cheia"
                pecas.append({"id": sid, "tipo": tipo, "layout": desenho if tipo == "cam" else tipo, "ini": q(u), "fim": q(v), "cap": cap, "atraso": atraso})
    t = 0.0
    for pc in pecas:
        pc["saida"] = round(t, 4); t += pc["fim"] - pc["ini"]
    print("%d pecas, duracao %.2f s; miniatura em %.1f s de %.1f s de fala" %
          (len(pecas), t, sum(p["fim"] - p["ini"] for p in pecas if p["layout"] == "mini"), sum(p["fim"] - p["ini"] for p in pecas if p["tipo"] == "cam")))

    # ---- fundos parados da miniatura
    fundo = {}
    for sid, (tf, desenho) in FUNDOS.items():
        fundo[sid] = os.path.join(tmp, "f_%s.png" % sid)
        vf = {"canto_dir": "null", "canto_esq": "null", "canto_esq_recorte": "crop=1690:950:115:0,scale=1920:1080:flags=lanczos"}.get(desenho)
        if desenho == "cartao":
            vf = "split[a][b];[a]gblur=sigma=110:steps=3,eq=brightness=-0.12[bg];[b]scale=1382:778:flags=lanczos,pad=1394:790:6:6:color=0xF5F1E8[card];[bg][card]overlay=40:40"
        run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-ss", f"{862.2 if sid == 'final' else tf}", "-i", BASE if sid == "final" else LIMPO,  # final: quadro limpo da gravacao
              "-frames:v", "1", "-vf", "scale=in_color_matrix=bt709,format=rgb24," + vf, fundo[sid]])
    POS = {"canto_dir": "W-w-48:H-h-48", "canto_esq": "48:H-h-48", "canto_esq_recorte": "48:H-h-48", "cartao": "W-w-48:H-h-48"}

    venc = ["-an", "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-video_track_timescale", "15360", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]

    def render(pc, ini, n, arq):
        """n quadros da fonte e do desenho da peca a partir do tempo ini (do corte2)."""
        cam = ["-hwaccel", "auto", "-ss", f"{ini - pc['atraso']:.3f}", "-i", GP.get(pc["cap"], "")]
        webcam = f"fps={FPS},scale=1920:1080:flags=lanczos,format=rgb24,{COR(pc['id'])}"
        if pc["layout"] == "cheia":
            cmd = [*cam, "-vf", webcam + "," + PADRAO]
        elif pc["layout"] == "mini":
            desenho = FUNDOS[pc["id"]][1]
            w, h = (720, 405) if desenho == "cartao" else (704, 396)
            fc = (f"[1:v]{webcam},{MINI_CROP},scale={w}:{h}:flags=lanczos,pad={w + 12}:{h + 12}:6:6:color=0xF5F1E8,{PADRAO}[c];[0:v]{PADRAO}[b];"
                  f"[b][c]overlay={POS[desenho]}:shortest=0,{PADRAO}[o]")
            cmd = ["-loop", "1", "-framerate", str(FPS), "-i", fundo[pc["id"]], *cam, "-filter_complex", fc, "-map", "[o]"]
        elif pc["layout"] == "pip":
            d = n / FPS
            fc = (f"[1:v]{webcam},{MINI_CROP},scale=560:315:flags=lanczos,pad=572:327:6:6:color=0xF5F1E8,scale=out_range=tv:out_color_matrix=bt709,format=yuva420p,"
                  f"fade=t=in:st=0:d=0.3:alpha=1,fade=t=out:st={d - 0.3:.3f}:d=0.3:alpha=1[c];[0:v]fps={FPS}[b];[b][c]overlay=W-w-48:48:shortest=0,{PADRAO}[o]")
            cmd = ["-ss", f"{no_limpo(ini):.3f}", "-i", LIMPO, *cam, "-filter_complex", fc, "-map", "[o]"]
        else:
            cmd = ["-ss", f"{no_limpo(ini):.3f}", "-i", LIMPO, "-vf", f"fps={FPS},tpad=stop_mode=clone:stop_duration=2,{PADRAO}"]
        run(["ffmpeg", "-nostdin", "-y", "-v", "error", *cmd, "-frames:v", str(n), *venc, arq])

    def transicao(a, b):
        """Tipo e duracao da passagem entre duas pecas vizinhas (None = corte seco, so nos respiros dentro da mesma fala)."""
        la, lb = a["layout"], b["layout"]
        if "pip" in (la, lb) or (a["id"] == b["id"] and la == lb and b["ini"] - a["fim"] < 5):
            return None
        if {la, lb} == {"cheia", "base"}:
            return ("faixa", 0.5)
        return ("fade", 0.35)

    def passagem(tipo, d):
        if tipo == "fade":
            return f"xfade=transition=fade:duration={d}:offset=0"
        # faixa diagonal ambar (#FBB024) da esquerda para a direita; P do xfade vai de 1 a 0
        pos = "((1-P)*(1-P)*(3-2*(1-P))*(W+0.36*H+0.18*W))"
        luz = "(X+0.36*(H-Y))"  # o xfade trabalha em 4:4:4: mesmas coordenadas nos 3 planos
        cor = "if(eq(PLANE,0),172,if(eq(PLANE,1),59,167))"
        expr = f"if(lt({luz},{pos}-0.18*W),B,if(lt({luz},{pos}),{cor},A))"
        return f"xfade=transition=custom:duration={d}:offset=0:expr='{expr}'"

    lista, so_audio = [], "--so-audio" in sys.argv
    cont = {}
    for i, pc in enumerate([] if so_audio else pecas):
        arq = os.path.join(tmp, "v%03d.mp4" % i)
        n = round((pc["fim"] - pc["ini"]) * FPS)
        render(pc, pc["ini"], n, arq)
        tr = transicao(pecas[i - 1], pc) if i else None
        if tr:  # a peca anterior "continua" por baixo durante a passagem: a duracao total e o audio nao mudam
            tipo, d = tr
            ant = pecas[i - 1]
            rabo, novo = os.path.join(tmp, "r%03d.mp4" % i), os.path.join(tmp, "t%03d.mp4" % i)
            render(ant, ant["fim"], round(d * FPS), rabo)
            run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", rabo, "-i", arq, "-filter_complex", f"[0:v][1:v]{passagem(tipo, d)},{PADRAO}[o]",
                 "-map", "[o]", "-frames:v", str(n), *venc, novo])
            arq = novo
            cont[tipo] = cont.get(tipo, 0) + 1
        lista.append(arq)
        print("peca %d/%d %s %s %.1f s %s" % (i + 1, len(pecas), pc["id"], pc["layout"], n / FPS, tr or ""), flush=True)
    if not so_audio:
        txt = os.path.join(tmp, "lista.txt")
        open(txt, "w", encoding="utf-8").write("".join("file '%s'" % os.path.basename(f) + chr(10) for f in lista))
        run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", txt, "-c", "copy", "-movflags", "+faststart",
             os.path.join(P, "video", "video_mudo.mp4")])
        print("passagens:", cont)

    # ---- audio: sempre o do corte2, recorte por amostra e fade de 10 ms em cada emenda; limitador uma vez no todo
    def montar(nome, ganho):
        import numpy as np
        from scipy.io import wavfile
        sr, x = wavfile.read(base_wav)
        partes = []
        for pc in pecas:
            a, n = int(round(pc["ini"] * sr)), int(round((pc["fim"] - pc["ini"]) * sr))
            s = x[a:a + n].astype(np.float32) / 32768.0 * 10 ** (ganho.get(pc["tipo"], 0) / 20)
            f = np.linspace(0, 1, int(0.01 * sr), dtype=np.float32)[:, None]
            s[:len(f)] *= f; s[-len(f):] *= f[::-1]
            partes.append(s)
        cru = os.path.join(tmp, "cru.wav")
        wavfile.write(cru, sr, np.concatenate(partes))
        run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", cru, "-af", "alimiter=limit=0.82:level=false:latency=1", "-c:a", "pcm_s16le", nome])

    vo = os.path.join(P, "audio_voz", "voz_original.wav")
    vt = os.path.join(P, "audio_voz", "voz_tratada.wav")
    montar(vo, {})
    ganhos = {}
    for grupo, tipos in (("cam", ("cam",)), ("base", ("base", "pip"))):
        conc = os.path.join(tmp, "nivel_" + grupo + ".wav")
        sel = "+".join(f"between(t,{p['saida']:.3f},{p['saida'] + p['fim'] - p['ini']:.3f})" for p in pecas if p["tipo"] in tipos)
        script = os.path.join(tmp, "sel.txt")
        open(script, "w").write(f"aselect='{sel}',asetpts=N/SR/TB")
        run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", vo, "-/filter:a", script, conc])
        ganhos[grupo] = -14.0 - lufs(conc)
        print("%s: ganho %+.1f dB" % (grupo, ganhos[grupo]))
    ganhos["pip"] = ganhos["base"]
    montar(vt, ganhos)
    run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", vt, "-c:a", "aac", "-b:a", "256k", vt[:-4] + ".m4a"])
    run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", vo, "-c:a", "aac", "-b:a", "256k", vo[:-4] + ".m4a"])
    json.dump({"duracao": round(t, 3), "pecas": pecas}, open(os.path.join(P, "video", "montagem.json"), "w"), indent=1)
    shutil.rmtree(tmp)
    print("pronto")

if __name__ == "__main__":
    main()
