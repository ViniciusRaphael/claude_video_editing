#!/usr/bin/env python3
"""Checagens mecanicas de QA, sem LLM, para a estrutura de pastas deste repositorio.
Uso: python vinicius_tec/recursos/scripts_estudio/qa_automatico.py vinicius_tec/<nome>
Grava output/_dados/qa/checagens_automaticas.json. Status: ok | aviso | falha | ausente.
Sai com codigo 1 se houver alguma falha."""
import json
import pathlib
import re
import subprocess
import sys


def tempo_s(t):
    partes = [int(v) for v in t.split(":")]
    return sum(v * 60 ** i for i, v in enumerate(reversed(partes)))


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--ajuda", "--help"):
        print(__doc__)
        return
    p = pathlib.Path(sys.argv[1])
    r = []

    def add(item, status, detalhe=""):
        r.append({"item": item, "status": status, "detalhe": detalhe})

    def ler_json(caminho):
        return json.loads(caminho.read_text(encoding="utf-8"))

    # Manifesto e padroes
    lufs_alvo = -14.0
    try:
        man = ler_json(p / "manifesto.json")
        lufs_alvo = float(man.get("padroes", {}).get("lufs_alvo", lufs_alvo))
        add("manifesto", "ok")
    except Exception as e:
        add("manifesto", "falha", str(e))

    # EDL: in < out; sobreposicao de trechos da fonte vira aviso (pode ser reuso intencional do gancho)
    f = p / "video" / "edl.json"
    if f.exists():
        try:
            edl = ler_json(f)
            erros = [f"corte {c.get('id', i)}: in >= out" for i, c in enumerate(edl) if c["in"] >= c["out"]]
            ordenada = sorted(edl, key=lambda c: c["in"])
            sobrepostos = [f"{a.get('id')} x {b.get('id')}" for a, b in zip(ordenada, ordenada[1:]) if b["in"] < a["out"]]
            if erros:
                add("edl", "falha", "; ".join(erros))
            elif sobrepostos:
                add("edl", "aviso", "trechos sobrepostos na fonte: " + ", ".join(sobrepostos))
            else:
                add("edl", "ok")
        except Exception as e:
            add("edl", "falha", str(e))
    else:
        add("edl", "ausente")

    # Capitulos
    f = p / "video" / "capitulos.json"
    if f.exists():
        try:
            ts = [tempo_s(c["tempo"]) for c in ler_json(f)]
            erros = []
            if not ts or ts[0] != 0:
                erros.append("o primeiro capitulo deve ser 00:00")
            if len(ts) < 3:
                erros.append("minimo de 3 capitulos")
            if any(b - a < 10 for a, b in zip(ts, ts[1:])):
                erros.append("capitulo com menos de 10 s")
            add("capitulos", "falha" if erros else "ok", "; ".join(erros))
        except Exception as e:
            add("capitulos", "falha", str(e))
    else:
        add("capitulos", "ausente")

    # Legendas (.srt): max. 2 linhas por bloco e 42 caracteres por linha (so a legenda final)
    srt = p / "legenda" / "legenda_youtube.srt"
    if srt.exists():
        blocos = re.split(r"\n\s*\n", srt.read_text(encoding="utf-8").strip())
        violacoes = sum(1 for b in blocos if len(b.splitlines()[2:]) > 2 or any(len(l) > 42 for l in b.splitlines()[2:]))
        add("legenda_youtube.srt", "aviso" if violacoes else "ok", f"{violacoes} bloco(s) fora do limite" if violacoes else "")
    else:
        add("legenda_youtube.srt", "ausente")

    # B-roll: cobertura >= 20% e nenhum trecho > 90 s sem cena
    f = p / "timeline.json"
    if f.exists():
        try:
            tl = ler_json(f)
            cenas = sorted(tl.get("broll", []), key=lambda b: b["inicio"])
            video = p / tl.get("video", "")
            dur = None
            if video.exists():
                s = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(video)],
                                   capture_output=True, text=True).stdout.strip()
                dur = float(s) if s else None
            if cenas and dur:
                cob = sum(b["duracao"] for b in cenas) / dur * 100
                lacunas = [b["inicio"] - (a["inicio"] + a["duracao"]) for a, b in zip(cenas, cenas[1:])]
                lacunas += [cenas[0]["inicio"], dur - (cenas[-1]["inicio"] + cenas[-1]["duracao"])]
                maior = max(lacunas)
                videos = sum(1 for b in cenas if b.get("cena", {}).get("modelo") == "video")
                ok = cob >= 20 and maior <= 90
                add("broll", "ok" if ok else "aviso", f"cobertura {cob:.0f}%, maior intervalo {maior:.0f} s, {videos} video(s) livre(s) de {len(cenas)} cenas")
            else:
                add("broll", "ausente")
        except Exception as e:
            add("broll", "falha", str(e))
    else:
        add("broll", "ausente")

    # Titulos e descricao (aviso: o parser e simples)
    for f in (p / "output" / "titulo_e_descricao.md", p / "a_aprovar" / "5_publicacao" / "PROPOSTA_PUBLICACAO.md"):
        if f.exists():
            texto = f.read_text(encoding="utf-8")
            longos = [m.group(2).strip() for m in re.finditer(r"^\s*(\d+[.)]|-)\s+(.+)$", texto, re.M)
                      if re.search(r"t[ií]tulo", texto[:m.start()][-400:], re.I) and len(m.group(2).strip()) > 100]
            add(f"titulos:{f.name}", "aviso" if longos else "ok", f"{len(longos)} linha(s) com mais de 100 caracteres" if longos else "")
            achou = re.findall(r"TODO|PLACEHOLDER|\[LINK[^\]]*\]|\[INSERIR[^\]]*\]", texto, re.I)
            add(f"placeholders:{f.name}", "aviso" if achou else "ok", f"{len(achou)} placeholder(s)" if achou else "")
            break
    else:
        add("titulo_e_descricao", "ausente")

    # Thumbnail: 1280x720 e ate 2 MB
    thumbs = sorted((p / "output").glob("thumbnail*.jpg")) + sorted((p / "output").glob("thumbnail*.png"))
    if not thumbs:
        add("thumbnail", "ausente")
    try:
        from PIL import Image
        for t in thumbs:
            with Image.open(t) as im:
                tam = im.size
            mb = t.stat().st_size / 1_000_000
            add(f"thumbnail:{t.name}", "ok" if tam == (1280, 720) and mb <= 2 else "falha", f"{tam[0]}x{tam[1]}, {mb:.2f} MB")
    except ImportError:
        if thumbs:
            add("thumbnail", "aviso", "Pillow nao instalado")

    # Loudness do mix final: alvo do manifesto (padrao -14 LUFS, tolerancia 1) e true peak <= -1,5
    mix = p / "som_fundo" / "mix_final.m4a"
    if mix.exists():
        try:
            saida = subprocess.run(["ffmpeg", "-nostats", "-i", str(mix), "-af", "ebur128=peak=true", "-f", "null", "-"],
                                   capture_output=True, text=True).stderr
            lufs = re.findall(r"I:\s+(-?\d+\.?\d*) LUFS", saida)
            pico = re.findall(r"Peak:\s+(-?\d+\.?\d*) dBFS", saida)
            if lufs and pico:
                i, pk = float(lufs[-1]), float(pico[-1])
                add("loudness_mix", "ok" if abs(i - lufs_alvo) <= 1 and pk <= -1.5 else "aviso", f"{i} LUFS (alvo {lufs_alvo}), pico {pk} dBFS")
            else:
                add("loudness_mix", "aviso", "nao foi possivel ler a medicao")
        except FileNotFoundError:
            add("loudness_mix", "aviso", "ffmpeg nao encontrado")
    else:
        add("loudness_mix", "ausente")

    qa = p / "output" / "_dados" / "qa"
    qa.mkdir(parents=True, exist_ok=True)
    (qa / "checagens_automaticas.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    contagem = {s: sum(x["status"] == s for x in r) for s in ("ok", "aviso", "falha", "ausente")}
    print(" ".join(f"{k}={v}" for k, v in contagem.items()))
    for x in r:
        if x["status"] in ("falha", "aviso"):
            print(f"- [{x['status']}] {x['item']}: {x['detalhe']}")
    sys.exit(1 if contagem["falha"] else 0)


if __name__ == "__main__":
    main()
