#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Integra clipes (motion graphics, videos livres, cenas) ao timeline.json de um projeto e mede cobertura.

Uso:
  .venv\\Scripts\\python.exe vinicius_tec/recursos/scripts_estudio/integrar_cenas.py vinicius_tec/<projeto> \\
      --lista cenas.json [--remover s01,s15] [--copiar-de <pasta>] [--mover] [--dry-run] [--forcar]

Formato de cenas.json (lista de objetos):
  [
    {"id": "m7", "inicio": 120.5, "duracao": 10,
     "arquivo": "broll_revisao/v3/clipes/m7.mp4",      # relativo ao projeto, ou caminho absoluto/externo
     "nome": "Funil de vagas",                          # opcional (padrao: id)
     "origem": "motion graphic (HyperFrames)"}          # opcional (padrao: esse texto)
  ]
- Se --copiar-de for dado (arquivo relativo a essa pasta), ou o caminho estiver fora do projeto ou
  dentro de a_aprovar/, o MP4 e copiado (movido com --mover) para broll_revisao/v3/clipes/<id>.mp4
  e esse caminho relativo e gravado em "arquivo" e "clipe".
- Cena gravada: {id, inicio, duracao, arquivo, nome, origem, cena:{modelo:"video",texto:""}, clipe}.
- Valida (ffprobe): existe, 1920x1080, 30 fps, duracao >= cena (falha se < cena-0,3 s sem --forcar),
  sem audio (so aviso).
