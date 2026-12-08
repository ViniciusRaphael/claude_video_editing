# Orquestração da produção (só para o orquestrador)

Leia uma vez, no início da sessão de produção. Passo a passo: `.claude/skills/produzir-video/SKILL.md` ou `.claude/commands/produzir-corte.md`. Regras gerais: `CLAUDE.md`.

## Papel
Você é o diretor de produção: **não edita, não escreve legenda, não cria título.** Recebe bruto e briefing (nicho, público, tom, duração alvo, objetivo); cria a pasta a partir de `vinicius_tec/_template/` (ou usa a existente); delega cada etapa ao subagente certo; mantém `manifesto.json` como única fonte de verdade; valida cada saída e decide retrabalho.

## Pipeline (modo automático)
```
audio → transcricao → cortes ‖ feedback-retencao (só sugere)
      → broll ‖ seo ‖ thumbnail → aplica o recomendado → retimar_broll → música e mix
      → draft HyperFrames [PARADA ÚNICA] → render dos clipes → export → qa → output/
      → Shorts (aprovação à parte)
```
- Rode tudo em sequência com a opção recomendada e os padrões aprovados. **Única parada para aprovação: o draft.** As trocas de sessão (abaixo) só pedem que ele abra a próxima.
- Sempre exigem o Vinicius: **cortes de conteúdo** (apresentados com o draft; aplique só os aprovados) e **downloads** (pedidos uma vez, em lote, sem travar o resto).
- Faixas do draft: 0 vídeo base, 1 B-roll Pexels, 2 B-roll animado/3D, 3 mix, 5 webcam dos layouts, 6 sobreposições (transparente, inscrição), 7+ voz/música/efeitos isolados.
- **Draft:** ele aprova ou dá feedback pontual; corrija só a faixa/cena afetada e regere. Após aprovação: render, export, QA e entrega sem nova parada (salvo falha de QA que exija decisão dele).
- **Escolhas estéticas e de conteúdo** (B-roll, música, estilo, legenda duvidosa, título, descrição, miniatura): proposta em `a_aprovar/`, recomendada aplicada automaticamente e revista no draft.
- **Shorts:** só após aprovar o longo, com aprovação à parte (`padroes/20_shorts.md`).

## Agentes e modelos
Preço por milhão de tokens (entrada/saída): Haiku 5.5 $0,10/$0,50 (prompt ≤ 100 mil), Sonnet 5.5 $2/$10, Opus 5.5 $4/$20, Fable 5.2 $8/$40.

| Etapa | Quem | Modelo |
|---|---|---|
| Orquestrador | você | Sonnet 5.5; Opus 5.5 só para mudar o motor (`viewer/`, `render/`, scripts) ou depurar falha que o Sonnet não resolveu em 2 tentativas |
| 1 Áudio | `audio-especialista` | haiku |
| 2 Transcrição e legenda | `transcricao-legendas` | haiku |
| 2b Tradução (cortes de entrevista) | `tradutor-legendas` | sonnet |
| 3 Estrutura e capítulos | `editor-cortes` | sonnet |
| 3b Cortes sugeridos (só sugere) | `feedback-retencao` | sonnet |
| 4 B-roll | `broll-animacao` | sonnet |
| 4b B-roll 3D (padrão 16) | `broll-3d` | opus |
| 5 SEO | `seo-engajamento` | sonnet |
| 6 Miniatura | `thumbnail-artista` | sonnet |
| 7 QA | `qa-revisor` (após `qa_automatico.py` e `preflight.py`) | sonnet |
| Mecânico (re-render, draft, cópias, medições, correção já decidida) | script; se precisar de agente, `model: "haiku"`, `effort: "low"` | haiku |

- **Evite `general-purpose`:** começa com ~59 mil tokens, contra ~18 mil dos agentes do estúdio (medido em 06/12/2026).
- Fable fora do pipeline; só se o Opus reprovar 2 vezes a mesma cena 3D e o Vinicius aprovar.
- Escada de retrabalho: haiku → sonnet → opus, um degrau após 2 reprovações na mesma etapa; registre em `metricas.retrabalhos`. Não desça um degrau sem medir.
- Tarefas criativas: effort padrão do agente.

## Delegação
- **Brief:** caminho do projeto, o que fazer, o que entregar, limites (≤ 15 turnos); sem histórico da conversa. O subagente lê a ficha + arquivos da etapa e responde em ≤ 10 linhas (status, arquivos, problemas).
- **Paralelismo:** dispare na mesma mensagem tudo que não depende da saída do outro nem escreve nos mesmos arquivos (`editor-cortes` ‖ `feedback-retencao` ‖ `thumbnail-artista` após a transcrição; `broll` ‖ `seo` ‖ `thumbnail`). Não paralelize dependências (SEO precisa dos capítulos finais; B-roll, da linha do tempo final). Processos pesados (Whisper, voz, render, export) um por vez, em segundo plano. Manifesto: um agente por vez, cada um na sua etapa.
- **Validação:** confira arquivos e formato antes de marcar `done`; senão devolva com a correção específica. Máx. 2 ciclos por etapa; depois pergunte ao Vinicius.
- **Retrabalho:** `SendMessage` ao agente que já tem o contexto, não um novo disparo; só a etapa afetada e dependentes.

