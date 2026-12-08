## Fluxo e comandos por etapa
Scripts em `vinicius_tec\recursos\scripts_tratamento_video\` (exceto onde indicado). Ordem e paradas: `orquestracao.md` e `/produzir-video`. Opções de cada script: padrão 22 (não leia o código para usar).

| # | Etapa | Comando / regra |
|---|---|---|
| 1 | Criar pasta | `novo_video.py <nome> "<bruto.mp4>" --titulo "Título"` (`--completar` se a pasta já existe) |
| 2 | Silêncios | `cortar_silencios.py`: pausas ≥ 0,45 s, limiar = piso de ruído + 14 dB (-52 a -38 dBFS), respiro 0,22 s; corta vídeo e áudio juntos; bruto vai para `video/original/` |
| 3 | Voz e Whisper | `preparar_video.py vinicius_tec\<nome>` (segundo plano, ~12 min por 15 min; pula o que existe): separa tela/webcam, vídeo mudo, voz original, Whisper, voz tratada a -14 LUFS. Mudar tratamento = 3 amostras de 30 s |
| 4 | Legenda | corrigir só `legenda_youtube.srt`; incertos em `correcoes_sugeridas.md` e `a_aprovar/3_legenda/` |
| 5 | Face zoom | `face_zoom.py <projeto> --entrada video/<nome>.mp4` → `video/video_zoom.mp4` (1080p; duração = mix ±0,1 s) |
| 6 | Plano de B-roll | texto em `a_aprovar/1_broll/` (receita 18) |
| 7 | Cenas e palavras | `palavras_janelas.py <voz> <broll_revisao/v3/palavras.json> ini:fim ...` (janela = início − 1,2 s até fim + 0,8 s); confira se cada gatilho `quando` cai na cena; `exemplo_cena.mjs` para 1 quadro de cada cena nova |
| 8 | Retimar | `python vinicius_tec/recursos/scripts_estudio/retimar_broll.py vinicius_tec/<projeto>` (backup em `timeline_antes_retimar.json`; i01, Pexels e 3D ficam fixos) |
| 9 | Música | prévias de 60 s com a voz em `a_aprovar/2_musica/` (no automático, a faixa aprovada mais recente); faixa em `som_fundo/musica/`, registrar em `recursos/sons/README.md` |
| 10 | Mix | `montar_audio.py vinicius_tec\<nome> [--faixas "<mp3>" --refazer-musica]` (~3 min); `--musica-db` = `20·log10(volume)` |
| 11 | Draft | `preflight.py`, `gerar_hyperframes.py vinicius_tec\<nome> --som-mix`, `abrir_hyperframes.bat <nome>` (padrão 07) |
| 12 | Render dos clipes | só após aprovar o draft: `node render/renderizar_cenas.mjs <nome> [ids] --jobs 5` (`--listar` antes; `--so-registrar` se o `timeline.json` não mudou) |
| 13 | Export | `montar_final.py vinicius_tec\<nome> --saida vinicius_tec\<nome>\output\<nome>_final.mp4` (segundo plano, arquivo novo, não abrir antes de terminar; `--teste <ini> <dur>` para trecho); `preflight.py --export output/<arquivo>` |
| 14 | QA | `qa_automatico.py`, depois `qa-revisor`; copiar a proposta aprovada para `output/titulo_e_descricao.md` antes |
| 15 | Limpeza | padrão 11 |

Cortes de retenção aprovados: `aplicar_cortes_aprovados.py` (`--lote N`). Comparativo antes/depois: `compor_comparativo.py <projeto> --inicio S --duracao S --original video/<nome>.mp4`.
