# Vertente "cortes de entrevistas": queima a legenda pt-BR (.srt) no video, estilo do canal
# (Inter Bold branca, contorno escuro e sombra, centralizada embaixo, ate 2 linhas).
#
# Uso (da raiz do repositorio):
#   python queimar_legenda.py <entrada.mp4> <legenda.srt> <saida.mp4> [--res 1920x1080] [--crf 18] [--preset medium]
# Previa rapida: --res 1280x720 --crf 23 --preset veryfast
import argparse, os, re, subprocess, sys, tempfile

sys.stdout.reconfigure(encoding="utf-8")
FONTES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts_identidade")


def ler_srt(caminho):
    blocos = re.split(r"\n\s*\n", open(caminho, encoding="utf-8-sig").read().strip())
    out = []
    for b in blocos:
        linhas = b.strip().splitlines()
        if len(linhas) < 3:
            continue
        m = re.match(r"(\S+)\s*-->\s*(\S+)", linhas[1])
        out.append((m.group(1), m.group(2), "\\N".join(l.strip() for l in linhas[2:])))
    return out


def ass_ts(srt_ts):
    h, m, s = srt_ts.replace(",", ".").split(":")
    return f"{int(h)}:{int(m):02}:{float(s):05.2f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada"); ap.add_argument("srt"); ap.add_argument("saida")
    ap.add_argument("--res", default="1920x1080"); ap.add_argument("--crf", default="18"); ap.add_argument("--preset", default="medium")
    a = ap.parse_args()
    W, H = (int(x) for x in a.res.split("x"))
    k = H / 1080
    cab = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Leg,Inter,{round(54 * k)},&H00FFFFFF&,&H00FFFFFF&,&H00101010&,&H96000000&,-1,0,0,0,100,100,0,0,1,{round(4 * k, 1)},{round(2.5 * k, 1)},2,{round(160 * k)},{round(160 * k)},{round(64 * k)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = [f"Dialogue: 0,{ass_ts(i)},{ass_ts(f)},Leg,,0,0,0,,{{\\fad(80,80)}}{t}" for i, f, t in ler_srt(a.srt)]
    tmpdir = tempfile.mkdtemp(dir=os.path.dirname(FONTES))  # mesmo disco das fontes: caminho relativo no filtro
    ass = os.path.join(tmpdir, "leg.ass")
    open(ass, "w", encoding="utf-8").write(cab + "\n".join(ev) + "\n")
    fontes_rel = os.path.relpath(FONTES, tmpdir).replace("\\", "/")
    vf = f"scale={W}:{H}:flags=lanczos,ass=leg.ass:fontsdir={fontes_rel}"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-stats", "-i", os.path.abspath(a.entrada), "-vf", vf,
                    "-c:v", "libx264", "-preset", a.preset, "-crf", a.crf, "-pix_fmt", "yuv420p",
                    "-c:a", "copy", "-movflags", "+faststart", os.path.abspath(a.saida)], check=True, cwd=tmpdir)
    os.remove(ass); os.rmdir(tmpdir)
    print(f"legenda queimada: {a.saida} ({len(ev)} blocos)")


if __name__ == "__main__":
    main()
