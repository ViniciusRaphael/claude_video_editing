# Uso: python aplicar_cortes_aprovados.py <pasta_do_projeto> <cortes_aprovados.json> [--lote 2]
# Aplica SO os cortes de conteudo aprovados pelo Vinicius (sugeridos pelo feedback-retencao e validados por
# validar_cortes_sugeridos.py). Formato: [{"inicio": s, "fim": s, "motivo": "..."}] na linha do tempo ja sem silencios.
#   - os tempos sao alinhados a quadros (30 fps) para video e audio ficarem sincronizados
#   - corta video/<nome>.mp4 (webcam+audio), video/tela.mp4, video/video_mudo.mp4, audio_voz/voz_original.m4a,
#     audio_voz/voz_tratada.wav/.m4a
#   - remapeia legenda/transcricao.json, todos os .srt de legenda/ e video/capitulos.json; refaz transcricao_compacta.txt
#   - tambem corta video/video_zoom.mp4 se existir; cada video e completado (tpad) ate a duracao do audio
#   - --lote N: segundo lote de cortes na linha ja cortada (guarda em antes_cortes_N/ e soma em cortes_conteudo.json)
#   - as versoes anteriores vao para <pasta>/antes_cortes/ (mesmos caminhos relativos); grava video/cortes_conteudo.json
# Rode ANTES do face zoom, do B-roll e da musica. Nao mexe em video/original/ nem em video/lado_a_lado.mp4.
import json, os, re, shutil, subprocess, sys

FPS = 30
AQUI = os.path.dirname(os.path.abspath(__file__))
COMPACTAR = os.path.join(os.path.dirname(AQUI), "scripts_estudio", "compactar_transcricao.py")

