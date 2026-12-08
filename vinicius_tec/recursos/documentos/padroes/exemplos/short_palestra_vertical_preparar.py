# h01 vertical de verdade, a partir do trecho original (CC BY 3.0) em video/original/wef_trecho/wef_h01.mp4.
# Rodar depois de preparar_fontes.py (substitui a versao em quadro 16:9). Depois: gerar_shorts_finalizado.py
# vinicius_tec/_modelo11 --videos h01 --etapas video,folha   (a capa_h01.jpg ja existe e nao muda)
import json, os, subprocess

S = os.path.dirname(os.path.abspath(__file__))
P = os.path.dirname(os.path.dirname(S))
SRC = os.path.join(P, "video", "original", "wef_trecho", "wef_h01.mp4")
FONTE = os.path.join(S, "..", "..", "..", "recursos", "fonts_identidade", "Inter-Bold.ttf")
INI, DUR = 1.635, 37.6          # = export 21,80-59,40 (atraso medido por correlacao: -20,165 s)
C1, C2 = 11.100, 23.633         # trocas de camera (12,733 e 25,267 s do trecho)
# legenda pt-BR (a mesma do longo), nos tempos da fala em ingles
CUES = [(0.00, 6.70, "O mais importante sobre a IA é que ela não é só mais uma ferramenta."),
        (7.40, 9.30, "É um agente."),
        (10.00, 15.80, "Ela aprende e muda sozinha, e toma decisões sozinha."),
        (16.64, 18.50, "Uma faca é uma ferramenta."),
        (19.30, 23.40, "Você pode usar uma faca para cortar salada ou para matar alguém,"),
        (23.76, 28.00, "mas é você quem decide o que fazer com a faca."),
        (28.80, 33.94, "A IA é uma faca que pode decidir sozinha"),
        (33.94, 37.30, "se vai cortar salada ou matar alguém.")]


def salvar(nome, dado):
    with open(os.path.join(S, nome), "w", encoding="utf-8") as f:
        json.dump(dado, f, ensure_ascii=False, indent=1)


# A: palco com o telao; B: close; C: plano geral -> Harari em cima, telao do cerebro embaixo (legenda nao cobre o rosto)
fonte = os.path.relpath(FONTE, S).replace("\\", "/")
fc = (f"[0:v]fps=30,split=4[a][b][c][d];"
      f"[a]crop=506:900:520:180,scale=1080:1920:flags=lanczos[A];"
      f"[b]crop=608:1080:646:0,scale=1080:1920:flags=lanczos[B];"
      f"[c]crop=450:400:10:430,scale=1080:960:flags=lanczos,unsharp=5:5:0.6[ct];"
      f"[d]crop=540:480:605:32,scale=1080:960:flags=lanczos[cb];[ct][cb]vstack[C];"
      f"[A][B]overlay=0:0:enable='between(t,{C1},{C2 - 0.001})'[ab];"
      f"[ab][C]overlay=0:0:enable='gte(t,{C2})',"
      f"drawtext=fontfile={fonte}:text='Yuval Noah Harari · WEF Davos 2026 · CC BY 3.0':fontcolor=white@0.85:fontsize=30:"
      f"borderw=2:bordercolor=black@0.6:x=(w-tw)/2:y=120:enable='gte(t,2.8)',setsar=1,format=yuv420p[v]")
os.makedirs(os.path.join(S, "fontes"), exist_ok=True)
subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-ss", f"{INI}", "-t", f"{DUR}", "-i", SRC, "-filter_complex", fc,
                "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-c:a", "aac", "-b:a", "256k",
                os.path.join(S, "fontes", "h01.mp4")], check=True, cwd=S, stdin=subprocess.DEVNULL)

palavras = []
for a, b, texto in CUES:
    ws = texto.split()
    total, t = sum(len(w) + 1 for w in ws), a
    for w in ws:
        d = (b - a) * (len(w) + 1) / total
        palavras.append({"t": round(t, 3), "fim": round(t + d, 3), "w": w})
        t += d
salvar("fontes/h01_palavras.json", [{"inicio": 0, "fim": DUR, "palavras": palavras}])

j = json.load(open(os.path.join(S, "shorts.json"), encoding="utf-8"))
v = j["videos"]["h01"]
v["arquivo"] = "a_aprovar/6_shorts/fontes/h01.mp4"
v["shorts"][0].update(inicio=0.0, fim=DUR)
salvar("shorts.json", j)
os.makedirs(os.path.join(S, "_tmp", "h01"), exist_ok=True)
info = {"cx": 540, "cy": 700, "fw": 300, "fh": 360, "t_capa": 12.0, "n": 0}
salvar("_tmp/h01/classif.json", {"h01": {"chave": f"0.000-{DUR:.3f}", "info": info, "faixas": []}})
