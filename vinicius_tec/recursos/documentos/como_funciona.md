# Como o estúdio funciona

Detalhes técnicos para quem quer entender ou modificar o projeto. Para só usar, siga o [README](../../../README.md).

## Como funciona

```mermaid
flowchart TD
    A[Vídeo bruto] --> B[Corte de silêncios e voz]
    B --> C[Transcrição e legenda]
    C --> D[Estrutura e capítulos]
    C --> E[Sugestões de retenção]
    D --> F[B-roll 2D, 3D e Pexels]
    D --> G[Título e descrição]
    D --> H[Miniaturas A/B]
    E --> I
    F --> I[Draft no HyperFrames]
    G --> I
    H --> I
    I --> J{Eu aprovo?}
    J -- ajustes --> I
    J -- sim --> K[Render, export e QA]
    K --> L[output/]
    L --> M[Shorts]
```

- **Uma parada principal:** o pipeline segue até o draft, e eu reviso tudo ali. Downloads e cortes de conteúdo também dependem da minha aprovação.
- **Só silêncios são cortados automaticamente.** Cortes de fala são sugeridos, nunca aplicados sem aprovação.
- **Script antes de IA:** medir, cortar, sincronizar e renderizar é código. Os agentes ficam com o que exige julgamento.
- **Estado em arquivo:** cada vídeo tem um `manifesto.json` (etapas) e um `contexto_minimo.md` (ficha), então dá para continuar em outra sessão.

## Comandos

| Comando | O que faz |
|---|---|
| [`/produzir-video <pasta>`](../../../.claude/skills/produzir-video/SKILL.md) (skill) | Produz um vídeo longo, do bruto à entrega, e depois os Shorts |
| [`/produzir-corte <fonte>`](../../../.claude/commands/produzir-corte.md) | Produz um corte de entrevista CC BY com legenda em português |
| [`/status-video <pasta>`](../../../.claude/commands/status-video.md) | Mostra o progresso e o que espera aprovação |

## Agentes

Ficam em [`.claude/agents/`](../../../.claude/agents). O modelo de cada um acompanha a dificuldade da tarefa.

| Agente | Função | Modelo |
|---|---|---|
| `audio-especialista` | Limpa a voz, ajusta o volume e remove silêncios | Haiku |
| `transcricao-legendas` | Transcreve e gera o `.srt` | Haiku |
| `tradutor-legendas` | Traduz a legenda dos cortes de entrevista | Sonnet |
| `editor-cortes` | Define gancho, estrutura e capítulos | Sonnet |
| `feedback-retencao` | Sugere cortes para melhorar a retenção | Sonnet |
| `broll-animacao` | Planeja as cenas alinhadas à fala | Sonnet |
| `broll-3d` | Constrói as cenas 3D | Opus |
| `seo-engajamento` | Escreve título, descrição, tags e capítulos | Sonnet |
| `thumbnail-artista` | Cria duas miniaturas para Teste A/B | Sonnet |
| `qa-revisor` | Revisa a coerência entre todas as entregas | Sonnet |

## Estrutura

```text
├── CLAUDE.md                     regras que valem em toda sessão
├── .claude/
│   ├── agents/                   os 10 agentes
│   ├── skills/produzir-video/    a skill principal e o instalador
│   └── commands/                 /produzir-corte e /status-video
├── requirements.txt
└── vinicius_tec/
    ├── _template/                modelo vazio, copiado a cada vídeo novo
    ├── recursos/
    │   ├── documentos/           orquestração e padrões aprovados
    │   ├── identidade/           paletas, layouts e exemplos de B-roll
    │   ├── scripts_tratamento_video/   motor: áudio, legenda, zoom, mix, export, Shorts
    │   ├── scripts_estudio/      checagens, QA e medição de tokens
    │   ├── modelos_face/         detecção de rosto
    │   └── sons/                 efeitos sonoros e fontes das músicas
    ├── viewer/                   motor das cenas (cenas.js) e visualizador
    ├── render/                   renderiza as cenas em vídeo
    └── hyperframes/              drafts gerados para revisão
```

Para entender o sistema, leia nesta ordem: [`CLAUDE.md`](../../../CLAUDE.md), [`SKILL.md`](../../../.claude/skills/produzir-video/SKILL.md), [`orquestracao.md`](orquestracao.md) e o [índice de padrões](padroes_aprovados.md).

## O que não está aqui

- Vídeos, vozes e músicas. Os links das músicas CC0 estão em [`sons/README.md`](../../../vinicius_tec/recursos/sons/README.md).
- Os projetos dos vídeos já produzidos. Os documentos citam alguns como exemplo (`_modelo8`, `_modelo10`, `_corte1_agentes_ia`), mas essas pastas, incluindo a base das cenas 3D, ficam só no meu computador.
- A lista de entrevistas do `/produzir-corte` (`vinicius_tec/cortes_entrevistas/`).