def dur(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", arq],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())

def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__ or "uso: aplicar_cortes_aprovados.py <projeto> <cortes.json>")
    p = os.path.abspath(sys.argv[1]); nome = os.path.basename(p)
    lote = sys.argv[sys.argv.index("--lote") + 1] if "--lote" in sys.argv else ""
    cortes = sorted(json.load(open(sys.argv[2], encoding="utf-8")), key=lambda c: c["inicio"])
    for c in cortes:
        c["inicio"] = round(round(c["inicio"] * FPS) / FPS, 4); c["fim"] = round(round(c["fim"] * FPS) / FPS, 4)
    bak = os.path.join(p, "antes_cortes" + ("_" + lote if lote else ""))
    if os.path.isdir(bak):
        sys.exit("Ja existe %s: cortes ja aplicados? Confira antes de rodar de novo." % bak)

    def mapa(t):
        d = 0.0
        for c in cortes:
            if t >= c["fim"]: d += c["fim"] - c["inicio"]
            elif t > c["inicio"]: return c["inicio"] - d
        return t - d
    def dentro(t0, t1):  # intervalo totalmente dentro de um corte
        return any(t0 >= c["inicio"] - 1e-3 and t1 <= c["fim"] + 1e-3 for c in cortes)

    expr = "+".join("gte(t,%.4f)*lt(t,%.4f)" % (c["inicio"] - 0.001, c["fim"] - 0.001) for c in cortes)
    vsel = "select='not(%s)',setpts=N/FRAME_RATE/TB" % expr
    asel = "aselect='not(%s)',asetpts=N/SR/TB" % expr
    venc = ["-c:v", "libx264", "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]

    def guardar(rel):
        src = os.path.join(p, rel); dst = os.path.join(bak, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.move(src, dst); return dst, src
    def ff(*args):
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", *args], check=True, stdin=subprocess.DEVNULL)

    feitos = []
    for rel, kind in [("video/%s.mp4" % nome, "va"), ("video/tela.mp4", "v"), ("video/video_mudo.mp4", "v"), ("video/video_zoom.mp4", "v"),
                      ("audio_voz/voz_original.m4a", "a"), ("audio_voz/voz_tratada.wav", "wav"), ("audio_voz/voz_tratada.m4a", "a")]:
        if not os.path.isfile(os.path.join(p, rel)): continue
        src, dst = guardar(rel)
        if kind == "va": ff("-i", src, "-vf", vsel, "-af", asel, *venc, "-c:a", "aac", "-b:a", "192k", dst)
        elif kind == "v": ff("-i", src, "-vf", vsel, "-an", *venc, dst)
        elif kind == "wav": ff("-i", src, "-af", asel, "-c:a", "pcm_f32le", dst)
        else: ff("-i", src, "-af", asel, "-c:a", "aac", "-b:a", "320k", dst)
        feitos.append((rel, dst))
    ref = os.path.join(p, "audio_voz", "voz_tratada.m4a")
    if os.path.isfile(ref):
        da = dur(ref)
        for rel, dst in feitos:
            if rel.startswith("video/"):
                falta = int(round((da - dur(dst)) * FPS))
                if falta > 0:
                    tmp = dst[:-4] + "_pad.mp4"
                    ff("-i", dst, "-vf", "tpad=stop_mode=clone:stop=%d" % falta, *(["-c:a", "copy"] if rel.endswith(nome + ".mp4") else ["-an"]), *venc, tmp)
                    os.replace(tmp, dst)
    feitos = [(rel, round(dur(dst), 3)) for rel, dst in feitos]

    # transcricao.json
    tj = os.path.join(p, "legenda", "transcricao.json")
    if os.path.isfile(tj):
        src, _ = guardar("legenda/transcricao.json")
        t = json.load(open(src, encoding="utf-8")); segs = []
        for s in t["segments"]:
            ws = [w for w in s.get("words", []) if not dentro(w["start"], w["end"])]
            if s.get("words") and not ws: continue
            if not s.get("words") and dentro(s["start"], s["end"]): continue
            for w in ws: w["start"], w["end"] = round(mapa(w["start"]), 3), round(mapa(w["end"]), 3)
            if ws and len(ws) != len(s["words"]): s["text"] = "".join(w["word"] for w in ws)
            s["words"] = ws
            s["start"], s["end"] = (ws[0]["start"], ws[-1]["end"]) if ws else (round(mapa(s["start"]), 3), round(mapa(s["end"]), 3))
            segs.append(s)
        for i, s in enumerate(segs): s["id"] = i
        t["segments"] = segs; t["text"] = "".join(s["text"] for s in segs)
        t["duration"] = round(mapa(t.get("duration", segs[-1]["end"])), 3)
        json.dump(t, open(tj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # .srt
    def ts(x):
        ms = int(round(x * 1000)); return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)
    def sec(x):
        h, m, r = x.strip().split(":"); a, b = r.split(","); return int(h) * 3600 + int(m) * 60 + int(a) + int(b) / 1000
    avisos = []
    for f in sorted(os.listdir(os.path.join(p, "legenda"))):
        if not f.endswith(".srt"): continue
        src, dst = guardar("legenda/" + f); out = []
        for b in open(src, encoding="utf-8").read().strip().split("\n\n"):
            l = b.strip().split("\n")
            if len(l) < 3: continue
            i0, i1 = [sec(x) for x in l[1].split("-->")]
            if dentro(i0, i1): continue
            if any(i0 < c["inicio"] < i1 or i0 < c["fim"] < i1 for c in cortes): avisos.append("%s: bloco %s cruza um corte" % (f, l[0]))
            out.append((mapa(i0), mapa(i1), l[2:]))
        with open(dst, "w", encoding="utf-8") as fo:
            for n, (a, b, tx) in enumerate(out, 1): fo.write("%d\n%s --> %s\n%s\n\n" % (n, ts(a), ts(b), "\n".join(tx)))

    # capitulos
    cj = os.path.join(p, "video", "capitulos.json")
    if os.path.isfile(cj):
        src, _ = guardar("video/capitulos.json"); caps = json.load(open(src, encoding="utf-8")); novos = []
        for c in caps:
            m_, s_ = c["tempo"].split(":"); t0 = mapa(int(m_) * 60 + int(s_)); c = dict(c)
            c["tempo"] = "00:00" if not novos else "%02d:%02d" % (int(t0) // 60, int(t0) % 60); novos.append(c)
        json.dump(novos, open(cj, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    tc = os.path.join(p, "legenda", "transcricao_compacta.txt")
    if os.path.isfile(tc): guardar("legenda/transcricao_compacta.txt")
    subprocess.run([sys.executable, COMPACTAR, p], check=True)

    total = sum(c["fim"] - c["inicio"] for c in cortes)
    cc = os.path.join(p, "video", "cortes_conteudo.json")
    reg = json.load(open(cc, encoding="utf-8")) if lote and os.path.isfile(cc) else {"lotes": []}
    if "lotes" not in reg: reg = {"lotes": [reg]}
    reg["lotes"].append({"lote": lote or "1", "cortes": cortes, "removido_s": round(total, 3), "arquivos": dict(feitos), "avisos": avisos})
    json.dump(reg, open(cc, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("removido %.2f s em %d cortes" % (total, len(cortes)))
    for rel, d in feitos: print("  %s: %.3f s" % (rel, d))
    for a in avisos: print("AVISO", a)

if __name__ == "__main__":
    main()
