#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tratar_voz.py - tratamento de voz (microfone Fifine, sala seca)

Cadeia (ordem fixa):
  1. Dereverberacao (WPE)          2. Reducao de ruido por IA (RNNoise)
  3. EQ automatico, fase linear    4. De-esser
  5. Nivelador de volume           6. Compressor suave
  7. Ganho para -14 LUFS + limitador (pico -1,5 dBFS)

Uso:
  python tratar_voz.py "video.mp4"
  python tratar_voz.py "video.mp4" --salvar-video
  python tratar_voz.py "audio.wav" --saida "voz_limpa.wav" --lufs -14

Requisitos: Python 3.10+, ffmpeg no PATH e:  pip install numpy scipy nara_wpe
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly, butter, sosfiltfilt, firwin2, fftconvolve, welch

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

SR = 48000

# =====================================================================
#  CONFIGURACAO - tudo o que define o som esta aqui
# =====================================================================
CONFIG = {
    "wpe": {                       # 1. dereverberacao
        "taps": 32, "delay": 2, "iteracoes": 4,
        "trecho_s": 40, "sobreposicao_s": 2,   # processa em blocos de 40 s
    },
    "rnnoise": {                   # 2. reducao de ruido
        "mix": 1.0,                # 1.0 = maximo; menor = mais natural (era 0.85 ate o 2o video)
        "modelo": "cb.rnnn",
        "url": "https://raw.githubusercontent.com/GregorR/rnnoise-models/master/conjoined-burgers-2018-08-28/cb.rnnn",
    },
    "eq": {                        # 3. equalizador automatico (fase linear)
        "hpf_hz": 80,              # corte de graves (4a ordem)
        "limite_db": (-5.0, 5.5),  # corte maximo / reforco maximo por banda
        "queda_db_oitava": -4.5,   # inclinacao-alvo acima de 500 Hz
        "plato_graves_db": -2.0,   # 160-500 Hz ficam 2 dB abaixo do nivel de referencia
        "presenca_db": 1.5,        # reforco de clareza em torno de 3 kHz
        "presenca_hz": 3000,
        "ajuste_hz": (300, 3000),  # faixa usada para casar o nivel geral
        "sem_reforco_acima_hz": (11000, 15500),  # codec corta ~15 kHz
        "taps_fir": 4095,
    },
    "deesser": {                   # 4. sibilancia
        "banda_hz": (5000, 10000), "referencia_hz": (1000, 4000),
        "percentil": 85, "razao": 3.0, "reducao_max_db": 8.0, "release_s": 0.025,
    },
    "nivelador": {                 # 5. equilibrio de volume (lento)
        "alvo_dbfs": -21.0, "ganho_min_db": -8.0, "ganho_max_db": 10.0,
        "gate_dbfs": -52.0, "ataque_s": 0.15, "release_s": 0.6,
    },
    "compressor": {                # 6. compressao suave
        "limiar_dbfs": -20.0, "razao": 2.5, "joelho_db": 6.0,
        "ataque_s": 0.006, "release_s": 0.15, "lookahead_s": 0.003,
    },
    "limpeza": {                   # 9. limpeza final (aprovada em 21/10/2026: opcao 3 "forte")
        "filtro": "afftdn=nr=12:nf=-50:tn=1,agate=threshold=0.045:range=0.25:ratio=3:attack=8:release=180:knee=3",
    },
    "final": {                     # 7. nivel final
        "lufs": -14.0, "limite_linear": 0.84,   # 0.84 = -1,5 dBFS
        "limitador_ataque_ms": 5, "limitador_release_ms": 80,
    },
}

def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)

def ffmpeg(args, cwd=None):
    r = subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error"] + args, cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        sys.exit("Erro do ffmpeg: " + r.stderr[-500:])

# ---------------------------------------------------------------- 1. WPE
def dereverb(m, c):
    from nara_wpe.wpe import wpe_v8
    from nara_wpe.utils import stft, istft
    x16 = resample_poly(m, 1, 3); N = len(x16)
    L = int(c["trecho_s"] * 16000); O = int(c["sobreposicao_s"] * 16000)
    z = np.zeros(N); w = np.zeros(N); pos = 0
    while pos < N:
        a = pos; b = min(N, pos + L + O); seg = x16[a:b]
        Y = stft(seg[None], size=512, shift=128).transpose(2, 0, 1)
        Z = wpe_v8(Y, taps=c["taps"], delay=c["delay"], iterations=c["iteracoes"], statistics_mode="full")
        zz = istft(Z.transpose(1, 2, 0), size=512, shift=128)[0]
        zz = np.nan_to_num(zz)   # WPE pode gerar NaN em trechos silenciosos; isso quebra o EQ depois
        zz = np.pad(zz, (0, max(0, len(seg) - len(zz))))[:len(seg)]
        win = np.ones(len(seg))
        if a > 0: win[:O] = np.linspace(0, 1, O)
        if b < N: win[-O:] = np.linspace(1, 0, O)
        z[a:b] += zz * win; w[a:b] += win; pos += L
        if b >= N: break
    z /= np.maximum(w, 1e-9)
    removido = resample_poly(x16 - z, 3, 1)[:len(m)]      # so a parte removida (ate 8 kHz)
    return m - np.pad(removido, (0, max(0, len(m) - len(removido))))

