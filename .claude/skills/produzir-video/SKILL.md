---
name: produzir-video
description: Executa o pipeline completo de produção de um vídeo para YouTube (silêncios, voz, legenda, B-roll, miniatura, SEO, draft, export e Shorts). Use quando pedirem para produzir ou editar um vídeo do estúdio, ou retomar um já iniciado.
argument-hint: <pasta-do-video, ex.: _modelo4>
model: sonnet
---

Produza o vídeo `$ARGUMENTS` (pasta `vinicius_tec/$ARGUMENTS/`) pelo pipeline de `vinicius_tec/recursos/documentos/orquestracao.md` (**leia primeiro**: papel, modelos, paralelismo, painel, custo). Os `padroes/` citados ficam na mesma pasta; abra cada um só na etapa que o usa. Armadilhas: `padroes/12_armadilhas_ja_resolvidas.md`. Receita visual: `padroes/18_receita_aprovada_modelo8.md`. Comandos: `padroes/04_fluxo_em_ordem_de_etapas.md`; opções dos scripts: `padroes/22_uso_dos_scripts.md` (não leia o código deles).

**Primeira vez neste computador:** se não existir `.venv/` ou `vinicius_tec/render/node_modules/`, rode `powershell -ExecutionPolicy Bypass -File .claude/skills/produzir-video/scripts/instalar.ps1 -Checar`, mostre o que falta e peça autorização antes de instalar. Se faltarem programas, instale os autorizados com os comandos `winget` que o script mostrar e peça para a pessoa fechar e reabrir o Claude Code nesta pasta (o PATH só atualiza assim). Com os programas prontos, rode o mesmo comando sem `-Checar` e confirme com `-Checar` que aparece "Tudo pronto". Explique cada passo em linguagem simples.

**Retomada:** se `contexto_minimo.md` tiver `## Retomada`, vá direto ao passo indicado nela. Nos pontos 🔁, encerre a sessão como manda "Troca de sessão" em `orquestracao.md`.

1. **Pasta e briefing.** Sem pasta: `novo_video.py` (`--completar` se só houver o bruto). Sem briefing: o `editor-cortes` propõe um em `a_aprovar/0_feedback/briefing_proposto.md`, que vale como base.
2. **Áudio e transcrição.** `cortar_silencios.py` → `separar_tela_webcam.py` → `audio-especialista` → `transcricao-legendas` (só correções seguras; o resto em `a_aprovar/3_legenda/`). Cache (hashes) antes de cada etapa; valide por script.
3. **Em paralelo:** `editor-cortes` (estrutura, capítulos, sem EDL) ‖ `feedback-retencao` (cortes sugeridos validados, nunca aplicados) ‖ `thumbnail-artista` (2 conceitos A/B (1 título) para Teste A/B, `thumbnails_ab.md`; precisa de título, entrega real do vídeo e fotos: faltou → pergunte). Depois `face_zoom.py` e atualize `contexto_minimo.md`. **🔁 Encerre a sessão (A).**
4. **Em paralelo:** `broll-animacao` (plano em `a_aprovar/1_broll/`) ‖ `seo-engajamento` ‖ `thumbnail-artista` (compõe A e B).
   - Logo que o plano de B-roll sair: peça os downloads Pexels em lote e siga; clipe não autorizado vira cena animada e fica listado para o draft.
   - **3D:** das candidatas "3D? sim", aplique 2 a 4 (conceito explicado pela fala). Agente `broll-3d` (Opus, invoca `motion-reel:motion-reel`; indisponível → parar e avisar). Regras: `padroes/16_b_roll_3d_motion_reel.md`. Um render por vez.
5. **Aplicar o recomendado.** Cenas no `timeline.json`; `palavras.json` medido (`palavras_janelas.py`); **`python vinicius_tec/recursos/scripts_estudio/retimar_broll.py vinicius_tec/<projeto>`** e confira as emendas; música (faixa aprovada mais recente, -8 dB, ducking) e mix a -14 LUFS; miniaturas em `output/` (`thumbnail_final.jpg` = A, `thumbnail_B.jpg`); título e descrição em `output/titulo_e_descricao.md`; legenda em `output/`.
6. **Draft (PARADA ÚNICA).** `preflight.py`, depois `gerar_hyperframes.py <projeto> --som-mix`. Não renderize os clipes ainda: o draft roda `cenas.js` ao vivo. Entregue: `abrir_hyperframes.bat <nome>`, duração, painel e uma lista única de decisões (cortes de retenção, título, miniatura, legenda duvidosa, clipes pendentes). **🔁 Encerre a sessão (B).** Feedback (na sessão nova): corrija só a faixa/cena afetada e regere.
7. **Após aprovar o draft.** Cortes aprovados: `aplicar_cortes_aprovados.py` (`--lote N`). Render dos clipes (`renderizar_cenas.mjs --jobs 5`, segundo plano) → export 1080p com `montar_final.py` em arquivo novo → durações zoom = mix = export (±0,1 s) → `qa_automatico.py` → `qa-revisor` → `output/` (vídeo, miniatura, título e descrição, `.srt`). Meça com `medir_tokens.py` e anote em `metricas.custo_por_etapa`. Proponha a limpeza (`padroes/11_...`). **🔁 Encerre a sessão (C).**
8. **Shorts (após aprovar o longo, à parte).** Proponha os trechos fortes (trecho, gancho, motivo) e produza os escolhidos: 9:16, legenda queimada, capa com texto 3D, B-roll do longo no layout do padrão 20: chamada que converte o clique e trecho com valor; grave em `a_aprovar/6_shorts/shorts.json` e rode `gerar_shorts.py <projeto>` (vídeo já finalizado: `gerar_shorts_finalizado.py`); aprovados vão para `output/shorts/` e o `seo-engajamento` gera `output/PUBLICAR_SHORTS.md` com a URL do longo. Passo a passo: `padroes/20_shorts.md`. Sempre em sessão nova. Referências: `recursos/documentos/shorts_referencias/`.

Ao fim de cada etapa, uma linha (etapa, status, arquivos) e o painel.
