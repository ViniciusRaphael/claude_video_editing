## Armadilhas técnicas
**Ambiente**
- PowerShell bloqueia `Activate.ps1`: chame `.venv\Scripts\python.exe`. Texto em UTF-8 sem BOM (nunca `Set-Content` do PS 5.1).
- `ffmpeg -nostdin` (e `stdin=DEVNULL` no `subprocess`) para não travar em pipe.
- O MP4 só abre após o export terminar. Windows não move/renomeia pasta com arquivo aberto.
- Leia um arquivo antes de `Write` por cima.

**Áudio**
- `arnndn` devolvia NaN no fim (corrigido em `rnnoise()`); `alimiter` precisa de `level=disabled`; o limiar do `sidechaincompress` é relativo à voz: meça a redução real.

**Vídeo**
- `zoompan` emite 25 fps: `fps=30` antes e `setpts=PTS*25/30`, senão o vídeo fica 20% mais longo. `min`/`max` do ffmpeg aceitam 2 argumentos.
- Muitos cortes num só `filter_complex` estoura a memória: corte por trecho e una com concat.
- `cortar_silencios` sai ~0,2 s mais curto que o áudio: iguale com `tpad=stop_mode=clone` e meça. Blocos de legenda que cruzam um corte aprovado (AVISO) precisam de texto ajustado à mão.
- Medidas de recorte pares (4:2:0): altura ímpar quebra o `alphamerge` (por isso o PiP tem 244 px).
- Clipe nunca mais curto que a cena.
- Estabilização: `maxshift` + zoom fixo pequeno não estabiliza; use `optzoom=1` e suavização longa. Meça tremor na resolução cheia.

**B-roll e cenas**
- Gatilho `quando` que o Whisper não reconheceu ou fora da cena: cena vazia ou tudo entrando junto. Meça `palavras.json` e confira cada gatilho.
- Texto transparente que espera a palavra deixa a cena "invisível": entre em até 1,2 s.
- Cenas com intervalo < 1 s e fade fazem a webcam "piscar": emenda seca (`retimar_broll.py`; `emendas()` em `layout_webcam.py`).
- SVG para `resvg`: sem aspas duplas dentro de atributos. Ids de gradiente SVG únicos por cena.
- Mudar a parte comum do `cenas.js` invalida o cache de todas as cenas; `--so-registrar` evita re-render se o `timeline.json` não mudou.
- `.mov` ProRes 4444 com alfa pesa ~43 MB/s; render com alfa ~0,7 s por quadro (sem alfa ~0,4 s).

**Legenda e SEO**
- Whisper `small` erra nomes e termos técnicos: segunda leitura com glossário; cue longa vira dois blocos (renumerar), nunca 3 linhas.
- A busca web não devolve títulos do YouTube.

**Miniatura**
- Recorte do rosto (rembg ou máscara heurística) corta cabelo ou deixa franja: use o quadro inteiro da webcam.
- Fundo desenhado em SVG parece ilustração; para realismo, foto Pexels com autorização. Ao renderizar em HTML, verifique sobreposição de texto com `getBoundingClientRect`.

## Render e export (29/11/2026)
- `renderizar_cenas.mjs`: o resvg roda no processador, sem GPU.
  - Agora: `--jobs 5` (cenas em paralelo), reaproveita quadros repetidos e manda RGBA cru ao ffmpeg. Os pixels ficam iguais e o render é ~4x mais rápido.
  - O cache usa `VERSAO_VISUAL`: projetos antigos precisam de `--so-registrar` uma vez.
- `montar_final.py` com base 1080p estourava a memória (-12).
  - Causa: clipes com `setpts+offset` e webcam com `split` acumulavam quadros na fila.
  - Agora cada clipe e cada janela de webcam é uma entrada com `-itsoffset`/`-ss`. Pico de ~5 GB; export de 10:33 em ~7 min.
- `face_zoom.py` saía fixo em 1280x720; agora sai na resolução da entrada. Passe `--entrada video/<nome>.mp4`.
  - Se o vídeo da fonte terminar antes do áudio, complete com o último quadro, por concat com cópia direta, até bater com o mix (±0,1 s).

- **GoPro grava em faixa de cor completa (`color_range=pc`):** ao concatenar com tela/palestra (`tv`), trechos saem com cor diferente no player, mesmo que o ffmpeg decodifique certo. Force `scale=out_range=tv:out_color_matrix=bt709,format=yuv420p` e `-color_range tv` em toda peça, e confira a faixa peça por peça (07/12/2026, _modelo11).
