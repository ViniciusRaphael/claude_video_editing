## Paleta D, layouts com a webcam, fundo transparente, transição
Regras de uso (variedade, proporções, tempo): padrão 18. Cores: `recursos/identidade/identidade_visual.md`. Modelos: padrão 08. Geometria única em `layout_webcam.py` (`geometria_cam`), espelhada em `viewer/cenas.js` (`caixaLayout`, `transformLayout`); vale no draft e no export (`montar_final.py`, 1920x1080).

### Ativar
- `timeline.json`: `"paleta": "gradiente"` (já no `_template/`).
- `cena.fundo` = `roxo` (padrão) | `azul` | `rosa` | `verde` | `laranja` | `ambar` | `transparente`. **Uma cor por assunto/capítulo**; troque quando o assunto mudar. `cena.tema` é ignorado.
- `layout` no item (não vale para `video` nem `inscricao`).

### Layouts
| `layout` | Campos | Webcam | Conteúdo | Uso |
|---|---|---|---|---|
| `cheio` (padrão) | — | não aparece | tela cheia | explicação visual, dataviz, tela |
| `split` | — | recorte 768x1080 (40%) à esquerda, centrado no rosto (`fx`) | painel direito, 60% | abertura, opinião com apoio, encerramento |
| `split_dir` | — | recorte 768x1080 à direita (x=1152) | painel esquerdo (x=90, w=972) | idem, alternando o lado |
| `pip` | `pip_pos`: `inf_esq` (padrão), `inf_dir`, `sup_dir`, `sup_esq` | 432x244, borda branca 3 px, raio 14; x=40 ou 1448, y=796 ou 40 | lado oposto (w=1248) | listas e comparações em que a reação importa |
| `cartao_cam` | `lado`: `esq` (padrão) / `dir` | cartão 1104x620, borda creme 8 px, raio 28, sombra; x=80 ou 736, y=230; entra deslizando 90 px em 0,5 s | lado livre (w=600) | opinião com um número ou lista ao lado |
| `texto_lateral` | `lado` (padrão: lado mais livre) | cheia, sem recorte | sobreposição com alfa no lado livre do rosto | frase-chave curta sobre a câmera |
| (sem B-roll) | — | cheia com face zoom | — | gancho pessoal, histórias, pedido de inscrição (+ `inscricao`) |

- Modelos antigos em `cartao_cam`/transparente ficam pequenos (escala): prefira os modelos novos, `frase` ou `contador` (têm versão em caixa).
- Em transição em faixa, a webcam da cena que entra aparece ~0,3 s depois.

### Fundo transparente (`cena.fundo = "transparente"` ou `"sobreposicao": true`)
- Qualquer modelo animado sobre a webcam cheia (com face zoom); `layout` ignorado. Conta como **tempo com rosto**.
- **Só o texto** (receita 18): frase ou palavras-chave, sem título, rótulo nem cartão. Inter Black branca 64 a 120 px, halo/contorno escuro suave, destaque âmbar `#FBB024`. Mínimo 64 px.
- Quando houver painel (ex.: lista): vidro fosco `#0E0E14` a 50%, borda branca 28%; destaque azul `#4D7CFF`; ícones em círculos brancos.
- Posição: `item.pos` = `dir` | `esq` | `sup` | `inf` | cantos; sem `pos`, o motor alterna, sempre fora da faixa do rosto. Caixa: de `fx·1920 + 260` até 70 px da borda (ou espelho); 260 = meia largura do rosto × 1,09 + margem ≥ 40.
- Entra em até 1,2 s do início da cena, sem esperar a palavra.
- Render `.mov` ProRes 4444 com alfa; trilha 6 do draft; `montar_final.py` preserva o alfa.

### Transição em faixa diagonal
- `"transicao": "faixa"` no item, ou `"transicao_fundo": "faixa"` no `timeline.json` (automática na troca de `cena.fundo` entre cenas animadas encostadas, folga < 0,1 s); `"transicao": "corte"` desliga. Só na troca de assunto.
- Faixa âmbar `#FBB024` (18% da largura, ~20°) varre em 0,4 s; a cena anterior congela 0,4 s (`tpad`). Não vale para Pexels nem 3D entrando.

### Não implementado
`tela_passo`, `progresso`, `assista_proximo`, `comentarios`, variante "Like + Inscrever-se" da `inscricao`. Não testado: visualizador `viewer/` com os layouts novos.
