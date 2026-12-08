# 19 Direção de arte: cortes de entrevistas (vertente `/produzir-corte`)

Vale para cortes de entrevistas CC BY. Prevalece sobre o padrão 18 onde os dois divergem; o resto do 18 continua valendo (tempo por gatilho, emenda seca, dataviz só com dados da fala, 3D por conceito).

**Aprovado em 01/12/2026:** drafts de `_corte1_agentes_ia`, `_corte2_ia_palavras` e `_corte3_ia_oppenheimer` ("incrivelmente boas"). São os exemplos de referência desta vertente.

## Princípio
O vídeo da entrevista é o palco; o B-roll **conversa com ele**. O espectador lê a legenda embaixo e recebe, no resto do quadro, o que dá sentido visual à fala: quem é a pessoa, o número, o objeto, a lista, a cena da metáfora. Pense como designer gráfico e editor: cada cena precisa de uma ideia visual, não de texto repetindo a fala.

## Regras (feedback do Vinicius, 01/12/2026)
- **Legenda sempre visível:** faixa de baixo (~18% da altura) é dela, o vídeo inteiro. Nenhuma cena transparente entra nela; clipes Pexels sem texto embaixo (`--sem-texto`).
- **Transparente só quando interage com o vídeo:** elemento posicionado em relação à pessoa (ao lado do rosto, no espaço vazio do cenário, apontando para quem fala), nunca uma faixa de texto solta repetindo a fala. Nada de "faixa de textos sobrepostos" genérica.
- **Sem desperdício de quadro:** cena cheia precisa de conteúdo à altura (ex.: comparação 1 frase × 1 frase é proibido; use citação/frase cinética curta ou um transparente).
- **Variedade:** o mesmo `cena.modelo` no máximo 2x por vídeo (Pexels até 4x); nunca o mesmo modelo ou layout em seguida; nunca o mesmo par layout+modelo. Confira com `recursos/scripts_estudio/checar_variedade.py <projeto>`.
- **Mistura alvo por corte de 8 a 12 min (20 a 30 cenas):** ~35% sobreposições interativas (transparentes), ~25% cenas cheias (dataviz, prompt/chat, linha do tempo, lista rica), ~15% Pexels sem texto, ~15% layouts com a câmera da entrevista (split, pip, cartao_cam) quando o motor suportar, 2 cenas 3D (Motion Reel, Opus).
- **Crédito CC BY:** cartão de atribuição nos primeiros ~4 s (autores × entrevistado, "trecho · CC BY") e nome/cargo de cada pessoa na primeira vez que fala (callout).
- **Ritmo:** cobertura 55 a 70%; nenhum trecho > 40 s sem cena; o rosto volta entre cenas cheias.
- Sem `inscricao` no corte (o react do Vinicius tem a dele).

## Catálogo novo (01/12/2026)
Sobreposições interativas (campos no padrão 08; exemplo testado em `padroes/exemplos/sobreposicoes_interativas.json`). Quando usar:
- `callout`: primeira vez que cada pessoa fala (nome e cargo; parte do crédito CC BY).
- `balao_chat`: quando alguém fala com/para um agente de IA ou lê a resposta dele.
- `adesivo`: uma palavra-chave ou número de impacto, em 2 a 4 s.
- `notificacoes`: lista de queixas, alertas ou eventos que chegam um a um.
- `citacao`: frase citada e atribuída a alguém.
- `numero_gigante`: um único número dito.
- `marcador`: conceito-chave em frase curta, com a palavra marcada quando dita.
- `zoom_foco`: momento emocional ou de punchline, em plano único.

Cada um no máximo 2x por vídeo, nunca dois seguidos, alternando com cenas cheias. A posição vem do rosto medido por cena (`rosto_cenas.py`); `callout` e `zoom_foco` só em intervalo dentro de um plano (sem troca de câmera).
