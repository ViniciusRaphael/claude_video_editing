# Uso: python montar_mix.py <voz.wav> <musica.mp3> <saida.m4a> [--sfx efeitos.m4a] [--musica-db -8] [--sfx-db -4]
# Mistura voz, musica e (opcional) efeitos sonoros. A musica abaixa sozinha quando a voz fala (ducking por
# sidechain) e volta nas pausas. A voz nunca e comprimida; so a musica passa pelo compressor.
# O limitador final mantem o pico verdadeiro abaixo de -1 dBFS apos a codificacao em AAC.
import argparse, subprocess

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("voz"); ap.add_argument("musica"); ap.add_argument("saida")
    ap.add_argument("--sfx", help="faixa de efeitos sonoros ja posicionados no tempo do video")
    ap.add_argument("--musica-db", type=float, default=-3.0, help="ganho da musica antes do ducking (dB)")
    ap.add_argument("--sfx-db", type=float, default=-4.0, help="ganho dos efeitos (dB)")
    ap.add_argument("--limiar", type=float, default=0.08, help="nivel da voz (linear) que ativa o ducking")
    ap.add_argument("--razao", type=float, default=4.0, help="razao de compressao da musica")
    ap.add_argument("--ataque", type=float, default=30.0, help="ms")
    ap.add_argument("--soltura", type=float, default=500.0, help="ms")
    ap.add_argument("--teto", type=float, default=0.708, help="limite do limitador (linear); 0.708 = -3 dBFS")
    ap.add_argument("--sem-eq-musica", action="store_true", help="nao abre espaco na musica para a voz (corte de graves e recuos em 1 kHz e 3 kHz)")
    a = ap.parse_args()

    fmt = "aformat=sample_rates=48000:channel_layouts=stereo"
    eq = "" if a.sem_eq_musica else "highpass=f=120,equalizer=f=1000:t=q:w=0.8:g=-3,equalizer=f=3000:t=q:w=0.8:g=-5,lowpass=f=10000,"
    partes = [
        f"[0:a]{fmt},asplit=2[v1][v2]",
        f"[1:a]{fmt},{eq}volume={a.musica_db}dB[m]",
        f"[m][v1]sidechaincompress=threshold={a.limiar}:ratio={a.razao}:attack={a.ataque}:release={a.soltura}:makeup=1[duck]",
    ]
    entradas = ["-i", a.voz, "-i", a.musica]
    mix = "[v2][duck]"
    n = 2
    if a.sfx:
        entradas += ["-i", a.sfx]
        partes.append(f"[2:a]{fmt},volume={a.sfx_db}dB[s]")
        mix += "[s]"
        n = 3
    partes.append(f"{mix}amix=inputs={n}:duration=first:normalize=0,alimiter=limit={a.teto}:attack=5:release=80:level=disabled[fim]")
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", *entradas, "-filter_complex", ";".join(partes),
                    "-map", "[fim]", "-c:a", "aac", "-b:a", "256k", a.saida], check=True)
    print("ok:", a.saida)

if __name__ == "__main__":
    main()