- Substitui cenas de mesmo id, remove as de --remover, detecta sobreposicao (com --forcar grava assim mesmo).
- Backup antes de gravar: <projeto>/timeline.bak-AAAAMMDD-HHMMSS.json. broll ordenado por inicio.
- Duracao total = ffprobe do campo "video" do timeline. Saida 1 em caso de falha.
"""
import argparse
import datetime
import json
import shutil
import subprocess
import sys
from pathlib import Path

ORIGEM = "motion graphic (HyperFrames)"
DEST = "broll_revisao/v3/clipes"


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration:stream=codec_type,width,height,r_frame_rate",
                        "-of", "json", str(path)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or "ffprobe falhou")
    return json.loads(r.stdout)


def fps(s):
    a, _, b = s.partition("/")
    den = float(b or 1)
    return float(a) / den if den else 0.0


def main():
    ap = argparse.ArgumentParser(description="Integra cenas ao timeline.json")
    ap.add_argument("projeto")
    ap.add_argument("--lista", required=True)
    ap.add_argument("--remover", default="")
    ap.add_argument("--copiar-de")
    ap.add_argument("--mover", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--forcar", action="store_true")
    a = ap.parse_args()

    proj = Path(a.projeto).resolve()
    tl_path = proj / "timeline.json"
    raw = tl_path.read_text(encoding="utf-8")
    ascii_only = "\\u" in raw
    tl = json.loads(raw)
    cenas_novas = json.loads(Path(a.lista).read_text(encoding="utf-8-sig"))
    remover = {x.strip() for x in a.remover.split(",") if x.strip()}
    erros, avisos, copias = [], [], []

    total = None
    try:
        total = float(probe(proj / tl["video"])["format"]["duration"])
    except Exception as e:
        avisos.append(f"duracao total indisponivel ({e}); cobertura sem %")

    novas = []
    for c in cenas_novas:
        cid = c.get("id")
        if not cid or "inicio" not in c or "duracao" not in c or "arquivo" not in c:
            erros.append(f"entrada invalida (precisa id, inicio, duracao, arquivo): {c}")
            continue
        src = Path(c["arquivo"])
        if not src.is_absolute():
            src = (Path(a.copiar_de) if a.copiar_de else proj) / src
        src = src.resolve()
        try:
            rel_proj = src.relative_to(proj)
        except ValueError:
            rel_proj = None
        if a.copiar_de or rel_proj is None or "a_aprovar" in rel_proj.parts:
            rel = f"{DEST}/{cid}.mp4"
            if src != (proj / rel).resolve():
                copias.append((src, proj / rel))
        else:
            rel = rel_proj.as_posix()
        if not src.exists():
            erros.append(f"{cid}: arquivo nao existe: {src}")
        else:
            try:
                p = probe(src)
                vs = [s for s in p["streams"] if s["codec_type"] == "video"]
                if not vs:
                    erros.append(f"{cid}: sem stream de video")
                else:
                    v = vs[0]
                    if (v["width"], v["height"]) != (1920, 1080):
                        erros.append(f"{cid}: resolucao {v['width']}x{v['height']} (esperado 1920x1080)")
                    f = fps(v["r_frame_rate"])
                    if abs(f - 30) > 0.01:
                        erros.append(f"{cid}: {f:.2f} fps (esperado 30)")
                d = float(p["format"]["duration"])
                if d < c["duracao"] - 0.3:
                    erros.append(f"{cid}: clipe {d:.2f}s < cena {c['duracao']}s - 0,3 (curto demais)")
                elif d < c["duracao"]:
                    avisos.append(f"{cid}: clipe {d:.2f}s um pouco menor que a cena {c['duracao']}s")
                if any(s["codec_type"] == "audio" for s in p["streams"]):
                    avisos.append(f"{cid}: clipe tem audio (recomendado sem)")
            except Exception as e:
                erros.append(f"{cid}: ffprobe falhou: {e}")
        novas.append({"id": cid, "inicio": c["inicio"], "duracao": c["duracao"], "arquivo": rel,
                      "nome": c.get("nome", cid), "origem": c.get("origem", ORIGEM),
                      "cena": {"modelo": "video", "texto": ""}, "clipe": rel})

    ids_novos = {n["id"] for n in novas}
    existentes = tl.get("broll", [])
    ids_exist = {b["id"] for b in existentes}
    substituidas = sorted(ids_novos & ids_exist)
    adicionadas = sorted(ids_novos - ids_exist)
    removidas = sorted(remover & ids_exist)
    for r in sorted(remover - ids_exist):
        avisos.append(f"--remover: id {r} nao existe")
    resto = [b for b in existentes if b["id"] not in ids_novos and b["id"] not in remover]
    final = sorted(resto + novas, key=lambda b: b["inicio"])

    sobre = []
    for i, x in enumerate(final):
        for y in final[i + 1:]:
            if y["inicio"] >= x["inicio"] + x["duracao"] - 1e-6:
                break
            sobre.append((x["id"], y["id"]))

    cob, ult, maior, onde = 0.0, 0.0, 0.0, 0.0
    for s, e in sorted((b["inicio"], b["inicio"] + b["duracao"]) for b in final):
        if s - ult > maior:
            maior, onde = s - ult, ult
        cob += max(0.0, e - max(s, ult))
        ult = max(ult, e)
    if total and total - ult > maior:
        maior, onde = total - ult, ult

    pct = f"{100 * cob / total:.1f}% de {total:.1f}s" if total else "n/d"
    print(f"Adicionadas: {', '.join(adicionadas) or '-'} | Substituidas: {', '.join(substituidas) or '-'}"
          f" | Removidas: {', '.join(removidas) or '-'}")
    print(f"B-roll: {len(final)} cenas, cobertura {cob:.1f}s ({pct}); "
          f"maior intervalo sem cena {maior:.1f}s a partir de {onde:.1f}s")
    print("Sobreposicoes: " + (", ".join(f"{x}/{y}" for x, y in sobre) if sobre else "nenhuma"))
    for w in avisos:
        print("AVISO:", w)
    if a.forcar:
        if sobre:
            print("AVISO: gravando com sobreposicao (--forcar)")
        for e in erros:
            if "curto demais" in e:
                print("AVISO (forcado):", e)
        erros = [e for e in erros if "curto demais" not in e]
    elif sobre:
        erros.append("sobreposicao (use --forcar para gravar assim mesmo)")
    for e in erros:
        print("ERRO:", e)
    if erros:
        print("Nada gravado.")
        sys.exit(1)
    if a.dry_run:
        print("[dry-run] nada gravado.")
        return

    for s, d in copias:
        d.parent.mkdir(parents=True, exist_ok=True)
        (shutil.move if a.mover else shutil.copy2)(s, d)
    bak = proj / f"timeline.bak-{datetime.datetime.now():%Y%m%d-%H%M%S}.json"
    shutil.copy2(tl_path, bak)
    tl["broll"] = final
    tl_path.write_text(json.dumps(tl, ensure_ascii=ascii_only, indent=2), encoding="utf-8")
    print(f"Gravado. Backup: {bak.name}" + (f"; {len(copias)} clipe(s) copiado(s)" if copias else ""))


if __name__ == "__main__":
    main()
