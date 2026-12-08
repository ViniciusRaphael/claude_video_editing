# Uso: python gerar_sfx.py <pasta_do_projeto>
# 1) Sintetiza uma biblioteca de efeitos sonoros (sem amostras de terceiros, logo sem copyright):
#    whoosh de entrada e de saida (transicao), pop, tecla, tique, blip e ding (movimentos).
# 2) Posiciona os efeitos nos eventos das cenas animadas do timeline.json (entrada, saida, itens que
#    aparecem, digitacao, contador, icones) e grava a faixa completa em som_fundo/efeitos_sonoros.m4a.
import json, os, subprocess, sys, tempfile
import numpy as np
from scipy.io import wavfile

SR = 48000
rng = np.random.default_rng(7)

# ---------------------------------------------------------------- sintese
def whoosh(dur, sobe):
    n = int(dur * SR); x = rng.standard_normal(n)
    f0, f1 = (250.0, 5200.0) if sobe else (5200.0, 250.0)
    fc = f0 * (f1 / f0) ** np.linspace(0, 1, n)
    low = band = 0.0; y = np.zeros(n); q = 1.1
    for i in range(n):
        f = 2 * np.sin(np.pi * fc[i] / SR)
        low += f * band
        high = x[i] - low - band / q
        band += f * high
        y[i] = band
    pos = np.linspace(0, 1, n)
    y *= np.sin(np.pi * pos ** (0.75 if sobe else 1.35)) ** 2
    return y / np.abs(y).max()

def pop(f0=720.0, f1=250.0, dur=0.16):
    t = np.arange(int(dur * SR)) / SR
    f = f1 + (f0 - f1) * np.exp(-t * 45)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 30)
    y[:48] += rng.standard_normal(48) * np.linspace(0.25, 0, 48)
    return y / np.abs(y).max()

def tecla():
    n = int(0.014 * SR)
    y = rng.standard_normal(n) * np.exp(-np.arange(n) / (0.0022 * SR))
    y = np.diff(y, prepend=0.0)
    return y / np.abs(y).max()

def tique(freq=1700.0, dur=0.05):
    t = np.arange(int(dur * SR)) / SR
    y = np.sin(2 * np.pi * freq * t) * np.exp(-t * 85)
    return y / np.abs(y).max()

def blip(dur=0.2):
    t = np.arange(int(dur * SR)) / SR
    f = 250 + 280 * np.exp(-t * 16)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 13)
    return y / np.abs(y).max()

def ding(dur=0.8):
    t = np.arange(int(dur * SR)) / SR
    y = (np.sin(2 * np.pi * 1318.5 * t) * np.exp(-t * 6) + 0.5 * np.sin(2 * np.pi * 1975.5 * t) * np.exp(-t * 9)
         + 0.25 * np.sin(2 * np.pi * 2637 * t) * np.exp(-t * 13))
    y[:24] *= np.linspace(0, 1, 24)
    return y / np.abs(y).max()

BIBLIOTECA = {
    "whoosh_entrada": whoosh(0.5, True),
    "whoosh_saida": whoosh(0.45, False),
    "pop": pop(),
    "tecla": tecla(),
    "tique": tique(),
    "blip": blip(),
    "ding": ding(),
}

# ------------------------------------------------------------ eventos
def norm(s):
    import unicodedata
    s = unicodedata.normalize("NFD", str(s).lower())
    return "".join(c for c in s if c.isalnum() and ord(c) < 128)

def tempo(item, palavras, q):
    if isinstance(q, (int, float)):
        return item["inicio"] + q
    a = norm(q)
    for p in palavras:
        if p["t"] >= item["inicio"] - 0.6 and a in norm(p["w"]):
            return p["t"]
    return item["inicio"] + 0.4

