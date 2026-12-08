# Uso dos scripts (consulte aqui, não abra o código)

Para **usar** um script, basta esta página. Dúvida em uma opção: `head -15 <script>`. Abra o código só para corrigir um erro ou mudar o motor, e só o trecho (`grep -n` antes). `<p>` = `vinicius_tec/<projeto>`. Python: `.venv\Scripts\python.exe`. Ordem das etapas: padrão 04.

## `recursos/scripts_tratamento_video/`

**Preparação**
| Script | Uso | Faz / saída |
|---|---|---|
| `novo_video.py` | `<nome> [bruto.mp4] [--titulo "T"] [--completar]` | cria a pasta a partir de `_template/` |
| `preparar_video.py` | `<p> [--refazer] [--sem-cortes]` | silêncios, separação tela/webcam, vídeo mudo, voz, Whisper, voz tratada; pula o que existe |
| `cortar_silencios.py` | `<p> [--limiar auto] [--pausa 0.45] [--respiro 0.22] [--so-medir]` | corta pausas; bruto vai para `video/original/`; grava `video/cortes_silencio.json` |
| `separar_tela_webcam.py` | `<p> [--forcar]` | 3840x1080 → `video/<nome>.mp4` (webcam) e `video/tela.mp4`; depois dos silêncios |
| `aplicar_cortes_aprovados.py` | `<p> <cortes.json> [--lote N]` | corta vídeo, voz, legendas e capítulos; versões anteriores em `antes_cortes/` |
| `face_zoom.py` | `<p> --entrada video/<nome>.mp4 [--saida video/video_zoom.mp4]` | zoom de 1,09x só em câmera cheia |
| `tratar_voz.py` | `<entrada> [--saida X] [--lufs -14] [--salvar-video] [--trecho INI DUR] [--sem-dereverb] [--sem-ruido]` | voz tratada |
| `tratar_carro.py` | `<entrada> <saida> [--trecho INI DUR] [--lado-a-lado] [--suavizacao 90]` | vídeo de celular no carro |

**Legenda e palavras**
| Script | Uso | Faz / saída |
|---|---|---|
| `gerar_legendas.py` | `<video> [saida.srt]` | Whisper → `.srt` |
| `agrupar_legendas.py` | `<entrada.srt> <saida.srt> [--max-chars 84] [--max-dur 6] [--max-gap 0.7] [--min-dur 1.5]` | junta blocos curtos em até 2 linhas |
| `palavras_janelas.py` | `<audio> <saida.json> ini:fim [ini:fim ...]` | tempo de cada palavra nas janelas (s) |
| `queimar_legenda.py` | `<entrada> <srt> <saida> [--res 1920x1080] [--crf 18] [--preset medium]` | legenda queimada; prévia: `--res 1280x720 --crf 23 --preset veryfast` |

**Som**
| Script | Uso | Faz / saída |
|---|---|---|
| `montar_audio.py` | `<p> [--musica-db -8] [--sfx-db -9] [--faixas a.mp3 ...] [--refazer-musica]` | efeitos + música + mix → `som_fundo/mix_final.m4a`, já medido (chama os três abaixo) |
| `gerar_sfx.py` | `<p>` | `som_fundo/efeitos_sonoros.m4a` |
| `montar_musica.py` | `<saida> <duracao_s> <faixas...> [--lufs -22] [--cross 4]` | fundo musical na duração do vídeo |
| `montar_mix.py` | `<voz> <musica> <saida> [--sfx X] [--musica-db N] [--sfx-db N]` | voz + música com ducking |

**B-roll, draft e export**
| Script | Uso | Faz / saída |
|---|---|---|
| `montar_clipe_broll.py` | `<orig> <saida> <dur_s> "<texto>" [--ss S] [--cropy 0-1] [--sem-texto]` | clipe Pexels em 1080p30 |
| `gerar_hyperframes.py` | `<p> --som-mix [--inicio S --fim S] [--saida pasta] [--sem-midia]` | draft em `vinicius_tec/hyperframes/<nome>` |
| `montar_final.py` | `<p> --saida <arquivo novo> [--res 1920x1080] [--fade 0.25] [--teste INI DUR]` | export H.264 25 Mbps |
| `compor_comparativo.py` | `<p> --inicio S --duracao 30 --original video/<nome>.mp4 --saida X [--modo empilhado\|divisor] [--passes 1\|2]` | antes/depois |
| `layout_webcam.py`, `rosto_cenas.py` | chamados pelos outros | layouts da webcam (padrão 17) e posição do rosto por cena |

**Shorts e cortes de entrevista**
| Script | Uso | Faz / saída |
|---|---|---|
| `gerar_shorts.py` | `<p> [--etapas prep,capa,video,folha] [--ids s01,s02] [--sem-broll] [--saida pasta]` | lê `a_aprovar/6_shorts/shorts.json` (padrão 20) |
| `gerar_shorts_finalizado.py` | `<p> [--videos X] [--ids X] [--etapas prep,capa,video,folha]` | Shorts de um export pronto, sem arquivos do projeto |
| `fonte_entrevista.py` | `baixar\|transcrever [pasta ...]` ou `status` | fonte CC BY e transcrição |
| `montar_corte.py` | `<p> --fonte <pasta> --blocos "a-b,c-d" [--respiro 0.12]` | vídeo base, `palavras.json` e mix do corte |
| `remover_musica.py` | `<p> --trechos "0-31.78,a-b"` | tira a música da fonte nos trechos |

## `recursos/scripts_estudio/`
| Script | Uso | Faz / saída |
|---|---|---|
| `preflight.py` | `<p> [--audio] [--lufs -14] [--export arquivo.mp4]` | checagens antes do draft e do export; não altera nada |
| `qa_automatico.py` | `<p>` | `output/_dados/qa/checagens_automaticas.json` |
| `retimar_broll.py` | `<p>` | ajusta cenas pelos gatilhos `quando`; backup em `timeline_antes_retimar.json` |
| `checar_variedade.py` | `<p> [--sem-render]` | repetição e cena rala; código 1 = falha |
| `integrar_cenas.py` | `<p> --lista cenas.json [--remover s01,s15] [--copiar-de pasta] [--mover] [--dry-run] [--forcar]` | põe clipes no `timeline.json` e mede a cobertura |
| `validar_cortes_sugeridos.py` | `<p> <cortes.json> [--transcricao legenda/transcricao.json]` | confere se cada corte cai em fronteira de fala |
| `compactar_transcricao.py` | `<p>` | `legenda/transcricao_compacta.txt` |
| `folha_de_quadros.py` | `<video> --tempos 10,60,300` ou `--n 8`, ou `<img1> <img2> ...` `[--colunas 3] [--largura 640] [--saida folha.png]` | uma imagem com vários quadros |
| `medir_tokens.py` | `[--desde AAAA-MM-DD] [--sessao <prefixo>]` | consumo real das sessões |
| `otimizador_local.py` | `titulo "<t>"` · `thumb <img>` · `palavras <txt>` · `tudo --titulo "<t>" --thumb <img>` | nota heurística de título e miniatura |

## `vinicius_tec/render/` (Node)
| Script | Uso | Faz / saída |
|---|---|---|
| `renderizar_cenas.mjs` | `<nome> [ids...] [--jobs 5] [--listar] [--forcar] [--so-registrar] [--saida pasta]` | clipes em `broll_revisao/v3/clipes`; só o que mudou |
| `exemplo_cena.mjs` | `<nome> <id> <saida> [segundo dentro da cena]` | 1 quadro de uma cena |