# ------------------------------------------------------------- 2. RNNoise
def garantir_modelo(c, pasta):
    destino = os.path.join(pasta, c["modelo"])
    if not os.path.exists(destino):
        log("Baixando modelo RNNoise (uma vez so)...")
        try:
            urllib.request.urlretrieve(c["url"], destino)
        except Exception as e:
            sys.exit("Nao consegui baixar o modelo. Baixe manualmente:\n  %s\ne salve como %s\n(%s)" % (c["url"], destino, e))
    return destino

def rnnoise(x, c, modelo, tmp):
    shutil.copy(modelo, os.path.join(tmp, c["modelo"]))
    wavfile.write(os.path.join(tmp, "_dn_in.wav"), SR, x.astype(np.float32))
    ffmpeg(["-i", "_dn_in.wav", "-af", "arnndn=m=%s:mix=%s" % (c["modelo"], c["mix"]),
            "-c:a", "pcm_f32le", "_dn_out.wav"], cwd=tmp)       # caminho relativo (evita problema com 'C:')
    y = wavfile.read(os.path.join(tmp, "_dn_out.wav"))[1].astype(np.float64)[:len(x)]
    y = np.pad(y, (0, max(0, len(x) - len(y))))
    return np.nan_to_num(y, nan=0.0, posinf=0.0, neginf=0.0)   # arnndn pode devolver um bloco NaN no fim; isso zerava o VAD e quebrava o EQ

# ------------------------------------------------------------------ 3. EQ
def vad_mask(x, rel=-28):
    hop = int(0.02 * SR); n = len(x) // hop
    rms = 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-9)
    return rms > (np.percentile(rms, 95) + rel), hop

def niveis_por_banda(x):
    act, hop = vad_mask(x)
    sm = np.repeat(act, hop)[:len(x)]; seg = x[:len(sm)][sm]
    f, P = welch(seg, SR, nperseg=8192); df = f[1] - f[0]
    cs = [125 * 2 ** (k / 3) for k in range(-2, 22)]; cs = [c for c in cs if 80 <= c <= 16000]
    lv = [10 * np.log10(np.sum(P[(f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))]) * df + 1e-20) for c in cs]
    return np.array(cs), np.array(lv)

def projetar_eq(x, c, mostrar=True):
    fc, lv = niveis_por_banda(x)
    alvo = np.where(fc >= 500, c["queda_db_oitava"] * np.log2(fc / 500),
           np.where(fc >= 160, c["plato_graves_db"], c["plato_graves_db"] - 12 * np.log2(160 / fc)))
    alvo = alvo + c["presenca_db"] * np.exp(-0.5 * (np.log2(fc / c["presenca_hz"]) / 0.6) ** 2)
    sel = (fc >= c["ajuste_hz"][0]) & (fc <= c["ajuste_hz"][1])
    corr = (alvo + np.mean(lv[sel] - alvo[sel])) - lv
    corr = np.convolve(np.pad(corr, 1, mode="edge"), [0.25, 0.5, 0.25], "valid")
    corr = np.clip(corr, *c["limite_db"])
    a, b = c["sem_reforco_acima_hz"]; alto = fc > a
    corr[alto] = np.interp(fc[alto], [a, b], [corr[fc <= a][-1], 0.0])
    if mostrar:
        log("EQ calculado (Hz: correcao em dB): " + "  ".join("%d:%+.1f" % (f, k) for f, k in zip(fc, corr)))
    grade = np.linspace(0, SR / 2, 1024)
    gdb = np.interp(np.log10(np.maximum(grade, 1)), np.log10(fc), corr)
    gdb += -10 * np.log10(1 + (c["hpf_hz"] / np.maximum(grade, 1)) ** 8)
    g = 10 ** (gdb / 20); g[0] = 0.0
    return firwin2(c["taps_fir"], grade / (SR / 2), g)

