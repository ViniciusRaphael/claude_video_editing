// Uso: node renderizar_cenas.mjs <projeto> [ids...] [--forcar] [--so-registrar] [--listar] [--jobs N] [--saida <pasta>]
// Cache por hash: so renderiza cenas cujo conteudo mudou (cena, duracao, inicio, paleta, palavras.json,
// viewer/cenas.js (por modelo: so o trecho do modelo da cena e a parte comum), VERSAO_VISUAL e as fontes). Cache em <projeto>/broll_revisao/v3/.cache_render.json.
//   --forcar        ignora o cache e renderiza tudo o que foi pedido
//   --so-registrar  nao renderiza; grava no cache o hash atual dos clipes que ja existem
//   --listar        mostra o que renderizaria e o que vem do cache, sem renderizar
//   --jobs N        cenas renderizadas ao mesmo tempo (worker_threads; padrao 5; 1 = em serie)
//   --saida <pasta> grava os clipes (e o cache) nessa pasta em vez de <projeto>/broll_revisao/v3/clipes (testes)
// VERSAO_VISUAL (constante abaixo): entra no hash global no lugar do conteudo deste script. Incremente SO quando uma
//   mudanca aqui alterar a imagem/codificacao dos clipes (codec, parametros do ffmpeg, fontes, SVG base). Otimizacao,
//   log, opcoes e paralelismo nao mudam pixel: nao incremente (senao todas as cenas de todos os projetos re-renderizam).
// Velocidade (29/11/2026, saida identica pixel a pixel ao caminho PNG antigo): quadro com SVG igual ao anterior reusa o
//   buffer sem chamar o Resvg; o ffmpeg recebe RGBA cru (img.pixels desmultiplicado com o mesmo arredondamento do
//   asPng do resvg) em vez de PNG; varias cenas em paralelo (--jobs). O cache so e gravado na thread principal.
// Paleta: padrao B (claro) e C (escuro); "paleta": "circuito" na cena ou no timeline usa a Paleta A; "gradiente" = Paleta D.
// Clipes com alfa (.mov ProRes 4444): sobreposicao, layout texto_lateral e cenas que entram com a transicao "faixa" (29/11/2026).
// Renderiza cada cena animada do timeline.json em um clipe MP4 (1920x1080, 30 fps) em
// <projeto>/broll_revisao/v3/clipes/. Os clipes saem sem fade: o fade e aplicado na montagem final.
import { Resvg } from "@resvg/resvg-js";
import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import crypto from "node:crypto";
import os from "node:os";
import { fileURLToPath } from "node:url";
import { Worker, isMainThread, parentPort, workerData } from "node:worker_threads";

const VERSAO_VISUAL = 1;

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const RAIZ = path.resolve(AQUI, "..");
const argv = isMainThread ? process.argv.slice(2) : workerData.argv;
const projeto = argv[0] || "_modelo";
const args = argv.slice(1);
const valorOpcao = (nome) => { const i = args.indexOf(nome); return i >= 0 ? args[i + 1] : undefined; };
const FORCAR = args.includes("--forcar");
const SO_REGISTRAR = args.includes("--so-registrar");
const LISTAR = args.includes("--listar");
const JOBS = Math.max(1, Number(valorOpcao("--jobs")) || 5);
const SAIDA_OPCAO = valorOpcao("--saida");
const filtro = args.filter((a, i) => !a.startsWith("--") && !["--jobs", "--saida"].includes(args[i - 1]));
const pasta = path.resolve(RAIZ, projeto);
const FPS = 30;
const LARGURA = 1920, ALTURA = 1080;

const timeline = JSON.parse(fs.readFileSync(path.join(pasta, "timeline.json"), "utf-8"));
const janelas = JSON.parse(fs.readFileSync(path.join(pasta, timeline.palavras), "utf-8"));
const palavras = janelas.flatMap((j) => j.palavras).sort((a, b) => a.t - b.t);