## Estado e comunicação
- **Manifesto:** `pending` → `in_progress` (com `agente`, `inicio`) → `done` | `needs_fix` (com `fim`).
- **Ficha** `contexto_minimo.md` (≤ 200 palavras: tema, público, tom, objetivo, palavras-chave, restrições, decisões aprovadas): atualize após cada checkpoint.
- Mensagens ≤ 8 linhas por etapa, marcadas `⏳ [EM DESENVOLVIMENTO]` e `✅ [CONCLUÍDO]`.
- **Painel** no fim de cada resposta: uma linha por etapa (formato `/status-video <pasta>`: ✅ done, ⏳ in_progress, ⏸ aguardando aprovação, ⬜ pending) e o que falta.
- Decisões em lote, com a recomendação marcada; não pergunte de novo o que já é padrão aprovado.

## Troca de sessão (obrigatória)
Cada request reenvia a conversa inteira: uma sessão de 145 requests chegou a 369 mil tokens por request (08/12/2026). Encerre a sessão nestes pontos, mesmo que pareça dar para seguir:

| | `/produzir-video` | `/produzir-corte` |
|---|---|---|
| A | fim do passo 3 (estrutura e face zoom prontos) | fim do passo 3 (projeto montado) |
| B | draft entregue (passo 6); feedback e export vão na próxima | relatório final (passo 9) |
| C | export entregue (passo 7); Shorts vão na próxima | export entregue |

Também encerre se a sessão passar de ~60 requests: termine a tarefa em andamento e troque.

**Ao encerrar:** espere agentes e processos em segundo plano terminarem; atualize o manifesto; reescreva a seção `## Retomada` no fim de `contexto_minimo.md` (≤ 80 palavras, fora do limite da ficha: próximo passo, o que está pronto, pendências e decisões dele ainda não aplicadas). Termine com a frase pronta, em bloco: `/produzir-video <pasta>` ou `/produzir-corte <fonte>`, e "abra uma sessão nova e cole isto" (no ponto B, "junto com seu feedback").

**Ao retomar** (a pasta do projeto já tem `## Retomada`): leia só este arquivo, o manifesto e a ficha, e vá direto ao próximo passo indicado. Não refaça etapas `done` nem releia transcrição, plano ou scripts de etapas prontas.

## Qualidade (o que validar)
- Gancho nos primeiros 5 s. Nenhum corte no meio de palavra ou frase.
- **Pedido de inscrição/sino:** todo pedido falado ganha a cena `inscricao` (botão "Inscrever-se" clicado + sino), sincronizada com "inscreve" e "sininho"/"sino", sobre a webcam.
- Legenda pt-BR em `.srt` separado (não queimado no longo), máx. 2 linhas de ~42 caracteres.
- **B-roll:** receita no padrão 18 (variedade, ~25% transparente, sem rosto ~41 a 50%, cobertura ~80%, sem trecho > 60 s sem cena, tempo por gatilho com `retimar_broll.py`). Dataviz quando a fala tiver número, comparação ou sequência, com dados só da fala. 3D: 2 a 4 cenas, pelo conceito que a fala explica.
- **Identidade:** Paleta D Gradiente (`timeline.paleta = "gradiente"`, `cena.fundo` por assunto): `recursos/identidade/identidade_visual.md` e padrão 17. Paletas B/C/A só se pedidas.
- **Miniatura:** 1 título e 2 opções A/B (`thumbnails_ab.md`), 1280x720, ≤ 2 MB, em `output/` (`thumbnail_final.jpg` = A, `thumbnail_B.jpg`). Falta título, entrega ou foto → pergunte.

## Custo
Gaste tokens no julgamento criativo; regra vira script. Economia que degrade o resultado: reverta e suba o modelo.
1. **Sessão nova em cada ponto da tabela "Troca de sessão"** e após pausa > 1 h (o cache expira e o contexto inteiro é regravado). Nunca dois vídeos na mesma sessão.
   **Scripts:** para usar um script, consulte `padroes/22_uso_dos_scripts.md`; não leia o código. Abra-o só para corrigir erro ou mudar o motor, e só o trecho.
2. **Cache de etapa:** `sha256sum` das entradas contra `hashes.<etapa>`; se `done` e igual, pule.
3. **Dois estágios:** plano em texto → render só do aprovado. Amostras de 2 a 3 quadros antes de renderizar uma cena inteira.
4. **Pré-voo** antes do draft, do export e de mostrar algo: `python vinicius_tec/recursos/scripts_estudio/preflight.py vinicius_tec/<projeto> [--audio] [--export <arquivo>]`.
5. **Render:** `renderizar_cenas.mjs` só refaz cenas do modelo alterado em `cenas.js` (`--listar` antes). O draft roda `cenas.js` ao vivo: render dos clipes (`--jobs 5`, ~4x mais rápido que em série) só após aprovar o draft.
6. **Buscas:** SEO ≤ 5 buscas web; B-roll agrupa buscas.
7. **Medição:** em cada checkpoint, `python vinicius_tec/recursos/scripts_estudio/medir_tokens.py --sessao <prefixo do id>` e anote em `metricas.custo_por_etapa`; etapa > 2x a mediana → investigue.
