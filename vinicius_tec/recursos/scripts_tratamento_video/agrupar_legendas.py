# Uso: python agrupar_legendas.py entrada.srt saida.srt [--max-chars 84] [--max-dur 6] [--max-gap 0.7] [--min-dur 1.5]
# Junta cues curtas em blocos de ate duas linhas, para o texto trocar menos vezes,
# e segura cada bloco na tela ate perto do proximo (sem "piscar" entre cues).
import argparse, re

def ms(h, m, s, f):
    return (int(h) * 3600 + int(m) * 60 + int(s)) * 1000 + int(f)

def ts(t):
    h, rem = divmod(int(t), 3600000)
    m, rem = divmod(rem, 60000)
    s, f = divmod(rem, 1000)
    return "%02d:%02d:%02d,%03d" % (h, m, s, f)

def ler(caminho):
    cues = []
    for bloco in open(caminho, encoding="utf-8").read().replace("\r", "").strip().split("\n\n"):
        l = bloco.split("\n")
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", l[1])
        if m:
            cues.append([ms(*m.group(1, 2, 3, 4)), ms(*m.group(5, 6, 7, 8)), " ".join(l[2:]).strip()])
    return cues

def duas_linhas(texto, max_linha):
    if len(texto) <= max_linha:
        return texto
    palavras = texto.split()
    melhor, melhor_dif = None, None
    for i in range(1, len(palavras)):
        a, b = " ".join(palavras[:i]), " ".join(palavras[i:])
        if len(a) > max_linha or len(b) > max_linha:
            continue
        dif = abs(len(a) - len(b))
        if melhor_dif is None or dif < melhor_dif:
            melhor, melhor_dif = a + "\n" + b, dif
    return melhor or texto

def cabe(texto, max_linha):
    return all(len(l) <= max_linha for l in duas_linhas(texto, max_linha).split("\n"))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada"); ap.add_argument("saida")
    ap.add_argument("--max-chars", type=int, default=84)
    ap.add_argument("--max-dur", type=float, default=6.0)
    ap.add_argument("--max-gap", type=float, default=0.7)
    ap.add_argument("--min-dur", type=float, default=1.5)
    a = ap.parse_args()
    cues = ler(a.entrada)
    max_linha = a.max_chars // 2

    blocos = []
    for ini, fim, texto in cues:
        if blocos:
            b = blocos[-1]
            junto = b[2] + " " + texto
            if (len(junto) <= a.max_chars and cabe(junto, max_linha) and (fim - b[0]) / 1000 <= a.max_dur
                    and (ini - b[1]) / 1000 <= a.max_gap and not b[2].rstrip().endswith((".", "?", "!"))):
                b[1], b[2] = fim, junto
                continue
        blocos.append([ini, fim, texto])

    for i, b in enumerate(blocos):
        proximo = blocos[i + 1][0] if i + 1 < len(blocos) else None
        fim_minimo = b[0] + int(a.min_dur * 1000)
        if proximo is not None:
            fim_max = proximo - 40
            if proximo - b[1] <= int(a.max_gap * 1000) + 400:
                b[1] = max(b[1], min(fim_max, b[1] + 600))
            b[1] = max(b[1], min(fim_minimo, fim_max))
        else:
            b[1] = max(b[1], fim_minimo)

    with open(a.saida, "w", encoding="utf-8") as f:
        for i, (ini, fim, texto) in enumerate(blocos, 1):
            f.write("%d\n%s --> %s\n%s\n\n" % (i, ts(ini), ts(fim), duas_linhas(texto, max_linha)))

    dur = sorted((b[1] - b[0]) / 1000 for b in blocos)
    print("cues originais:", len(cues), "| blocos:", len(blocos),
          "| duracao media: %.1fs" % (sum(dur) / len(dur)), "| mediana: %.1fs" % dur[len(dur) // 2])

if __name__ == "__main__":
    main()