/* Rosto por cena e faixa da legenda (01/12/2026): o Python mede (recursos/scripts_tratamento_video/rosto_cenas.py, com cache em
   video/rostos_cenas.json) e devolve item.rosto / item.leg_y, os mesmos que o draft (gerar_hyperframes.py) e o export usam. */
const INTERATIVOS = ["callout", "balao_chat", "adesivo", "notificacoes", "citacao", "numero_gigante", "marcador", "zoom_foco"];
{
  const py = [path.resolve(RAIZ, "..", ".venv", "Scripts", "python.exe"), path.resolve(RAIZ, "..", ".venv", "bin", "python")].find((f) => fs.existsSync(f)) || "python";
  const cod = "import json,sys; sys.path.insert(0, sys.argv[1]); from layout_webcam import anotar; p=sys.argv[2]; " +
    "tl=json.load(open(p+'/timeline.json',encoding='utf-8')); anotar(p, tl); " +
    "print(json.dumps({b['id']: {k: b[k] for k in ('rosto','leg_y') if k in b} for b in tl['broll']}))";
  const r = spawnSync(py, ["-c", cod, path.join(RAIZ, "recursos", "scripts_tratamento_video"), pasta], { encoding: "utf-8", maxBuffer: 1 << 26 });
  const ultima = (x) => String(x || "").trim().split(/\r?\n/).pop();
  if (r.status !== 0) { if (isMainThread) console.error("aviso: rosto por cena nao medido (" + ultima(r.stderr || r.error) + ")"); }
  else { const m = JSON.parse(ultima(r.stdout)); for (const b of timeline.broll) Object.assign(b, m[b.id] || {}); }
}

globalThis.window = globalThis;
globalThis.__SEM_FADE = true;
/* Centro do rosto (fx de video/face_zoom_plano.json) para o layout texto_lateral (29/11/2026). */
let FX_ROSTO = 0.5;
try { FX_ROSTO = Number(JSON.parse(fs.readFileSync(path.join(pasta, "video", "face_zoom_plano.json"), "utf-8")).fx) || 0.5; } catch {}
globalThis.__FX = FX_ROSTO;
vm.runInThisContext(fs.readFileSync(path.join(RAIZ, "viewer", "cenas.js"), "utf-8"));

/* Identidade (desde 22/10/2026): Inter para texto e Cascadia Code para codigo, carregadas por caminho relativo ao projeto. */
const pastaFontes = path.join(RAIZ, "recursos", "fonts_identidade");
const fontes = ["Inter-Regular", "Inter-Medium", "Inter-SemiBold", "Inter-Bold", "Inter-ExtraBold", "Inter-Black", "CascadiaCode"]
  .map((f) => path.join(pastaFontes, `${f}.ttf`))
  .filter((f) => fs.existsSync(f));
if (!fontes.some((f) => f.includes("Inter"))) throw new Error("Fonte Inter nao encontrada em " + pastaFontes);

const saida = SAIDA_OPCAO ? path.resolve(SAIDA_OPCAO) : path.join(pasta, "broll_revisao", "v3", "clipes");
if (isMainThread) fs.mkdirSync(saida, { recursive: true });

/* Transicao "faixa" (29/11/2026): item.transicao = "faixa", ou timeline.transicao_fundo = "faixa" (automatica na troca de cena.fundo
   entre cenas animadas encostadas; "transicao": "corte" desliga). Mesma regra de transicoes() em layout_webcam.py. */
const transparente = (b) => b.layout === "texto_lateral" || !!(b.cena && b.cena.fundo === "transparente") || !!b.sobreposicao
  || !!(b.cena && INTERATIVOS.includes(b.cena.modelo));
