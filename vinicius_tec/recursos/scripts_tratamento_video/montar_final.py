# Uso: python montar_final.py <pasta_do_projeto> [--saida output/video_final.mp4] [--res 1920x1080] [--fade 0.25] [--teste INICIO_S DURACAO_S]
# Monta o video final: video mudo (ampliado para a resolucao pedida) + clipes de B-roll do timeline.json com fade
# de entrada e de saida + o mix de audio (campo "mix" de timeline.json). MP4 H.264 alto, 30 fps, 25 Mbps, AAC 320 kbps.
# Campo "layout" do item (desde 28/11/2026; ampliado em 29/11/2026): split, split_dir, pip (com pip_pos) e cartao_cam recolocam a webcam
# por cima da cena; texto_lateral e uma sobreposicao com alfa sobre a webcam cheia. Transicao "faixa" (item.transicao ou
# timeline.transicao_fundo): a cena nova entra pela faixa diagonal (alfa no clipe) e a anterior fica parada por baixo. Ver layout_webcam.py.
import argparse, json, os, re, subprocess, sys, tempfile, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layout_webcam import LAYOUTS_CAM, anotar, com_alfa, emendas, geometria_cam, mascara_arredondada, transicoes, x_recorte_split  # noqa: E402

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("projeto")
    ap.add_argument("--saida", default=None)
    ap.add_argument("--res", default="1920x1080")
    ap.add_argument("--fade", type=float, default=0.25)
    ap.add_argument("--bitrate", default="25M")
    ap.add_argument("--teste", nargs=2, type=float, metavar=("INICIO_S", "DURACAO_S"), help="exporta so um trecho para conferir")
    a = ap.parse_args()

    pasta = os.path.abspath(a.projeto)
    tl = json.load(open(os.path.join(pasta, "timeline.json"), encoding="utf-8"))
    anotar(pasta, tl)  # rosto medido por cena (01/12/2026): recorte do split e foco do zoom_foco seguem o plano da entrevista
    mix = next(x for x in tl["audio"] if x["id"] == "mix")
    video = os.path.join(pasta, tl["video"])
    audio = os.path.join(pasta, mix["arquivo"])
    saida = a.saida or os.path.join(pasta, "output", os.path.basename(pasta) + "_final.mp4")
    os.makedirs(os.path.dirname(os.path.abspath(saida)), exist_ok=True)
    w, h = a.res.split("x")
    entra, estende = transicoes(tl)
    seca_in, seca_out, antecipa = emendas(tl)  # emendas secas (29/11/2026): sem fade entre cenas encostadas (<= 1 s)

    def nome_clipe(b):
        limpo = re.sub(r"[^A-Za-z0-9]+", "_", unicodedata.normalize("NFD", b["nome"]).encode("ascii", "ignore").decode()).strip("_")
        return f"broll_revisao/v3/clipes/{b['id']}_{limpo}.{'mov' if com_alfa(b, entra) else 'mp4'}"

    clipes = []
    for b in tl["broll"]:
        arq = b.get("clipe") or nome_clipe(b)
        if not arq or not os.path.isfile(os.path.join(pasta, arq)):
            sys.exit("Clipe ausente para %s: %s (rode renderizar_cenas.mjs)" % (b["id"], arq))
        clipes.append((b, os.path.join(pasta, arq)))

    # Layouts com a webcam (ver layout_webcam.py). Medidas em 1920x1080.
    com_cam = [b for b, _ in clipes if b.get("layout") in LAYOUTS_CAM]
    if com_cam and a.res != "1920x1080":
        sys.exit("Layouts com a webcam so estao medidos para 1920x1080.")
    # Memoria (29/11/2026): sem split/trim da base nem split das mascaras e sem setpts+offset nos clipes. Cada clipe, janela de webcam e
    # mascara e uma entrada propria com -itsoffset (e -ss na webcam): o agendador do ffmpeg so le uma entrada quando a saida chega no
    # tempo dela, em vez de decodificar todas desde o inicio e enfileirar quadros 1080p (ProRes 4444 = 16 MB/quadro) ate estourar a RAM.
    # Os tempos no grafo continuam absolutos e os filtros sao os mesmos: resultado identico ao grafo anterior. -threads 2 por decodificador
    # dessas entradas: menos quadros presos em threads (pico medido 6,2 -> 4,8 GB no grafo completo, e mais rapido).
    t0, t1 = (a.teste[0], a.teste[0] + a.teste[1]) if a.teste else (0.0, float("inf"))
    def seek(t):  # -ss/-itsoffset iguais mantem o PTS absoluto; 1 s antes para o trim/fade decidirem o quadro exato
        s = max(0.0, t - 1.0)
        return ["-ss", "%.6f" % s, "-itsoffset", "%.6f" % s] if s > 0 else []
    entradas = seek(t0) + ["-i", video] + seek(t0) + ["-i", audio]
    fmt_base = f"scale={w}:{h}:flags=lanczos,fps=30,format=yuv420p"
    partes = [f"[0:v]{fmt_base}[base0]"]
    n_ent = 2
    ultimo = "[base0]"
    # zoom_foco (01/12/2026): punch-in no video base, centrado no rosto da cena; entra em 0,45 s (cubico) e volta nos ultimos 0,35 s
    # (mesma curva do draft: power3.out / power2.inOut). zoompan com x/y que mantem o ponto (fx, fy) parado na tela.
    for b in tl["broll"]:
        if b.get("cena", {}).get("modelo") != "zoom_foco" or b["inicio"] + b["duracao"] <= t0 or b["inicio"] >= t1:
            continue
        i, d, r = b["inicio"], b["duracao"], b.get("rosto") or {}
        z1, fx, fy = float(b["cena"].get("zoom", 1.25)) - 1, r.get("fx", 0.5), r.get("fy", 0.35)
        x = f"(on/30)"
        k_in = f"(1-pow(1-min({x}/0.45,1),3))"
        u = f"min(max(({x}-{d - 0.35:.3f})/0.35,0),1)"
        k_out = f"if(lt({u},0.5),2*{u}*{u},1-pow(-2*{u}+2,2)/2)"
        zexp = f"1+{z1:.3f}*{k_in}*(1-{k_out})"
        entradas += ["-threads", "2"] + seek(i) + ["-i", video]
        partes.append(f"[{n_ent}:v]{fmt_base},trim=start={i}:end={i + d},setpts=PTS-STARTPTS,"
                      f"zoompan=z='{zexp}':x='(iw-iw/zoom)*{fx:.4f}':y='(ih-ih/zoom)*{fy:.4f}':d=1:s={w}x{h}:fps=30,"
                      f"setpts=PTS-STARTPTS+{i}/TB[z{n_ent}]")
        partes.append(f"{ultimo}[z{n_ent}]overlay=eof_action=pass:format=auto[oz{n_ent}]")
        ultimo = f"[oz{n_ent}]"
        n_ent += 1
    for k, (b, arq) in enumerate(clipes):
        i, d, f = b["inicio"], b["duracao"], a.fade
        ext = estende.get(b["id"], 0)  # a proxima cena entra pela faixa: esta fica parada no ultimo quadro, sem fade de saida
        ant = antecipa.get(b["id"], 0)  # intervalo curto antes desta cena: o 1o quadro cobre o intervalo (sem camera na emenda)
        if i + d + ext <= t0 or i - ant >= t1:
            continue  # --teste: cena fora do trecho
        entradas += ["-threads", "2", "-itsoffset", "%.6f" % (i - ant), "-i", arq]
        f_in = f"fade=t=in:st=0:d={f}:alpha=1," if b["id"] not in entra and b["id"] not in seca_in else ""
        f_in = (f"tpad=start_mode=clone:start_duration={ant}," if ant else "") + f_in
        f_out = (f"tpad=stop_mode=clone:stop_duration={ext}," if ext else "" if b["id"] in seca_out else f"fade=t=out:st={d - f}:d={f}:alpha=1,")
        # setpts=PTS-STARTPTS desfaz o -itsoffset (clipes comecam em 0): os fades usam o tempo do clipe, como antes
        partes.append(f"[{n_ent}:v]setpts=PTS-STARTPTS,scale={w}:{h},format=yuva420p,{f_in}{f_out}setpts=PTS+{i - ant}/TB[c{k}]")
        n_ent += 1
        partes.append(f"{ultimo}[c{k}]overlay=eof_action=pass:format=auto[o{k}]")
        ultimo = f"[o{k}]"
        g = geometria_cam(b)
        if not g:
            continue
        # webcam do mesmo trecho, entrada propria com seek (PTS absoluto), mesmo fade da cena
        atraso = 0.3 if b["id"] in entra else 0  # entrada com faixa: a webcam aparece depois que a faixa passa
        fades = ("format=yuva420p" + (f",fade=t=in:st={i + atraso}:d={f}:alpha=1" if b["id"] not in seca_in or atraso else "")
                 + (f",fade=t=out:st={i + d - f}:d={f}:alpha=1" if not ext and b["id"] not in seca_out else ""))
        entradas += ["-threads", "2"] + seek(i - ant) + ["-i", video]
        src = f"[{n_ent}:v]{fmt_base},trim=start={i - ant}:end={i + d + ext}"
        n_ent += 1
        if b["layout"] in ("split", "split_dir"):
            partes.append(f"{src},crop={g['w']}:{h}:{x_recorte_split(pasta, rosto=b.get('rosto'))}:0,{fades}[w{k}]")
            pos = f"{g['x']}:0"
        else:
            # mascara de cantos arredondados: uma entrada por cena, so na janela dela
            arq_m = mascara_arredondada(os.path.join(tempfile.gettempdir(), "mascara_%dx%d_r%d.png" % (g["w"], g["h"], g["raio"])),
                                        g["w"], g["h"], g["raio"])
            entradas += ["-loop", "1", "-framerate", "30", "-t", "%.6f" % (d + ext + ant + 2)] + seek(i - ant)[2:] + ["-i", arq_m]
            iw, ih = g["w"] - 2 * g["borda"], g["h"] - 2 * g["borda"]
            partes.append(f"{src},scale={iw}:{ih}:force_original_aspect_ratio=increase,crop={iw}:{ih},"
                          f"pad={g['w']}:{g['h']}:{g['borda']}:{g['borda']}:{g['cor']},format=yuva420p[p{k}]")
            partes.append(f"[{n_ent}:v]format=gray[m{k}]")
            partes.append(f"[p{k}][m{k}]alphamerge,{fades}[w{k}]")
            n_ent += 1
            if g.get("desliza"):  # cartao_cam: entra deslizando (mesmo ease cubico do cenas.js e do draft)
                pos = f"x='{g['x']}+({g['desliza']})*pow(1-clip((t-{i})/{g['dur']},0,1),3)':y={g['y']}"
            else:
                pos = f"{g['x']}:{g['y']}"
        partes.append(f"{ultimo}[w{k}]overlay={pos}:eof_action=pass:shortest=0:format=auto[o{k}w]")
        ultimo = f"[o{k}w]"
    if a.teste:
        partes.append(f"{ultimo}format=yuv420p,trim=start={t0}:end={t1},setpts=PTS-STARTPTS[v]")
        partes.append(f"[1:a]atrim=start={t0}:end={t1},asetpts=PTS-STARTPTS[a]")
    else:
        partes.append(f"{ultimo}format=yuv420p[v]")

    cmd = ["ffmpeg", "-nostdin", "-y", "-v", "error", "-stats"]
    cmd += entradas + ["-filter_complex", ";".join(partes), "-map", "[v]", "-map", "[a]" if a.teste else "1:a",
            "-c:v", "libx264", "-profile:v", "high", "-preset", "slow", "-b:v", a.bitrate, "-maxrate", "30M", "-bufsize", "60M",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-r", "30",
            "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-shortest"]
    if a.teste:
        cmd += ["-t", str(a.teste[1])]
    cmd += [saida]
    subprocess.run(cmd, check=True)
    print("ok:", saida)

if __name__ == "__main__":
    main()
