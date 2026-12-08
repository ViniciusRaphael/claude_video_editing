## B-roll 3D com Motion Reel
Cena 3D por código (skill `motion-reel:motion-reel`, three.js): objetos com mola, leve órbita e aproximação, sombra suave, texto extrudado em Inter, rótulos 2D nítidos. Exemplo aprovado: `_modelo8` d18 e as 4 cenas 3D do `_modelo8` (receita 18).

### Quando
- 2 a 4 cenas por vídeo, escolhidas pelo **conceito que a fala explica** (mecanismo, processo; ex.: a palavra se quebrando em tokens, um pipeline, uma ferramenta), não só por números. Nada de 3D só para enfeitar; textos e dados só da fala.
- O `broll-animacao` marca candidatas ("3D? sim" + motivo); o orquestrador escolhe.
- Construção: agente **`broll-3d`** (Opus 5.5), um para todas as cenas. Ele invoca `motion-reel:motion-reel` primeiro; indisponível → parar e avisar.

### Na tela
- Padrão: clipe `*_3d.mp4` em tela cheia (conta como sem rosto), trilha 2 do draft, duração fixa no `retimar_broll.py`.
- **Fundo claro nunca em tela cheia sobre a webcam:** cartão proporcional com alfa (`"sobreposicao": true`), ≤ ~25% do quadro (~650x680 px), fora do rosto e do corpo (centro em `fx` de `video/face_zoom_plano.json`, margem ≥ 40 px contando o zoom 1,09x) e fora do conteúdo de `video/tela.mp4`. Sem área livre → a cena fica em 2D. (Ainda sem exemplo aprovado do cartão.)
- Sobreposição sem cartão: texto claro (título escuro some sobre a webcam).

### Comandos
- Base: `_modelo8/broll_revisao/motion3d/` (film `d18/`, `film.js` comentado; `node_modules` por junção para `node_modules` na raiz do repositório: `three`, `playwright`, `opentype.js`).
- Render pelo Chrome instalado, na pasta da base: `node _render/render.mjs --film <film> --gpu --fps 30 --video-only`.
- Com alfa: `FILM_ALPHA=1 node _render/render_alpha.mjs --film <film> --gpu --fps 30 --video-only --keep`, depois `ffmpeg -framerate 30 -i out/<film>/frames/%05d.png -c:v prores_ks -profile:v 4444 -pix_fmt yuva444p10le -alpha_bits 16 <id>.mov`.
- Ajustes ao estúdio: 30 fps, sem áudio/trilha/SFX, `beats.json` com `period: 1` (u = segundos), `fonts/display.ttf` = Inter-Bold, `fonts/ui.ttf` = Inter-SemiBold, `NeutralToneMapping`, chão com `ShadowMaterial` (fundo exatamente na cor da paleta).
- Tempos: `inicio`, `duracao` e `quando` do `timeline.json`; palavras de `broll_revisao/v3/palavras.json` (tempo − `inicio`). 1920x1080, 30 fps. Medido (GTX 1060): 12 s em ~18 s (sem alfa) / ~24 s (com alfa); `.mov` de 12 s ≈ 205 MB.
- Conferir: **uma** folha (`folha_de_quadros.py`) com antes do gatilho, no gatilho e fim (sobre o quadro real se for sobreposição) + `ffprobe`.
- Revisão em `a_aprovar/1_broll/` (vídeo, `antes_depois.mp4` se substituir cena 2D, folha). Aprovado → `broll_revisao/v3/clipes/`, campo `clipe` no item; `montar_final.py` usa `clipe` e preserva o alfa.
