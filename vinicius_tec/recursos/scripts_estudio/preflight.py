"""Pré-voo de um projeto: checagens mecânicas em uma passada, antes do draft e do export.

Uso: python preflight.py vinicius_tec/<projeto> [--audio] [--export <arquivo.mp4>]

Substitui conferências manuais e releituras de agentes (economiza tokens e retrabalho). Saída curta:
OK / AVISO / FALHA por item. Não altera nada.

Checagens:
- vídeo base, mix e (se existir) voz: existem e têm a mesma duração (±0,1 s);
- B-roll: cenas sem sobreposição, cobertura (>= 20%), maior intervalo (<= 90 s), arquivos presentes;
- clipes de vídeo/motion: 1920x1080, 30 fps, duração >= duração da cena;
- draft do HyperFrames (se existir): só o mix audível, fontes Inter presentes, duração igual ao mix;
- legenda: roda o qa_automatico (limites de linha, ordem, sobreposição);
- --audio: mede LUFS e true peak do mix; --export: confere duração, resolução, LUFS e pico do export.
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys

res = []


def add(nivel, item, msg=""):
    res.append((nivel, item, msg))


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def dur(p):
    o = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).stdout.strip()
    try:
        return float(o)
    except ValueError:
        return None


def video_info(p):
    o = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate",
             "-of", "csv=p=0", p]).stdout.strip().split(",")
    try:
        n, d = o[2].split("/")
        return int(o[0]), int(o[1]), float(n) / float(d)
    except Exception:
        return None


def loudness(p):
    o = run(["ffmpeg", "-nostdin", "-hide_banner", "-i", p, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", o)
    pk = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", o)
    return (float(i[-1]) if i else None, float(pk[-1]) if pk else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("projeto")
    ap.add_argument("--audio", action="store_true", help="mede LUFS e pico do mix")
    ap.add_argument("--lufs", type=float, default=-14.0, help="alvo de loudness (padrão -14; vídeos antigos -16)")
    ap.add_argument("--export", help="arquivo exportado a conferir (relativo ao projeto)")
    a = ap.parse_args()
    pasta = os.path.abspath(a.projeto)
    nome = os.path.basename(pasta)
    try:
        tl = json.load(open(os.path.join(pasta, "timeline.json"), encoding="utf-8"))
    except Exception as e:
        print("FALHA timeline.json:", e)
        sys.exit(1)

    # 1) vídeo, mix e voz
    video = os.path.join(pasta, tl.get("video", ""))
    mix_item = next((x for x in tl.get("audio", []) if x["id"] == "mix"), None)
    mix = os.path.join(pasta, mix_item["arquivo"]) if mix_item else None
    dv = dur(video) if os.path.isfile(video) else None
    dm = dur(mix) if mix and os.path.isfile(mix) else None
    if dv is None:
        add("FALHA", "vídeo base", f"não encontrado: {tl.get('video')}")
    if dm is None:
        add("FALHA", "mix", "não encontrado")
    if dv and dm:
        d = abs(dv - dm)
        add("OK" if d <= 0.1 else "FALHA", "duração vídeo x mix", f"vídeo {dv:.2f} s, mix {dm:.2f} s (dif. {d:.2f} s)")
    if tl.get("video", "").endswith("video_mudo.mp4") and os.path.isfile(os.path.join(pasta, "video", "video_zoom.mp4")):
        add("AVISO", "face zoom", "existe video/video_zoom.mp4, mas a timeline usa video_mudo.mp4")
    D = dv or dm or 0

    # 2) B-roll
    cenas = sorted(tl.get("broll", []), key=lambda c: c["inicio"])
    sobre = [(x["id"], y["id"]) for x, y in zip(cenas, cenas[1:]) if x["inicio"] + x["duracao"] > y["inicio"] + 0.05]
    add("OK" if not sobre else "FALHA", "B-roll sem sobreposição", "" if not sobre else f"{sobre[:5]}")
    if D and cenas:
        cob = sum(c["duracao"] for c in cenas)
        prev, maior, onde = 0.0, 0.0, 0.0
        for c in cenas:
            if c["inicio"] - prev > maior:
                maior, onde = c["inicio"] - prev, prev
            prev = max(prev, c["inicio"] + c["duracao"])
        if D - prev > maior:
            maior, onde = D - prev, prev
        add("OK" if cob / D >= 0.2 else "AVISO", "cobertura de B-roll", f"{100 * cob / D:.1f}% ({len(cenas)} cenas)")
        add("OK" if maior <= 90 else "AVISO", "maior trecho sem cena", f"{maior:.1f} s a partir de {onde:.1f} s")
    falt = []
    for c in cenas:
        if c.get("cena", {}).get("modelo") == "video" or c.get("clipe"):
            arq = c.get("clipe") or c.get("arquivo")
            caminhos = [os.path.join(pasta, arq)] if arq else []
        else:
            caminhos = (glob.glob(os.path.join(pasta, "broll_revisao", "v3", "clipes", c["id"] + "_*.mp4")) + glob.glob(os.path.join(pasta, "broll_revisao", "v3", "clipes", c["id"] + "_*.mov")))
            if not caminhos:
                falt.append(c["id"])
                continue
        if not caminhos or not os.path.isfile(caminhos[0]):
            falt.append(c["id"])
            continue
        inf = video_info(caminhos[0])
        d = dur(caminhos[0])
        if inf and (inf[0], inf[1]) != (1920, 1080):
            add("AVISO", f"clipe {c['id']}", f"resolução {inf[0]}x{inf[1]} (esperado 1920x1080)")
        if inf and abs(inf[2] - 30) > 0.5:
            add("AVISO", f"clipe {c['id']}", f"{inf[2]:.1f} fps (esperado 30)")
        if d and d + 0.15 < c["duracao"]:
            add("AVISO", f"clipe {c['id']}", f"dura {d:.2f} s, a cena pede {c['duracao']} s")
    add("OK" if not falt else "FALHA", "arquivos das cenas", "" if not falt else f"faltando: {falt[:8]}")

    # 3) draft
    html = os.path.join(os.path.dirname(pasta), "hyperframes", nome, "index.html")
    if os.path.isfile(html):
        t = open(html, encoding="utf-8").read()
        aud = re.findall(r'<audio id="(\w+)"[^>]*data-volume="([\d.]+)"', t)
        ouv = [i for i, v in aud if float(v) > 0]
        add("OK" if ouv == ["mix"] else "AVISO", "draft: áudio audível", f"{ouv} (esperado só o mix; use --som-mix)")
        fontes = os.path.join(os.path.dirname(html), "fonts")
        add("OK" if os.path.isfile(os.path.join(fontes, "Inter-Regular.ttf")) else "AVISO", "draft: fonte Inter", "")
        dbase = dur(os.path.join(os.path.dirname(html), "media", "video_base.mp4"))
        if dbase and dv:
            add("OK" if abs(dbase - dv) <= 0.1 else "AVISO", "draft: vídeo base atualizado", f"{dbase:.2f} s x timeline {dv:.2f} s")
    else:
        add("AVISO", "draft", "ainda não gerado (gerar_hyperframes.py)")

    # 4) legenda
    qa = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qa_automatico.py")
    o = run([sys.executable, qa, pasta]).stdout.strip().splitlines()
    for linha in o[1:]:
        m = re.match(r"- \[(\w+)\] (.*)", linha)
        if m and m.group(1) in ("aviso", "falha") and ("legenda" in m.group(2) or "placeholder" in m.group(2)):
            add("AVISO" if m.group(1) == "aviso" else "FALHA", m.group(2).split(":")[0], m.group(2))

    # 5) áudio e export
    if a.audio and mix:
        i, pk = loudness(mix)
        alvo = a.lufs
        add("OK" if i is not None and abs(i - alvo) <= 0.6 else "AVISO", "mix: loudness", f"{i} LUFS, pico {pk} dBFS (alvo {alvo}, pico <= -1,5)")
    if a.export:
        ex = os.path.join(pasta, a.export)
        de = dur(ex) if os.path.isfile(ex) else None
        inf = video_info(ex) if de else None
        if de is None:
            add("FALHA", "export", "arquivo não encontrado")
        else:
            add("OK" if dm and abs(de - dm) <= 0.1 else "FALHA", "export: duração", f"{de:.2f} s (mix {dm})")
            add("OK" if inf and inf[:2] == (1920, 1080) else "FALHA", "export: resolução", str(inf))
            i, pk = loudness(ex)
            add("OK" if pk is not None and pk <= -1.5 else "AVISO", "export: loudness", f"{i} LUFS, pico {pk} dBFS")

    n = {k: sum(1 for r in res if r[0] == k) for k in ("OK", "AVISO", "FALHA")}
    print(f"pré-voo {nome}: ok={n['OK']} aviso={n['AVISO']} falha={n['FALHA']}")
    for nivel, item, msg in res:
        if nivel != "OK":
            print(f"- [{nivel}] {item}: {msg}")
    sys.exit(1 if n["FALHA"] else 0)


if __name__ == "__main__":
    main()
