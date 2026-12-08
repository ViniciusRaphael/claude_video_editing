# Recursos do estúdio (pasta única)

Tudo que o estúdio consulta ou usa para produzir vídeos fica aqui. Antes havia `referencias/` e `recursos/` separadas; foram unificadas em 22/10/2026.

| Pasta | O que tem | Quem usa |
|---|---|---|
| `documentos/` | `canal.md` (identidade do canal), `padroes_aprovados.md` (padrões aprovados, comandos do motor, armadilhas), `exemplos_titulos.md`, `concorrentes.md`, `cache_pesquisa/` (buscas web reaproveitáveis por 30 dias), `terceiros/` (projetos de terceiros só para consulta, como o `supoclip`; fora do git) | orquestrador e agentes |
| `identidade/` | `identidade_visual.md` (Paleta B claro e C escuro como padrão, A Circuito como segunda opção, regras e dataviz), `paleta.json`, `prompt.md` e `imagens/` (referência do Vinicius), `layout/` (`guia_layout.md`, `exemplos_broll/` com 17 imagens, `exemplo_dataviz.json`) | `broll-animacao`, `qa-revisor`, motor de cenas |
| `fonts_identidade/` | Inter e Cascadia Code (padrão desde 22/10/2026) | motor de cenas, comparativo |
| `font_roboto/` | Roboto (identidade anterior e miniaturas) | geradores de miniatura |
| `scripts_tratamento_video/` | motor local: corte de silêncios, voz, Whisper, mix, B-roll, HyperFrames, face zoom, comparativo | orquestrador |
| `scripts_estudio/` | `qa_automatico.py`, `compactar_transcricao.py`, `preflight.py` (pré-voo do projeto), `folha_de_quadros.py` (uma imagem com vários quadros) | orquestrador, `qa-revisor` |
| `modelos_face/` | modelo YuNet de detecção de rosto (face zoom) | `face_zoom.py` |
| `sons/` | efeitos, músicas CC0, lo-fi e áudios de referência | mix e música |
| `estilo_legendas.json` | estilo padrão de legendas | motor |

## Regras
- Os nomes `scripts_tratamento_video/`, `font_*` e `fonts_identidade/` não mudam: scripts e geradores dos projetos `_modelo*` dependem deles.
- Documentos novos de referência vão em `documentos/`; material visual da identidade, em `identidade/`.
- Projetos de terceiros ficam só em `documentos/terceiros/`. Não copie código deles (licença AGPL no caso do `supoclip`).
- Vídeos, áudios e músicas não vão para o git (ver `.gitignore`).
