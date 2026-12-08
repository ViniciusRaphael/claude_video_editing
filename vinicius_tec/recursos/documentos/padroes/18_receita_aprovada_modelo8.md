# Receita aprovada: _modelo8 (29/11/2026, "está tudo perfeito")

Padrão de edição dos vídeos novos. Em caso de conflito, prevalece sobre as seções 05, 08, 16 e 17. Exemplo: `padroes/exemplos/_modelo8_timeline_aprovado.json` (draft 5).

## B-roll: variedade
- Nunca repetir em seguida o mesmo `layout` nem o mesmo `cena.modelo`.
- Mistura aprovada em 55 cenas (10:33):

| layout | cenas | modelo | cenas |
|---|---|---|---|
| `cheio` | 14 | `titulo_cinetico` | 13 |
| transparente (`texto_lateral`) | 14 | `lista_check` | 9 |
| `split` | 6 | `icones` | 8 |
| `cartao_cam` | 5 | `comparacao` | 5 |
| Pexels | 5 | `frase` | 5 |
| 3D | 4 | `linha_tempo` | 4 |
| `split_dir` | 4 | `contador` | 1 |
| `pip` | 3 | `prompt` | 1 |

- Sem rosto (cheio + Pexels + 3D): ~41 a 45%. Cobertura total ~82%. Sincronismo vale mais que a meta de 45%.
- Nunca "só slides": misture texto cinético, lista, ícones, comparação, linha do tempo, prompt/chat, webcam em cartão.

## Sobreposição transparente sobre a webcam (~25% das cenas)
- **Só o texto**: frase ou palavras-chave, sem título, rótulo nem cartão.
- Estilo:
  - Inter Black branca, 64 a 120 px, halo escuro suave.
  - Destaque âmbar `#FBB024`.
  - Mínimo de 64 px: f16 e f20 ficaram no limite.
- Posições variadas (`item.pos` = dir/esq/sup/inf/cantos). Sem `pos`, o motor alterna sozinho, sempre fora da faixa do rosto (x 640 a 1280).
- O texto entra em até 1,2 s, sem esperar a palavra. Se esperar, a cena fica vazia e "invisível" (erro da f11b e da f13).

## Tempo das cenas (o que mais gerou retrabalho)
Por script, com os gatilhos `quando` medidos em `palavras.json`:

| Regra | Valor |
|---|---|
| Entrada | no máximo **0,6 s antes** da palavra do 1º elemento; nunca com o título segundos antes da fala |
| Saída | o último elemento fica **≥ 3 s** na tela (mínimo absoluto ~1,8 s, quando a cena seguinte é fixa) |
| Intervalo | se for **< 1 s** entre cenas, emende: estenda a anterior; se ela for um clipe fixo (Pexels/3D), antecipe a seguinte |
| Emenda | encostadas (intervalo ≤ 1 s) = corte seco, sem fade (`emendas()` em `layout_webcam.py`); fade só para a câmera pura, senão a webcam "pisca" |
| Fixos | o pedido de inscrição (`i01`) e os clipes Pexels/3D não mudam de duração; mova os vizinhos |

## 3D explicativo (Motion Reel, Opus 5.5)
- 4 cenas, escolhidas pelo **conceito** que a fala explica, não pelo número.
  - Exemplo: tokens = a palavra se quebrando em tokens; também pipeline e ferramenta.
- Clipe `*_3d.mp4` em tela cheia, trilha 2 do draft.

## Ritmo e áudio
- Velocidade **1,0x**. A fala já tem ~213 palavras/min depois do corte de silêncios. Testamos de 1,1 a 1,2x (amostras) e foi recusado.
- Sem cortes de conteúdo além dos silêncios. Mix a -14 LUFS.

## Processo que funcionou
1. Plano de B-roll em texto → render só do aprovado.
2. `retimar` por gatilhos.
3. Preflight.
4. Draft com faixas separadas.
5. Feedback pontual → corrigir só o motor ou as cenas afetadas.

O draft renderiza `cenas.js` ao vivo: re-render dos clipes (`--jobs 5`) só depois da aprovação, para o export.

Shorts: `20_shorts.md`. Miniatura: `thumbnails_ab.md`.
