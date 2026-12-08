// Uso: node gerar_thumbnails.mjs
// Gera 3 opcoes de thumbnail (1280x720, JPG abaixo de 2 MB) a partir de um quadro do video, na identidade do canal.
import { createRequire } from "node:module";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const RAIZ = path.resolve(AQUI, "..", "..", "..");
const { Resvg } = createRequire(path.join(RAIZ, "render", "package.json"))("@resvg/resvg-js");

const quadro = path.join(AQUI, "frame_base.jpg");
if (!fs.existsSync(quadro)) {
  const r = spawnSync("ffmpeg", ["-nostdin", "-y", "-v", "error", "-ss", "8", "-i", path.join(AQUI, "..", "..", "video", "video_mudo.mp4"),
    "-frames:v", "1", "-vf", "scale=1280:720", "-q:v", "2", quadro], { stdio: "inherit" });
  if (r.status !== 0) throw new Error("nao foi possivel extrair o quadro base");
}
const foto = "data:image/jpeg;base64," + fs.readFileSync(quadro).toString("base64");
const fontes = ["Medium", "Bold", "ExtraBold"].map((p) => path.join(RAIZ, "recursos", "font_roboto", `Roboto-${p}.ttf`));

const AREIA = "#D9B08C", ESCURO = "#2C3531", TEAL = "#116466", CLARO = "#F4F8F4";
const opcoes = [
  { id: "A_processo_seletivo", chip: "ÁREA DE DADOS", l1: "PROCESSO", l2: "SELETIVO", tam: 128, sub: "as 3 etapas na prática" },
  { id: "B_sql_python_case", chip: "ENTREVISTA TÉCNICA", l1: "SQL, PYTHON", l2: "E CASE", tam: 104, sub: "o que esperar" },
  { id: "C_experiencia", chip: "MINHA EXPERIÊNCIA", l1: "8 A 9", l2: "ENTREVISTAS", tam: 96, sub: "em 2 anos e meio" },
];

function svg(o) {
  const chipW = o.chip.length * 21 + 56;
  return `<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 1280 720" width="1280" height="720">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="${ESCURO}" stop-opacity="1"/><stop offset="0.375" stop-color="${ESCURO}" stop-opacity="1"/><stop offset="0.6" stop-color="${ESCURO}" stop-opacity="0.92"/><stop offset="0.85" stop-color="${ESCURO}" stop-opacity="0.5"/><stop offset="1" stop-color="${ESCURO}" stop-opacity="0"/></linearGradient></defs>
<rect width="1280" height="720" fill="${ESCURO}"/>
<image x="300" y="0" width="1280" height="720" xlink:href="${foto}"/>
<rect x="0" y="0" width="880" height="720" fill="url(#g)"/>
<rect x="0" y="0" width="1280" height="12" fill="${AREIA}"/>
<rect x="64" y="230" width="10" height="320" rx="5" fill="${AREIA}"/>
<g><rect x="96" y="96" width="${chipW}" height="60" rx="30" fill="${TEAL}"/>
<text x="${96 + chipW / 2}" y="137" text-anchor="middle" font-family="Roboto" font-size="32" font-weight="700" fill="#FFFFFF">${o.chip}</text></g>
<text x="96" y="${290 + o.tam * 0.3}" font-family="Roboto" font-size="${o.tam}" font-weight="800" fill="#FFFFFF">${o.l1}</text>
<text x="96" y="${290 + o.tam * 1.3}" font-family="Roboto" font-size="${o.tam}" font-weight="800" fill="${AREIA}">${o.l2}</text>
<text x="100" y="${290 + o.tam * 1.3 + 78}" font-family="Roboto" font-size="46" font-weight="500" fill="${CLARO}">${o.sub}</text>
</svg>`;
}

for (const o of opcoes) {
  const png = new Resvg(svg(o), { font: { fontFiles: fontes, loadSystemFonts: false, defaultFontFamily: "Roboto" } }).render().asPng();
  const tmp = path.join(AQUI, `thumb_${o.id}.png`), jpg = path.join(AQUI, "..", `thumbnail_${o.id}.jpg`);
  fs.writeFileSync(tmp, png);
  const r = spawnSync("ffmpeg", ["-nostdin", "-y", "-v", "error", "-i", tmp, "-q:v", "2", jpg], { stdio: "inherit" });
  fs.unlinkSync(tmp);
  if (r.status !== 0) throw new Error("falha ao converter " + o.id);
  console.log(path.basename(jpg), (fs.statSync(jpg).size / 1024).toFixed(0) + " KB");
}