# ------------------------------------------------------------- 4. De-esser
def deesser(x, c):
    sb = butter(4, list(c["banda_hz"]), "band", fs=SR, output="sos")
    mb = butter(4, list(c["referencia_hz"]), "band", fs=SR, output="sos")
    banda = sosfiltfilt(sb, x); medio = sosfiltfilt(mb, x); hop = 48; n = len(x) // hop
    eb = np.sqrt((banda[:n * hop].reshape(n, hop) ** 2).mean(1))
    em = np.sqrt((medio[:n * hop].reshape(n, hop) ** 2).mean(1))
    r = 20 * np.log10((eb + 1e-9) / (em + 1e-9)); voz = em > np.percentile(em, 50)
    lim = np.percentile(r[voz], c["percentil"])
    red = np.clip((r - lim) * (1 - 1 / c["razao"]), 0, c["reducao_max_db"]); red[~voz] = 0
    g = np.zeros(n); cur = 0.0; ar = 1 - np.exp(-0.001 / c["release_s"])
    for i in range(n):
        cur = red[i] if red[i] > cur else cur + (red[i] - cur) * ar
        g[i] = cur
    gl = 10 ** (-np.interp(np.arange(len(x)), np.arange(n) * hop + hop / 2, g) / 20)
    return x - banda * (1 - gl), float(np.mean(red > 0.5))

# ----------------------------------------------------------- 5. Nivelador
def nivelador(x, c):
    hop = 480; n = len(x) // hop
    p = np.convolve((x[:n * hop].reshape(n, hop) ** 2).mean(1), np.ones(30) / 30, "same")
    lvl = 10 * np.log10(p + 1e-12); alvo = np.clip(c["alvo_dbfs"] - lvl, c["ganho_min_db"], c["ganho_max_db"])
    fala = lvl > c["gate_dbfs"]; g = np.zeros(n); cur = 0.0
    aa = 1 - np.exp(-0.01 / c["ataque_s"]); ar = 1 - np.exp(-0.01 / c["release_s"])
    for i in range(n):
        if fala[i]: cur += (alvo[i] - cur) * (aa if alvo[i] < cur else ar)
        g[i] = cur
    return x * 10 ** (np.interp(np.arange(len(x)), np.arange(n) * hop + hop / 2, g) / 20)

# ---------------------------------------------------------- 6. Compressor
def compressor(x, c):
    hop = 48; n = len(x) // hop
    lv = 20 * np.log10(np.abs(x[:n * hop]).reshape(n, hop).max(1) + 1e-9)
    o = lv - c["limiar_dbfs"]; k = c["joelho_db"]; s = 1 - 1 / c["razao"]
    gr = np.where(o < -k / 2, 0, np.where(o > k / 2, s * o, s * (o + k / 2) ** 2 / (2 * k)))
    g = np.zeros(n); cur = 0.0
    aa = 1 - np.exp(-0.001 / c["ataque_s"]); ar = 1 - np.exp(-0.001 / c["release_s"])
    for i in range(n):
        cur += (gr[i] - cur) * (aa if gr[i] > cur else ar); g[i] = cur
    t = np.arange(len(x)) + c["lookahead_s"] * SR
    return x * 10 ** (-np.interp(t, np.arange(n) * hop + hop / 2, g) / 20)

# ----------------------------------------------------- 7. Nivel e limitador
def medir_lufs(x, tmp):
    p = os.path.join(tmp, "_lufs.wav"); wavfile.write(p, SR, np.stack([x, x], 1).astype(np.float32))
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", p, "-af", "loudnorm=I=-14:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    return float(json.loads(r[r.rindex("{"):r.rindex("}") + 1])["input_i"])

def limitar(x, c, tmp):
    pin = os.path.join(tmp, "_lim_in.wav"); pout = os.path.join(tmp, "_lim_out.wav")
    wavfile.write(pin, SR, x.astype(np.float32))
    ffmpeg(["-i", pin, "-af", "alimiter=limit=%s:attack=%s:release=%s:level=disabled" %
            (c["limite_linear"], c["limitador_ataque_ms"], c["limitador_release_ms"]), "-c:a", "pcm_f32le", pout])
    y = wavfile.read(pout)[1].astype(np.float64)
    i = int(np.argmax(np.abs(x))); a = max(0, min(i - 50000, len(x) - 160000)); seg = x[a:a + 100000]; best = (-1e30, 0)
    for d in range(0, 1200):                      # o limitador atrasa o audio (lookahead): compensa
        if a + d + len(seg) > len(y): break
        cc = float(np.dot(seg, y[a + d:a + d + len(seg)]))
        if cc > best[0]: best = (cc, d)
    d = best[1]
    return np.pad(y[d:], (0, d))[:len(x)]

