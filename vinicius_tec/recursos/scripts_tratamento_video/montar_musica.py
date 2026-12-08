# Uso: python montar_musica.py <saida.mp3> <duracao_s> <faixa1> <faixa2> [...] [--lufs -22] [--cross 4]
# Encadeia as faixas (repete a lista se precisar) com crossfade, corta na duracao pedida com fade-out
# final e normaliza o volume. Serve para criar o fundo musical de um video inteiro.
import argparse, subprocess, sys

def duracao(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", arq],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("saida"); ap.add_argument("duracao", type=float); ap.add_argument("faixas", nargs="+")
    ap.add_argument("--lufs", type=float, default=-22.0)
    ap.add_argument("--cross", type=float, default=4.0)
    a = ap.parse_args()

    durs = [duracao(f) for f in a.faixas]
    ordem, total, i = [], 0.0, 0
    while total < a.duracao + a.cross:
        k = i % len(a.faixas)
        ordem.append(k); total += durs[k] - (a.cross if ordem[1:] else 0); i += 1
    entradas = [x for k in ordem for x in ("-i", a.faixas[k])]
    filtro, ultimo = [], "[0:a]"
    for n in range(1, len(ordem)):
        saida = f"[x{n}]"
        filtro.append(f"{ultimo}[{n}:a]acrossfade=d={a.cross}:c1=tri:c2=tri{saida}")
        ultimo = saida
    filtro.append(f"{ultimo}atrim=0:{a.duracao},afade=t=out:st={a.duracao - a.cross}:d={a.cross},"
                  f"loudnorm=I={a.lufs}:TP=-2:LRA=11[fim]")
    cmd = ["ffmpeg", "-nostdin", "-y", "-v", "error", *entradas, "-filter_complex", ";".join(filtro), "-map", "[fim]",
           "-ar", "48000", "-ac", "2", "-c:a", "libmp3lame", "-b:a", "192k", a.saida]
    subprocess.run(cmd, check=True)
    print("ok:", a.saida, "| faixas usadas:", len(ordem), "| duracao final: %.1f s" % duracao(a.saida))

if __name__ == "__main__":
    main()
