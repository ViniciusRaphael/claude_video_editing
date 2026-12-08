"""Checa variedade e legibilidade do B-roll (padroes/18 e 19). Uso: python checar_variedade.py <projeto> [--sem-render]

Falha (codigo 1) se:
  - o mesmo cena.modelo aparece mais de 2x no video (video Pexels: ate 4x);
  - o mesmo par layout+modelo se repete (exceto video Pexels);
  - duas cenas seguidas tem o mesmo modelo ou o mesmo layout (layout efetivo: cheio, split, split_dir, pip, cartao_cam,
    transparente (texto_lateral, fundo transparente, sobreposicao e sobreposicoes interativas), pexels, 3d);
  - cena cheia com conteudo ralo: comparacao com <= 1 item por lado, icones < 3, lista_check < 3, linha_tempo < 3 marcos,
    dataviz < 3 itens, contador sozinho > 4 s;
  - cena transparente desenha na faixa da legenda (so com legenda.queimar = true): renderiza 5 quadros de cada uma com o motor
    viewer/cenas.js e conta pixels com alfa > 25% abaixo do topo da faixa (--sem-render pula esta checagem).
Aviso (nao falha): callout / zoom_foco em cena com troca de camera (rosto_cenas.py), quando a ancora pode ficar no plano errado.
"""
import json, os, subprocess, sys, tempfile
from collections import Counter

AQUI = os.path.dirname(os.path.abspath(__file__))
VT = os.path.abspath(os.path.join(AQUI, "..", ".."))  # .../vinicius_tec
sys.path.insert(0, os.path.join(VT, "recursos", "scripts_tratamento_video"))
from layout_webcam import INTERATIVOS, anotar, centro_rosto, posicoes_transparentes, transparente  # noqa: E402

LIMITE = {"video": 4}
PIXELS_MAX = 400  # halo/sombra residual tolerado na faixa


def layout_ef(b):
    if transparente(b):
        return "transparente"
    if b["cena"].get("modelo") == "video":
        return "pexels"
    if str(b.get("clipe", "")).endswith("_3d.mp4"):
        return "3d"
    return b.get("layout") or "cheio"


def ralo(b):
    c, m = b["cena"], b["cena"].get("modelo")
    if m == "comparacao" and min(len((c.get("esquerda") or {}).get("itens") or []), len((c.get("direita") or {}).get("itens") or [])) <= 1:
        return "comparacao com <= 1 item por lado"
    if m == "icones" and len(c.get("itens") or []) < 3:
        return "icones < 3"
    if m == "lista_check" and len(c.get("itens") or []) < 3:
        return "lista_check < 3 itens"
    if m == "linha_tempo" and len(c.get("marcos") or []) < 3:
        return "linha_tempo < 3 marcos"
    if m == "dataviz" and len(c.get("itens") or []) < 3:
        return "dataviz < 3 itens"
    if m == "contador" and b["duracao"] > 4:
        return "contador sozinho por %.1f s (> 4 s)" % b["duracao"]
    return None