def eventos_da_cena(item, palavras):
    c, ini, dur = item["cena"], item["inicio"], item["duracao"]
    ev = [(ini - 0.18, "whoosh_entrada", 0.9), (ini + dur - 0.42, "whoosh_saida", 0.8)]
    m = c["modelo"]
    if m == "etapas":
        for i in range(len(c.get("nomes", [0, 0, 0]))):
            ev.append((ini + 0.15 + i * 0.14, "pop", 0.55))
        for it in c.get("itens", []):
            ev.append((tempo(item, palavras, it["quando"]), "pop", 0.8))
    elif m == "frase":
        ev.append((ini + 0.05, "pop", 0.55))
        for ln in c["linhas"]:
            ev.append((tempo(item, palavras, ln["quando"]), "pop", 1.0 if ln.get("estilo") == "destaque" else 0.8))
    elif m == "codigo":
        ev.append((ini + 0.1, "pop", 0.6))
        for ab in c.get("abas", []):
            ev.append((tempo(item, palavras, ab["quando"]), "tique", 0.9))
        for ln in c["linhas"]:
            t0, n = tempo(item, palavras, ln["quando"]), len(ln["texto"])
            for k in range(0, n, 3):
                ev.append((t0 + k * 0.04 + float(rng.uniform(-0.008, 0.008)), "tecla", float(rng.uniform(0.55, 1.0))))
    elif m == "blocos":
        for b in c.get("blocos", []):
            t_abre = tempo(item, palavras, b["abre"])
            t0 = max(tempo(item, palavras, b["quando"]), t_abre + 0.3)
            ev.append((t_abre, "pop", 0.7))
            ev.append((t0, "tique", 0.8))
            ts = t0
            for ln in b["linhas"]:
                for k in range(0, len(ln), 3):
                    ev.append((ts + k * 0.03 + float(rng.uniform(-0.008, 0.008)), "tecla", float(rng.uniform(0.5, 0.9))))
                ts += len(ln) * 0.03 + 0.25
    elif m == "churn":
        t_ch, t_pa, t_re = tempo(item, palavras, "churn"), tempo(item, palavras, "param"), tempo(item, palavras, "renovar")
        ev.append((t_ch, "pop", 0.9))
        for d in c.get("definicao", []):
            ev.append((tempo(item, palavras, d["quando"]), "pop", 0.7))
        for k in range(7):
            ev.append((t_pa + k * (t_re - t_pa) / 6, "blip", 0.8))
    elif m == "contador":
        t20, t_pos = tempo(item, palavras, "20"), tempo(item, palavras, "positiva")
        for i in range(1, 21):
            x = 1 - (1 - i / 20) ** (1 / 3)
            ev.append((t20 + 0.8 * x, ("tique", 1700 * 1.025 ** i), 0.7))
        ev.append((tempo(item, palavras, "negativas"), "pop", 0.7))
        ev.append((t_pos, "ding", 1.0))
    return ev

def main():
    if len(sys.argv) < 2:
        sys.exit("Uso: python gerar_sfx.py <pasta_do_projeto>")
    pasta = os.path.abspath(sys.argv[1])
    tl = json.load(open(os.path.join(pasta, "timeline.json"), encoding="utf-8"))
    janelas = json.load(open(os.path.join(pasta, tl["palavras"]), encoding="utf-8"))
    palavras = sorted((p for j in janelas for p in j["palavras"]), key=lambda p: p["t"])
    total = max((b["inicio"] + b["duracao"] for b in tl["broll"]), default=0) + 3
    dur_video = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1",
                                      os.path.join(pasta, tl["video"])], capture_output=True, text=True, check=True).stdout)
    buf = np.zeros(int(max(total, dur_video) * SR) + SR, dtype=np.float64)

    lista = []
    for item in tl["broll"]:
        if "cena" not in item:
            continue
        for t, tipo, ganho in eventos_da_cena(item, palavras):
            nome, freq = (tipo if isinstance(tipo, tuple) else (tipo, None))
            som = tique(freq) if freq else BIBLIOTECA[nome]
            i = max(0, int(t * SR))
            buf[i:i + len(som)] += som[:len(buf) - i] * ganho
            lista.append({"t": round(t, 3), "efeito": nome, "cena": item["id"]})
    if np.abs(buf).max() > 0:
        buf *= 0.35 / np.abs(buf).max()
    lista.sort(key=lambda e: e["t"])

    saida = os.path.join(pasta, "som_fundo")
    lib = os.path.join(saida, "sfx"); os.makedirs(lib, exist_ok=True)
    for nome, som in BIBLIOTECA.items():
        wavfile.write(os.path.join(lib, nome + ".wav"), SR, (som / np.abs(som).max() * 0.7 * 32767).astype(np.int16))
    json.dump(lista, open(os.path.join(saida, "sfx_eventos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "sfx.wav")
        wavfile.write(wav, SR, (buf * 32767).astype(np.int16))
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", wav, "-af", f"atrim=0:{dur_video},apad=whole_dur={dur_video}",
                        "-c:a", "aac", "-b:a", "192k", os.path.join(saida, "efeitos_sonoros.m4a")], check=True)
    print("%d efeitos em %d cenas -> som_fundo/efeitos_sonoros.m4a (biblioteca em som_fundo/sfx/)" % (len(lista), len({e['cena'] for e in lista})))

if __name__ == "__main__":
    main()
