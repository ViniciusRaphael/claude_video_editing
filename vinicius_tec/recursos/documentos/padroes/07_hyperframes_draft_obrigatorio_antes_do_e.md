## Draft no HyperFrames (obrigatório antes do export)
- `npx hyperframes` com `HYPERFRAMES_SKIP_SKILLS=1` (Chrome headless em `%USERPROFILE%\.cache\hyperframes`, telemetria off). Ele baixa a versão mais recente sem avisar: fixe a versão se o draft mudar de comportamento.
- Gerar: `gerar_hyperframes.py vinicius_tec\<nome> --som-mix [--saida ...] [--inicio S --fim S] [--sem-midia]` → `hyperframes/<nome>/`. Sem `--som-mix`, voz e música separadas tocam e o mix fica mudo. Regere quando áudio ou timeline mudarem.
- O draft roda `viewer/cenas.js` ao vivo (não precisa dos clipes renderizados); `video` e `*_3d.mp4` entram como clipe.
- Faixas: 0 vídeo base (`video_zoom.mp4`), 1 Pexels, 2 cenas animadas e 3D, 3 mix, 5 webcam dos layouts (`<video class="cam ...">` com `data-media-start`), 6 sobreposições (`"sobreposicao": true`, `fundo: "transparente"`, `texto_lateral`, `inscricao`; z-index 20), 7+ voz, música e efeitos isolados (volume 0 até ligar).
- Abrir: `abrir_hyperframes.bat <nome>` no terminal do Vinicius (`npx hyperframes preview` falha aqui com EXDEV; `init` falha pelo cache do npm).
- Conferir: `npx hyperframes lint`, `check`, `timeline`, `snapshot --at 10,50 --no-end -o <pasta>`. Render de prova: `npx hyperframes render -q high -o renders\<nome>.mp4` (o export oficial é o `montar_final.py`).
- Regeneráveis: `media/`, `.thumbnails`, `.waveform-cache`, `.hyperframes/preview`.