const animada = (b) => b.cena && b.cena.modelo !== "video" && !String(b.clipe || "").endsWith("_3d.mp4");
function comFaixa(tl) {
  const itens = tl.broll.filter((b) => !transparente(b)).sort((a, b) => a.inicio - b.inicio);
  const auto = tl.transicao_fundo === "faixa" && tl.paleta === "gradiente", entra = new Set();
  let ant = null;
  for (const b of itens) {
    const folga = ant ? b.inicio - (ant.inicio + ant.duracao) : null, encosta = ant !== null && folga >= -0.05 && folga < 0.1;
    const autoOk = auto && b.transicao !== "corte" && encosta && animada(ant) && (ant.cena.fundo || "roxo") !== (b.cena.fundo || "roxo");
    if (animada(b) && (b.transicao === "faixa" || autoOk)) entra.add(b.id);
    ant = b;
  }
  return entra;
}
const ENTRA_FAIXA = comFaixa(timeline);
for (const b of timeline.broll) if (ENTRA_FAIXA.has(b.id) && b.transicao !== "faixa") b.transicao = "faixa";
/* Posicao do texto nas cenas transparentes (29/11/2026): item.pos ou alternancia (igual a posicoes_transparentes() em layout_webcam.py). */
const POS_CICLO = ["dir", "esq", "inf_dir", "sup_esq", "inf_esq", "sup_dir"];
const CAIXA_POS = { dir: [1320, 150, 540, 780], esq: [60, 150, 540, 780], sup: [140, 20, 1640, 200], inf: [140, 880, 1640, 190],
  sup_esq: [60, 40, 560, 520], sup_dir: [1300, 40, 560, 520], inf_esq: [60, 520, 560, 520], inf_dir: [1300, 520, 560, 520] };
const livre = (pos, r, ly) => { /* igual a _livre() em layout_webcam.py: fora do rosto medido e da faixa da legenda */
  const [x, y, w, h] = CAIXA_POS[pos];
  if (ly < 1080 && y + 120 > ly) return false;
  return !r || x + w < r.x0 * 1920 - 20 || x > r.x1 * 1920 + 20 || y + h < r.y0 * 1080 || y > r.y1 * 1080;
};
{
  let k = 0;
  timeline.broll.filter((b) => transparente(b) && b.cena.modelo !== "inscricao" && !INTERATIVOS.includes(b.cena.modelo)).sort((a, b) => a.inicio - b.inicio)
    .forEach((b) => {
      if (!b.pos) {
        let p = POS_CICLO[k % POS_CICLO.length];
        for (let j = 0; j < POS_CICLO.length; j++) { const q = POS_CICLO[(k + j) % POS_CICLO.length]; if (livre(q, b.rosto, b.leg_y || 1080)) { p = q; break; } }
        b.pos = p;
      }
      k++;
    });
}

/* Clipe com alfa (.mov ProRes 4444): sobreposicao, texto_lateral ou entrada com faixa (a frente da faixa e transparente). */
const comAlfa = (item) => transparente(item) || item.transicao === "faixa";
function nomeArquivo(item) {
  const limpo = item.nome.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^A-Za-z0-9]+/g, "_").replace(/^_|_$/g, "");
  return `${item.id}_${limpo}.${comAlfa(item) ? "mov" : "mp4"}`;
}

/* img.pixels do resvg e RGBA pre-multiplicado; o asPng desmultiplica com trunc(c / (a/255) + 0.5) em f64 (alfa 255 intacto).
   Tabela [a*256 + c] com a mesma conta (conferida contra o PNG decodificado pelo ffmpeg em todos os 32.896 pares c <= a). */
const DESMULT = new Uint8Array(65536);
for (let a = 1; a < 255; a++) for (let c = 0; c < 256; c++) DESMULT[a * 256 + c] = Math.min(255, Math.trunc(c / (a / 255) + 0.5));
for (let c = 0; c < 256; c++) DESMULT[255 * 256 + c] = c;
function desmultiplicar(px) {
  for (let i = 3; i < px.length; i += 4) {
    const a = px[i];
    if (a === 255) continue;
    const base = a << 8;
    px[i - 3] = DESMULT[base + px[i - 3]]; px[i - 2] = DESMULT[base + px[i - 2]]; px[i - 1] = DESMULT[base + px[i - 1]];
  }
  return px;
}

