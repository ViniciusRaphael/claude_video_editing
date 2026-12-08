// Uso: node exemplo_cena.mjs <projeto> <id_da_cena> <saida.png> [segundos_dentro_da_cena]
// Opcional: --tema=claro|escuro e --paleta=circuito (sobrepoem os campos da cena so neste quadro).
// Paleta: padrao B (claro) e C (escuro); "paleta": "circuito" na cena ou no timeline usa a Paleta A. <projeto> pode ser caminho absoluto.
// Salva um quadro 1920x1080 de uma cena do timeline.json (sem esperar o render dos clipes).
// Sem o 4o argumento, usa o fim da cena (todas as linhas ja apareceram). Serve para guardar exemplos aprovados
// em recursos/identidade/layout/exemplos_broll/.
import { Resvg } from "@resvg/resvg-js";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const RAIZ = path.resolve(AQUI, "..");
const flags = Object.fromEntries(process.argv.slice(2).filter((a) => a.startsWith("--")).map((a) => a.slice(2).split("=")));
const [projeto, id, saida, dentro] = process.argv.slice(2).filter((a) => !a.startsWith("--"));
if (!projeto || !id || !saida) { console.error("Uso: node exemplo_cena.mjs <projeto> <id> <saida.png> [segundos]"); process.exit(1); }

const pasta = path.resolve(RAIZ, projeto);
const timeline = JSON.parse(fs.readFileSync(path.join(pasta, "timeline.json"), "utf-8"));
const janelas = JSON.parse(fs.readFileSync(path.join(pasta, timeline.palavras), "utf-8"));
const palavras = janelas.flatMap((j) => j.palavras).sort((a, b) => a.t - b.t);
const item = timeline.broll.find((b) => b.id === id);
if (!item) { console.error("Cena nao encontrada: " + id); process.exit(1); }

if (flags.tema) item.cena.tema = flags.tema;
if (flags.paleta) item.cena.paleta = flags.paleta;
globalThis.window = globalThis;
globalThis.__SEM_FADE = true;
vm.runInThisContext(fs.readFileSync(path.join(RAIZ, "viewer", "cenas.js"), "utf-8"));

/* Identidade (desde 22/10/2026): Inter para texto e Cascadia Code para codigo, carregadas por caminho relativo ao projeto. */
const pastaFontes = path.join(RAIZ, "recursos", "fonts_identidade");
const fontes = ["Inter-Regular", "Inter-Medium", "Inter-SemiBold", "Inter-Bold", "Inter-ExtraBold", "Inter-Black", "CascadiaCode"]
  .map((f) => path.join(pastaFontes, `${f}.ttf`)).filter((f) => fs.existsSync(f));
if (!fontes.some((f) => f.includes("Inter"))) throw new Error("Fonte Inter nao encontrada em " + pastaFontes);

const t = item.inicio + (dentro !== undefined ? parseFloat(dentro) : item.duracao - 0.2);
const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" width="1920" height="1080">${window.Cenas.render(item, t, palavras, timeline.paleta)}</svg>`;
const png = new Resvg(svg, { font: { fontFiles: fontes, loadSystemFonts: false, defaultFontFamily: "Inter" } }).render().asPng();
fs.mkdirSync(path.dirname(path.resolve(saida)), { recursive: true });
fs.writeFileSync(saida, png);
console.log(`${id} em ${(t - item.inicio).toFixed(1)} s -> ${saida}`);
