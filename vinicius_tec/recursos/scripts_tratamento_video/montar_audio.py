# Uso: python montar_audio.py <pasta_do_projeto> [--musica-db -8] [--sfx-db -9] [--faixas a.mp3 b.mp3 ...] [--refazer-musica]
# Depois que as cenas de B-roll estao em timeline.json e palavras.json:
#   1. gerar_sfx.py           efeitos sonoros posicionados nas cenas -> som_fundo/efeitos_sonoros.m4a
#   2. montar_musica.py       fundo musical (CC0) na duracao do video -> som_fundo/musica_fundo.mp3 (pula se ja existe)
#   3. montar_mix.py          voz + musica com ducking e abertura de espaco para a voz + efeitos -> som_fundo/mix_final.m4a
#   4. mede o resultado (LUFS e pico do mix e nivel medio da musica com ducking)
# Padrao aprovado: musica -8 dB, efeitos -9 dB, faixas de recursos/sons/musica/ (Families, Opinions, Autumn).
import argparse, glob, json, os, re, shutil, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))  # .../vinicius_tec
PY = sys.executable

def rodar(cmd):
    if subprocess.run(cmd).returncode != 0:
        sys.exit("Erro ao rodar: " + " ".join(str(c) for c in cmd))

def duracao(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", arq],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())

def medir(arq, filtro):
    r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", arq, "-af", filtro, "-f", "null", "-"], capture_output=True, text=True)
    return r.stderr

def resumo(texto):
    return " | ".join(m.strip() for m in re.findall(r"^\s+(I:\s+-?[\d.]+ LUFS|LRA:\s+[\d.]+ LU|Peak:\s+-?[\d.]+ dBFS)", texto, re.M))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("projeto")
    ap.add_argument("--musica-db", type=float, default=-8.0)
    ap.add_argument("--sfx-db", type=float, default=-9.0)
    ap.add_argument("--faixas", nargs="+")
    ap.add_argument("--refazer-musica", action="store_true")
    a = ap.parse_args()
    p = os.path.abspath(a.projeto)
    tl = json.load(open(os.path.join(p, "timeline.json"), encoding="utf-8"))
    mudo = os.path.join(p, tl["video"])
    som = os.path.join(p, "som_fundo")
    os.makedirs(som, exist_ok=True)
    musica, efeitos, mix = (os.path.join(som, n) for n in ("musica_fundo.mp3", "efeitos_sonoros.m4a", "mix_final.m4a"))
    voz = next((f for f in (os.path.join(p, "audio_voz", "voz_tratada.wav"), os.path.join(p, "audio_voz", "voz_tratada.m4a")) if os.path.isfile(f)), None)
    if not voz:
        sys.exit("Voz tratada nao encontrada (rode preparar_video.py).")

    print("[EM DESENVOLVIMENTO] 1/3 efeitos sonoros", flush=True)
    rodar([PY, "-u", os.path.join(AQUI, "gerar_sfx.py"), p])

    if os.path.isfile(musica) and not a.refazer_musica:
        print("[CONCLUIDO] 2/3 musica ja existe, pulando:", musica, flush=True)
    else:
        faixas = a.faixas or sorted(glob.glob(os.path.join(RAIZ, "recursos", "sons", "musica", "*.mp3")))
        if not faixas:
            sys.exit("Sem faixas de musica: coloque .mp3 em recursos/sons/musica/ ou use --faixas.")
        print("[EM DESENVOLVIMENTO] 2/3 musica de fundo com %d faixas" % len(faixas), flush=True)
        rodar([PY, "-u", os.path.join(AQUI, "montar_musica.py"), musica, str(duracao(mudo)), *faixas])
        lic = os.path.join(RAIZ, "recursos", "sons", "LICENCAS.md")
        if os.path.isfile(lic) and not os.path.isfile(os.path.join(som, "LICENCAS.md")):
            shutil.copy2(lic, os.path.join(som, "LICENCAS.md"))

    print("[EM DESENVOLVIMENTO] 3/3 mix final (musica %+.0f dB, efeitos %+.0f dB)" % (a.musica_db, a.sfx_db), flush=True)
    rodar([PY, "-u", os.path.join(AQUI, "montar_mix.py"), voz, musica, mix, "--sfx", efeitos,
           "--musica-db", str(a.musica_db), "--sfx-db", str(a.sfx_db)])

    print("[CONCLUIDO] mix:", mix)
    print("Mix final :", resumo(medir(mix, "ebur128=peak=true")))
    eq = "highpass=f=120,equalizer=f=1000:t=q:w=0.8:g=-3,equalizer=f=3000:t=q:w=0.8:g=-5,lowpass=f=10000"
    fc = ("[0:a]aformat=sample_rates=48000:channel_layouts=stereo[v1];"
          f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,{eq},volume={a.musica_db}dB[m];"
          "[m][v1]sidechaincompress=threshold=0.08:ratio=4:attack=30:release=500:makeup=1,ebur128[o]")
    r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", voz, "-i", musica, "-filter_complex", fc, "-map", "[o]", "-f", "null", "-"],
                       capture_output=True, text=True)
    print("Musica com ducking (media):", resumo(r.stderr), "(a voz esta em -14 LUFS)")

if __name__ == "__main__":
    main()
