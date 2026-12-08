/* Motor de cenas animadas de B-roll. Identidade desde 22/10/2026 (vinicius_tec/recursos/identidade/paleta.json):
   padrao = Paleta B Dados claros (tema 'claro') e Paleta C Terminal verde (tema 'escuro');
   segunda opcao = Paleta A Circuito, ativada por cena (cena.paleta = "circuito") ou por projeto (timeline.paleta = "circuito"),
   caso em que 'claro' e 'escuro' usam A clara e A escura. Nao misture paletas num video.
   Cada cena e uma funcao do tempo: Cenas.render(item, t, palavras, paletaDoProjeto) devolve o SVG (1920x1080) daquele instante.
   Os textos aparecem no momento em que sao ditos: "quando" e uma palavra da fala, procurada nos tempos por palavra.
   Temas: cena.tema = 'escuro' ou 'claro'. O valor antigo 'verde' e tratado como 'escuro' (alias).
   Linguagem visual: fundo chapado, alinhamento a esquerda com margem de 140 px, rotulo em caixa-alta (cor rot), titulo grande
   com UMA palavra em destaque, subtitulo cinza, conteudo em cartao com borda, pilulas de rodape so com borda na cor de destaque. */
(function () {
  const CL = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const prog = (t, t0, d) => CL((t - t0) / d);
  const out = (x) => 1 - Math.pow(1 - CL(x), 3);
  const back = (x) => { x = CL(x); const c = 1.70158; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
  const norm = (s) => String(s).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]/g, "");
  const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const FONTE = "Inter, 'Segoe UI', Arial, sans-serif";
  const MONO = "'Cascadia Code', Consolas, 'Courier New', monospace";

  /* Campos: rot = rotulo (verde-agua/verde/ciano); acento = serie principal, cursor, circulos; acento2 = palavra de destaque do titulo e
     pilulas; enfase = numero-chave; neutra = series secundarias; sobreNeutra = texto sobre barra neutra. Derivados fora do paleta.json:
     apagado, eixo, abaTexto, codComent, neutra (A). */
  const B = {
    bg: "#F8FAFC", texto: "#0F172A", suave: "#64748B", cartao: "#FFFFFF", borda: "#0D9488", rot: "#0D9488",
    acento: "#F97316", acento2: "#F97316", enfase: "#F97316", sobre: "#FFFFFF", sombra: true, flood: "#0F172A",
    neutra: "#64748B", sobreNeutra: "#FFFFFF", apagado: "#CBD5E1", eixo: "#94A3B8", abaTexto: "#94A3B8", codCartao: "#0F172A",
    codTexto: "#E2E8F0", codComent: "#94A3B8", codKw: "#5EEAD4", codFn: "#FDBA74", codStr: "#A7F3D0", codNum: "#FDBA74",
  };
  const C = {
    bg: "#0D1117", texto: "#C9D1D9", suave: "#8B949E", cartao: "#010409", borda: "#3FB950", rot: "#3FB950",
    acento: "#58A6FF", acento2: "#58A6FF", enfase: "#58A6FF", sobre: "#0D1117", sombra: false, flood: "#000000",
    neutra: "#8B949E", sobreNeutra: "#0D1117", apagado: "#3D444D", eixo: "#484F58", abaTexto: "#8B949E", codCartao: "#010409",
    codTexto: "#C9D1D9", codComent: "#8B949E", codKw: "#FF7B72", codFn: "#D2A8FF", codStr: "#A5D6FF", codNum: "#D2A8FF",
  };
  const AE = {
    bg: "#0B1020", texto: "#E2E8F0", suave: "#94A3B8", cartao: "#0F1629", borda: "#22D3EE", rot: "#22D3EE",
    acento: "#22D3EE", acento2: "#A78BFA", enfase: "#FBBF24", sobre: "#0B1020", sombra: false, flood: "#0B1020",
    neutra: "#475569", sobreNeutra: "#E2E8F0", apagado: "#475569", eixo: "#475569", abaTexto: "#94A3B8", codCartao: "#0F1629",
    codTexto: "#E2E8F0", codComent: "#94A3B8", codKw: "#A78BFA", codFn: "#22D3EE", codStr: "#86EFAC", codNum: "#FBBF24",
  };
  const AC = {
    bg: "#F5F7FF", texto: "#0B1020", suave: "#475569", cartao: "#FFFFFF", borda: "#0891B2", rot: "#0891B2",
    acento: "#0891B2", acento2: "#7C3AED", enfase: "#D97706", sobre: "#FFFFFF", sombra: true, flood: "#0B1020",
    neutra: "#94A3B8", sobreNeutra: "#0B1020", apagado: "#CBD5E1", eixo: "#94A3B8", abaTexto: "#475569", codCartao: "#EEF2FF",
    codTexto: "#0B1020", codComent: "#475569", codKw: "#7C3AED", codFn: "#0891B2", codStr: "#059669", codNum: "#D97706",
  };
  /* Paleta D Gradiente (padrao dos videos novos desde 28/11/2026, estudo video_estudo/nota_estudo_edicao_tristen_obrien.md):
     fundo em gradiente saturado com brilho e vinheta, UMA cor por assunto (cena.fundo: roxo | azul | rosa | verde | laranja | ambar;
     sem o campo: roxo). Cartoes creme com texto escuro; fora do cartao o texto e claro (tf/sf). Rotulo monoespacado; pilula preenchida.
     Campos extras: g1/g2 = cores do gradiente, tf/sf = titulo e texto secundario sobre o fundo, mono = rotulo em fonte mono,
     pilulaCheia = pilula preenchida (pilulaFundo/pilulaTexto). cena.tema nao muda a cor nesta paleta. */
  const GF = {
    roxo:    { g1: "#7B5CF0", g2: "#4338CA", tf: "#FFFFFF", sf: "#E4DEFF", acento2: "#FBB024", rot: "#FFD58A" },
    azul:    { g1: "#3B6BF5", g2: "#1A2F99", tf: "#FFFFFF", sf: "#DCE4FF", acento2: "#FBB024", rot: "#FFD58A" },
    rosa:    { g1: "#F6648E", g2: "#A82A58", tf: "#FFFFFF", sf: "#FFE0EA", acento2: "#FFD166", rot: "#FFE3A3" },
    verde:   { g1: "#0F7F6F", g2: "#023F38", tf: "#FFFFFF", sf: "#D3F2EC", acento2: "#FBB024", rot: "#FFD58A" },
    laranja: { g1: "#F8A438", g2: "#DD5F27", tf: "#FFFFFF", sf: "#FFEFD9", acento2: "#FFF1C2", rot: "#FFF1C2" },
    ambar:   { g1: "#FFD98C", g2: "#EE9A30", tf: "#1C1206", sf: "#4A3410", acento2: "#B4370F", rot: "#7C2D12" },
  };
  const GBASE = {
    texto: "#141414", suave: "#6B645A", cartao: "#F6F0E6", borda: "#E6DCCB", acento: "#2B5BE6", enfase: "#E8722E",
    sobre: "#FFFFFF", sombra: true, flood: "#000000", neutra: "#A39B8E", sobreNeutra: "#FFFFFF", apagado: "#DDD4C5",
    eixo: "#B5AC9D", abaTexto: "#8A8275", codCartao: "#16161D", codTexto: "#E6E6EA", codComent: "#8B8B99", codKw: "#FF7B72",
    codFn: "#D2A8FF", codStr: "#A5D6FF", codNum: "#FBB024", mono: true, pilulaCheia: true, pilulaFundo: "#141414", pilulaTexto: "#FFFFFF",
  };
  const GRAD = {};
  for (const k in GF) GRAD[k] = Object.assign({}, GBASE, GF[k], { bg: GF[k].g2, nomeFundo: k });
  const PALETAS = { padrao: { escuro: C, claro: B }, circuito: { escuro: AE, claro: AC }, gradiente: null };
  let PAL = "padrao"; /* paleta do projeto durante o render atual */

  /* Tema da cena: cena.tema ('escuro' | 'claro' | 'verde'=escuro); paleta: cena.paleta ou a do projeto ('circuito' = Paleta A,
     'gradiente' = Paleta D, cor em cena.fundo). */
  /* Fundo transparente (29/11/2026): cena.fundo = "transparente" (ou item.sobreposicao = true em qualquer modelo animado): sem gradiente e sem
     cartao creme; elementos soltos sobre a webcam, texto branco/ambar com sombra e contorno, paineis de vidro fosco escuro translucido. */
  const VIDRO = Object.assign({}, GBASE, GF.roxo, {
    bg: "#000000", nomeFundo: "transparente", vidro: true, texto: "#FFFFFF", suave: "#E6E6EE", cartao: "#0E0E14", borda: "#FFFFFF",
    tf: "#FFFFFF", sf: "#F1F1F1", acento: "#4D7CFF", acento2: "#FBB024", enfase: "#FBB024", rot: "#FFD58A", sombra: false,
    neutra: "#C4C4D0", sobreNeutra: "#141414", apagado: "#6B6B78", eixo: "#FFFFFF", abaTexto: "#C4C4D0", sobre: "#FFFFFF",
  });
  function temaDe(c, padrao) {
    if (c && c.fundo === "transparente") return VIDRO;
    const nome = (c && c.paleta) || PAL;
    if (nome === "gradiente") return GRAD[(c && c.fundo) || "roxo"] || GRAD.roxo;
    const P = PALETAS[nome] || PALETAS.padrao;
    let k = (c && c.tema) || padrao;
    if (k === "verde") k = "escuro";
    return P[k] || P[padrao];
  }

  /* Paleta D: elementos desenhados direto sobre o gradiente (sem cartao) usam texto claro e destaque ambar. Nas outras paletas, T igual. */
  const fora = (T) => (T.g1 ? Object.assign({}, T, { texto: T.tf, suave: T.sf, enfase: T.acento2, acento: T.acento2 }) : T);

  /* Procura a palavra dita (a partir de "depois") e devolve o tempo em que ela comeca. */
  function achar(palavras, alvo, depois) {
    const a = norm(alvo);
    const p = palavras.find((p) => p.t >= depois && norm(p.w).includes(a));
    return p ? p.t : null;
  }
  function tempo(item, P, q, extra) {
    if (typeof q === "number") return item.inicio + q;
    const v = q ? achar(P, q, item.inicio - 0.6 + (extra || 0)) : null;
    return v === null ? item.inicio + 0.4 : v;
  }

  /* ---- linguagem visual (alinhada a esquerda, margem de 140 px) ---- */
  const MX = 140, LARGURA = 1640;
  function txt(x, y, s, tam, cor, peso, ancora, extra) {
    return `<text x="${x}" y="${y}" text-anchor="${ancora || "middle"}" font-family="${FONTE}" font-size="${tam}" font-weight="${peso || 500}" fill="${cor}" ${extra || ""}>${esc(s)}</text>`;
  }
  /* Rotulo: texto pequeno em caixa-alta, com espacamento entre letras, na cor do destaque, sem caixa. */
  function rotulo(T, s, tl, y, x) {
    if (!s) return "";
    const k = back(prog(tl, 0, 0.4));
    const fam = T.mono ? MONO : FONTE, tam = T.mono ? 30 : 32, ls = T.mono ? 5 : 7;
    if (T.vidro) { /* fundo transparente: rotulo em pilula solida escura (legivel sobre parede clara) */
      const S = String(s).toUpperCase(), w = S.length * (tam * 0.6 + ls) + 36;
      return `<g opacity="${CL(k)}" transform="translate(${(1 - k) * -30} 0)"><rect x="${x ?? MX}" y="${(y || 140) - tam - 6}" width="${w}" height="${tam + 26}" rx="${(tam + 26) / 2}" fill="#141414" fill-opacity="0.85"/>` +
        `<text x="${(x ?? MX) + 18}" y="${y || 140}" text-anchor="start" font-family="${fam}" font-size="${tam}" font-weight="700" fill="${T.rot}" letter-spacing="${ls}">${esc(S)}</text></g>`;
    }
    return `<g opacity="${CL(k)}" transform="translate(${(1 - k) * -30} 0)">` +
      `<text x="${x ?? MX}" y="${y || 140}" text-anchor="start" font-family="${fam}" font-size="${tam}" font-weight="700" fill="${T.rot}" letter-spacing="${ls}">${esc(String(s).toUpperCase())}</text></g>`;
  }
  /* Titulo grande e curto; a ultima palavra (se houver mais de uma) recebe o destaque secundario (roxo). */
  function titulo(T, s, y, tam, tl, peso, x, larg) {
    s = String(s || "");
    tam = Math.min(tam || 104, (larg || LARGURA) / (Math.max(s.length, 1) * 0.6));
    const k = out(prog(tl, 0.05, 0.4)), i = s.lastIndexOf(" ");
    const corpo = i > 0 ? `${esc(s.slice(0, i + 1))}<tspan fill="${T.acento2}">${esc(s.slice(i + 1))}</tspan>` : `<tspan fill="${T.acento2}">${esc(s)}</tspan>`;
    const ls = T.mono ? Math.round(-tam * 0.035) : -2, pw = T.mono ? 900 : (peso || 800);
    return `<text x="${x ?? MX}" y="${y}" font-family="${FONTE}" font-size="${tam}" font-weight="${pw}" fill="${T.tf || T.texto}" opacity="${CL(k)}" xml:space="preserve" letter-spacing="${ls}">${corpo}</text>`;
  }
  function subtitulo(T, s, y, tl, x) {
    if (!s) return "";
    return `<g opacity="${CL(prog(tl, 0.2, 0.4))}">${txt(x ?? MX, y, s, 42, T.sf || T.suave, T.mono ? 500 : 400, "start")}</g>`;
  }
  /* Etiqueta de rodape: pilula so com borda roxa e texto roxo (sem preenchimento). Ancora a esquerda em x. */
  const larguraPilula = (s, tam) => String(s).length * tam * 0.58 + tam * 1.9;
  function pilula(x, y, s, tam, T, escala, opac) {
    const w = larguraPilula(s, tam), h = tam * 2;
    const cheia = T.pilulaCheia, fill = cheia ? T.pilulaFundo : "none", cor = cheia ? T.pilulaTexto : T.acento2;
    return `<g transform="translate(${x} ${y}) scale(${escala ?? 1})" opacity="${opac ?? 1}"><rect x="0" y="${-h / 2}" width="${w}" height="${h}" rx="${h / 2}" fill="${fill}" stroke="${cheia ? "none" : T.acento2}" stroke-width="2.5"/>` +
      `<text x="${w / 2}" y="${tam * 0.36}" text-anchor="middle" font-family="${FONTE}" font-size="${tam}" font-weight="${cheia ? 700 : 600}" fill="${cor}">${esc(s)}</text></g>`;
  }
  /* Cartao: borda de 2 px no ciano, cantos arredondados, sombra suave no tema claro. */
  function cartao(x, y, w, h, T, uid, fill) {
    const f = T.sombra ? ` filter="url(#sb_${uid})"` : "";
    const d = T.sombra ? `<defs><filter id="sb_${uid}" x="-10%" y="-10%" width="120%" height="140%"><feDropShadow dx="0" dy="14" stdDeviation="20" flood-color="${T.flood}" flood-opacity="0.16"/></filter></defs>` : "";
    if (T.vidro) return `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="22" fill="${fill || T.cartao}" fill-opacity="${fill ? 0.92 : 0.5}" stroke="#FFFFFF" stroke-opacity="0.28" stroke-width="2"/>`;
    return d + `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="22" fill="${fill || T.cartao}" stroke="${T.borda}" stroke-width="2"${f}/>`;
  }
  /* Fundo chapado (paletas A, B, C). Na Paleta D: gradiente diagonal g1 -> g2, brilho radial claro no canto superior direito que
     deriva devagar com o tempo, vinheta escura nas bordas e grao fixo discreto. */
  function fundo(T, tl) {
    if (!T.g1) return `<rect width="1920" height="1080" fill="${T.bg}"/>`;
    const k = T.nomeFundo, dx = Math.round(Math.sin((tl || 0) * 0.35) * 60);
    return `<defs><linearGradient id="gl_${k}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${T.g1}"/><stop offset="1" stop-color="${T.g2}"/></linearGradient>` +
      `<radialGradient id="gb_${k}" cx="${1500 + dx}" cy="120" r="1100" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#FFFFFF" stop-opacity="0.22"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></radialGradient>` +
      `<radialGradient id="gv_${k}" cx="960" cy="540" r="1150" gradientUnits="userSpaceOnUse"><stop offset="0.55" stop-color="#000000" stop-opacity="0"/><stop offset="1" stop-color="#000000" stop-opacity="0.32"/></radialGradient>` +
      `<filter id="gg_${k}" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="1" seed="7"/><feColorMatrix type="saturate" values="0"/></filter></defs>` +
      `<rect width="1920" height="1080" fill="url(#gl_${k})"/><rect width="1920" height="1080" fill="url(#gb_${k})"/>` +
      `<rect width="1920" height="1080" filter="url(#gg_${k})" opacity="0.05"/><rect width="1920" height="1080" fill="url(#gv_${k})"/>`;
  }
  /* Layout com a webcam (item.layout, desde 28/11/2026, ampliado em 29/11/2026; a webcam entra no montar_final.py e na trilha 5 do draft;
     geometria igual a recursos/scripts_tratamento_video/layout_webcam.py):
     'cheio' (padrao) = cena em tela cheia; 'split' = webcam nos 768 px da esquerda, conteudo no painel direito;
     'split_dir' = webcam nos 768 px da direita, conteudo no painel esquerdo;
     'pip' = webcam 432x244 no canto item.pip_pos (inf_esq padrao | inf_dir | sup_dir | sup_esq), conteudo deslocado para o outro lado;
     'cartao_cam' = webcam num cartao 1104x620 (borda creme 8 px, raio 28, sombra desenhada aqui) no lado item.lado (esq padrao | dir),
       entrando com deslize de 90 px em 0,5 s; conteudo no espaco livre do outro lado;
     'texto_lateral' = sobreposicao sem fundo sobre a webcam cheia (clipe com alfa); conteudo no lado livre do rosto (window.__FX = fx do
       face_zoom_plano.json; item.lado forca o lado), com sombra e contorno escuros para legibilidade.
     Os modelos antigos sao reduzidos por transformacao (transformLayout); os modelos de 29/11/2026 desenham direto na caixa (caixaLayout). */
  const PIP_POS = { inf_esq: [40, 796], inf_dir: [1448, 796], sup_dir: [1448, 40], sup_esq: [40, 40] };
  const CARTAO = { w: 1104, h: 620, y: 230, xEsq: 80, xDir: 736, raio: 28, desliza: 90, dur: 0.5, cor: "#F6F0E6" };
  const FX = () => (typeof window !== "undefined" && Number(window.__FX)) || 0.5;
  /* Rosto da cena (01/12/2026): item.rosto = medida no intervalo da cena (rosto_cenas.py; entrevista multicamera); sem ela, fx global. */
  const fxDe = (item) => (item.rosto && Number(item.rosto.fx)) || FX();
  /* Topo da faixa da legenda queimada (item.leg_y, posto pelos geradores; 1080 = sem legenda): nada transparente desce dele. */
  const legY = (item) => item.leg_y || 1080;
  const ehTransp = (item) => item.layout === "texto_lateral" || !!(item.cena && item.cena.fundo === "transparente");
  const pipEsq = (item) => String(item.pip_pos || "inf_esq").endsWith("esq");
  function ladoLateral(item) {
    if (item.lado === "esq" || item.lado === "dir") return item.lado;
    return fxDe(item) >= 0.5 ? "esq" : "dir"; /* o lado com mais espaco livre */
  }
  /* Caixa do conteudo (x, y, w, h) em cada layout: fora da webcam e do rosto. */
  function caixaLayout(item) {
    const L = ehTransp(item) ? "texto_lateral" : item.layout;
    if (L === "split") return { x: 858, y: 90, w: 972, h: 900 };
    if (L === "split_dir") return { x: 90, y: 90, w: 972, h: 900 };
    if (L === "pip") return { x: pipEsq(item) ? 532 : 140, y: 90, w: 1248, h: 900 };
    if (L === "cartao_cam") return item.lado === "dir" ? { x: 70, y: 150, w: 600, h: 780 } : { x: 1250, y: 150, w: 600, h: 780 };
    if (L === "texto_lateral") {
      const r = item.rosto, fc = fxDe(item) * 1920, h = Math.min(800, legY(item) - 30 - 140);
      const e = r ? r.x0 * 1920 - 60 : fc - 260, d = r ? r.x1 * 1920 + 60 : fc + 260; /* borda da caixa de rostos medida */
      return ladoLateral(item) === "esq" ? { x: 70, y: 140, w: Math.max(420, e - 70), h }
        : { x: d, y: 140, w: Math.max(420, 1920 - 70 - d), h };
    }
    return { x: MX, y: 90, w: LARGURA, h: 900 };
  }
  /* Reducao dos modelos antigos (desenhados para 1920x1080 com margem de 140 px). Split e pip inf_esq iguais aos de 28/11/2026. */
  function transformLayout(item) {
    const L = ehTransp(item) ? "texto_lateral" : item.layout;
    if (L === "split") return "translate(768 216) scale(0.6)";
    if (L === "split_dir") return "translate(0 216) scale(0.6)";
    if (L === "pip") return `translate(${pipEsq(item) ? 400 : 0} ${String(item.pip_pos || "").startsWith("sup") ? 186 : 30}) scale(0.8)`;
    if (L === "cartao_cam" || L === "texto_lateral") {
      const B = caixaLayout(item), k = B.w / LARGURA;
      return `translate(${(B.x - MX * k).toFixed(1)} ${(B.y + B.h / 2 - 540 * k).toFixed(1)}) scale(${k.toFixed(4)})`;
    }
    return null;
  }
  /* Cartao da webcam (cartao_cam): sombra longa + moldura creme; a webcam e posta por cima no export/draft com o mesmo deslize. */
  function cartaoCam(item, tl) {
    const dir = item.lado === "dir", x = (dir ? CARTAO.xDir : CARTAO.xEsq) + (dir ? 1 : -1) * CARTAO.desliza * Math.pow(1 - CL(tl / CARTAO.dur), 3);
    const { y, w, h, raio } = CARTAO, id = "cc_" + item.id;
    return `<defs><filter id="${id}" x="-20%" y="-20%" width="140%" height="160%"><feGaussianBlur stdDeviation="26"/></filter></defs>` +
      `<rect x="${x}" y="${y + 30}" width="${w}" height="${h}" rx="${raio}" fill="#000000" opacity="0.42" filter="url(#${id})"/>` +
      `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${raio}" fill="${CARTAO.cor}"/>` +
      `<rect x="${x + 8}" y="${y + 8}" width="${w - 16}" height="${h - 16}" rx="${raio - 8}" fill="#1A1A22"/>`;
  }
  /* texto_lateral: sombra projetada + contorno escuro (texto legivel sobre a imagem da webcam). */
  function filtroLegivel(item) {
    return `<defs><filter id="lg_${item.id}" filterUnits="userSpaceOnUse" x="0" y="0" width="1920" height="1080">` +
      `<feMorphology in="SourceAlpha" operator="dilate" radius="3" result="d"/><feFlood flood-color="#000000" flood-opacity="0.55"/><feComposite in2="d" operator="in" result="c"/>` +
      `<feGaussianBlur in="SourceAlpha" stdDeviation="12" result="b"/><feFlood flood-color="#000000" flood-opacity="0.55"/><feComposite in2="b" operator="in" result="s0"/><feOffset in="s0" dy="8" result="s"/>` +
      `<feMerge><feMergeNode in="s"/><feMergeNode in="c"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>`;
  }
  /* Transicao em faixa diagonal ambar (item.transicao = "faixa", 29/11/2026): nos primeiros 0,4 s um paralelogramo ambar #FBB024
     (18% da largura, inclinado ~20 graus) varre a tela da esquerda para a direita (ease power2.inOut); a cena nova aparece atras da faixa
     e a frente fica transparente (o clipe sai com alfa e a cena anterior fica parada por baixo). */
  const FAIXA = { dur: 0.4, larg: 346, incl: 196, cor: "#FBB024" };
  const inOut2 = (x) => { x = CL(x); return x < 0.5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2; };
  function faixa(item, tl, conteudo) {
    if (item.transicao !== "faixa" || tl >= FAIXA.dur) return conteudo;
    const total = 1920 + FAIXA.larg + 2 * FAIXA.incl, cx = -FAIXA.larg / 2 - FAIXA.incl + total * inOut2(tl / FAIXA.dur);
    const tras = cx - FAIXA.larg / 2, frente = cx + FAIXA.larg / 2, I = FAIXA.incl;
    const pts = (a, b) => `${a + I},0 ${b + I},0 ${b - I},1080 ${a - I},1080`, id = "fx_" + item.id;
    return `<defs><clipPath id="${id}"><polygon points="${pts(-3000, tras + 2)}"/></clipPath></defs><g clip-path="url(#${id})">${conteudo}</g>` +
      `<polygon points="${pts(tras, frente)}" fill="${FAIXA.cor}"/><polygon points="${pts(frente - 18, frente)}" fill="#FFFFFF" opacity="0.35"/>`;
  }
  /* nativo = modelo que ja desenha na caixa do layout (sem reducao). item.saida = "faixa" (posto pelo draft): sem fade de saida,
     porque a proxima cena entra pela faixa por cima desta. */
  function moldura(item, t, T, corpo, nativo) {
    const tl = t - item.inicio;
    /* entrada_seca / saida_seca (29/11/2026, gerar_hyperframes.py/layout_webcam.emendas): cena encostada em outra (<= 1 s) entra/sai
       em corte seco, sem deixar a camera aparecer na emenda; o fade fica so para quando a cena encosta em camera pura. */
    const fi = item.transicao === "faixa" || item.entrada_seca ? 1 : prog(tl, 0, 0.25);
    const fo = item.saida === "faixa" || item.saida_seca ? 1 : 1 - prog(tl, item.duracao - 0.25, 0.25);
    const a = (typeof window !== "undefined" && window.__SEM_FADE) ? 1 : Math.min(fi, fo);
    const tr = nativo ? null : transformLayout(item), lat = ehTransp(item);
    let c = tr ? `<g transform="${tr}">${corpo}</g>` : corpo;
    if (lat) c = `${filtroLegivel(item)}<g filter="url(#lg_${item.id})">${c}</g>`;
    const base = lat ? "" : fundo(T, tl) + (item.layout === "cartao_cam" ? cartaoCam(item, tl) : "");
    return `<g opacity="${CL(a)}">${faixa(item, tl, base + c)}</g>`;
  }

  /* ---- modelos ---- */
  function etapas(item, t, P) {
    const c = item.cena, T = temaDe(c, "claro"), tl = t - item.inicio;
    const nomes = c.nomes || ["RH", "Técnica", "Gestor"], N = nomes.length, y = 560;
    const xs = N >= 4 ? [340, 740, 1140, 1540] : [420, 960, 1500];
    const geral = c.foco === null || c.foco === undefined;
    let s = rotulo(T, geral ? (c.rotulo || "O processo") : `Etapa ${c.foco + 1} de ${N}`, tl);
    s += titulo(T, c.titulo, 255, 104, tl);
    s += subtitulo(T, c.subtitulo, 335, tl);
    s += cartao(MX, 404, LARGURA, 380, T, item.id);
    for (let i = 0; i < N - 1; i++) {
      const p = out(prog(tl, 0.4 + i * 0.3, 0.5)), x1 = xs[i] + 95, x2 = xs[i + 1] - 95;
      s += `<line x1="${x1}" y1="${y}" x2="${x1 + (x2 - x1) * p}" y2="${y}" stroke="${T.acento}" stroke-width="6" stroke-linecap="round" stroke-dasharray="2 16"/>`;
    }
    nomes.forEach((nome, i) => {
      const foco = c.foco === i, ativo = foco || geral;
      const pop = back(prog(tl, 0.15 + i * 0.14, 0.45));
      const r = 66 * pop * (foco ? 1.12 : 1);
      if (foco) {
        const k = (tl % 1.4) / 1.4;
        s += `<circle cx="${xs[i]}" cy="${y}" r="${r + 6 + 50 * k}" fill="none" stroke="${T.acento}" stroke-width="4" opacity="${0.55 * (1 - k)}"/>`;
      }
      s += ativo ? `<circle cx="${xs[i]}" cy="${y}" r="${Math.max(r, 0)}" fill="${T.acento}"/>`
        : `<circle cx="${xs[i]}" cy="${y}" r="${Math.max(r - 2, 0)}" fill="none" stroke="${T.apagado}" stroke-width="4"/>`;
      s += txt(xs[i], y + 24, String(i + 1), 66 * pop, ativo ? T.sobre : T.suave, 800);
      const corte = nome.length > 10 && nome.includes(" ") ? nome.indexOf(" ") : -1;
      const partes = corte > 0 ? [nome.slice(0, corte), nome.slice(corte + 1)] : [nome];
      partes.forEach((pt, k) => { s += txt(xs[i], y + 142 + k * 50, pt, partes.length > 1 ? 40 : 46, ativo ? T.texto : T.suave, foco ? 800 : 600); });
    });
    let x0 = MX;
    (c.itens || []).forEach((it) => {
      const p = back(prog(t, tempo(item, P, it.quando), 0.4)), w = larguraPilula(it.texto, 32);
      const xx = x0; x0 += w + 24;
      if (p <= 0.01) return;
      s += pilula(xx, 940 + (1 - p) * 30, it.texto, 32, T, 1, CL(p));
    });
    return moldura(item, t, T, s);
  }

  /* Frase: rotulo no topo, linhas grandes alinhadas a esquerda; a linha de destaque usa o roxo
     (so a ultima palavra quando a linha tem mais de duas palavras). */
  function frase(item, t, P) {
    const c = item.cena, T = temaDe(c, "escuro"), tl = t - item.inicio;
    if (ehTransp(item)) return fraseCaixa(item, t, P);
    let s = rotulo(T, c.rotulo, tl);
    const n = c.linhas.length, passo = c.passo || (n >= 4 ? 150 : 170), centro = n >= 4 ? 580 : 540;
    /* Padrao unico (30/10/2026): todas as linhas com o mesmo tamanho e o mesmo peso, sem pilulas; so a linha de destaque muda de cor. */
    const tamUnico = Math.min(...c.linhas.map((l) => Math.min(Math.round((l.tam || 112) * 1.15), (LARGURA - (c.marcadores ? 90 : 0)) / (l.texto.length * 0.58))));
    c.linhas.forEach((ln, i) => {
      const t0 = tempo(item, P, ln.quando), p = back(prog(t, t0, 0.45));
      if (p <= 0.01) return;
      const tam = tamUnico;
      const y = centro + (i - (n - 1) / 2) * passo + (1 - p) * 40;
      {
        const dest = ln.estilo === "destaque", pal = ln.texto.split(" ");
        /* Marcadores (c.marcadores): bullet na cor de destaque a esquerda de cada linha; o texto recua para abrir espaco. */
        const rec = c.marcadores ? Math.round(tam * 0.62) : 0;
        if (c.marcadores) s += `<circle cx="${MX + tam * 0.16}" cy="${y - tam * 0.3}" r="${Math.round(tam * 0.13)}" fill="${T.acento2}" opacity="${CL(p)}"/>`;
        let corpo;
        if (!dest) corpo = esc(ln.texto);
        else if (pal.length <= 2) corpo = `<tspan fill="${T.acento2}">${esc(ln.texto)}</tspan>`;
        else corpo = `${esc(pal.slice(0, -1).join(" ") + " ")}<tspan fill="${T.acento2}">${esc(pal[pal.length - 1])}</tspan>`;
        s += `<text x="${MX + rec}" y="${y}" font-family="${FONTE}" font-size="${tam}" font-weight="${T.mono ? 900 : (dest ? 800 : 700)}" fill="${T.tf || T.texto}" opacity="${CL(p)}" xml:space="preserve" letter-spacing="${T.mono ? Math.round(-tam * 0.035) : -2}">${corpo}</text>`;
      }
    });
    return moldura(item, t, T, s);
  }

  const KW = new Set(["SELECT", "FROM", "WHERE", "GROUP", "BY", "import", "as", "def", "return", "JOIN", "SUM", "ORDER", "ON", "AND", "OR", "COUNT", "AVG", "from", "for", "in", "if", "else"]);
  /* Colore uma linha de codigo (so os primeiros n caracteres): palavras-chave, strings, numeros, funcoes (nome seguido de "(") e comentarios. */
  function colorir(texto, n, T) {
    const comentario = /^\s*(#|--)/.test(texto);
    let s = "", usados = 0, ant = "";
    const re = /"[^"]*"?|'[^']*'?|\d+(?:\.\d+)?|[A-Za-z_]\w*|\s+|[\s\S]/g;
    let m;
    while ((m = re.exec(texto)) && usados < n) {
      const tok = m[0], pedaco = tok.slice(0, n - usados);
      usados += pedaco.length;
      let cor = T.codTexto, peso = 400;
      if (comentario) cor = T.codComent;
      else if (/^["']/.test(tok)) cor = T.codStr;
      else if (/^\d/.test(tok)) cor = T.codNum;
      else if (/^[A-Za-z_]/.test(tok)) {
        if (KW.has(tok)) { cor = T.codKw; peso = 700; }
        else if (texto[m.index + tok.length] === "(" && ant !== ".") cor = T.codFn;
      }
      if (!/^\s+$/.test(tok)) ant = tok.slice(-1);
      s += `<tspan fill="${cor}" font-weight="${peso}" xml:space="preserve">${esc(pedaco)}</tspan>`;
    }
    return s;
  }
  /* Codigo: rotulo, titulo opcional (c.titulo) e um cartao de codigo (cor do bloco de codigo da paleta). */
  function codigo(item, t, P) {
    const c = item.cena, T = temaDe(c, "escuro"), tl = t - item.inicio;
    let s = rotulo(T, c.rotulo, tl);
    if (c.titulo) { s += titulo(T, c.titulo, 255, 104, tl); s += subtitulo(T, c.subtitulo, 335, tl); }
    const comp = !!c.titulo, tam = comp ? 40 : 48, passo = comp ? 64 : 88, y0 = comp ? 100 : 150; /* com titulo: codigo compacto, como na referencia */
    const Y = comp ? 404 : 200, H = comp ? Math.min(480, y0 + 20 + (c.linhas || []).length * passo) : 700;
    const pop = back(prog(tl, 0.1, 0.5));
    s += `<g transform="translate(960 ${Y + H / 2}) scale(${pop}) translate(-960 ${-(Y + H / 2)})" opacity="${CL(pop)}">`;
    s += cartao(MX, Y, LARGURA, H, T, item.id, T.codCartao);
    (c.abas || []).forEach((ab, k) => {
      const lit = t >= tempo(item, P, ab.quando);
      s += txt(MX + 60 + k * 200, Y + 70, ab.nome.toUpperCase(), 26, lit ? T.acento : T.abaTexto, 700, "start", `letter-spacing="5"`);
    });
    (c.linhas || []).forEach((ln, i) => {
      const t0 = tempo(item, P, ln.quando), n = Math.floor((t - t0) / 0.04);
      if (n <= 0) return;
      const y = Y + y0 + i * passo, total = ln.texto.length, mostra = Math.min(n, total);
      s += `<text x="${MX + 60}" y="${y}" font-family="${MONO}" font-size="${tam}" xml:space="preserve">${colorir(ln.texto, mostra, T)}</text>`;
      if (n < total + 25 && Math.floor(t * 2) % 2 === 0 && i === (c.linhas.filter((l) => t >= tempo(item, P, l.quando)).length - 1)) {
        s += `<rect x="${MX + 60 + mostra * tam * 0.585}" y="${y - tam * 0.83}" width="${tam * 0.46}" height="${tam * 1.04}" fill="${T.acento}"/>`;
      }
    });
    s += `</g>`;
    let x0 = MX; /* pilulas de rodape opcionais (c.itens: [{texto, quando}]), como no modelo etapas */
    (c.itens || []).forEach((it) => {
      const p = back(prog(t, tempo(item, P, it.quando), 0.4)), w = larguraPilula(it.texto, 32);
      const xx = x0; x0 += w + 24;
      if (p > 0.01) s += pilula(xx, 960 + (1 - p) * 30, it.texto, 32, T, 1, CL(p));
    });
    if (c.placeholder) s += txt(MX, 980, "GRAVAÇÃO DE TELA: você grava e troca este cartão", 32, T.suave, 500, "start");
    return moldura(item, t, T, s);
  }

  /* Churn: rotulo, titulo grande (CHURN, a palavra de destaque em roxo), definicoes a esquerda; grade de clientes num cartao a direita. */
  function churn(item, t, P) {
    const c = item.cena, T = temaDe(c, "claro"), tl = t - item.inicio;
    const tChurn = tempo(item, P, "churn"), tPara = tempo(item, P, "param"), tRenova = tempo(item, P, "renovar");
    let s = rotulo(T, "O que é", tl);
    s += `<g opacity="${CL(back(prog(t, tChurn - 0.1, 0.5)))}"><text x="${MX}" y="400" font-family="${FONTE}" font-size="190" font-weight="800" fill="${T.acento2}" letter-spacing="-4">Churn</text></g>`;
    (c.definicao || []).forEach((d, i) => {
      const t0 = tempo(item, P, d.quando), p = back(prog(t, t0, 0.4));
      if (p <= 0.01) return;
      s += `<g opacity="${CL(p)}" transform="translate(0 ${(1 - p) * 30})">${txt(MX, 520 + i * 80, d.texto, 46, i === 0 ? fora(T).texto : fora(T).suave, i === 0 ? 600 : 400, "start")}</g>`;
    });
    const CX = 1040, CW = 740, CY = 200, CH = 700;
    s += cartao(CX, CY, CW, CH, T, item.id);
    const saem = [3, 7, 10, 14, 17, 5, 12], xs0 = CX + (CW - 4 * 130) / 2, ys0 = CY + 130;
    for (let k = 0; k < 20; k++) {
      const col = k % 5, lin = Math.floor(k / 5), cx = xs0 + col * 130, cy = ys0 + lin * 128;
      const p = back(prog(t, tChurn + k * 0.04, 0.35));
      const ordem = saem.indexOf(k);
      const tSai = ordem >= 0 ? tPara + ordem * ((tRenova - tPara) / (saem.length - 1)) : 1e9;
      const saiu = t >= tSai, e = out(prog(t, tSai, 0.4));
      const cor = saiu ? T.apagado : T.acento;
      s += `<g transform="translate(${cx} ${cy}) scale(${Math.max(p, 0) * (1 - 0.14 * e)})" opacity="${saiu ? 0.9 - 0.45 * e : 1}">` +
        `<circle r="46" fill="${cor}"/><circle cy="-10" r="14" fill="${T.sobre}"/><path d="M-26 28 a26 26 0 0 1 52 0z" fill="${T.sobre}"/></g>`;
    }
    s += `<g opacity="${CL(prog(t, tChurn + 0.8, 0.4))}"><circle cx="${CX + 90}" cy="${CY + CH - 56}" r="14" fill="${T.acento}"/>${txt(CX + 118, CY + CH - 44, "ativo", 34, T.texto, 600, "start")}` +
      `<circle cx="${CX + 290}" cy="${CY + CH - 56}" r="14" fill="${T.apagado}"/>${txt(CX + 318, CY + CH - 44, "saiu", 34, T.texto, 600, "start")}</g>`;
    return moldura(item, t, T, s);
  }

  /* Contador: numero-chave em ambar (unico elemento ambar da cena), legenda em cor secundaria. */
  function contador(item, t, P) {
    const c = item.cena, T = fora(temaDe(c, "escuro")), tl = t - item.inicio;
    if (c.valor !== undefined && (item.layout === "cartao_cam" || ehTransp(item))) return contadorCaixa(item, t, P);
    let s = rotulo(T, c.rotulo, tl);
    if (c.valor !== undefined) {
      const tv = tempo(item, P, c.quandoValor), tg = tempo(item, P, c.quandoLegenda || c.quandoValor);
      const n = Math.round(c.valor * out(prog(t, tv, 1.0))), tam = c.tam || 320;
      s += `<g opacity="${CL(prog(t, tv - 0.1, 0.25))}">${txt(MX - 8, 540, (c.prefixo || "") + n + (c.sufixo || ""), tam, T.enfase, 800, "start", `letter-spacing="-6"`)}</g>`;
      s += `<g opacity="${CL(back(prog(t, tg + 0.3, 0.4)))}">${txt(MX, 680, c.legenda || "", 72, T.texto, 600, "start")}</g>`;
      s += `<rect x="${MX}" y="760" width="${400 * out(prog(t, tv + 0.5, 0.8))}" height="8" rx="4" fill="${T.acento}"/>`;
      return moldura(item, t, T, s);
    }
    const t20 = tempo(item, P, "20"), tNeg = tempo(item, P, "negativas"), tPos = tempo(item, P, "positiva");
    const n = Math.round(20 * out(prog(t, t20, 0.8)));
    s += `<g opacity="${CL(prog(t, t20 - 0.1, 0.2))}">${txt(MX - 8, 560, String(n), 380, T.texto, 800, "start", `letter-spacing="-6"`)}</g>`;
    s += `<g opacity="${CL(back(prog(t, tNeg, 0.4)))}">${txt(MX, 680, "respostas negativas", 60, T.suave, 600, "start")}</g>`;
    const pp = back(prog(t, tPos, 0.45));
    if (pp > 0.01) s += `<g opacity="${CL(pp)}">${txt(1000, 560, "1", 380, T.enfase, 800, "start")}${txt(1000, 680, "positiva", 60, T.texto, 700, "start")}</g>`;
    for (let i = 0; i < 21; i++) {
      const p = back(prog(t, t20 + i * 0.03, 0.3)), x = MX + i * 56 + 22;
      const ultimo = i === 20, pq = ultimo ? back(prog(t, tPos, 0.4)) : p;
      s += `<rect x="${x - 22 * pq}" y="${800 - 22 * pq}" width="${44 * pq}" height="${44 * pq}" rx="8" fill="${ultimo ? T.enfase : T.apagado}" opacity="${ultimo ? 1 : 0.8}"/>`;
    }
    return moldura(item, t, T, s);
  }

  /* Dois cartoes de codigo lado a lado (ex.: SQL e Python). Cada cartao abre quando a palavra "abre" e dita,
     digita as linhas a partir de "quando" e pulsa nas palavras de "pulsos" ditas depois. */
  function blocos(item, t, P) {
    const c = item.cena, T = temaDe(c, "escuro"), tl = t - item.inicio;
    const W = 790, H = 560, Y = 230, XS = [MX, MX + W + 60], CHAR = 22.3, VEL = 0.03, PAUSA = 0.25;
    let s = rotulo(T, c.rotulo, tl);
    (c.blocos || []).forEach((b, i) => {
      const x = XS[i], cx = x + W / 2, cy = Y + H / 2;
      const tAbre = tempo(item, P, b.abre), tDigita = Math.max(tempo(item, P, b.quando), tAbre + 0.3);
      const pop = back(prog(t, tAbre, 0.45));
      if (pop <= 0.01) return;
      const ativo = t >= tDigita;
      s += `<g transform="translate(${cx} ${cy}) scale(${pop}) translate(${-cx} ${-cy})" opacity="${CL(pop)}">`;
      for (const pw of b.pulsos || []) {
        const tp = achar(P, pw, tDigita + 1.0);
        const k = tp === null ? 0 : prog(t, tp, 0.8);
        if (k > 0 && k < 1) s += `<rect x="${x - 30 * k}" y="${Y - 30 * k}" width="${W + 60 * k}" height="${H + 60 * k}" rx="${22 + 20 * k}" fill="none" stroke="${T.acento}" stroke-width="4" opacity="${0.7 * (1 - k)}"/>`;
      }
      s += cartao(x, Y, W, H, T, item.id + "_" + i, T.codCartao);
      s += txt(x + 44, Y + 66, String(b.nome).toUpperCase(), 26, ativo ? T.acento : T.abaTexto, 700, "start", `letter-spacing="5"`);
      let ts = tDigita, cursor = null;
      (b.linhas || []).forEach((ln, j) => {
        const n = Math.floor((t - ts) / VEL), y = Y + 190 + j * 88;
        ts += ln.length * VEL + PAUSA;
        if (n <= 0) return;
        s += `<text x="${x + 44}" y="${y}" font-family="${MONO}" font-size="38" xml:space="preserve">${colorir(ln, Math.min(n, ln.length), T)}</text>`;
        cursor = { x: x + 44 + Math.min(n, ln.length) * CHAR, y };
      });
      if (cursor && Math.floor(t * 2) % 2 === 0) s += `<rect x="${cursor.x}" y="${cursor.y - 32}" width="17" height="40" fill="${T.acento}"/>`;
      s += `</g>`;
    });
    return moldura(item, t, T, s);
  }

  /* Grafico que ilustra a fala, estruturado como um slide: rotulo, titulo (ultima palavra em roxo), subtitulo e cartao com o grafico.
     Campos: tipo ('barras' | 'funil' | 'linha'), titulo, subtitulo (opcional), itens [{rotulo, valor}],
     destaque (indice do item principal, base 0), tema ('escuro' | 'claro'), quando (palavra-gatilho), rotulo (opcional).
     Serie principal em ciano, demais em cinza-azulado, numero-chave em ambar. So desenha valores numericos recebidos. */
  const fmt = (v) => v.toLocaleString("pt-BR", { maximumFractionDigits: 2 });
  function dataviz(item, t, P) {
    const c = item.cena, T = temaDe(c, "escuro"), tl = t - item.inicio;
    const todos = c.itens || [];
    const val = todos.map((it) => Number(it.valor));
    const validos = val.filter((v) => Number.isFinite(v));
    const max = Math.max(0, ...validos) || 1;
    const tCome = tempo(item, P, c.quando);
    const dest = Number.isInteger(c.destaque) ? c.destaque : -1;
    const cor = (i) => (i === dest ? T.acento : T.neutra);
    let s = rotulo(T, c.rotulo || "Dados", tl);
    s += titulo(T, c.titulo || "", 255, 104, tl);
    s += subtitulo(T, c.subtitulo, 335, tl);
    const CY = c.subtitulo ? 404 : 350, CH = 960 - CY;
    s += cartao(MX, CY, LARGURA, CH, T, item.id);
    const passo = 0.2;
    const ok = (i) => Number.isFinite(val[i]);
    const base = CY + CH - 110, altMax = CH - 230;

    if (c.tipo === "funil") {
      const n = todos.length, cx = 1060, wMax = 1000, hRow = Math.min(100, (CH - 80 - 18 * (n - 1)) / n), yTop = CY + 40;
      todos.forEach((it, i) => {
        if (!ok(i)) return;
        const v = val[i], k = out(prog(t, tCome + i * passo, 0.6)), y = yTop + i * (hRow + 18);
        const w = Math.max(150, wMax * (v / max)) * k;
        s += `<rect x="${cx - w / 2}" y="${y}" width="${w}" height="${hRow}" rx="14" fill="${cor(i)}"/>`;
        s += txt(cx, y + hRow / 2 + Math.min(20, hRow * 0.18), (it.exibir ?? fmt(v)), Math.min(56, hRow * 0.5), i === dest ? T.sobre : T.sobreNeutra, 800);
        s += `<g opacity="${CL(prog(t, tCome + i * passo, 0.3))}">${txt(MX + 60, y + hRow / 2 + 14, it.rotulo || "", 38, T.texto, 600, "start")}</g>`;
      });
    } else if (c.tipo === "linha") {
      const n = todos.length, x0 = 360, x1 = 1620, yTop = CY + 110, yBase = base;
      const vmin = Math.min(...validos), vmax = Math.max(...validos);
      const pts = todos.map((it, i) => {
        const frac = vmax === vmin ? 0.5 : (val[i] - vmin) / (vmax - vmin);
        return { x: n === 1 ? 960 : x0 + i * (x1 - x0) / (n - 1), y: yBase - (yBase - yTop) * frac };
      });
      s += `<line x1="${MX + 60}" y1="${yBase}" x2="${MX + LARGURA - 60}" y2="${yBase}" stroke="${T.eixo}" stroke-width="2"/>`;
      for (let i = 1; i < n; i++) {
        if (!ok(i) || !ok(i - 1)) continue;
        const p = out(prog(t, tCome + i * passo, 0.35)), a = pts[i - 1], b = pts[i];
        s += `<line x1="${a.x}" y1="${a.y}" x2="${a.x + (b.x - a.x) * p}" y2="${a.y + (b.y - a.y) * p}" stroke="${T.acento}" stroke-width="8" stroke-linecap="round"/>`;
      }
      todos.forEach((it, i) => {
        if (!ok(i)) return;
        const p = back(prog(t, tCome + i * passo, 0.35)), pt = pts[i], e = i === dest;
        const r = (e ? 18 : 11) * Math.max(p, 0);
        s += `<circle cx="${pt.x}" cy="${pt.y}" r="${r}" fill="${e ? T.acento : T.cartao}" stroke="${T.acento}" stroke-width="5"/>`;
        const ap = CL(prog(t, tCome + i * passo, 0.3));
        s += `<g opacity="${ap}">${txt(pt.x, pt.y - 32, (it.exibir ?? fmt(val[i])), 48, e ? T.enfase : T.texto, 800)}` +
          `${txt(pt.x, yBase + 56, it.rotulo || "", 36, T.suave, 600)}</g>`;
      });
    } else {
      const n = todos.length, gap = 40;
      const w = Math.min(220, (1400 - gap * (n - 1)) / n), x0 = 960 - (n * w + (n - 1) * gap) / 2;
      s += `<line x1="${MX + 60}" y1="${base}" x2="${MX + LARGURA - 60}" y2="${base}" stroke="${T.eixo}" stroke-width="2"/>`;
      todos.forEach((it, i) => {
        if (!ok(i)) return;
        const v = val[i], k = out(prog(t, tCome + i * passo, 0.6));
        const h = altMax * (v / max) * k, x = x0 + i * (w + gap), cxb = x + w / 2;
        s += `<rect x="${x}" y="${base - h}" width="${w}" height="${h}" rx="10" fill="${cor(i)}"/>`;
        s += `<g opacity="${CL(prog(t, tCome + i * passo + 0.3, 0.3))}">${txt(cxb, base - altMax * (v / max) - 16, (it.exibir ?? fmt(v)), 56, i === dest ? T.enfase : T.texto, 800)}` +
          `${txt(cxb, base + 62, it.rotulo || "", Math.min(40, w / ((it.rotulo || "x").length * 0.6)), T.suave, 600)}</g>`;
      });
    }
    return moldura(item, t, T, s);
  }

  /* Montanha: duas pessoas sobem a mesma montanha; uma sobe "a" e a outra "b" (relativo: "um pouco alem"). Sem escala numerica nem
     outros numeros alem dos rotulos recebidos. Campos: rotulo, titulo, subtitulo, tema, quando (gatilho), sobe: [{rotulo, valor, rotuloValor}]
     (2 itens; o de maior valor e o destaque), pico (altura do pico em unidades de valor; padrao 1,25 x o maior; nao e exibido). */
  function pessoa(x, y, cor, k, braco) {
    const e = 1.35 * k, b = braco ? 1 : 0;
    return `<g transform="translate(${x} ${y}) scale(${e})" stroke="${cor}" stroke-linecap="round" fill="none" stroke-width="9">` +
      `<line x1="0" y1="-44" x2="0" y2="-16"/><line x1="0" y1="-16" x2="-11" y2="0"/><line x1="0" y1="-16" x2="11" y2="0"/>` +
      `<line x1="0" y1="-36" x2="-16" y2="${-26 - 22 * b}"/><line x1="0" y1="-36" x2="16" y2="${-26 - 22 * b}"/>` +
      `<circle cx="0" cy="-62" r="15" fill="${cor}" stroke="none"/></g>`;
  }
  function montanha(item, t, P) {
    const c = item.cena, T = temaDe(c, "claro"), tl = t - item.inicio;
    const sobe = c.sobe || [], vmax = Math.max(1, ...sobe.map((o) => Number(o.valor) || 0)), pico = c.pico || vmax * 1.25;
    const tCome = tempo(item, P, c.quando);
    let s = rotulo(T, c.rotulo || "Sempre um pouco além", tl);
    s += titulo(T, c.titulo || "", 255, 104, tl);
    s += subtitulo(T, c.subtitulo, 335, tl);
    const CY = c.subtitulo ? 404 : 350, CH = 960 - CY;
    s += cartao(MX, CY, LARGURA, CH, T, item.id);
    const base = CY + CH - 50, topo = CY + 70, H = base - topo;
    const yDe = (v) => base - H * (v / pico);
    const xB = 330, xP = 920, xD = 1500; /* base esquerda, pico, base direita */
    const xEsq = (y) => xB + (base - y) / H * (xP - xB);
    const kM = out(prog(tl, 0.1, 0.6));
    /* serra ao fundo + montanha */
    s += `<g opacity="${CL(kM)}"><polygon points="${xP + 120},${base} ${xP + 480},${base - H * 0.62} ${xD + 90},${base}" fill="${T.apagado}" opacity="0.45"/>` +
      `<polygon points="${xB},${base} ${xP},${topo} ${xD},${base}" fill="${T.apagado}" stroke="${T.eixo}" stroke-width="3" stroke-linejoin="round"/>` +
      `<polygon points="${xP - 62},${topo + H * 0.1} ${xP},${topo} ${xP + 62},${topo + H * 0.1} ${xP + 24},${topo + H * 0.07} ${xP},${topo + H * 0.12} ${xP - 28},${topo + H * 0.07}" fill="${T.cartao}" opacity="0.9"/></g>`;
    s += `<line x1="${MX + 50}" y1="${base}" x2="${MX + LARGURA - 50}" y2="${base}" stroke="${T.eixo}" stroke-width="2"/>`;
    const dur = 2.6;
    sobe.slice(0, 2).forEach((o, i) => {
      const v = Number(o.valor) || 0, dest = v === vmax, cor = dest ? T.acento : T.neutra;
      const y1 = yDe(v), dx = dest ? 0 : 150; /* quem sobe menos fica um pouco para dentro, para nao sobrepor */
      const tm = tCome + (dest ? 0.15 : 0);
      const k = out(prog(t, tm, dur * (v / vmax) * 0.9 + 0.6)), y = base - (base - y1) * k, x = xEsq(y) + dx;
      const x0 = xEsq(base) + dx, aparece = CL(prog(t, tm - 0.4, 0.4));
      /* trilha pontilhada ate a posicao atual */
      s += `<line x1="${x0}" y1="${base}" x2="${x}" y2="${y}" stroke="${cor}" stroke-width="6" stroke-linecap="round" stroke-dasharray="2 16" opacity="${aparece}"/>`;
      /* linha do nivel alcancado + rotulo */
      const chegou = CL(prog(t, tm + dur * (v / vmax) * 0.9 + 0.3, 0.35));
      if (chegou > 0) {
        s += `<line x1="${xEsq(y1) + dx + 40}" y1="${y1}" x2="${1700 - 20}" y2="${y1}" stroke="${cor}" stroke-width="3" stroke-dasharray="14 12" opacity="${0.8 * chegou}"/>`;
        s += `<g opacity="${chegou}" transform="translate(0 ${(1 - chegou) * 14})">${txt(1700, y1 - 70, o.rotuloValor || ("+" + v), 84, dest ? T.enfase : T.texto, 800, "end")}` +
          `${txt(1700, y1 - 24, o.rotulo || "", 36, T.suave, 600, "end")}</g>`;
      }
      s += `<g opacity="${aparece}">${pessoa(x, y, cor, 1, chegou > 0.9)}</g>`;
    });
    return moldura(item, t, T, s);
  }

  /* Tarefas (27/11/2026): boneco (pessoa) com o cartao da tarefa atual embaixo; com a IA, cartoes de tarefa entram antes (esquerda)
     e depois (direita), ligados por linha pontilhada. Campos: rotulo, titulo, subtitulo, tema, centro {texto, quando},
     antes [{texto, quando}], depois [{texto, quando}] (1 por lado; so tarefas ditas na fala). */
  function tarefas(item, t, P) {
    const c = item.cena, T = temaDe(c, "claro"), tl = t - item.inicio;
    let s = rotulo(T, c.rotulo || "Com a IA", tl);
    s += titulo(T, c.titulo || "", 255, 104, tl);
    s += subtitulo(T, c.subtitulo, 335, tl);
    s += cartao(MX, 404, LARGURA, 556, T, item.id);
    const W = 420, H = 100, CX = 960, Y = 742;
    const caixa = (x, y, texto, k, centro) => {
      const tam = Math.min(40, (W - 50) / (String(texto).length * 0.56));
      return `<g opacity="${CL(k)}" transform="translate(${x} ${y + (1 - CL(k)) * 24})">` +
        `<rect x="${-W / 2}" y="0" width="${W}" height="${H}" rx="18" fill="${centro ? T.acento : T.cartao}" stroke="${centro ? T.acento : T.borda}" stroke-width="3"/>` +
        txt(0, H / 2 + tam * 0.36, texto, tam, centro ? T.sobre : T.texto, 700) + `</g>`;
    };
    const kP = back(prog(tl, 0.2, 0.5));
    s += `<g opacity="${CL(kP)}">${pessoa(CX, 690, T.texto, 1.55 * Math.max(kP, 0.01), false)}</g>`;
    const cen = c.centro || { texto: "" };
    s += caixa(CX, Y, cen.texto, out(prog(t, tempo(item, P, cen.quando), 0.5)), true);
    const lado = (lista, sinal, nome) => {
      (lista || []).slice(0, 1).forEach((it, i) => {
        const k = out(prog(t, tempo(item, P, it.quando), 0.6));
        if (k <= 0.01) return;
        const xf = CX + sinal * (W + 120) * (i + 1), x = CX + (xf - CX) * k;
        const xa = CX + sinal * (W / 2), xb = x - sinal * (W / 2);
        s += `<line x1="${xa}" y1="${Y + H / 2}" x2="${xb}" y2="${Y + H / 2}" stroke="${T.acento}" stroke-width="6" stroke-linecap="round" stroke-dasharray="2 16" opacity="${CL(k)}"/>`;
        if (i === 0) s += `<g opacity="${CL(k)}">${txt(xf, Y - 26, nome.toUpperCase(), 30, T.g1 ? T.enfase : T.rot, 700, "middle", `letter-spacing="6"`)}</g>`;
        s += caixa(x, Y, it.texto, k, false);
      });
    };
    lado(c.antes, -1, "antes");
    lado(c.depois, 1, "depois");
    return moldura(item, t, T, s);
  }

  /* Inscricao (27/11/2026): SOBREPOSICAO no terco inferior, sem fundo (sai com alfa; item.sobreposicao = true). Icone do YouTube +
     botao vermelho "INSCREVER-SE"; o cursor entra e clica (vira cinza "INSCRITO"); depois clica no sino, que balanca.
     Campos: quando (palavra do clique no botao, ex. "inscreve"), quandoSino (ex. "sininho"), texto, textoInscrito. */
  function inscricao(item, t, P) {
    const c = item.cena, tl = t - item.inicio, d = item.duracao;
    const tB = tempo(item, P, c.quando || "inscreve"), tS = Math.max(tempo(item, P, c.quandoSino || "sininho"), tB + 1.2);
    const ent = out(prog(tl, 0, 0.45)), sai = 1 - prog(tl, d - 0.4, 0.4), op = CL(Math.min(ent, sai));
    const H = 96, wI = 136, wB = 400, wS = 104, gap = 28, W = wI + gap + wB + gap + wS;
    const x0 = 960 - W / 2, y0 = 860, xB = x0 + wI + gap, xS = xB + wB + gap;
    const inscrito = t >= tB + 0.12, kClique = 1 - 0.06 * Math.sin(Math.PI * prog(t, tB - 0.05, 0.25));
    const kSino = 1 - 0.08 * Math.sin(Math.PI * prog(t, tS - 0.05, 0.25));
    const ang = t >= tS ? 22 * Math.exp(-2.2 * (t - tS)) * Math.sin(2 * Math.PI * 3.2 * (t - tS)) : 0;
    const sombra = `<defs><filter id="si_${item.id}" x="-20%" y="-30%" width="140%" height="190%"><feDropShadow dx="0" dy="6" stdDeviation="9" flood-color="#000000" flood-opacity="0.35"/></filter></defs>`;
    let s = sombra + `<g filter="url(#si_${item.id})">`;
    /* icone do YouTube */
    s += `<rect x="${x0}" y="${y0}" width="${wI}" height="${H}" rx="26" fill="#FF0000"/>` +
      `<polygon points="${x0 + wI / 2 - 16},${y0 + 26} ${x0 + wI / 2 - 16},${y0 + H - 26} ${x0 + wI / 2 + 24},${y0 + H / 2}" fill="#FFFFFF"/>`;
    /* botao inscrever-se / inscrito */
    const cxB = xB + wB / 2, cyB = y0 + H / 2;
    s += `<g transform="translate(${cxB} ${cyB}) scale(${kClique}) translate(${-cxB} ${-cyB})">` +
      `<rect x="${xB}" y="${y0}" width="${wB}" height="${H}" rx="${H / 2}" fill="${inscrito ? "#E5E7EB" : "#FF0000"}"/>` +
      txt(cxB, cyB + 15, inscrito ? (c.textoInscrito || "INSCRITO") : (c.texto || "INSCREVER-SE"), 42, inscrito ? "#374151" : "#FFFFFF", 800, "middle", `letter-spacing="1"`) + `</g>`;
    /* sino */
    const cxS = xS + wS / 2, cyS = y0 + H / 2, ativo = t >= tS;
    const corS = ativo ? "#F97316" : "#0F172A";
    s += `<g transform="translate(${cxS} ${cyS}) scale(${kSino}) translate(${-cxS} ${-cyS})">` +
      `<rect x="${xS}" y="${y0}" width="${wS}" height="${H}" rx="${H / 2}" fill="#FFFFFF" stroke="${ativo ? "#F97316" : "#0D9488"}" stroke-width="3"/>` +
      `<g transform="translate(${cxS} ${cyS - 22}) rotate(${ang}) translate(0 22)">` +
      `<path d="M -22 10 Q -22 -26 0 -28 Q 22 -26 22 10 L 28 18 L -28 18 Z" fill="${corS}"/>` +
      `<circle cx="0" cy="25" r="6" fill="${corS}"/><circle cx="0" cy="-30" r="4.5" fill="${corS}"/></g>`;
    if (ativo && t - tS < 1.6) {
      const ko = CL(1 - (t - tS) / 1.6);
      [-1, 1].forEach((sg) => {
        s += `<path d="M ${cxS + sg * 36} ${cyS - 18} Q ${cxS + sg * 46} ${cyS} ${cxS + sg * 36} ${cyS + 18}" fill="none" stroke="#F97316" stroke-width="4" stroke-linecap="round" opacity="${ko}"/>`;
      });
    }
    s += `</g></g>`;
    /* cursor: entra pela direita, clica no botao em tB e no sino em tS */
    const pB = [cxB + 60, cyB + 10], pS = [cxS + 8, cyS + 12], pIni = [1500, 1060];
    let cx, cy;
    if (t < tB) { const k = out(prog(t, tB - 0.7, 0.65)); cx = pIni[0] + (pB[0] - pIni[0]) * k; cy = pIni[1] + (pB[1] - pIni[1]) * k; }
    else if (t < tS) { const k = out(prog(t, Math.max(tB + 0.35, tS - 0.7), 0.6)); cx = pB[0] + (pS[0] - pB[0]) * k; cy = pB[1] + (pS[1] - pB[1]) * k; }
    else { cx = pS[0]; cy = pS[1]; }
    const opC = CL(prog(t, tB - 0.75, 0.2)) * (1 - prog(t, tS + 0.9, 0.3));
    const kc = (t >= tB - 0.05 && t < tB + 0.15) || (t >= tS - 0.05 && t < tS + 0.15) ? 0.88 : 1;
    s += `<g opacity="${CL(opC)}" transform="translate(${cx} ${cy}) scale(${1.25 * kc})">` +
      `<path d="M0 0 L0 34 L9 26 L15 40 L21 37 L15 24 L27 24 Z" fill="#FFFFFF" stroke="#0F172A" stroke-width="2.5" stroke-linejoin="round"/></g>`;
    return `<g opacity="${op}" transform="translate(0 ${(1 - ent) * 40})">${s}</g>`;
  }

  /* ==== Modelos dinamicos (29/11/2026, padroes/17 secao "Layouts e modelos dinamicos") ====
     Desenham direto na caixa do layout (caixaLayout), com tamanhos medidos pelos avancos reais do Inter; cada elemento entra na palavra
     dita (quando / palavras.json). Ficam legiveis em todos os layouts, inclusive cartao_cam e texto_lateral. */
  const CARS = " !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~áàâãéêíóôõúüçÁÀÂÃÉÊÍÓÔÕÚÇ×–—…’“”";
  const AV = {
    900: "199,381,625,662,666,1044,695,372,388,388,608,693,373,475,373,412,711,452,646,669,702,666,675,595,679,675,373,378,693,693,693,601,1059,795,668,748,723,613,584,754,750,291,596,759,565,956,770,775,656,787,668,666,687,722,795,1082,786,775,694,388,412,388,500,493,401,597,646,603,646,606,422,647,649,296,296,606,296,943,649,625,646,646,434,588,399,649,632,877,609,636,590,505,405,505,693,597,597,597,597,606,606,296,625,625,625,649,649,603,795,795,795,795,613,613,291,775,775,775,722,748,693,500,1000,1119,353,625,610",
    700: "237,338,552,649,655,1016,672,339,377,377,559,679,334,468,334,388,674,431,630,646,676,639,649,582,651,649,334,343,679,679,679,560,1016,747,662,740,722,607,587,750,747,281,584,719,565,932,762,771,648,777,657,655,667,732,747,1038,738,731,664,377,388,377,487,476,365,581,630,588,630,596,398,632,623,271,271,580,271,913,623,613,630,630,407,560,366,623,600,850,580,602,573,469,372,469,679,581,581,581,581,596,596,271,613,613,613,623,623,588,747,747,747,747,607,607,281,771,771,771,732,740,679,500,1000,1002,311,540,532",
    500: "267,304,494,639,646,993,653,313,369,369,521,667,303,462,303,370,646,415,616,627,656,618,630,571,629,630,303,315,667,667,667,527,982,709,657,733,722,603,589,748,745,272,575,688,565,913,756,767,642,769,648,646,653,740,709,1003,701,696,641,369,370,369,477,463,337,568,618,577,618,587,379,620,602,252,252,559,252,888,602,604,618,618,387,539,340,602,575,829,557,575,559,440,346,440,667,568,568,568,568,587,587,252,604,604,604,602,602,577,709,709,709,709,603,603,272,767,767,767,740,733,667,500,1000,910,277,474,471",
  };
  for (const k in AV) AV[k] = AV[k].split(",").map(Number);
  /* Largura de um texto em px (sem kerning): peso 900/800 usa Inter Black, 600/700 Bold, ate 500 Medium; ls = letter-spacing em px. */
  function larg(s, tam, peso, ls) {
    const tab = AV[peso >= 800 ? 900 : peso >= 600 ? 700 : 500];
    let n = 0, q = 0;
    for (const ch of String(s)) { const i = CARS.indexOf(ch); n += i >= 0 ? tab[i] : 640; q++; }
    return (n * tam) / 1000 + (ls || 0) * q;
  }
  const lsTit = (tam) => -0.035 * tam;
  /* Quebra palavras em linhas que cabem em largMax. */
  function quebrar(pals, tam, largMax, peso, ls) {
    const L = [[]];
    pals.forEach((p) => {
      const cur = L[L.length - 1];
      if (cur.length && larg(cur.concat(p).join(" "), tam, peso, ls) > largMax) L.push([p]); else cur.push(p);
    });
    return L.map((l) => l.join(" "));
  }
  /* Maior tamanho (ate tamMax) em que o texto cabe em ate maxLinhas linhas de largMax. */
  function ajustar(s, tamMax, largMax, peso, maxLinhas) {
    const pals = String(s || "").split(/\s+/).filter(Boolean);
    let tam = tamMax, linhas = quebrar(pals, tam, largMax, peso);
    while (tam > 18 && (linhas.length > maxLinhas || linhas.some((l) => larg(l, tam, peso) > largMax))) { tam -= 2; linhas = quebrar(pals, tam, largMax, peso); }
    return { tam, linhas };
  }
  /* Mistura de duas cores #RRGGBB. */
  function mistura(a, b, k) {
    k = CL(k);
    const pa = [1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16)), pb = [1, 3, 5].map((i) => parseInt(b.slice(i, i + 2), 16));
    return "#" + pa.map((v, i) => Math.round(v + (pb[i] - v) * k).toString(16).padStart(2, "0")).join("");
  }
  const mola = (x) => (x <= 0 ? 0 : 1 - Math.exp(-6 * x) * Math.cos(11 * x)); /* x em segundos desde a entrada */
  /* Tempo de cada palavra de uma frase: busca em sequencia a partir de t0 (palavra igual, ou contida se tiver 4+ letras),
     ate 2,5 s depois da anterior; sem achar, entra 0,2 s depois da anterior. */
  function temposPalavras(P, pals, t0) {
    const r = [];
    let ult = t0;
    pals.forEach((w, i) => {
      if (i === 0) { r.push(t0); return; }
      const a = norm(w);
      const p = a ? P.find((p) => p.t > ult + 0.01 && p.t <= ult + 2.5 && (norm(p.w) === a || (a.length >= 4 && norm(p.w).includes(a)))) : null;
      ult = p ? p.t : ult + 0.2;
      r.push(ult);
    });
    return r;
  }
  /* Tema dos modelos novos: no texto_lateral o texto fica sempre branco com destaque ambar (sobre a imagem da webcam). */
  function temaNovo(item, padrao) {
    const T = temaDe(item.cena, padrao || "escuro");
    if (!ehTransp(item) || T.vidro) return T;
    return Object.assign({}, T, { tf: "#FFFFFF", sf: "#F1F1F1", acento2: "#FBB024", rot: "#FFD58A", mono: true });
  }
  const corTit = (T) => T.tf || T.texto, corSub = (T) => T.sf || T.suave;
  /* Cabecalho comum: rotulo + titulo opcional dentro da caixa; devolve [svg, y onde o conteudo comeca]. */
  function cabecalho(item, T, B, tl) {
    const c = item.cena;
    let s = rotulo(T, c.rotulo, tl, B.y + 30, B.x), y = B.y + (c.rotulo ? 64 : 0);
    if (c.titulo) {
      const tt = Math.min(c.tamTitulo || 92, Math.max(44, B.w / 9.5));
      const aj = ajustar(c.titulo, tt, B.w, 900, 1);
      s += titulo(T, c.titulo, y + aj.tam * 0.92, aj.tam, tl, 900, B.x, B.w * 1.6);
      y += aj.tam * 1.35;
    }
    return [s, y];
  }
  function linhasTexto(x, y, linhas, tam, cor, peso, ancora, passo) {
    return linhas.map((l, i) => txt(x, y + i * (passo || tam * 1.18), l, tam, cor, peso, ancora || "start")).join("");
  }
  function marcaCheck(cx, cy, R, k, cor) {
    const L = 1.34 * R;
    return `<path d="M ${cx - 0.45 * R} ${cy + 0.02 * R} L ${cx - 0.12 * R} ${cy + 0.33 * R} L ${cx + 0.48 * R} ${cy - 0.32 * R}" fill="none" stroke="${cor}" stroke-width="${R * 0.2}" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="${L}" stroke-dashoffset="${L * (1 - CL(k))}"/>`;
  }
  function marcaX(cx, cy, R, k, cor) {
    const a = 0.34 * R, k1 = CL(k * 2), k2 = CL(k * 2 - 1), sw = R * 0.2;
    let s = k1 > 0 ? `<line x1="${cx - a}" y1="${cy - a}" x2="${cx - a + 2 * a * k1}" y2="${cy - a + 2 * a * k1}" stroke="${cor}" stroke-width="${sw}" stroke-linecap="round"/>` : "";
    if (k2 > 0) s += `<line x1="${cx + a}" y1="${cy - a}" x2="${cx + a - 2 * a * k2}" y2="${cy - a + 2 * a * k2}" stroke="${cor}" stroke-width="${sw}" stroke-linecap="round"/>`;
    return s;
  }
  const VERDE_OK = "#16A34A", VERMELHO = "#DC2626";

  /* Titulo cinetico: frase grande (Inter Black) que entra palavra a palavra quando cada palavra e dita: escala 1,35 -> 1 com
     overshoot e subida de 40 px; as palavras de "destaque" entram brancas e viram a cor de destaque 0,2 s depois, com um pulso.
     Campos: rotulo, frase (texto) ou linhas [texto] (quebra manual), destaque (palavra ou lista), quando (1a palavra; padrao = a 1a
     palavra da frase), tam (opcional), alinhar ('esq' padrao | 'dir'). */
  function titulo_cinetico(item, t, P) {
    const c = item.cena, T = temaNovo(item), B = caixaLayout(item), tl = t - item.inicio;
    const manual = Array.isArray(c.linhas) ? c.linhas.map((l) => String(l.texto ?? l)) : null;
    const todas = (manual ? manual.join(" ") : String(c.frase || "")).split(/\s+/).filter(Boolean);
    const dest = new Set([].concat(c.destaque || []).flatMap((d) => String(d).split(/\s+/)).map(norm));
    const ts = temposPalavras(P, todas, tempo(item, P, c.quando || todas[0]));
    const topo = B.y + (c.rotulo ? 70 : 0), hDisp = B.y + B.h - topo, maxL = manual ? manual.length : (B.w < 800 ? 4 : 3);
    const fazer = (tam) => (manual ? manual : quebrar(todas, tam, B.w, 900, lsTit(tam)));
    let tam = c.tam || Math.min(180, B.w / 4), linhas = fazer(tam);
    while (!c.tam && tam > 40 && (linhas.length > maxL || linhas.some((l) => larg(l, tam, 900, lsTit(tam)) > B.w) || linhas.length * tam * 1.06 > hDisp)) { tam -= 4; linhas = fazer(tam); }
    const passo = tam * 1.06, dir = c.alinhar === "dir";
    let y = topo + (hDisp - linhas.length * passo) / 2 + tam * 0.8, k = 0;
    let s = rotulo(T, c.rotulo, tl, B.y + 30, B.x);
    const esp = larg(" ", tam, 900, lsTit(tam));
    linhas.forEach((l) => {
      const pals = l.split(" ").filter(Boolean);
      let x = dir ? B.x + B.w - larg(l, tam, 900, lsTit(tam)) : B.x;
      pals.forEach((w) => {
        const tw = ts[k++] ?? item.inicio, p = prog(t, tw, 0.42), pw = larg(w, tam, 900, lsTit(tam));
        if (p > 0) {
          const e = back(p), isD = dest.has(norm(w)), kc = isD ? prog(t, tw + 0.2, 0.25) : 0;
          const pulso = isD ? 1 + 0.1 * Math.sin(Math.PI * prog(t, tw + 0.2, 0.35)) : 1;
          const cx = x + pw / 2, cy = y - tam * 0.36, sc = (1.35 - 0.35 * e) * pulso;
          const cor = isD ? mistura(corTit(T), T.acento2, kc) : corTit(T);
          s += `<g opacity="${CL(p * 2.5)}" transform="translate(${cx.toFixed(1)} ${(cy + (1 - out(p)) * 40).toFixed(1)}) scale(${sc.toFixed(3)}) translate(${(-cx).toFixed(1)} ${(-cy).toFixed(1)})">` +
            `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" font-family="${FONTE}" font-size="${tam}" font-weight="900" fill="${cor}" letter-spacing="${lsTit(tam).toFixed(1)}">${esc(w)}</text></g>`;
        }
        x += pw + esp;
      });
      y += passo;
    });
    return moldura(item, t, T, s, true);
  }

  /* Lista com check: itens em cartoes que entram na palavra dita, com circulo verde e check desenhado (ou vermelho com X para
     "o que nao fazer"). Campos: rotulo, titulo, itens [{texto, quando, marca: 'check' | 'x'}], marca (padrao da lista), destaque
     (indice do item principal: cartao azul com texto branco). */
  function lista_check(item, t, P) {
    const c = item.cena, T = temaNovo(item), B = caixaLayout(item), tl = t - item.inicio;
    const itens = c.itens || [], n = Math.max(itens.length, 1);
    let [s, yTop] = cabecalho(item, T, B, tl);
    yTop += 10;
    const gap = 22, h = Math.min(B.w < 800 ? 150 : 124, (B.y + B.h - yTop - gap * (n - 1)) / n);
    yTop += Math.max(0, (B.y + B.h - yTop - (n * h + (n - 1) * gap)) / 2.4); /* bloco um pouco acima do centro */
    itens.forEach((it, i) => {
      const t0 = tempo(item, P, it.quando), p = prog(t, t0, 0.45);
      if (p <= 0) return;
      const e = out(p), y = yTop + i * (h + gap), x = B.x - (1 - e) * 60, ok = (it.marca || c.marca || "check") !== "x", dest = c.destaque === i;
      const R = h * 0.3, cx = x + h * 0.52, cy = y + h / 2, tx = x + h * 1.02;
      const aj = ajustar(it.texto, Math.min(h * 0.4, 52), B.w - h * 1.02 - 28, 700, 2), passo = aj.tam * 1.16;
      const kc = back(prog(t, t0 + 0.12, 0.35)), kd = out(prog(t, t0 + 0.3, 0.35));
      s += `<g opacity="${CL(p * 2)}">` + cartao(x, y, B.w, h, T, item.id + "_" + i, dest ? T.acento : undefined);
      s += `<circle cx="${cx}" cy="${cy}" r="${Math.max(0, R * kc)}" fill="${ok ? VERDE_OK : VERMELHO}"/>`;
      s += ok ? marcaCheck(cx, cy, R, kd, "#FFFFFF") : marcaX(cx, cy, R, kd, "#FFFFFF");
      s += linhasTexto(tx, cy - ((aj.linhas.length - 1) * passo) / 2 + aj.tam * 0.36, aj.linhas, aj.tam, dest ? "#FFFFFF" : T.texto, 700, "start", passo);
      s += `</g>`;
    });
    return moldura(item, t, T, s, true);
  }

  /* Comparacao: dois cartoes lado a lado (empilhados em caixa estreita), cada um com cabecalho e itens que entram na fala; selo ambar
     entre eles; na palavra "quandoVencedor" o vencedor ganha borda azul, selo com check e cresce 4%, e o outro fica apagado.
     Campos: rotulo, titulo, esquerda / direita {titulo, quando, itens [{texto, quando}]}, vencedor ('esquerda' | 'direita'),
     quandoVencedor, selo (texto do selo, padrao "VS"). */
  function comparacao(item, t, P) {
    const c = item.cena, T = temaNovo(item), B = caixaLayout(item), tl = t - item.inicio;
    let [s, yTop] = cabecalho(item, T, B, tl);
    yTop += 10;
    const vert = B.w < 900, gap = vert ? 64 : 100, lados = [c.esquerda || {}, c.direita || {}];
    const W = vert ? B.w : (B.w - gap) / 2, H = vert ? (B.y + B.h - yTop - gap) / 2 : B.y + B.h - yTop;
    const kV = c.vencedor ? out(prog(t, tempo(item, P, c.quandoVencedor), 0.4)) : 0;
    lados.forEach((L, i) => {
      const x = vert ? B.x : B.x + i * (W + gap), y = vert ? yTop + i * (H + gap) : yTop;
      const p = back(prog(t, tempo(item, P, L.quando), 0.45));
      if (p <= 0.01) return;
      const ven = c.vencedor === (i ? "direita" : "esquerda"), per = c.vencedor && !ven;
      const sc = (0.92 + 0.08 * p) * (ven ? 1 + 0.04 * kV : 1), cx = x + W / 2, cy = y + H / 2;
      s += `<g opacity="${CL(p) * (per ? 1 - 0.5 * kV : 1)}" transform="translate(${cx} ${cy}) scale(${sc.toFixed(3)}) translate(${-cx} ${-cy})">`;
      s += cartao(x, y, W, H, T, item.id + "_c" + i);
      if (ven && kV > 0) s += `<rect x="${x}" y="${y}" width="${W}" height="${H}" rx="22" fill="none" stroke="${T.acento}" stroke-width="${(8 * kV).toFixed(1)}"/>`;
      const pad = vert ? 30 : 44, ajH = ajustar(L.titulo || "", Math.min(64, H * 0.2), W - 2 * pad - (ven ? 70 : 0), 900, 1);
      s += txt(x + pad, y + pad + ajH.tam * 0.85, ajH.linhas[0] || "", ajH.tam, ven ? mistura(T.texto, T.acento, kV) : T.texto, 900, "start", `letter-spacing="${lsTit(ajH.tam).toFixed(1)}"`);
      const it = L.itens || [], y0 = y + pad + ajH.tam * 1.3, passoMax = (y + H - pad - y0) / Math.max(it.length, 1);
      it.forEach((d, j) => {
        const q = prog(t, tempo(item, P, d.quando), 0.4);
        if (q <= 0) return;
        const duas = passoMax > 90, aj = ajustar(d.texto, Math.min(44, passoMax * (duas ? 0.42 : 0.62)), W - 2 * pad - 34, 700, duas ? 2 : 1), yy = y0 + j * passoMax + aj.tam;
        s += `<g opacity="${CL(q * 2)}" transform="translate(${(1 - out(q)) * 24} 0)"><circle cx="${x + pad + 9}" cy="${yy - aj.tam * 0.34}" r="9" fill="${ven ? T.acento : T.neutra}"/>` +
          linhasTexto(x + pad + 34, yy, aj.linhas, aj.tam, T.texto, 700, "start") + `</g>`;
      });
      if (ven && kV > 0) {
        const bx = x + W - pad - 26, by = y + pad + ajH.tam * 0.5, R = 30 * back(kV);
        s += `<circle cx="${bx}" cy="${by}" r="${Math.max(0, R)}" fill="${VERDE_OK}"/>${marcaCheck(bx, by, 30, prog(t, tempo(item, P, c.quandoVencedor) + 0.2, 0.3), "#FFFFFF")}`;
      }
      s += `</g>`;
    });
    const kS = back(prog(t, tempo(item, P, (c.direita || {}).quando) + 0.15, 0.4));
    if (kS > 0.01) {
      const sx = vert ? B.x + W / 2 : B.x + W + gap / 2, sy = vert ? yTop + H + gap / 2 : yTop + H / 2, r = 54 * kS, selo = c.selo || "VS";
      s += `<circle cx="${sx}" cy="${sy}" r="${r}" fill="#FBB024" stroke="#141414" stroke-width="4"/>` +
        txt(sx, sy + 13 * kS, selo, (selo.length > 2 ? 28 : 38) * kS, "#141414", 900);
    }
    return moldura(item, t, T, s, true);
  }

  /* Prompt: janela de chat creme; o prompt e digitado (cursor laranja) a partir de prompt.quando e a resposta da IA aparece palavra a
     palavra quando cada palavra e dita a partir de resposta.quando (texto da fala). Campos: rotulo (padrao "SEU PROMPT"), titulo,
     prompt {texto, quando, destaque: [palavras realcadas em ambar depois de digitadas]}, resposta {texto, quando}, nome_ia (padrao "IA"). */
  function prompt(item, t, P) {
    const c = item.cena, T = temaNovo(item), B = caixaLayout(item), tl = t - item.inicio;
    const cc = Object.assign({}, c, { rotulo: c.rotulo ?? "Seu prompt" });
    let [s, yTop] = cabecalho(Object.assign({}, item, { cena: cc }), T, B, tl);
    yTop += 6;
    const pr = c.prompt || {}, rs = c.resposta || {}, barra = 62, pad = 32, av = 34;
    const tam = Math.max(30, Math.min(52, B.w / 24)), passo = tam * 1.3, wBal = B.w * (B.w < 800 ? 0.86 : 0.74) - 2 * pad;
    const lp = quebrar(String(pr.texto || "").split(/\s+/).filter(Boolean), tam, wBal - 2 * 26, 500);
    const pals = String(rs.texto || "").split(/\s+/).filter(Boolean), wR = B.w - 2 * pad - 2 * av - 20;
    const lr = quebrar(pals, tam, wR - 2 * 26, 500), hP = lp.length * passo + 40;
    /* janela do tamanho do conteudo, um pouco acima do centro da caixa */
    const Hmax = B.y + B.h - yTop, H = Math.min(Hmax, barra + pad + hP + 30 + Math.max(lr.length * passo + 40, 2 * av) + pad + 10);
    yTop += (Hmax - H) / 2.4;
    const kJ = back(prog(tl, 0.05, 0.45)), jx = B.x + B.w / 2, jy = yTop + H / 2;
    s += `<g opacity="${CL(kJ)}" transform="translate(${jx} ${jy}) scale(${(0.94 + 0.06 * kJ).toFixed(3)}) translate(${-jx} ${-jy})">`;
    s += cartao(B.x, yTop, B.w, H, T, item.id);
    s += `<path d="M ${B.x} ${yTop + barra} H ${B.x + B.w}" stroke="${T.borda}" stroke-width="2"/>`;
    ["#E8722E", "#FBB024", "#16A34A"].forEach((cor, i) => { s += `<circle cx="${B.x + 40 + i * 32}" cy="${yTop + barra / 2}" r="9" fill="${cor}"/>`; });
    s += txt(B.x + B.w - 32, yTop + barra / 2 + 10, "CHAT", 26, T.suave, 700, "end", `font-family="${MONO}" letter-spacing="4"`).replace(`font-family="${FONTE}" `, "");
    /* balao do usuario (direita, escuro), digitando */
    const tP = tempo(item, P, pr.quando), total = lp.join(" ").length, nChar = Math.max(0, Math.floor((t - tP) / 0.035));
    const dest = new Set((pr.destaque || []).map(norm));
    const xP = B.x + B.w - pad - wBal, yP = yTop + barra + pad;
    const kP = out(prog(t, tP - 0.1, 0.3));
    if (kP > 0) {
      s += `<g opacity="${CL(kP)}"><rect x="${xP}" y="${yP}" width="${wBal}" height="${hP}" rx="24" fill="#141414"/>`;
      let resto = nChar, cur = null;
      lp.forEach((l, i) => {
        if (resto <= 0) return;
        const vis = l.slice(0, resto), y = yP + 20 + tam * 0.95 + i * passo;
        resto -= l.length + 1;
        const partes = vis.split(/(\s+)/).map((w) => (dest.has(norm(w)) && w.length === (l.split(/\s+/).find((x) => norm(x) === norm(w)) || "").length
          ? `<tspan fill="#FBB024">${esc(w)}</tspan>` : esc(w))).join("");
        s += `<text x="${xP + 26}" y="${y}" font-family="${FONTE}" font-size="${tam}" font-weight="500" fill="#FFFFFF" xml:space="preserve">${partes}</text>`;
        cur = { x: xP + 26 + larg(vis, tam, 500), y };
      });
      if (!cur) cur = { x: xP + 26, y: yP + 20 + tam * 0.95 };
      if (nChar < total + 20 && Math.floor(t * 2.5) % 2 === 0) s += `<rect x="${cur.x + 3}" y="${cur.y - tam * 0.8}" width="${tam * 0.12 + 2}" height="${tam * 0.98}" fill="#E8722E"/>`;
      s += `</g>`;
    }
    /* resposta da IA (esquerda, creme mais escuro, com avatar), palavra a palavra na fala */
    const tR = tempo(item, P, rs.quando || pals[0]);
    const ts = temposPalavras(P, pals, tR), xR = B.x + pad, yR = yP + hP + 30, hR = Math.min(lr.length * passo + 40, yTop + H - pad - yR);
    const fimP = tP + total * 0.035;
    if (t >= fimP && kP > 0) {
      s += `<circle cx="${xR + av}" cy="${yR + av}" r="${av}" fill="${T.acento}"/>` + txt(xR + av, yR + av + 11, c.nome_ia || "IA", 30, "#FFFFFF", 800);
      const bx = xR + 2 * av + 20;
      if (t < tR) { /* digitando... */
        s += `<rect x="${bx}" y="${yR}" width="150" height="${tam + 40}" rx="24" fill="${T.vidro ? "#FFFFFF" : "#E9DFCD"}" fill-opacity="${T.vidro ? 0.16 : 1}"/>`;
        [0, 1, 2].forEach((i) => { s += `<circle cx="${bx + 45 + i * 30}" cy="${yR + (tam + 40) / 2}" r="8" fill="${T.suave}" opacity="${0.35 + 0.65 * (Math.floor(t * 4 - i) % 3 === 0 ? 1 : 0)}"/>`; });
      } else {
        s += `<rect x="${bx}" y="${yR}" width="${wR}" height="${hR}" rx="24" fill="${T.vidro ? "#FFFFFF" : "#E9DFCD"}" fill-opacity="${T.vidro ? 0.16 : 1}"/>`;
        let k = 0;
        lr.forEach((l, i) => {
          const y = yR + 20 + tam * 0.95 + i * passo;
          if (y > yR + hR) { k += l.split(" ").length; return; }
          let x = bx + 26;
          l.split(" ").forEach((w) => {
            const q = prog(t, ts[k++] ?? tR, 0.2);
            if (q > 0) s += `<text x="${x.toFixed(1)}" y="${y}" font-family="${FONTE}" font-size="${tam}" font-weight="500" fill="${T.texto}" opacity="${CL(q)}">${esc(w)}</text>`;
            x += larg(w + " ", tam, 500);
          });
        });
      }
    }
    s += `</g>`;
    return moldura(item, t, T, s, true);
  }

  /* Linha do tempo: linha horizontal (vertical em caixa estreita) com marcos que acendem em sequencia na palavra dita; a linha de
     progresso corre ate o marco atual. Campos: rotulo, titulo, marcos [{rotulo (ex.: ano), texto, quando}], destaque (indice do marco
     em laranja). So datas e fatos ditos na fala. */
  function linha_tempo(item, t, P) {
    const c = item.cena, T = temaNovo(item), B = caixaLayout(item), tl = t - item.inicio;
    let [s, yTop] = cabecalho(item, T, B, tl);
    const M = c.marcos || [], n = Math.max(M.length, 1), vert = B.w < 800;
    const tm = M.map((m) => tempo(item, P, m.quando));
    const kL = out(prog(tl, 0.05, 0.5));
    if (!vert) {
      const wC = Math.min(440, (B.w - 28 * (n - 1)) / n), yL = yTop + (B.y + B.h - yTop) * 0.42, x0 = B.x + wC / 2, x1 = B.x + B.w - wC / 2, xs = M.map((m, i) => (n === 1 ? (x0 + x1) / 2 : x0 + (i * (x1 - x0)) / (n - 1)));
      s += `<line x1="${B.x}" y1="${yL}" x2="${B.x + B.w * kL}" y2="${yL}" stroke="${corTit(T)}" stroke-width="6" stroke-linecap="round" opacity="0.35"/>`;
      let xp = xs[0] ?? x0;
      M.forEach((m, i) => { if (i > 0) xp = xs[i - 1] + (xs[i] - xs[i - 1]) * out(prog(t, tm[i] - 0.3, 0.4)); });
      if (t >= (tm[0] ?? 1e9) - 0.3) s += `<line x1="${xs[0]}" y1="${yL}" x2="${xp}" y2="${yL}" stroke="${T.acento2}" stroke-width="10" stroke-linecap="round"/>`;
      const cel = (x1 - x0) / Math.max(n - 1, 1);
      M.forEach((m, i) => {
        const k = back(prog(t, tm[i], 0.45)), on = t >= tm[i], d = c.destaque === i, cor = d ? T.enfase : T.acento2;
        s += `<circle cx="${xs[i]}" cy="${yL}" r="${on ? 26 * Math.max(k, 0) + 0.01 : 16}" fill="${on ? cor : "none"}" stroke="${on ? "#FFFFFF" : corTit(T)}" stroke-width="${on ? 6 : 5}" opacity="${on ? 1 : 0.55}"/>`;
        if (on && t - tm[i] < 1.2) { const q = (t - tm[i]) / 1.2; s += `<circle cx="${xs[i]}" cy="${yL}" r="${30 + 46 * q}" fill="none" stroke="${cor}" stroke-width="4" opacity="${0.7 * (1 - q)}"/>`; }
        if (!on) return;
        const ajR = ajustar(m.rotulo || "", 76, Math.max(cel, wC) - 20, 900, 1);
        s += `<g opacity="${CL(k)}" transform="translate(0 ${(1 - CL(k)) * 20})">` + txt(xs[i], yL - 56, ajR.linhas[0] || "", ajR.tam, d ? T.enfase : corTit(T), 900, "middle", `letter-spacing="${lsTit(ajR.tam).toFixed(1)}"`);
        if (m.texto) {
          const aj = ajustar(m.texto, 42, wC - 36, 700, 3), hC = aj.linhas.length * aj.tam * 1.2 + 34;
          const xc = CL(xs[i] - wC / 2, B.x, B.x + B.w - wC);
          s += cartao(xc, yL + 54, wC, hC, T, item.id + "_m" + i) + linhasTexto(xc + wC / 2, yL + 54 + 17 + aj.tam * 0.95, aj.linhas, aj.tam, T.texto, 700, "middle");
        }
        s += `</g>`;
      });
    } else {
      const xL = B.x + 30, y0 = yTop + 50, y1 = B.y + B.h - 60, ys = M.map((m, i) => (n === 1 ? (y0 + y1) / 2 : y0 + (i * (y1 - y0)) / (n - 1)));
      s += `<line x1="${xL}" y1="${yTop}" x2="${xL}" y2="${yTop + (B.y + B.h - yTop) * kL}" stroke="${corTit(T)}" stroke-width="6" stroke-linecap="round" opacity="0.35"/>`;
      let yp = ys[0] ?? y0;
      M.forEach((m, i) => { if (i > 0) yp = ys[i - 1] + (ys[i] - ys[i - 1]) * out(prog(t, tm[i] - 0.3, 0.4)); });
      if (t >= (tm[0] ?? 1e9) - 0.3) s += `<line x1="${xL}" y1="${ys[0]}" x2="${xL}" y2="${yp}" stroke="${T.acento2}" stroke-width="10" stroke-linecap="round"/>`;
      M.forEach((m, i) => {
        const k = back(prog(t, tm[i], 0.45)), on = t >= tm[i], d = c.destaque === i, cor = d ? T.enfase : T.acento2;
        s += `<circle cx="${xL}" cy="${ys[i]}" r="${on ? 22 * Math.max(k, 0) + 0.01 : 14}" fill="${on ? cor : "none"}" stroke="${on ? "#FFFFFF" : corTit(T)}" stroke-width="5" opacity="${on ? 1 : 0.55}"/>`;
        if (!on) return;
        const aj = ajustar(m.rotulo || "", 60, B.w - 80, 900, 1), ajT = ajustar(m.texto || "", 32, B.w - 80, 700, 2);
        s += `<g opacity="${CL(k)}" transform="translate(${(1 - CL(k)) * 20} 0)">` + txt(xL + 50, ys[i] + aj.tam * 0.3, aj.linhas[0] || "", aj.tam, d ? T.enfase : corTit(T), 900, "start") +
          linhasTexto(xL + 52, ys[i] + aj.tam * 0.3 + ajT.tam * 1.3, ajT.linhas, ajT.tam, corSub(T), 600, "start") + `</g>`;
      });
    }
    return moldura(item, t, T, s, true);
  }

  /* Icones simples (traco ou preenchimento na cor "c", fundo "f"), desenhados num quadro de -50 a 50. */
  const ICONES = {
    martelo: (c) => `<g transform="rotate(-40) translate(4 4)"><line x1="0" y1="-12" x2="0" y2="46" stroke="${c}" stroke-width="10" stroke-linecap="round"/><rect x="-32" y="-40" width="58" height="26" rx="6" fill="${c}"/><path d="M26 -36 Q40 -30 38 -16" fill="none" stroke="${c}" stroke-width="8" stroke-linecap="round"/></g>`,
    carro: (c, f) => `<path d="M-46 16 L-46 0 Q-46 -7 -39 -9 L-27 -11 L-16 -28 Q-13 -32 -8 -32 L18 -32 Q23 -32 26 -28 L37 -11 L43 -9 Q48 -7 48 0 L48 16 Z" fill="${c}"/><path d="M-12 -26 L-20 -13 L-2 -13 L-2 -26 Z M4 -26 L4 -13 L29 -13 L21 -26 Z" fill="${f}"/><circle cx="-24" cy="17" r="12" fill="${c}" stroke="${f}" stroke-width="5"/><circle cx="26" cy="17" r="12" fill="${c}" stroke="${f}" stroke-width="5"/>`,
    bicicleta: (c) => `<g fill="none" stroke="${c}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"><circle cx="-27" cy="14" r="18"/><circle cx="27" cy="14" r="18"/><path d="M-27 14 L-8 -14 L18 -14 L27 14 M-8 -14 L2 14 L18 -14 M-16 -24 L-1 -24 M18 -14 L14 -27 L24 -27"/></g>`,
    aviao: (c) => `<path d="M0 -46 Q7 -46 7 -36 L7 -10 L46 13 L46 22 L7 9 L7 30 L17 38 L17 45 L0 40 L-17 45 L-17 38 L-7 30 L-7 9 L-46 22 L-46 13 L-7 -10 L-7 -36 Q-7 -46 0 -46 Z" fill="${c}"/>`,
    calculadora: (c) => `<rect x="-30" y="-46" width="60" height="92" rx="10" fill="none" stroke="${c}" stroke-width="6"/><rect x="-19" y="-35" width="38" height="20" rx="4" fill="${c}"/>` +
      [-2, 14, 30].map((y) => [-14, 0, 14].map((x) => `<circle cx="${x}" cy="${y}" r="5" fill="${c}"/>`).join("")).join(""),
    moeda: (c) => `<circle r="42" fill="none" stroke="${c}" stroke-width="7"/><circle r="31" fill="none" stroke="${c}" stroke-width="3"/><text x="0" y="17" text-anchor="middle" font-family="${FONTE}" font-size="48" font-weight="900" fill="${c}">$</text>`,
    cerebro: (c) => `<g fill="none" stroke="${c}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"><path d="M-3 -38 C-22 -46 -40 -32 -35 -16 C-48 -10 -46 10 -33 14 C-36 30 -18 40 -3 33 Z"/><path d="M3 -38 C22 -46 40 -32 35 -16 C48 -10 46 10 33 14 C36 30 18 40 3 33 Z"/><path d="M-21 -20 Q-11 -15 -14 -3 M21 -20 Q11 -15 14 -3 M-24 15 Q-15 10 -10 19 M24 15 Q15 10 10 19"/></g>`,
    codigo: (c) => `<path d="M-18 -26 L-42 0 L-18 26 M18 -26 L42 0 L18 26 M9 -36 L-9 36" fill="none" stroke="${c}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>`,
    robo: (c, f) => `<line x1="0" y1="-28" x2="0" y2="-40" stroke="${c}" stroke-width="6"/><circle cx="0" cy="-44" r="6" fill="${c}"/><rect x="-34" y="-28" width="68" height="56" rx="14" fill="${c}"/><circle cx="-14" cy="-5" r="8" fill="${f}"/><circle cx="14" cy="-5" r="8" fill="${f}"/><rect x="-14" y="11" width="28" height="6" rx="3" fill="${f}"/><rect x="-44" y="-10" width="8" height="22" rx="3" fill="${c}"/><rect x="36" y="-10" width="8" height="22" rx="3" fill="${c}"/>`,
    pessoa: (c) => `<circle cx="0" cy="-22" r="17" fill="${c}"/><path d="M-32 42 Q-32 4 0 4 Q32 4 32 42 Z" fill="${c}"/>`,
    corrida: (c) => `<circle cx="10" cy="-36" r="10" fill="${c}"/><path d="M5 -22 L-4 6 L12 22 L8 42 M-4 6 L-20 20 L-36 18 M2 -16 L18 -4 L32 -10 M2 -16 L-14 -6 L-24 -16" fill="none" stroke="${c}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>`,
    grafico: (c) => `<path d="M-40 -40 L-40 40 L42 40" fill="none" stroke="${c}" stroke-width="6" stroke-linecap="round"/><rect x="-28" y="12" width="16" height="22" rx="3" fill="${c}"/><rect x="-4" y="-4" width="16" height="38" rx="3" fill="${c}"/><rect x="20" y="-22" width="16" height="56" rx="3" fill="${c}"/><path d="M-30 -6 L-6 -24 L8 -14 L34 -38 M22 -38 L34 -38 L34 -26" fill="none" stroke="${c}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>`,
    lampada: (c) => `<path d="M-14 18 Q-15 6 -24 -4 A27 27 0 1 1 24 -4 Q15 6 14 18 Z" fill="none" stroke="${c}" stroke-width="6" stroke-linejoin="round"/><path d="M-11 28 L11 28 M-7 38 L7 38 M0 -26 L0 -8" stroke="${c}" stroke-width="6" stroke-linecap="round"/>`,
    relogio: (c) => `<circle r="42" fill="none" stroke="${c}" stroke-width="7"/><path d="M0 0 L0 -26 M0 0 L19 11" stroke="${c}" stroke-width="7" stroke-linecap="round"/><circle r="5" fill="${c}"/>`,
    chat: (c) => `<path d="M-40 -30 Q-40 -38 -32 -38 L32 -38 Q40 -38 40 -30 L40 12 Q40 20 32 20 L-4 20 L-22 38 L-20 20 L-32 20 Q-40 20 -40 12 Z" fill="none" stroke="${c}" stroke-width="6" stroke-linejoin="round"/><circle cx="-16" cy="-9" r="5" fill="${c}"/><circle cx="0" cy="-9" r="5" fill="${c}"/><circle cx="16" cy="-9" r="5" fill="${c}"/>`,
    foguete: (c, f) => `<path d="M0 -46 Q22 -26 18 14 L-18 14 Q-22 -26 0 -46 Z" fill="${c}"/><circle cx="0" cy="-14" r="8" fill="${f}"/><path d="M-18 0 L-32 22 L-16 18 Z M18 0 L32 22 L16 18 Z" fill="${c}"/><path d="M-8 20 L0 40 L8 20" fill="#E8722E"/>`,
    check: (c) => marcaCheck(0, 0, 60, 1, c),
    x: (c) => marcaX(0, 0, 60, 1, c),
  };

  /* Icones: fileira (grade de 2 linhas a partir de 6; 2 colunas em caixa estreita) de icones simples em circulos creme que entram com
     mola na palavra dita, com legenda embaixo. Campos: rotulo, titulo, itens [{icone, texto, quando}], destaque (indice: circulo ambar).
     Icones: martelo, carro, bicicleta, aviao, calculadora, moeda, cerebro, codigo, robo, pessoa, corrida, grafico, lampada, relogio, chat,
     foguete, check, x. */
  function icones(item, t, P) {
    const c = item.cena, T = temaNovo(item), B = caixaLayout(item), tl = t - item.inicio;
    let [s, yTop] = cabecalho(item, T, B, tl);
    const its = c.itens || [], n = Math.max(its.length, 1);
    const cols = B.w < 800 ? Math.min(n, 2) : n <= 5 ? n : Math.ceil(n / 2), rows = Math.ceil(n / cols);
    const cw = B.w / cols, ch = (B.y + B.h - yTop) / rows, R = Math.min(cw * 0.34, ch * 0.3, 118);
    its.forEach((it, i) => {
      const col = i % cols, row = Math.floor(i / cols), nr = Math.min(cols, n - row * cols);
      const cx = B.x + (cols - nr) * cw / 2 + col * cw + cw / 2, cy = yTop + row * ch + ch * 0.42;
      const t0 = tempo(item, P, it.quando), m = mola(t - t0);
      if (t < t0) return;
      const d = c.destaque === i, f = d ? "#FBB024" : T.vidro ? "#FFFFFF" : (T.cartao || "#F6F0E6"), ic = ICONES[it.icone] || ICONES.check;
      s += `<g transform="translate(${cx.toFixed(1)} ${cy.toFixed(1)}) scale(${Math.max(0, m).toFixed(3)}) rotate(${((1 - m) * -14).toFixed(1)})">` +
        `<circle r="${R}" fill="${f}" stroke="${d || T.vidro ? "#FFFFFF" : T.borda}" stroke-width="${d ? 6 : 3}"/><g transform="scale(${(R / 72).toFixed(3)})">${ic("#141414", f)}</g></g>`;
      if (it.texto) {
        const aj = ajustar(it.texto, Math.min(44, R * 0.5), cw - 16, 700, 2), q = CL(prog(t, t0 + 0.15, 0.3));
        s += `<g opacity="${q}">${linhasTexto(cx, cy + R + 22 + aj.tam, aj.linhas, aj.tam, d ? T.acento2 : corTit(T), 800, "middle")}</g>`;
      }
    });
    return moldura(item, t, T, s, true);
  }

  /* Contador em caixa (cartao_cam e texto_lateral): numero grande no espaco livre, legenda quebrada e barra. */
  function contadorCaixa(item, t, P) {
    const c = item.cena, T = fora(temaNovo(item)), B = caixaLayout(item), tl = t - item.inicio;
    let s = rotulo(T, c.rotulo, tl, B.y + 30, B.x);
    const tv = tempo(item, P, c.quandoValor), tg = tempo(item, P, c.quandoLegenda || c.quandoValor);
    const n = Math.round(c.valor * out(prog(t, tv, 1.0))), final = (c.prefixo || "") + c.valor + (c.sufixo || "");
    const tam = Math.min(c.tam || 300, B.w / Math.max(1, larg(final, 1, 900) - 0.05 * final.length) * 0.98), y = B.y + B.h * 0.5;
    s += `<g opacity="${CL(prog(t, tv - 0.1, 0.25))}">${txt(B.x - 6, y, (c.prefixo || "") + n + (c.sufixo || ""), tam, T.enfase, 900, "start", `letter-spacing="${(-0.05 * tam).toFixed(1)}"`)}</g>`;
    const aj = ajustar(c.legenda || "", 64, B.w, 700, 3);
    s += `<g opacity="${CL(back(prog(t, tg + 0.3, 0.4)))}">${linhasTexto(B.x, y + aj.tam * 1.6, aj.linhas, aj.tam, T.texto, 700, "start")}</g>`;
    s += `<rect x="${B.x}" y="${y + aj.tam * 1.6 + aj.linhas.length * aj.tam * 1.18}" width="${Math.min(400, B.w * 0.6) * out(prog(t, tv + 0.5, 0.8))}" height="8" rx="4" fill="${T.acento}"/>`;
    return moldura(item, t, T, s, true);
  }

  /* Frase no modo transparente / texto_lateral: as linhas cabem na caixa do lado livre do rosto (mesmo destaque da frase). */
  function fraseCaixa(item, t, P) {
    const c = item.cena, T = temaNovo(item), B = caixaLayout(item), tl = t - item.inicio;
    let s = rotulo(T, c.rotulo, tl, B.y + 30, B.x);
    const n = c.linhas.length, topo = B.y + (c.rotulo ? 70 : 0), hDisp = B.y + B.h - topo;
    let tam = Math.min(120, ...c.linhas.map((l) => B.w / Math.max(1, larg(l.texto, 1, 900, -0.035))));
    tam = Math.min(tam, hDisp / (n * 1.12));
    c.linhas.forEach((ln, i) => {
      const p = back(prog(t, tempo(item, P, ln.quando), 0.45));
      if (p <= 0.01) return;
      const y = topo + (hDisp - n * tam * 1.12) / 2 + tam * 0.85 + i * tam * 1.12 + (1 - p) * 30, pal = ln.texto.split(" ");
      const dest = ln.estilo === "destaque";
      const corpo = !dest ? esc(ln.texto) : pal.length <= 2 ? `<tspan fill="${T.acento2}">${esc(ln.texto)}</tspan>`
        : `${esc(pal.slice(0, -1).join(" ") + " ")}<tspan fill="${T.acento2}">${esc(pal[pal.length - 1])}</tspan>`;
      s += `<text x="${B.x}" y="${y.toFixed(1)}" font-family="${FONTE}" font-size="${tam.toFixed(1)}" font-weight="900" fill="${corTit(T)}" opacity="${CL(p)}" xml:space="preserve" letter-spacing="${lsTit(tam).toFixed(1)}">${corpo}</text>`;
    });
    return moldura(item, t, T, s, true);
  }


  /* Cena transparente sobre a webcam (29/11/2026, feedback do draft 4): SO o texto (frase/palavras-chave animadas), sem rotulo nem
     caixa. Branco Inter Black com halo escuro suave (contraste local >= 4,5:1 sobre parede clara), destaque ambar #FBB024, palavra
     principal >= 64 px. item.pos = dir | esq | sup | inf | sup_esq | sup_dir | inf_esq | inf_dir (sem pos: alternancia posta pelo
     gerar_hyperframes.py / renderizar_cenas.mjs). Caixas sempre fora da area do rosto (x 640-1280, y 120-900 do quadro 1920x1080).
     As palavras entram em sequencia ate 1,2 s depois do inicio (ou antes, na palavra dita): nunca esperam a fala para aparecer. */
  const CAIXA_POS = {
    dir: { x: 1320, y: 150, w: 540, h: 780 }, esq: { x: 60, y: 150, w: 540, h: 780 },
    sup: { x: 140, y: 20, w: 1640, h: 200 }, inf: { x: 140, y: 880, w: 1640, h: 190 },
    sup_esq: { x: 60, y: 40, w: 560, h: 520 }, sup_dir: { x: 1300, y: 40, w: 560, h: 520 },
    inf_esq: { x: 60, y: 520, w: 560, h: 520 }, inf_dir: { x: 1300, y: 520, w: 560, h: 520 },
  };
  const AMBAR = "#FBB024";
  function textoSobre(item, t, P) {
    const c = item.cena, B0 = CAIXA_POS[item.pos] || CAIXA_POS[ladoLateral(item)] || CAIXA_POS.dir;
    const B = item.leg_y ? Object.assign({}, B0, { h: Math.max(140, Math.min(B0.h, item.leg_y - 24 - B0.y)) }) : B0; /* fora da faixa da legenda */
    const fonte = Array.isArray(c.linhas) ? c.linhas.map((l) => String(l.texto ?? l))
      : c.frase ? [String(c.frase)] : Array.isArray(c.itens) ? c.itens.map((x) => String(x.texto ?? x.titulo ?? x)).slice(0, 4)
      : Array.isArray(c.marcos) ? c.marcos.map((x) => String(x.texto ?? x.titulo ?? x)).slice(0, 4) : [String(c.titulo || c.rotulo || "")];
    const todas = fonte.join(" ").split(/\s+/).filter(Boolean);
    const dest = new Set([].concat(c.destaque || []).flatMap((d) => String(d).split(/\s+/)).map(norm));
    if (!dest.size && todas.length) dest.add(norm(todas[todas.length - 1]));
    const faixa = B.h < 300, maxL = faixa ? 2 : 5;
    let tam = 120, linhas = quebrar(todas, tam, B.w, 900, lsTit(tam));
    while (tam > 64 && (linhas.length > maxL || linhas.some((l) => larg(l, tam, 900, lsTit(tam)) > B.w) || linhas.length * tam * 1.1 > B.h)) { tam -= 4; linhas = quebrar(todas, tam, B.w, 900, lsTit(tam)); }
    const t0 = tempo(item, P, c.quando || todas[0]), falado = temposPalavras(P, todas, t0);
    const passo = tam * 1.1, alinhaDir = /dir$/.test(item.pos || "dir") && !faixa;
    let y = B.y + (B.h - linhas.length * passo) / 2 + tam * 0.8, k = 0, s = "";
    const esp = larg(" ", tam, 900, lsTit(tam));
    linhas.forEach((l) => {
      const pals = l.split(" ").filter(Boolean), lw = larg(l, tam, 900, lsTit(tam));
      let x = faixa ? B.x + (B.w - lw) / 2 : alinhaDir ? B.x + B.w - lw : B.x;
      pals.forEach((w) => {
        const tw = Math.min(falado[k] ?? item.inicio, item.inicio + 0.15 + Math.min(1.05, 0.09 * k)); k++;
        const p = prog(t, tw, 0.4), pw = larg(w, tam, 900, lsTit(tam)), isD = dest.has(norm(w));
        if (p > 0) {
          const cor = isD ? mistura("#FFFFFF", AMBAR, prog(t, tw + 0.15, 0.25)) : "#FFFFFF";
          s += `<text x="${x.toFixed(1)}" y="${(y + (1 - out(p)) * 30).toFixed(1)}" font-family="${FONTE}" font-size="${tam}" font-weight="900" fill="${cor}" opacity="${CL(p * 2)}" letter-spacing="${lsTit(tam).toFixed(1)}">${esc(w)}</text>`;
        }
        x += pw + esp;
      });
      y += passo;
    });
    const id = "ts_" + item.id;
    const filtro = `<defs><filter id="${id}" filterUnits="userSpaceOnUse" x="0" y="0" width="1920" height="1080">` +
      `<feMorphology in="SourceAlpha" operator="dilate" radius="10" result="d"/><feGaussianBlur in="d" stdDeviation="16" result="b"/>` +
      `<feFlood flood-color="#000000" flood-opacity="0.62"/><feComposite in2="b" operator="in" result="halo"/>` +
      `<feGaussianBlur in="SourceAlpha" stdDeviation="3" result="b2"/><feFlood flood-color="#000000" flood-opacity="0.7"/><feComposite in2="b2" operator="in" result="s0"/><feOffset in="s0" dy="3" result="s"/>` +
      `<feMerge><feMergeNode in="halo"/><feMergeNode in="s"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>`;
    const tl = t - item.inicio, a = (typeof window !== "undefined" && window.__SEM_FADE) ? 1
      : Math.min(item.entrada_seca ? 1 : prog(tl, 0, 0.25), item.saida_seca ? 1 : 1 - prog(tl, item.duracao - 0.25, 0.25));
    return `<g opacity="${CL(a)}">${filtro}<g filter="url(#${id})">${s}</g></g>`;
  }

  /* ==== Sobreposicoes interativas (01/12/2026, cortes de entrevistas; padroes/08 "Sobreposicoes interativas" e padroes/19) ====
     Transparentes por natureza (clipe .mov com alfa, trilha 6 do draft): cada elemento se posiciona EM RELACAO a pessoa em quadro,
     usando o rosto medido no intervalo da cena (item.rosto, rosto_cenas.py): fica no lado livre do rosto, nunca sobre ele, e nunca
     desce na faixa da legenda (item.leg_y). Movimento: molas, mascaras que revelam, traco que se desenha, parallax leve. Textos so da
     fala; cada elemento entra na palavra dita ("quando"). Campos comuns: lado ('esq' | 'dir', no item ou na cena; padrao = lado com
     mais espaco). */
  const INTERATIVOS = ["callout", "balao_chat", "adesivo", "notificacoes", "citacao", "numero_gigante", "marcador", "zoom_foco"];
  const TINTA = "#141414", CREME = "#F6F0E6";
  function rostoDe(item) {
    if (item.rosto) return item.rosto;
    const fx = FX();
    return { fx, fy: 0.32, fw: 0.12, fh: 0.22, x0: fx - 0.13, y0: 0.12, x1: fx + 0.13, y1: 0.56, pessoas: [{ fx, fy: 0.32, fw: 0.12, fh: 0.22 }], trocas: 0 };
  }
  /* Area livre ao lado do rosto (px): x, y, w, h; yb = limite de baixo (acima da legenda); rx0/rx1/ry0/ry1 = caixa dos rostos.
     Candidatas: a esquerda e a direita da caixa de todos os rostos e, em plano unico com 2 pessoas (trocas = 0), o vao entre elas
     ('meio'). Vence a mais larga; item.lado / cena.lado ('esq' | 'dir' | 'meio') forca. */
  function zona(item, wMin) {
    const r = rostoDe(item), c = item.cena || {}, M = 56, folga = 64; /* a caixa do detector nao cobre cabelo nem orelhas */
    const rx0 = r.x0 * 1920, rx1 = r.x1 * 1920, yb = legY(item) - 30;
    const cand = { esq: [M, rx0 - folga], dir: [rx1 + folga, 1920 - M] };
    const ps = r.pessoas || [];
    if (ps.length >= 2 && !r.trocas) {
      const a = ps[0], b = ps[ps.length - 1];
      cand.meio = [(a.fx + a.fw * 0.6) * 1920 + folga, (b.fx - b.fw * 0.6) * 1920 - folga];
    }
    const largura = (k) => (cand[k] ? cand[k][1] - cand[k][0] : -1);
    let lado = item.lado || c.lado;
    if (!cand[lado]) lado = Object.keys(cand).reduce((m, k) => (largura(k) > largura(m) ? k : m), "dir");
    /* Plano aberto (rostos pequenos no alto): se a lateral nao tem wMin de largura, usa a faixa ABAIXO dos rostos (corpos/mesa), larga,
       centrada no vao entre as pessoas (ou do lado oposto ao rosto): o texto nunca encolhe abaixo do minimo legivel. */
    const yBx = r.y1 * 1080 + 48;
    if (wMin && largura(lado) < wMin && !(item.lado || c.lado) && yb - yBx >= 220) {
      const wb = Math.min(1920 - 2 * M, Math.max(wMin, 900));
      const mx = ps.length >= 2 ? ((ps[0].fx + ps[ps.length - 1].fx) / 2) * 1920 : (r.fx < 0.5 ? 0.66 : 0.34) * 1920;
      const xb = CL(mx - wb / 2, M, 1920 - M - wb);
      return { lado: "dir", meio: true, baixo: true, x: xb, y: yBx, w: wb, h: yb - yBx, yb, rx0, rx1, ry0: r.y0 * 1080, ry1: r.y1 * 1080, r };
    }
    const w = Math.max(320, largura(lado)), x = lado === "esq" ? M : lado === "dir" ? Math.min(cand.dir[0], 1920 - M - w) : cand.meio[0];
    return { lado: lado === "meio" ? "dir" : lado, meio: lado === "meio", x, y: 60, w, h: yb - 60, yb, rx0, rx1, ry0: r.y0 * 1080, ry1: r.y1 * 1080, r };
  }
  /* Coluna de largura wq encostada no lado do rosto (o elemento "conversa" com a pessoa, nao fica jogado na borda). */
  const encaixe = (z, wq) => (z.meio ? z.x + (z.w - wq) / 2 : z.lado === "dir" ? z.x : z.x + z.w - wq);
  function sombraF(id, dy, sd, op) {
    return `<filter id="${id}" x="-30%" y="-30%" width="160%" height="180%"><feDropShadow dx="0" dy="${dy || 12}" stdDeviation="${sd || 16}" flood-color="#000000" flood-opacity="${op ?? 0.45}"/></filter>`;
  }
  /* Halo escuro para texto branco solto sobre a imagem (mesmo do textoSobre). */
  function haloF(id) {
    return `<filter id="${id}" x="-15%" y="-25%" width="130%" height="150%">` + /* regiao so em volta do texto: 1920x1080 custava ~2 s por quadro */
      `<feMorphology in="SourceAlpha" operator="dilate" radius="8" result="d"/><feGaussianBlur in="d" stdDeviation="14" result="b"/>` +
      `<feFlood flood-color="#000000" flood-opacity="0.6"/><feComposite in2="b" operator="in" result="halo"/>` +
      `<feGaussianBlur in="SourceAlpha" stdDeviation="3" result="b2"/><feFlood flood-color="#000000" flood-opacity="0.7"/><feComposite in2="b2" operator="in" result="s0"/><feOffset in="s0" dy="3" result="s"/>` +
      `<feMerge><feMergeNode in="halo"/><feMergeNode in="s"/><feMergeNode in="SourceGraphic"/></feMerge></filter>`;
  }
  /* Saida comum: nos ultimos 0,3 s tudo desce 14 px e some (o fade do export/draft soma por cima). */
  function interativo(item, t, defs, s) {
    const tl = t - item.inicio, k = prog(tl, item.duracao - 0.3, 0.3);
    return `<defs>${defs}</defs><g opacity="${CL(1 - k).toFixed(3)}" transform="translate(0 ${(14 * out(k)).toFixed(1)})">${s}</g>`;
  }
  const corSel = (nome) => (nome === "branco" ? "#FFFFFF" : nome === "creme" ? CREME : nome && GF[nome] ? GF[nome].g1 : AMBAR);
  const textoSobreCor = (fill) => (["#FFFFFF", CREME, AMBAR, GF.ambar.g1, GF.laranja.g1].includes(fill) ? TINTA : "#FFFFFF");
  const r1 = (v) => Number(v).toFixed(1);

  /* Callout: nome e cargo de quem fala. Um ponto ambar pulsa no ombro da pessoa, a linha-guia se desenha em cotovelo para fora e o
     cartao (nome em Inter Black sobre tinta, cargo em pilula ambar mono) e revelado por mascara a partir da ponta da linha.
     Campos: nome, cargo, quando, alvo ('esq' | 'dir' = qual pessoa no plano aberto; padrao: a maior), lado. */
  function callout(item, t, P) {
    const c = item.cena, z = zona(item), r = z.r, ps = (r.pessoas && r.pessoas.length ? r.pessoas : [r]);
    const pe = c.alvo === "esq" ? ps[0] : c.alvo === "dir" ? ps[ps.length - 1] : ps.reduce((a, b) => (b.fw * b.fh > a.fw * a.fh ? b : a));
    const lado = ps.length > 1 && !item.lado && !c.lado ? (pe === ps[0] ? "esq" : "dir") : z.lado, sg = lado === "dir" ? 1 : -1;
    const t0 = tempo(item, P, c.quando), tl = t - t0;
    const ax = pe.fx * 1920 + sg * pe.fw * 1920 * 1.15, ay = Math.min((pe.fy + pe.fh * 1.7) * 1080, z.yb - 40); /* ombro */
    const nome = String(c.nome || ""), cargo = String(c.cargo || "");
    const limX = sg > 0 ? 1920 - 56 - (ax + 120) : ax - 120 - 56;
    let tn = 66, tc = 26;
    while (tn > 40 && Math.max(larg(nome, tn, 900, -0.03 * tn) + 56, larg(cargo.toUpperCase(), tc, 700, 3) + 48) > limX) { tn -= 2; tc = Math.max(20, tc - 0.6); }
    const wN = larg(nome, tn, 900, -0.03 * tn) + 56, hN = tn * 1.42, wC = larg(cargo.toUpperCase(), tc, 700, 3) + 48, hC = tc * 1.9;
    const W = Math.max(wN, wC);
    const ey = CL(ay - 110, 70 + hN / 2, z.yb - hN - hC - 10), ex = ax + sg * 70; /* cotovelo */
    const lx = ex + sg * 50, bx = sg > 0 ? lx : lx - W, by = ey - hN / 2;
    const kL = out(prog(tl, 0.12, 0.45)), kM = out(prog(tl, 0.45, 0.4)), kC = mola(tl - 0.75);
    const seg1 = Math.hypot(ex - ax, ey - ay), seg2 = Math.abs(lx - ex), L = seg1 + seg2;
    let s = "";
    const kp = mola(tl);
    if (tl >= 0) {
      const q = (tl % 1.6) / 1.6;
      s += `<circle cx="${r1(ax)}" cy="${r1(ay)}" r="${r1(14 + 34 * q)}" fill="none" stroke="${AMBAR}" stroke-width="3" opacity="${r1(0.8 * (1 - q))}"/>` +
        `<circle cx="${r1(ax)}" cy="${r1(ay)}" r="${r1(Math.max(0, 11 * kp))}" fill="${AMBAR}" stroke="${TINTA}" stroke-width="3"/>`;
      s += `<path d="M ${r1(ax)} ${r1(ay)} L ${r1(ex)} ${r1(ey)} L ${r1(lx)} ${r1(ey)}" fill="none" stroke="${AMBAR}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="${r1(L)}" stroke-dashoffset="${r1(L * (1 - kL))}"/>`;
    }
    if (kM > 0) {
      const id = "cm_" + item.id, wv = W * kM;
      s += `<defs><clipPath id="${id}"><rect x="${r1(sg > 0 ? bx : bx + W - wv)}" y="${r1(by - 4)}" width="${r1(wv)}" height="${r1(hN + hC + 24)}"/></clipPath></defs>`;
      s += `<g clip-path="url(#${id})"><g filter="url(#so_${item.id})"><rect x="${r1(sg > 0 ? bx : bx + W - wN)}" y="${r1(by)}" width="${r1(wN)}" height="${r1(hN)}" rx="12" fill="${TINTA}" fill-opacity="0.92"/></g>` +
        `<text x="${r1((sg > 0 ? bx : bx + W - wN) + 28)}" y="${r1(by + hN * 0.5 + tn * 0.35 + (1 - kM) * 26)}" font-family="${FONTE}" font-size="${tn}" font-weight="900" fill="#FFFFFF" letter-spacing="${r1(-0.03 * tn)}">${esc(nome)}</text></g>`;
    }
    if (cargo && kC > 0) {
      const cx0 = sg > 0 ? bx : bx + W - wC, cy0 = by + hN + 10;
      s += `<g transform="translate(${r1(cx0 + (sg > 0 ? 0 : wC))} ${r1(cy0)}) scale(${r1(Math.max(0, kC))}) translate(${r1(-(sg > 0 ? 0 : wC))} 0)">` +
        `<rect x="0" y="0" width="${r1(wC)}" height="${r1(hC)}" rx="${r1(hC / 2)}" fill="${AMBAR}"/>` +
        `<text x="24" y="${r1(hC * 0.5 + tc * 0.36)}" font-family="${MONO}" font-size="${r1(tc)}" font-weight="700" fill="${TINTA}" letter-spacing="3">${esc(cargo.toUpperCase())}</text></g>`;
    }
    return interativo(item, t, sombraF("so_" + item.id, 10, 14, 0.5), s);
  }

  /* Balao de chat: mensagens surgem ao lado de quem fala, com mola a partir do bico; as antigas sobem empurradas pela nova. A IA
     (creme, avatar com robo) mostra "digitando..." 0,7 s antes. A pessoa (azul) fica do lado do rosto, com o bico apontando para ele.
     Campos: mensagens [{texto, quando, de: 'ia' | 'pessoa'}], nome_ia (padrao "IA"), lado. Maximo 4 visiveis. */
  function balao_chat(item, t, P) {
    const c = item.cena, z = zona(item, 560), msgs = c.mensagens || [];
    const W = Math.min(z.w, 760), x0 = encaixe(z, W), tam = 38, av = 34, gap = 16; /* texto fixo 38 px: legivel em 1080p em qualquer plano */
    const pr = (z.lado === "dir") ? -1 : 1; /* sentido "para o rosto" */
    const L = msgs.map((m, i) => {
      const ia = m.de !== "pessoa", tk = tempo(item, P, m.quando, 0), ti = ia ? tk - 0.7 : tk;
      const wMax = W * 0.92 - (ia ? 2 * av + 14 : 0), aj = { tam, linhas: quebrar(String(m.texto || "").split(/\s+/).filter(Boolean), tam, wMax - 48, 600) };
      const wb = Math.min(wMax, Math.max(...aj.linhas.map((l) => larg(l, aj.tam, 600))) + 48), hb = aj.linhas.length * aj.tam * 1.22 + 34;
      return { ia, tk, ti, aj, wb, hb };
    });
    const yBase = z.baixo ? z.yb - 10 : Math.min(z.yb - 10, z.ry1 + 160);
    let s = "";
    L.forEach((m, i) => {
      if (t < m.ti) return;
      let yb = yBase;
      for (let j = i + 1; j < L.length; j++) if (t >= L[j].ti) yb -= (L[j].hb + gap) * CL(mola(t - L[j].ti), 0, 1.15);
      const digit = m.ia && t < m.tk, hb = digit ? tam + 34 : m.hb, wb = digit ? 128 : m.wb, ytop = yb - hb;
      if (yb < z.y + 30) return;
      const fadeTopo = CL((ytop - z.y) / 60), km = mola(t - (digit ? m.ti : (m.ia ? m.tk : m.ti)));
      const paraRosto = m.ia ? -pr : pr; /* IA do lado de fora, pessoa encostada no rosto */
      const xb = m.ia ? (pr > 0 ? x0 + 2 * av + 14 : x0 + W - 2 * av - 14 - wb) : (pr > 0 ? x0 + W - wb : x0);
      const ox = paraRosto > 0 ? xb + wb : xb, oy = yb, sc = digit ? mola(t - m.ti) : 0.6 + 0.4 * km;
      const fill = m.ia ? CREME : "#2B5BE6", ink = m.ia ? TINTA : "#FFFFFF";
      s += `<g opacity="${r1(CL(km * 3) * fadeTopo)}" transform="translate(${r1(ox)} ${r1(oy)}) scale(${CL(sc, 0, 1.2).toFixed(3)}) translate(${r1(-ox)} ${r1(-oy)})" filter="url(#so_${item.id})">`;
      const bx = paraRosto > 0 ? xb + wb - 6 : xb + 6;
      s += `<rect x="${r1(xb)}" y="${r1(ytop)}" width="${r1(wb)}" height="${r1(hb)}" rx="26" fill="${fill}"/>` +
        `<path d="M ${r1(bx - paraRosto * 22)} ${r1(yb - 2)} Q ${r1(bx + paraRosto * 8)} ${r1(yb + 2)} ${r1(bx + paraRosto * 16)} ${r1(yb + 10)} Q ${r1(bx + paraRosto * 2)} ${r1(yb - 6)} ${r1(bx - paraRosto * 2)} ${r1(yb - 22)} Z" fill="${fill}"/>`;
      if (digit) [0, 1, 2].forEach((d) => { s += `<circle cx="${r1(xb + 36 + d * 28)}" cy="${r1(ytop + hb / 2 - 3 * Math.sin(Math.PI * 2 * (t * 2.2 - d * 0.18)))}" r="7" fill="#8A8275"/>`; });
      else {
        const pals = String(msgs[i].texto).split(/\s+/).filter(Boolean), ts = temposPalavras(P, pals, m.tk);
        let k = 0;
        m.aj.linhas.forEach((l, li) => {
          let x = xb + 24;
          const y = ytop + 17 + m.aj.tam * 0.95 + li * m.aj.tam * 1.22;
          l.split(" ").forEach((w) => {
            const q = m.ia ? prog(t, Math.min(ts[k] ?? m.tk, m.tk + 0.06 * k), 0.18) : 1; k++;
            s += `<text x="${r1(x)}" y="${r1(y)}" font-family="${FONTE}" font-size="${m.aj.tam}" font-weight="600" fill="${ink}" opacity="${r1(q)}">${esc(w)}</text>`;
            x += larg(w + " ", m.aj.tam, 600);
          });
        });
      }
      s += `</g>`;
      if (m.ia) { /* avatar */
        const ax = pr > 0 ? x0 + av : x0 + W - av, ay = yb - av, ka = mola(t - m.ti);
        s += `<g opacity="${r1(fadeTopo)}" transform="translate(${r1(ax)} ${r1(ay)}) scale(${CL(ka, 0, 1.2).toFixed(3)})"><circle r="${av}" fill="${GF.roxo.g1}" stroke="#FFFFFF" stroke-width="3"/>` +
          `<g transform="scale(${r1(av / 62)})">${ICONES.robo("#FFFFFF", GF.roxo.g1)}</g></g>`;
      }
    });
    const nome = c.nome_ia;
    if (nome && L.length && t >= L[0].ti) {
      const tn = 26, wn = larg(String(nome).toUpperCase(), tn, 700, 3) + 32;
      const nx = pr > 0 ? x0 : x0 + W - wn, ny = Math.max(z.y, yBase - L.filter((m) => t >= m.ti).reduce((a, m) => a + m.hb + gap, 0) - 58);
      s += `<g opacity="${r1(CL(prog(t, L[0].ti, 0.3)))}"><rect x="${r1(nx)}" y="${r1(ny)}" width="${r1(wn)}" height="40" rx="20" fill="${TINTA}" fill-opacity="0.85"/>` +
        `<text x="${r1(nx + 16)}" y="${r1(ny + 28)}" font-family="${MONO}" font-size="${tn}" font-weight="700" fill="${AMBAR}" letter-spacing="3">${esc(String(nome).toUpperCase())}</text></g>`;
    }
    return interativo(item, t, sombraF("so_" + item.id, 8, 12, 0.35), s);
  }

  /* Adesivo: palavra-chave num selo/etiqueta com borda branca grossa, colado ao lado da cabeca. Entra com mola girando (-28 graus ate o
     giro final), balanca de leve e um brilho atravessa o adesivo depois de colado. Campos: texto, subtexto (opcional), quando,
     cor ('ambar' padrao | rosa | azul | verde | roxo | laranja | branco | creme), forma ('etiqueta' padrao | 'selo'), giro (graus, padrao -6), lado. */
  function adesivo(item, t, P) {
    const c = item.cena, z = zona(item, 460), t0 = tempo(item, P, c.quando), tl = t - t0;
    if (tl < 0) return interativo(item, t, "", "");
    const fill = corSel(c.cor), ink = textoSobreCor(fill), texto = String(c.texto || "").toUpperCase(), sub = c.subtexto ? String(c.subtexto) : "";
    const selo = c.forma === "selo", giro = c.giro ?? -6, wMax = Math.min(z.w, selo ? 460 : 640);
    let tam, linhas, W, H;
    if (selo) {
      const aj = ajustar(texto, 76, wMax * 0.62, 900, 3); tam = aj.tam; linhas = aj.linhas;
      W = H = Math.min(wMax, Math.max(260, Math.max(...linhas.map((l) => larg(l, tam, 900))) / 0.62));
    } else {
      tam = Math.min(96, (wMax - 88) / Math.max(1, larg(texto, 1, 900, -0.03))); linhas = [texto];
      W = larg(texto, tam, 900, -0.03 * tam) + 88; H = tam * 1.45 + (sub ? 46 : 0) + 28;
    }
    const ts2 = sub ? Math.max(24, Math.min(34, tam * 0.44)) : 0;
    const cx = z.meio ? z.x + z.w / 2 : z.lado === "dir" ? Math.min(z.x + W / 2 + 10, 1920 - 56 - W / 2) : Math.max(z.x + z.w - W / 2 - 10, 56 + W / 2);
    const cy = CL(z.ry0 + H / 2 + 10, 60 + H / 2, z.yb - H / 2);
    const m = mola(tl), rot = giro + (1 - CL(m, 0, 1.2)) * -28 + (tl > 0.6 ? 1.6 * Math.sin(2 * Math.PI * 0.55 * (tl - 0.6)) : 0);
    const fl = tl > 0.6 ? 5 * Math.sin(2 * Math.PI * 0.4 * (tl - 0.6)) : 0, id = "ad_" + item.id;
    let forma, borda;
    if (selo) {
      const R = W / 2, n = 18;
      const pts = (rr) => Array.from({ length: n * 2 }, (_, i) => { const a = (Math.PI * i) / n, q = i % 2 ? rr * 0.9 : rr; return `${r1(q * Math.cos(a))},${r1(q * Math.sin(a))}`; }).join(" ");
      borda = `<polygon points="${pts(R)}" fill="#FFFFFF"/>`; forma = `<polygon points="${pts(R - 12)}" fill="${fill}"/>`;
    } else {
      borda = `<rect x="${r1(-W / 2)}" y="${r1(-H / 2)}" width="${r1(W)}" height="${r1(H)}" rx="26" fill="#FFFFFF"/>`;
      forma = `<rect x="${r1(-W / 2 + 10)}" y="${r1(-H / 2 + 10)}" width="${r1(W - 20)}" height="${r1(H - 20)}" rx="18" fill="${fill}"/>`;
    }
    let txs = "";
    if (selo) {
      const y0 = -((linhas.length - 1) * tam * 1.02) / 2 + tam * 0.35;
      linhas.forEach((l, i) => { txs += txt(0, r1(y0 + i * tam * 1.02), l, tam, ink, 900, "middle", `letter-spacing="${r1(-0.03 * tam)}"`); });
    } else {
      txs += txt(0, r1(-H / 2 + 14 + tam * 1.08), texto, r1(tam), ink, 900, "middle", `letter-spacing="${r1(-0.03 * tam)}"`);
      if (sub) txs += txt(0, r1(H / 2 - 30), sub, r1(ts2), ink, 700, "middle", `font-family="${MONO}"`).replace(`font-family="${FONTE}" `, "");
    }
    const kb = prog(tl, 0.55, 0.6), bxp = -W * 0.9 + 1.8 * W * inOut2(kb);
    const brilho = kb > 0 && kb < 1 ? `<g clip-path="url(#${id}c)"><polygon points="${r1(bxp - 40)},${r1(-H)} ${r1(bxp + 30)},${r1(-H)} ${r1(bxp - 30)},${r1(H)} ${r1(bxp - 100)},${r1(H)}" fill="#FFFFFF" opacity="0.45"/></g>` : "";
    const defs = sombraF(id + "s", 14, 14, 0.5) + `<clipPath id="${id}c">${selo ? forma.replace(`fill="${fill}"`, "") : `<rect x="${r1(-W / 2 + 10)}" y="${r1(-H / 2 + 10)}" width="${r1(W - 20)}" height="${r1(H - 20)}" rx="18"/>`}</clipPath>`;
    const s = `<g transform="translate(${r1(cx)} ${r1(cy + fl)}) rotate(${r1(rot)}) scale(${Math.max(0, m).toFixed(3)})"><g filter="url(#${id}s)">${borda}</g>${forma}${txs}${brilho}</g>`;
    return interativo(item, t, defs, s);
  }

  /* Notificacoes: cartoes de interface (icone do app, nome, "agora", titulo e texto) deslizam do lado de fora com mola e empilham
     no alto, ao lado do rosto; a nova entra em cima e empurra as outras para baixo. Campos: itens [{app, titulo, texto, quando, icone}]
     (icones do modelo icones), lado. Maximo 4 visiveis. */
  function notificacoes(item, t, P) {
    const c = item.cena, z = zona(item, 600), its = c.itens || [], W = Math.min(z.w, 680), x0 = encaixe(z, W), gap = 16, sg = z.lado === "dir" ? 1 : -1;
    const cores = [GF.azul.g1, GF.roxo.g1, GF.verde.g1, GF.rosa.g1, GF.laranja.g2];
    const C = its.map((it, i) => {
      const tk = tempo(item, P, it.quando), aT = { tam: 38, linhas: quebrar(String(it.titulo || "").split(/\s+/).filter(Boolean), 38, W - 136, 800).slice(0, 1) }, aX = { tam: 34, linhas: quebrar(String(it.texto || "").split(/\s+/).filter(Boolean), 34, W - 136, 500).slice(0, 2) };
      return { it, tk, aT, aX, h: 34 + 26 + 14 + (it.titulo ? aT.tam * 1.2 : 0) + aX.linhas.length * aX.tam * 1.25 + 18, cor: cores[i % cores.length] };
    });
    const yTopo = z.baixo ? z.y : Math.max(z.y + 10, Math.min(z.ry0, z.yb - 520));
    let s = "";
    C.forEach((n, i) => {
      if (t < n.tk) return;
      let y = yTopo;
      for (let j = i + 1; j < C.length; j++) if (t >= C[j].tk) y += (C[j].h + gap) * CL(mola(t - C[j].tk), 0, 1.1);
      if (y + n.h > z.yb + 4) return;
      const m = mola(t - n.tk), op = CL(prog(t, n.tk, 0.2)) * CL((z.yb - (y + n.h)) / 40 + 0.3), x = x0 + sg * 160 * (1 - Math.min(1, m));
      s += `<g opacity="${r1(op)}" transform="translate(${r1(x)} ${r1(y)})"><g filter="url(#so_${item.id})"><rect width="${r1(W)}" height="${r1(n.h)}" rx="28" fill="#FFFFFF" fill-opacity="0.96"/></g>`;
      s += `<rect x="24" y="24" width="64" height="64" rx="16" fill="${n.cor}"/><g transform="translate(56 56) scale(0.46)">${(ICONES[n.it.icone] || ICONES.chat)("#FFFFFF", n.cor)}</g>`;
      s += `<text x="108" y="${24 + 22}" font-family="${MONO}" font-size="24" font-weight="700" fill="#6B645A" letter-spacing="2">${esc(String(n.it.app || "").toUpperCase())}</text>` +
        `<text x="${r1(W - 24)}" y="46" text-anchor="end" font-family="${FONTE}" font-size="24" font-weight="500" fill="#8A8275">agora</text>`;
      let yy = 34 + 26 + 12;
      if (n.it.titulo) { yy += n.aT.tam; s += `<text x="108" y="${r1(yy)}" font-family="${FONTE}" font-size="${n.aT.tam}" font-weight="800" fill="${TINTA}">${esc(n.aT.linhas[0] || "")}</text>`; yy += n.aT.tam * 0.25; }
      n.aX.linhas.forEach((l, k) => { s += `<text x="108" y="${r1(yy + n.aX.tam * (1 + 1.25 * k))}" font-family="${FONTE}" font-size="${n.aX.tam}" font-weight="500" fill="#3A3631">${esc(l)}</text>`; });
      s += `</g>`;
    });
    return interativo(item, t, sombraF("so_" + item.id, 12, 18, 0.4), s);
  }

  /* Citacao: cartao de vidro escuro revelado de cima para baixo, aspas ambar gigantes que pulam com giro, frase palavra a palavra na
     fala (no maximo 1,4 s de atraso) e autor com sublinhado que se desenha; barra ambar lateral cresce. Campos: texto, autor, quando, lado. */
  function citacao(item, t, P) {
    const c = item.cena, z = zona(item, 600), W = Math.min(z.w, z.baixo ? 980 : 860), x0 = encaixe(z, W), pad = 44;
    const pals = String(c.texto || "").split(/\s+/).filter(Boolean), t0 = tempo(item, P, c.quando || pals[0]);
    let aj = ajustar(c.texto, 54, W - 2 * pad - 10, 700, 4);
    if (aj.tam < 40) aj = { tam: 40, linhas: quebrar(pals, 40, W - 2 * pad - 10, 700) }; /* nunca letra miuda */
    const passo = aj.tam * 1.24, rod = 26, yMin = z.y + 40, cab = 92;
    /* Se as linhas nao cabem na area livre, o cartao mostra so nFit linhas por vez e troca de pagina quando a 1a palavra da
       pagina seguinte e dita (em vez de encolher o texto). */
    const nFit = Math.max(1, Math.floor((z.yb - yMin - cab - rod) / passo)), nL = Math.min(aj.linhas.length, nFit);
    const H = cab + nL * passo + rod, topo = z.baixo ? yMin : (z.ry0 + z.ry1) / 2 - H / 2;
    const y0 = CL(topo, yMin, z.yb - H);
    const kR = out(prog(t, t0 - 0.2, 0.5)), ts = temposPalavras(P, pals, t0), id = "ci_" + item.id;
    const ini = []; let acc = 0; aj.linhas.forEach((l) => { ini.push(acc); acc += l.split(" ").length; }); /* 1a palavra de cada linha */
    const tw = (k) => Math.min(ts[k] ?? t0, t0 + Math.min(1.4, 0.1 * k));
    /* paginas: trocam na fala (1a palavra da pagina) ou, sem fala casada, distribuidas ate 0,6 s antes do fim da cena */
    const nPg = Math.ceil(aj.linhas.length / nFit), fimC = item.inicio + item.duracao - 0.6;
    const tPg = (pg) => Math.max(ts[ini[pg * nFit]] ?? t0, t0 + (pg * (fimC - t0)) / nPg);
    let pag = 0;
    for (let pg = 1; pg < nPg; pg++) if (t >= tPg(pg)) pag = pg;
    let s = `<defs><clipPath id="${id}"><rect x="${r1(x0 - 20)}" y="${r1(y0 - 120)}" width="${r1(W + 40)}" height="${r1((H + 120) * kR)}"/></clipPath></defs>`;
    s += `<g clip-path="url(#${id})"><g filter="url(#so_${item.id})"><rect x="${r1(x0)}" y="${r1(y0)}" width="${r1(W)}" height="${r1(H)}" rx="28" fill="#101016" fill-opacity="0.84"/></g>` +
      `<rect x="${r1(x0)}" y="${r1(y0 + 28)}" width="8" height="${r1((H - 56) * out(prog(t, t0, 0.7)))}" rx="4" fill="${AMBAR}"/>`;
    aj.linhas.slice(pag * nFit, pag * nFit + nFit).forEach((l, i) => {
      let x = x0 + pad, k = ini[pag * nFit + i];
      const y = y0 + cab + i * passo;
      l.split(" ").forEach((w) => {
        const q = prog(t, Math.max(tw(k), pag ? tPg(pag) + 0.06 * (k - ini[pag * nFit]) : 0), 0.3); k++;
        if (q > 0) s += `<text x="${r1(x)}" y="${r1(y + (1 - out(q)) * 14)}" font-family="${FONTE}" font-size="${aj.tam}" font-weight="700" fill="#FFFFFF" opacity="${r1(CL(q * 1.6))}">${esc(w)}</text>`;
        x += larg(w + " ", aj.tam, 700);
      });
    });
    if (c.autor) {
      /* autor na linha das aspas, alinhado a direita (sobra altura para o texto) */
      const ta = prog(t, t0 + 0.6, 0.4), A = "— " + c.autor, wa = larg(A, 30, 700, 1), xa = x0 + W - pad - wa, ya = y0 + 16;
      s += `<g opacity="${r1(ta)}"><text x="${r1(xa)}" y="${r1(ya + 18)}" font-family="${MONO}" font-size="30" font-weight="700" fill="${AMBAR}" letter-spacing="1">${esc(A)}</text></g>` +
        `<line x1="${r1(xa)}" y1="${r1(ya + 34)}" x2="${r1(xa + wa * out(prog(t, t0 + 0.8, 0.5)))}" y2="${r1(ya + 34)}" stroke="${AMBAR}" stroke-width="3" stroke-linecap="round" opacity="${r1(ta)}"/>`;
    }
    s += `</g>`;
    const kq = mola(t - t0 + 0.1), qx = x0 + 18, qy = y0 + 14;
    s += `<g transform="translate(${r1(qx)} ${r1(qy)}) rotate(${r1((1 - CL(kq, 0, 1.2)) * -30)}) scale(${Math.max(0, kq).toFixed(3)})">` +
      `<text x="0" y="96" font-family="${FONTE}" font-size="220" font-weight="900" fill="${AMBAR}">“</text></g>`;
    return interativo(item, t, sombraF("so_" + item.id, 14, 20, 0.45), s);
  }

  /* Numero gigante: numero enorme ao lado da pessoa, revelado por mascara de baixo para cima e contando ate o valor; um eco em contorno
     ambar atras se move em parallax; legenda embaixo palavra a palavra com barra que se desenha. Campos: valor, prefixo, sufixo,
     decimais, legenda, quandoValor, quandoLegenda, lado. Valor so da fala. */
  function fmtNum(v, dec) {
    const [i, d] = Math.abs(v).toFixed(dec || 0).split(".");
    return (v < 0 ? "-" : "") + i.replace(/\B(?=(\d{3})+(?!\d))/g, ".") + (d ? "," + d : "");
  }
  function numero_gigante(item, t, P) {
    const c = item.cena, z = zona(item), tv = tempo(item, P, c.quandoValor), tg = tempo(item, P, c.quandoLegenda || c.quandoValor) + 0.35;
    const final = (c.prefixo || "") + fmtNum(c.valor, c.decimais) + (c.sufixo || ""), wMax = Math.min(z.w, 820);
    const ajL = ajustar(c.legenda || "", 46, wMax, 800, 2);
    const hLeg = c.legenda ? ajL.linhas.length * ajL.tam * 1.2 + 40 : 0;
    let tam = Math.min(c.tam || 340, wMax / Math.max(1, larg(final, 1, 900, -0.05)));
    tam = Math.min(tam, (z.yb - z.y - hLeg) / 1.05);
    const wN = larg(final, tam, 900, -0.05 * tam), W = Math.max(wN, c.legenda ? Math.max(...ajL.linhas.map((l) => larg(l, ajL.tam, 800))) : 0);
    const x0 = encaixe(z, W), base = CL((z.ry0 + z.ry1) / 2 + tam * 0.3, z.y + tam * 0.85, z.yb - hLeg - 10);
    const k = out(prog(t, tv, 1.1)), n = c.valor * k, cur = (c.prefixo || "") + fmtNum(c.decimais ? n : Math.round(n), c.decimais) + (c.sufixo || "");
    const kM = out(prog(t, tv - 0.05, 0.5)), id = "ng_" + item.id, tl = t - item.inicio;
    const ax = z.lado === "dir" ? x0 : x0 + W - wN, anc = "start";
    const par = 16 + 6 * Math.sin(tl * 1.3), dy = (1 - kM) * tam * 0.9;
    let s = `<defs><clipPath id="${id}"><rect x="${r1(ax - 40)}" y="${r1(base - tam * 0.95)}" width="${r1(wN + 120)}" height="${r1(tam * 1.2)}"/></clipPath></defs>`;
    s += `<g clip-path="url(#${id})">` +
      `<text x="${r1(ax + par)}" y="${r1(base + par * 0.6 + dy * 1.25)}" font-family="${FONTE}" font-size="${r1(tam)}" font-weight="900" fill="none" stroke="${AMBAR}" stroke-width="4" letter-spacing="${r1(-0.05 * tam)}" text-anchor="${anc}">${esc(cur)}</text>` +
      `<g filter="url(#h_${item.id})"><text x="${r1(ax)}" y="${r1(base + dy)}" font-family="${FONTE}" font-size="${r1(tam)}" font-weight="900" fill="#FFFFFF" letter-spacing="${r1(-0.05 * tam)}" text-anchor="${anc}">${esc(cur)}</text></g></g>`;
    if (c.legenda) {
      const pals = String(c.legenda).split(/\s+/).filter(Boolean), ts = temposPalavras(P, pals, tg);
      let kk = 0, sl = "";
      ajL.linhas.forEach((l, i) => {
        const lw = larg(l, ajL.tam, 800);
        let x = z.lado === "dir" ? x0 : x0 + W - lw;
        const y = base + 36 + ajL.tam * 0.9 + i * ajL.tam * 1.2;
        l.split(" ").forEach((w) => {
          const q = prog(t, Math.min(ts[kk] ?? tg, tg + 0.08 * kk), 0.25); kk++;
          if (q > 0) sl += `<text x="${r1(x)}" y="${r1(y + (1 - out(q)) * 12)}" font-family="${FONTE}" font-size="${ajL.tam}" font-weight="800" fill="#FFFFFF" opacity="${r1(CL(q * 1.5))}">${esc(w)}</text>`;
          x += larg(w + " ", ajL.tam, 800);
        });
      });
      const wb = Math.min(W, 320) * out(prog(t, tg + 0.2, 0.5)), bx = z.lado === "dir" ? x0 : x0 + W - wb;
      s += `<g filter="url(#h_${item.id})">${sl}</g><rect x="${r1(bx)}" y="${r1(base + 14)}" width="${r1(wb)}" height="9" rx="4.5" fill="${AMBAR}"/>`;
    }
    return interativo(item, t, haloF("h_" + item.id), s);
  }

  /* Marcador: frase curta (branca, Inter Black) ao lado da pessoa; na palavra "quandoMarca" um traco a mao (circulo de duas voltas,
     sublinhado ondulado, marca-texto ou risco) se desenha sobre a palavra-chave. Campos: texto, marca (palavra ou trecho do texto),
     tipo ('circulo' padrao | 'sublinhado' | 'marca_texto' | 'riscado'), quando, quandoMarca, lado. */
  function marcador(item, t, P) {
    const c = item.cena, z = zona(item, 560), todas = String(c.texto || "").split(/\s+/).filter(Boolean);
    const W = Math.min(z.w, 820), x0 = encaixe(z, W), dir = z.lado === "esq";
    let tam = 120, linhas = quebrar(todas, tam, W, 900, lsTit(tam));
    while (tam > 64 && (linhas.length > 3 || linhas.some((l) => larg(l, tam, 900, lsTit(tam)) > W - 20) || linhas.length * tam * 1.12 > z.yb - z.y)) { tam -= 4; linhas = quebrar(todas, tam, W, 900, lsTit(tam)); }
    const t0 = tempo(item, P, c.quando || todas[0]), ts = temposPalavras(P, todas, t0), passo = tam * 1.12;
    const alvo = String(c.marca || todas[todas.length - 1]).split(/\s+/).map(norm);
    let i0 = todas.findIndex((w, i) => alvo.every((a, j) => norm(todas[i + j] || "") === a));
    if (i0 < 0) i0 = todas.length - 1;
    const i1 = i0 + alvo.length - 1, tM = tempo(item, P, c.quandoMarca || todas[i0], 0), tipo = c.tipo || "circulo";
    const yTop = CL(z.baixo ? z.y : (z.ry0 + z.ry1) / 2 - (linhas.length * passo) / 2, z.y + 20, z.yb - linhas.length * passo - 40);
    let y = yTop + tam * 0.82, k = 0, s = "", caixa = null, esp = larg(" ", tam, 900, lsTit(tam));
    const kMt = prog(t, tM + 0.05, 0.3), inkMarca = tipo === "marca_texto" ? mistura("#FFFFFF", TINTA, kMt) : mistura("#FFFFFF", AMBAR, kMt);
    let txs = "";
    linhas.forEach((l) => {
      const lw = larg(l, tam, 900, lsTit(tam));
      let x = dir ? x0 + W - lw : x0;
      l.split(" ").forEach((w) => {
        const q = prog(t, Math.min(ts[k] ?? t0, t0 + Math.min(1.1, 0.09 * k)), 0.4), pw = larg(w, tam, 900, lsTit(tam)), em = k >= i0 && k <= i1;
        if (em) caixa = caixa && Math.abs(caixa.y - y) < 1 ? Object.assign(caixa, { x1: x + pw }) : caixa || { x0: x, x1: x + pw, y };
        if (q > 0) txs += `<text x="${r1(x)}" y="${r1(y + (1 - out(q)) * 26)}" font-family="${FONTE}" font-size="${tam}" font-weight="900" fill="${em ? inkMarca : "#FFFFFF"}" opacity="${r1(CL(q * 2))}" letter-spacing="${r1(lsTit(tam))}">${esc(w)}</text>`;
        x += pw + esp; k++;
      });
      y += passo;
    });
    let mk = "", fundoMk = "";
    if (caixa && t >= tM) {
      const kd = out(prog(t, tM, tipo === "circulo" ? 0.65 : 0.4)), { x0: a, x1: b } = caixa, yb = caixa.y, cxm = (a + b) / 2;
      const j = (i) => Math.sin(i * 12.9898 + 4.1) * 0.5; /* tremor fixo do traco a mao */
      if (tipo === "circulo") {
        const rx = (b - a) / 2 + 30, ry = tam * 0.62, cy = yb - tam * 0.36, N = 64, pts = [];
        for (let i = 0; i <= N; i++) {
          const u = i / N, ang = -Math.PI * 0.62 + u * Math.PI * 2 * 1.12, f = 1 + 0.06 * j(i) + 0.05 * u;
          pts.push(`${r1(cxm + rx * f * Math.cos(ang))},${r1(cy + ry * f * Math.sin(ang) - 6 * u)}`);
        }
        const Lc = Math.PI * (rx + ry) * 1.15;
        mk = `<polyline points="${pts.join(" ")}" fill="none" stroke="${AMBAR}" stroke-width="${r1(Math.max(6, tam * 0.075))}" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="${r1(Lc)}" stroke-dashoffset="${r1(Lc * (1 - kd))}"/>`;
      } else if (tipo === "sublinhado" || tipo === "riscado") {
        const yy = tipo === "riscado" ? yb - tam * 0.33 : yb + tam * 0.16, N = 24, pts = [];
        for (let i = 0; i <= N; i++) { const u = i / N; pts.push(`${r1(a - 10 + (b - a + 20) * u)},${r1(yy + (tipo === "riscado" ? 3 * j(i) : 7 * Math.sin(u * Math.PI * 3)) + 4 * u)}`); }
        const Ls = (b - a + 20) * 1.08;
        mk = `<polyline points="${pts.join(" ")}" fill="none" stroke="${tipo === "riscado" ? "#FF5A4F" : AMBAR}" stroke-width="${r1(Math.max(6, tam * 0.08))}" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="${r1(Ls)}" stroke-dashoffset="${r1(Ls * (1 - kd))}"/>`;
      } else {
        const h = tam * 0.92, wv = (b - a + 28) * kd;
        fundoMk = `<g transform="rotate(-1.5 ${r1(a)} ${r1(yb)})"><rect x="${r1(a - 14)}" y="${r1(yb - tam * 0.78)}" width="${r1(wv)}" height="${r1(h)}" rx="8" fill="${AMBAR}" opacity="0.95"/></g>`;
      }
    }
    s = `<g filter="url(#h_${item.id})">${txs}</g>`;
    return interativo(item, t, haloF("h_" + item.id) + sombraF("so_" + item.id, 4, 6, 0.45), `${fundoMk}${s}<g filter="url(#so_${item.id})">${mk}</g>`);
  }

  /* Zoom de foco: punch-in no video base (o draft anima #video-base e o export usa zoompan, centrados no rosto da cena; zoom 1,25x
     padrao, entra em 0,45 s e volta nos ultimos 0,35 s). Esta camada desenha a vinheta centrada no rosto, os cantos de foco que fecham
     em volta do rosto com mola e o rotulo em pilula ambar ao lado. Campos: rotulo (curto, da fala), quando, zoom, lado. */
  function zoom_foco(item, t, P) {
    const c = item.cena, z = zona(item), r = z.r, tl = t - item.inicio, d = item.duracao, Z = Number(c.zoom) || 1.25;
    const kz = out(prog(tl, 0, 0.45)) * (1 - inOut2(prog(tl, d - 0.35, 0.35))), zz = 1 + (Z - 1) * kz;
    const fx = r.fx * 1920, fy = r.fy * 1080, id = "zf_" + item.id;
    let s = `<defs><radialGradient id="${id}v" cx="${r1(fx)}" cy="${r1(fy)}" r="1150" gradientUnits="userSpaceOnUse"><stop offset="0.32" stop-color="#000000" stop-opacity="0"/><stop offset="1" stop-color="#000000" stop-opacity="0.62"/></radialGradient></defs>`;
    /* a vinheta some antes da faixa da legenda (a legenda fica sobre o video limpo) */
    const ly = legY(item);
    s += `<defs><linearGradient id="${id}g" x1="0" y1="0" x2="0" y2="1080" gradientUnits="userSpaceOnUse"><stop offset="${r1((ly - 160) / 1080 * 100)}%" stop-color="#FFFFFF"/><stop offset="${r1(ly / 1080 * 100)}%" stop-color="#000000"/></linearGradient>` +
      `<mask id="${id}k" maskUnits="userSpaceOnUse" x="0" y="0" width="1920" height="1080"><rect width="1920" height="1080" fill="url(#${id}g)"/></mask></defs>`;
    s += `<rect width="1920" height="1080" fill="url(#${id}v)" opacity="${r1(kz)}"${ly < 1080 ? ` mask="url(#${id}k)"` : ""}/>`;
    const km = mola(tl - 0.15), esc2 = 1 + 0.5 * (1 - CL(km, 0, 1.2));
    const hw = r.fw * 1920 * zz * 0.85 * esc2, hh = Math.min(r.fh * 1080 * zz * 0.8 * esc2, fy - 30, z.yb - fy - 10), arm = Math.max(34, Math.min(70, hw * 0.35));
    if (tl > 0.15) {
      const cant = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([sx, sy]) => { const x = fx + sx * hw, y = fy + sy * hh;
        return `M ${r1(x - sx * arm)} ${r1(y)} L ${r1(x)} ${r1(y)} L ${r1(x)} ${r1(y - sy * arm)}`; }).join(" ");
      s += `<g opacity="${r1(CL(km * 2) * (1 - prog(tl, d - 0.35, 0.3)))}" filter="url(#so_${item.id})"><path d="${cant}" fill="none" stroke="#FFFFFF" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></g>`;
    }
    if (c.rotulo) {
      const tr = tempo(item, P, c.quando), kr = out(prog(t, tr, 0.4)), tam = 30, R = String(c.rotulo).toUpperCase(), w = larg(R, tam, 700, 3) + 68, h = 58;
      const sg = z.lado === "dir" ? 1 : -1, xr = sg > 0 ? Math.min(fx + hw + 26, 1920 - 56 - w) : Math.max(fx - hw - 26 - w, 56), yr = CL(fy - hh, 60, z.yb - h);
      const id2 = id + "m", wv = w * kr;
      s += `<defs><clipPath id="${id2}"><rect x="${r1(sg > 0 ? xr : xr + w - wv)}" y="${r1(yr - 4)}" width="${r1(wv)}" height="${h + 8}"/></clipPath></defs>` +
        `<g clip-path="url(#${id2})" filter="url(#so_${item.id})"><rect x="${r1(xr)}" y="${r1(yr)}" width="${r1(w)}" height="${h}" rx="${h / 2}" fill="${AMBAR}"/>` +
        `<circle cx="${r1(xr + 26)}" cy="${r1(yr + h / 2)}" r="7" fill="#E0242B" opacity="${Math.floor(tl * 2) % 2 ? 0.35 : 1}"/>` +
        `<text x="${r1(xr + 42)}" y="${r1(yr + h / 2 + tam * 0.36)}" font-family="${MONO}" font-size="${tam}" font-weight="700" fill="${TINTA}" letter-spacing="3">${esc(R)}</text></g>`;
    }
    return interativo(item, t, sombraF("so_" + item.id, 4, 8, 0.5), s);
  }

  const MODELOS = { etapas, frase, codigo, blocos, churn, contador, dataviz, montanha, tarefas, inscricao,
    titulo_cinetico, lista_check, comparacao, prompt, linha_tempo, icones,
    callout, balao_chat, adesivo, notificacoes, citacao, numero_gigante, marcador, zoom_foco };
  window.Cenas = {
    render(item, t, palavras, paleta) {
      PAL = item.paleta || paleta || "padrao";
      if (item.sobreposicao && item.cena && item.cena.modelo !== "inscricao" && item.cena.fundo !== "transparente")
        item = Object.assign({}, item, { cena: Object.assign({}, item.cena, { fundo: "transparente" }) });
      if (item.cena.modelo !== "inscricao" && !INTERATIVOS.includes(item.cena.modelo) && ehTransp(item)) return textoSobre(item, t, palavras || []); /* so o texto (29/11/2026) */
      const f = MODELOS[item.cena.modelo];
      return f ? f(item, t, palavras || []) : "";
    },
  };
})();