def main():
    ap = argparse.ArgumentParser(description="Tratamento de voz (replicavel).")
    ap.add_argument("entrada", help="video ou audio")
    ap.add_argument("--saida", help="WAV de saida (padrao: <nome>_voz_tratada.wav)")
    ap.add_argument("--lufs", type=float, default=CONFIG["final"]["lufs"], help="loudness final (padrao -14)")
    ap.add_argument("--salvar-video", action="store_true", help="tambem gera um MP4 com o audio tratado (video sem recodificar)")
    ap.add_argument("--trecho", nargs=2, type=float, metavar=("INICIO_S", "DURACAO_S"), help="processa so um trecho (para testar)")
    ap.add_argument("--sem-dereverb", action="store_true"); ap.add_argument("--sem-ruido", action="store_true")
    ap.add_argument("--rnnoise-mix", type=float, help="intensidade do RNNoise (0 a 1)")
    ap.add_argument("--sem-limpeza", action="store_true", help="nao aplica a limpeza final (denoiser espectral + gate)")
    a = ap.parse_args(); cfg = CONFIG
    if a.rnnoise_mix is not None: cfg["rnnoise"]["mix"] = a.rnnoise_mix
    if not shutil.which("ffmpeg"): sys.exit("ffmpeg nao encontrado. Instale com:  winget install Gyan.FFmpeg  (e reabra o terminal)")
    if not os.path.exists(a.entrada): sys.exit("Arquivo nao encontrado: " + a.entrada)
    base = os.path.splitext(a.entrada)[0]; saida = a.saida or base + "_voz_tratada.wav"
    modelo = garantir_modelo(cfg["rnnoise"], os.path.dirname(os.path.abspath(__file__)))
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        log("1/8 Extraindo o audio (48 kHz, mono)")
        cut = ["-ss", str(a.trecho[0]), "-t", str(a.trecho[1])] if a.trecho else []
        ffmpeg(cut + ["-i", a.entrada, "-vn", "-ar", str(SR), "-c:a", "pcm_f32le", os.path.join(tmp, "in.wav")])
        x = wavfile.read(os.path.join(tmp, "in.wav"))[1].astype(np.float64)
        m = x.mean(1) if x.ndim == 2 else x; del x
        log("   duracao: %.1f s" % (len(m) / SR))
        if not a.sem_dereverb:
            log("2/8 Dereverberacao (WPE)"); m = dereverb(m, cfg["wpe"])
        if not a.sem_ruido:
            log("3/8 Reducao de ruido (RNNoise)"); m = rnnoise(m, cfg["rnnoise"], modelo, tmp)
        log("4/8 Equalizador automatico"); m = fftconvolve(m, projetar_eq(m, cfg["eq"]), mode="same")
        log("5/8 De-esser"); m, frac = deesser(m, cfg["deesser"]); log("   atuou em %.0f%% do tempo" % (100 * frac))
        log("6/8 Nivelador de volume"); m = nivelador(m, cfg["nivelador"])
        log("7/8 Compressor"); m = compressor(m, cfg["compressor"])
        log("8/8 Ajuste de loudness (%.1f LUFS) e limitador" % a.lufs)
        g = 10 ** ((a.lufs - medir_lufs(m, tmp)) / 20)
        for _ in range(2):
            y = limitar(m * g, cfg["final"], tmp)
            g *= 10 ** ((a.lufs - medir_lufs(y, tmp)) / 20)
        tmpw = os.path.join(tmp, "final.wav"); wavfile.write(tmpw, SR, np.stack([y, y], 1).astype(np.float32))
        ffmpeg(["-i", tmpw, "-c:a", "pcm_s24le", saida])
        if not a.sem_limpeza:
            log("9/9 Limpeza final (denoiser espectral + gate nas pausas)")
            limpo = os.path.join(tmp, "limpo.wav")
            ffmpeg(["-i", saida, "-af", cfg["limpeza"]["filtro"], "-c:a", "pcm_s24le", limpo])
            shutil.copyfile(limpo, saida)
            r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", saida, "-af", "ebur128=peak=true", "-f", "null", "-"],
                               capture_output=True, text=True, stdin=subprocess.DEVNULL)
            li = re.findall(r"^\s+I:\s+(-?[\d.]+) LUFS", r.stderr, re.M); pk = re.findall(r"^\s+Peak:\s+(-?[\d.]+) dBFS", r.stderr, re.M)
            log("Loudness final: %s LUFS | pico: %s dBFS" % (li[-1] if li else "?", pk[-1] if pk else "?"))
        else:
            log("Loudness final: %.1f LUFS | pico de amostra: %.1f dBFS" % (medir_lufs(y, tmp), 20 * np.log10(np.abs(y).max())))
    log("Pronto: " + saida)
    if a.salvar_video:
        if a.trecho: log("--salvar-video ignorado quando se usa --trecho")
        else:
            vid = base + "_voz_tratada.mp4"
            ffmpeg(["-i", a.entrada, "-i", saida, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", vid])
            log("Video com audio tratado: " + vid)
    log("Tempo total: %.0f s" % (time.time() - t0))

if __name__ == "__main__":
    main()
