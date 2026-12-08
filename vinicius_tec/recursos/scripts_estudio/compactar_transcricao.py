#!/usr/bin/env python3
"""Gera legenda/transcricao_compacta.txt: uma linha por segmento, com timestamp [MM:SS].
Fonte: legenda/transcricao.json (formato Whisper, "segments") ou, se nao existir, legenda/legenda_youtube.srt
(ou o primeiro .srt da pasta legenda/).
Uso: python vinicius_tec/recursos/scripts_estudio/compactar_transcricao.py vinicius_tec/<nome>"""
import json
import pathlib
import re
import sys


def mmss(s):
    s = int(s)
    return f"{s // 60:02d}:{s % 60:02d}"


def do_json(arq):
    data = json.loads(arq.read_text(encoding="utf-8"))
    segs = data.get("segments", []) if isinstance(data, dict) else data
    return [(float(s["start"]), s["text"].strip()) for s in segs if s.get("text", "").strip()]


def do_srt(arq):
    saida = []
    for bloco in re.split(r"\n\s*\n", arq.read_text(encoding="utf-8").strip()):
        linhas = bloco.splitlines()
        if len(linhas) < 3:
            continue
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)", linhas[1])
        if not m:
            continue
        h, mi, s, ms = (int(x) for x in m.groups())
        saida.append((h * 3600 + mi * 60 + s + ms / 1000, " ".join(l.strip() for l in linhas[2:])))
    return saida


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--ajuda", "--help"):
        print(__doc__)
        return
    base = pathlib.Path(sys.argv[1]) / "legenda"
    if (base / "transcricao.json").exists():
        itens = do_json(base / "transcricao.json")
    else:
        srt = base / "legenda_youtube.srt"
        if not srt.exists():
            srts = sorted(base.glob("*.srt"))
            if not srts:
                sys.exit("sem transcricao.json nem .srt em " + str(base))
            srt = srts[0]
        itens = do_srt(srt)
    linhas = [f"[{mmss(t)}] {texto}" for t, texto in itens]
    destino = base / "transcricao_compacta.txt"
    destino.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(f"{len(linhas)} linhas -> {destino}")


if __name__ == "__main__":
    main()