async function renderizar(item) {
  const arquivo = path.join(saida, nomeArquivo(item));
  const quadros = Math.round(item.duracao * FPS);
  const ff = spawn("ffmpeg", ["-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", `${LARGURA}x${ALTURA}`, "-framerate", String(FPS), "-i", "-",
    ...(comAlfa(item) ? ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-alpha_bits", "16"]
      : ["-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]), arquivo],
    { stdio: ["pipe", "inherit", "inherit"] });
  const terminou = new Promise((res, rej) => { ff.on("close", (c) => (c === 0 ? res() : rej(new Error("ffmpeg saiu com codigo " + c)))); });
  const opcoes = { font: { fontFiles: fontes, loadSystemFonts: false, defaultFontFamily: "Inter" } };
  let svgAnt = null, bufAnt = null, reusados = 0;
  for (let n = 0; n < quadros; n++) {
    const t = item.inicio + n / FPS;
    const interno = window.Cenas.render(item, t, palavras, timeline.paleta);
    let buf;
    if (interno === svgAnt) { buf = bufAnt; reusados++; }
    else {
      const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" width="1920" height="1080">${interno}</svg>`;
      const img = new Resvg(svg, opcoes).render();
      if (img.width !== LARGURA || img.height !== ALTURA) throw new Error(`quadro ${img.width}x${img.height} != ${LARGURA}x${ALTURA}`);
      buf = desmultiplicar(img.pixels);
      svgAnt = interno; bufAnt = buf;
    }
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once("drain", r));
  }
  ff.stdin.end();
  await terminou;
  return { arquivo, quadros, reusados };
}

/* ---- worker: recebe ids, renderiza, devolve o resultado (nao toca no cache) ---- */
if (!isMainThread) {
  parentPort.on("message", async (id) => {
    const item = timeline.broll.find((b) => b.id === id);
    try { parentPort.postMessage({ id, ok: true, ...(await renderizar(item)) }); }
    catch (e) { parentPort.postMessage({ id, ok: false, erro: String(e && e.stack || e) }); }
  });
} else {
  await principal();
}

async function principal() {
  /* ---- cache por hash ---- */
  const sha1 = (x) => crypto.createHash("sha1").update(x).digest("hex");
  const arqCache = SAIDA_OPCAO ? path.join(saida, ".cache_render.json") : path.join(pasta, "broll_revisao", "v3", ".cache_render.json");
  let cache = {};
  try { cache = JSON.parse(fs.readFileSync(arqCache, "utf-8")); } catch {}
  /* cenas.js e dividido em trechos por modelo: mudar um modelo so invalida as cenas desse modelo; mudar o resto (auxiliares, motor) invalida todas */
  const textoCenas = fs.readFileSync(path.join(RAIZ, "viewer", "cenas.js"), "utf-8");
  const trechosModelo = {};
  let comumCenas = textoCenas;
  const nomesModelo = ((textoCenas.match(/const MODELOS = \{([^}]*)\}/) || [, ""])[1]).split(",").map((x) => x.trim()).filter(Boolean);
  for (const nome of nomesModelo) {
    const ini = textoCenas.search(new RegExp("\n  function " + nome + "\\(item"));
    if (ini < 0) continue;
    const resto = textoCenas.slice(ini + 1);
    const m = resto.search(/\n  (function |\/\*|const MODELOS)/);
    const trecho = textoCenas.slice(ini, m < 0 ? textoCenas.length : ini + 1 + m);
    trechosModelo[nome] = trecho;
    comumCenas = comumCenas.replace(trecho, "");
  }
  const hashGlobal = sha1([
    fs.readFileSync(path.join(pasta, timeline.palavras)),
    Buffer.from(comumCenas),
    Buffer.from("VERSAO_VISUAL=" + VERSAO_VISUAL),
    ...fontes.map((f) => fs.readFileSync(f)),
  ].map((b) => sha1(b)).join("|"));
  function hashCena(item) {
    const { arquivo, ...resto } = item; // "arquivo" e metadado (null em cenas animadas), nao afeta a imagem
    const modelo = item.cena && item.cena.modelo;
    const fx = transparente(item) && item.cena.modelo !== "inscricao" ? FX_ROSTO : undefined; /* so as cenas sobre a webcam dependem do rosto */
    return sha1(JSON.stringify({ item: resto, paleta: timeline.paleta ?? null, g: hashGlobal, m: sha1(trechosModelo[modelo] || ""), fx }));
  }
  const salvarCache = () => fs.writeFileSync(arqCache, JSON.stringify(cache, null, 2));
  const clipeOk = (item) => { const a = path.join(saida, nomeArquivo(item)); return fs.existsSync(a) && fs.statSync(a).size > 0; };

  const itens = timeline.broll.filter((b) => animada(b) && (filtro.length === 0 || filtro.includes(b.id)));
  const t0 = Date.now();
  const seg = () => ((Date.now() - t0) / 1000).toFixed(0);
  let nRend = 0, nCache = 0, nErro = 0;

  if (SO_REGISTRAR) {
    for (const item of itens) {
      if (!clipeOk(item)) { console.log(`${item.id} sem clipe: nao registrado`); continue; }
      cache[item.id] = { hash: hashCena(item), arquivo: nomeArquivo(item), quando: new Date().toISOString() };
      nCache++;
    }
    salvarCache();
    console.log(`${nCache} clipes registrados no cache (nada renderizado)`);
    process.exit(0);
  }

  const fila = [];
  for (const item of itens) {
    const h = hashCena(item);
    const c = cache[item.id];
    const valido = !FORCAR && c && c.hash === h && c.arquivo === nomeArquivo(item) && clipeOk(item);
    if (valido) { nCache++; console.log(`${item.id} cache`); continue; }
    if (LISTAR) { nRend++; console.log(`${item.id} renderizar${FORCAR ? " (forcado)" : c ? " (mudou)" : " (sem cache)"}`); continue; }
    fila.push({ item, h });
  }

  if (fila.length) {
    const nWorkers = Math.min(JOBS, fila.length);
    console.log(`${fila.length} cena(s) a renderizar, ${nWorkers} em paralelo (${os.availableParallelism()} threads na CPU)`);
    const pendentes = new Map(fila.map((f) => [f.item.id, f]));
    let proxima = 0;
    await Promise.all(Array.from({ length: nWorkers }, () => new Promise((resolve, reject) => {
      const w = new Worker(fileURLToPath(import.meta.url), { workerData: { argv } });
      const despachar = () => { if (proxima < fila.length) w.postMessage(fila[proxima++].item.id); else w.terminate().then(() => resolve()); };
      w.on("message", (r) => {
        const { item, h } = pendentes.get(r.id);
        if (r.ok) {
          cache[item.id] = { hash: h, arquivo: path.basename(r.arquivo), quando: new Date().toISOString() };
          salvarCache();
          nRend++;
          console.log(`${item.id} ok: ${r.quadros} quadros (${r.reusados} reusados) -> ${path.relative(pasta, r.arquivo)} (${seg()} s)`);
        } else { nErro++; console.error(`${item.id} ERRO: ${r.erro}`); }
        despachar();
      });
      w.on("error", reject);
      despachar();
    })));
  }
  console.log(`${nRend} ${LISTAR ? "a renderizar" : "renderizadas"}, ${nCache} do cache${nErro ? `, ${nErro} com erro` : ""}, ${seg()} s`);
  if (nErro) process.exitCode = 1;
}
