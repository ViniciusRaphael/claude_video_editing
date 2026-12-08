# Referências de terceiros

Projetos clonados só para consulta. Não fazem parte do nosso repositório (ver `.gitignore`).

## supoclip/
https://github.com/FujiwaraChoki/supoclip (licença **AGPL-3.0**, clone raso de 21/10/2026, cerca de 21 MB).
Aplicativo web que gera Shorts a partir de vídeos longos (LLM escolhe os trechos, recorte vertical com rosto centralizado, legendas palavra a palavra, título de gancho). Exige Docker, AssemblyAI e uma chave de LLM, por isso **não o usamos**. O canal não produz Shorts (removidos do plano em 24/10/2026).
Uso como inspiração: `backend/src/` (seleção de trechos e prompts em `ai.py`), estilos de legenda e `docs/`. **Não copie código** (a AGPL exigiria abrir o nosso código sob a mesma licença).
