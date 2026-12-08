# Estúdio de Vídeo YouTube

Canal do Vinicius (tecnologia e inovação), pt-BR. Este arquivo vai em todo request, inclusive dos subagentes: só o que vale sempre. O resto fica nos documentos abaixo; **abra só o da tarefa, uma vez**.

## Onde está cada coisa
Base: `vinicius_tec/recursos/documentos/` (`padroes/` fica dentro dela).

| Tarefa | Abra |
|---|---|
| **Produzir um vídeo ou corte (você é o orquestrador)** | `orquestracao.md`, antes de qualquer etapa |
| Comandos por etapa · armadilhas técnicas | `padroes/04_...` · `padroes/12_...` |
| Cortes, face zoom, gravação lado a lado | `padroes/21_cortes_face_zoom_gravacao.md` |
| B-roll: receita (prevalece) · layouts · modelos · 3D | `padroes/18_...` · `17_...` · `08_...` · `16_...` |
| Shorts · cortes de entrevista | `padroes/20_shorts.md` · `padroes/19_...` |
| Miniatura | `thumbnails_ab.md` |
| Voz, música, mix, export, publicação | `padroes/09_...` |
| Pastas · canal · qualquer outro | `padroes/03_...` · `canal.md` · `padroes_aprovados.md` (índice) |

Subagente: siga o seu prompt e a "Entrada" dele; não abra `orquestracao.md`.

## Regras do Vinicius (sempre)
- Respostas concisas e diretas, sem omitir: aprovações pendentes, problemas, números medidos, o que não foi verificado. Nunca diga como algo "soa" ou "parece" sem medir ou ver.
- **Conteúdo:** só silêncios são cortados. Nenhum corte de fala, reordenação ou descarte sem ele aprovar cada um. Nunca cortar o pedido de inscrição/sino. Velocidade 1,0x.
- **Propostas** em `a_aprovar/`; entrega em `output/`.
- **Downloads:** peça antes (nome, fonte, tamanho). Só música CC0 e vídeos/fotos da licença Pexels.
- **Apagar:** liste nome, data e tamanho antes (ele renomeia arquivos). Nunca apague exports, `video/original/`, voz original, legenda final ou publicação sem confirmar. Use `rm` no Bash. Nunca sobrescreva o bruto.
- Sem commit sem ele pedir. Ele publica no YouTube.
- Não invente: falta informação → pergunte. Título, SEO e miniatura fiéis ao conteúdo, sem sensacionalismo.
- Algo aprovado: salve o exemplo e atualize o padrão correspondente em `padroes/` e `vinicius_tec/recursos/`.

## Técnico (sempre)
- Raiz: a pasta deste repositório; `.venv\Scripts\python.exe` direto; FFmpeg; Node (`@resvg/resvg-js`); `npx hyperframes`; faster-whisper `small` (permissão para baixar modelos). Ferramenta ausente → avise, não improvise.
- Scripts em `vinicius_tec/recursos/`: `scripts_estudio/` (checagens), `scripts_tratamento_video/` (motor).
- Vídeo: `vinicius_tec/<nome>/`, com `manifesto.json` (fonte da verdade) e `contexto_minimo.md` (ficha). Não renomeie pastas: os scripts dependem dos nomes.
- Mix: -14 LUFS, true peak ≤ -1,5 dBTP.

## Economia de tokens (sempre)
- **Cada request reenvia a conversa inteira.** Junte na mesma mensagem todas as chamadas independentes, e num só comando os passos em sequência que não exigem decisão.
- Script antes de LLM (medidas, contagens, SRT). Vídeo/áudio só via `ffprobe`. Grep antes de Read; offset/limit; logs só com `tail`/`grep`.
- Não releia o que já leu ou escreveu. Imagens: uma folha reduzida (`folha_de_quadros.py`) por conferência.
- Não edite este arquivo nem prompts de agentes no meio de uma produção.
