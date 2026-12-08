---
description: Mostra o painel de progresso de um vídeo (etapas, agentes, o que falta e o que espera aprovação)
argument-hint: <pasta-do-video, ex.: _modelo4>
---

Mostre o painel de progresso de `vinicius_tec/$ARGUMENTS/` **sem rodar nenhuma etapa** e em no máximo 20 linhas.

1. Leia `manifesto.json` (só o que precisa: `etapas`, `historico`, `metricas`). Não abra mídia.
2. Confira processos pesados em andamento (PowerShell: `Get-CimInstance Win32_Process` filtrando `preparar_video`, `montar_final`, `renderizar_cenas`, `ffmpeg`, `whisper`) e o fim de qualquer `*_log.txt` do projeto (últimas 2 linhas, com a % se houver).
3. Liste o que espera aprovação em `a_aprovar/` (nomes das subpastas/arquivos).
4. Monte o painel neste formato:

```
Vídeo: <slug>   Progresso: ███████░░░ 5/8 etapas (62%)   Custo: <se registrado>
Etapa          Agente (modelo)               Status        Saída/nota
1 audio        audio-especialista (haiku)    done          voz_tratada.m4a, -14,1 LUFS
2 transcricao  transcricao-legendas (haiku)  in_progress   Whisper 40%...
...
Agora: <o que está rodando> | Falta: <etapas pendentes> | Aguardando você: <aprovações>
```

Use ✅ done, ⏳ in_progress, ⏸ aguardando aprovação, ⚠ needs_fix, ⬜ pending. Estimativa de tempo restante só quando houver uma % medida (ex.: Whisper, render); senão escreva "sem estimativa".