JS = r"""
import fs from "node:fs"; import vm from "node:vm"; import { createRequire } from "node:module";
const [vt, dadosArq] = process.argv.slice(2);
const { Resvg } = createRequire(vt + "/render/package.json")("@resvg/resvg-js");
const d = JSON.parse(fs.readFileSync(dadosArq, "utf-8"));
globalThis.window = globalThis; globalThis.__SEM_FADE = true; globalThis.__FX = d.fx;
vm.runInThisContext(fs.readFileSync(vt + "/viewer/cenas.js", "utf-8"));
const fontes = ["Inter-Regular", "Inter-Medium", "Inter-SemiBold", "Inter-Bold", "Inter-ExtraBold", "Inter-Black", "CascadiaCode"].map((f) => vt + "/recursos/fonts_identidade/" + f + ".ttf").filter((f) => fs.existsSync(f));
const res = {};
for (const it of d.itens) {
  let pior = 0, tPior = 0;
  for (let k = 0; k < 5; k++) {
    const t = it.inicio + 0.3 + (k / 4) * Math.max(0, it.duracao - 0.7);
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" width="1920" height="1080">${window.Cenas.render(it, t, d.palavras, d.paleta)}</svg>`;
    const px = new Resvg(svg, { font: { fontFiles: fontes, loadSystemFonts: false, defaultFontFamily: "Inter" } }).render().pixels;
    let n = 0;
    for (let y = it.leg_y; y < 1080; y++) for (let x = 0; x < 1920; x++) if (px[(y * 1920 + x) * 4 + 3] > 64) n++;
    if (n > pior) { pior = n; tPior = t; }
  }
  res[it.id] = [pior, tPior];
}
console.log(JSON.stringify(res));
"""


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    p = os.path.abspath(args[0])
    tl = json.load(open(os.path.join(p, "timeline.json"), encoding="utf-8"))
    itens = sorted(tl["broll"], key=lambda b: b["inicio"])
    falhas, avisos = [], []

    cont = Counter(b["cena"].get("modelo") for b in itens)
    demais = ["%s %dx" % (m, n) for m, n in cont.most_common() if n > LIMITE.get(m, 2)]
    if demais:
        falhas.append("modelo acima do limite (2x; video 4x): " + ", ".join(demais))
    pares = Counter((layout_ef(b), b["cena"].get("modelo")) for b in itens if b["cena"].get("modelo") != "video")
    rep = ["%s+%s %dx" % (l, m, n) for (l, m), n in pares.most_common() if n > 1]
    if rep:
        falhas.append("par layout+modelo repetido: " + ", ".join(rep))
    seg_m = ["%s>%s (%s)" % (a["id"], b["id"], a["cena"].get("modelo")) for a, b in zip(itens, itens[1:]) if a["cena"].get("modelo") == b["cena"].get("modelo")]
    seg_l = ["%s>%s (%s)" % (a["id"], b["id"], layout_ef(a)) for a, b in zip(itens, itens[1:]) if layout_ef(a) == layout_ef(b)]
    if seg_m:
        falhas.append("mesmo modelo em seguida: " + ", ".join(seg_m))
    if seg_l:
        falhas.append("mesmo layout em seguida: " + ", ".join(seg_l))
    ralas = ["%s %s" % (b["id"], ralo(b)) for b in itens if not transparente(b) and ralo(b)]
    if ralas:
        falhas.append("cena cheia com conteudo ralo: " + "; ".join(ralas))

    leg = tl.get("legenda") if isinstance(tl.get("legenda"), dict) else {}
    transp = [b for b in itens if transparente(b)]
    if transp and (leg.get("queimar") is True or any(b["cena"].get("modelo") in INTERATIVOS for b in transp)):
        anotar(p, tl)  # rosto por cena e topo da legenda (copia em memoria; o timeline.json nao e gravado)
        for b in transp:
            r = b.get("rosto") or {}
            if b["cena"].get("modelo") in ("callout", "zoom_foco") and r.get("trocas"):
                avisos.append("%s (%s) tem %d troca(s) de camera: prefira um plano so" % (b["id"], b["cena"]["modelo"], r["trocas"]))
    if transp and leg.get("queimar") is True and "--sem-render" not in sys.argv:
        pos = posicoes_transparentes(tl)
        for b in transp:
            if b["id"] in pos:
                b["pos"] = pos[b["id"]]
        ws = json.load(open(os.path.join(p, tl["palavras"]), encoding="utf-8"))
        palavras = sorted((w for j in ws for w in j["palavras"]), key=lambda w: w["t"])
        dados = dict(itens=transp, palavras=palavras, paleta=tl.get("paleta"), fx=centro_rosto(p))
        with tempfile.TemporaryDirectory() as tmp:
            arq_d, arq_js = os.path.join(tmp, "d.json"), os.path.join(tmp, "faixa.mjs")
            json.dump(dados, open(arq_d, "w", encoding="utf-8"), ensure_ascii=False)
            open(arq_js, "w", encoding="utf-8").write(JS)
            out = subprocess.run(["node", arq_js, VT.replace("\\", "/"), arq_d], capture_output=True, text=True, encoding="utf-8")
        if out.returncode:
            falhas.append("render da checagem da legenda falhou: " + (out.stderr.strip().splitlines() or ["?"])[-1])
        else:
            for i, (n, t) in json.loads(out.stdout.strip().splitlines()[-1]).items():
                if n > PIXELS_MAX:
                    falhas.append("%s transparente invade a faixa da legenda (%d px em %.1f s)" % (i, n, t))

    print("%d cenas | modelos: %s" % (len(itens), ", ".join("%s %d" % kv for kv in cont.most_common())))
    for f in falhas:
        print("FALHA", f)
    for a in avisos:
        print("aviso", a)
    print("OK" if not falhas else "%d falha(s)" % len(falhas))
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
