## Modelos de cena (`cena.modelo` em `timeline.json`; motor `viewer/cenas.js`)
- Cada elemento entra na palavra do seu `quando` (palavra ou segundos desde o início da cena); uma mudança a cada 2 a 4 s.
- Textos e números só da fala; nunca inventar dados.
- O texto quebra e reduz sozinho para caber na caixa do layout.
- Campos comuns: `cena.fundo` e o `layout` do item (padrão 17).

### Modelos preferidos (dinâmicos)
| Modelo | O que faz | Campos |
|---|---|---|
| `titulo_cinetico` | frase grande palavra a palavra; destaque âmbar com pulso | `rotulo`, `frase` ou `linhas`, `destaque` (palavra/lista), `quando`, `tam`, `alinhar` (`esq`/`dir`) |
| `lista_check` | cartões com ✓ verde (ou ✗ para "o que não fazer") | `rotulo`, `titulo`, `itens` [{texto, quando, marca}], `marca` (`check`/`x`), `destaque` (índice) |
| `comparacao` | dois cartões com selo "VS"; vencedor com borda azul e ✓ | `rotulo`, `titulo`, `esquerda`/`direita` {titulo, quando, itens [{texto, quando}]}, `vencedor`, `quandoVencedor`, `selo`. Em caixa estreita fica pequena: use em `cheio`, `split`, `split_dir`, `pip` |
| `prompt` | janela de chat: prompt digitando, resposta palavra a palavra | `rotulo`, `titulo`, `prompt` {texto, quando, destaque []}, `resposta` {texto, quando}, `nome_ia` |
| `linha_tempo` | marcos acendem em sequência | `rotulo`, `titulo`, `marcos` [{rotulo, texto, quando}], `destaque` |
| `icones` | ícones em círculos entram com mola | `rotulo`, `titulo`, `itens` [{icone, texto, quando}], `destaque`. Ícones: martelo, carro, bicicleta, aviao, calculadora, moeda, cerebro, codigo, robo, pessoa, corrida, grafico, lampada, relogio, chat, foguete, check, x |
| `contador` | número que sobe (versão em caixa para `cartao_cam`/transparente) | `rotulo`, `valor`, `sufixo`, `quandoValor`, `legenda` |
| `dataviz` | `tipo` barras, funil ou linha | `tipo`, `titulo`, `itens` [{rotulo, valor, exibir}], `destaque`, `quando`. Exemplo: `recursos/identidade/layout/exemplo_dataviz.json` |
| `frase` | 2 a 4 linhas inteiras com destaque | `rotulo`, `linhas` [{texto, quando, estilo}], `marcadores: true` (bullets de mesmo tamanho, sem pílulas; padrão, salvo frase única de gancho). Máx. 1 a cada 3 cenas |

### Outros
| Modelo | Uso | Campos |
|---|---|---|
| `etapas` | 3 ou 4 círculos com foco e chips | `titulo`, `subtitulo`, `nomes`, `foco`, `itens` [{texto, quando}] |
| `tarefas` | pessoa com a tarefa atual; com IA, 1 cartão antes e 1 depois | `rotulo`, `titulo`, `subtitulo`, `centro` {texto, quando}, `antes`/`depois` [{texto, quando}] |
| `blocos` / `codigo` | duas janelas / uma janela de código (≤ 6 a 8 linhas) | `rotulo`, `blocos` [{nome, abre, quando, linhas, pulsos}] / `abas`, `linhas` [{texto, quando}] |
| `churn` | definição com ícones | `definicao` [{texto, quando}] |
| `montanha` (em aprovação) | duas pessoas sobem a mesma montanha, sem escala | `rotulo`, `titulo`, `subtitulo`, `quando`, `sobe` [{rotulo, valor, rotuloValor}] (2 itens) |
| `inscricao` | sobreposição: botão "INSCREVER-SE" clicado (vira "INSCRITO") e sino que balança. Item `i01` com `"sobreposicao": true`, `.mov` ProRes 4444 com alfa, duração fixa | `quando` ("inscreve"), `quandoSino` ("sininho"), `texto`, `textoInscrito` |
| `video` | clipe Pexels pré-montado (padrão 05) | — |

Exemplos de JSON: `padroes/exemplos/_modelo8_timeline_aprovado.json` (vídeo aprovado completo). Paletas B/C/A (só se pedidas): `cena.tema` = `claro` | `escuro` (`verde` = `escuro`).

### Sobreposições interativas (01/12/2026, cortes de entrevistas)
Transparentes por natureza (`.mov` com alfa, faixa 6 do draft; dispensam `fundo: "transparente"`). Exemplo testado: `padroes/exemplos/sobreposicoes_interativas.json`. Todos aceitam `lado`.

| Modelo | O que faz | Campos |
|---|---|---|
| `callout` | ponto no ombro, linha-guia e cartão nome + cargo | `nome`, `cargo`, `quando`, `alvo` (`esq`/`dir`; padrão a maior pessoa) |
| `balao_chat` | balões ao lado de quem fala; IA com "digitando..."; máx. 4 | `mensagens` [{texto, quando, de: `ia`/`pessoa`}], `nome_ia` |
| `adesivo` | etiqueta/selo entra girando com mola | `texto`, `subtexto`, `quando`, `cor` (padrão `ambar`), `forma` (`etiqueta`/`selo`), `giro` |
| `notificacoes` | cartões de app empilham ao lado do rosto; máx. 4 | `itens` [{app, titulo, texto, quando, icone}] |
| `citacao` | cartão escuro, aspas âmbar, frase palavra a palavra, autor | `texto`, `autor`, `quando` |
| `numero_gigante` | número enorme contando, legenda palavra a palavra | `valor`, `prefixo`, `sufixo`, `decimais`, `legenda`, `quandoValor`, `quandoLegenda` |
| `marcador` | frase curta; traço à mão na palavra-chave | `texto`, `marca`, `tipo` (`circulo`/`sublinhado`/`marca_texto`/`riscado`), `quando`, `quandoMarca` |
| `zoom_foco` | punch-in no vídeo base no rosto, cantos de foco, rótulo | `rotulo`, `quando`, `zoom` (padrão 1,25) |

- **Rosto por cena:** posição pelo rosto medido no intervalo da cena (`video/rostos_cenas.json`, `rosto_cenas.py`; draft, render e export chamam sozinhos). Layouts com câmera também: `split` centrado no rosto da cena, `texto_lateral` ao lado da união dos rostos. Sem `video/face_zoom_plano.json` (cortes) mede toda cena com câmera/transparente; na webcam do Vinicius só os interativos (`timeline.rosto_por_cena = true` força).
- **Zona livre:** esquerda, direita ou vão entre 2 pessoas (`meio`, só em plano único); `cena.lado`/`item.lado` força `esq`|`dir`|`meio`. O `textoSobre` genérico também evita rosto e legenda.
- **Legenda:** nunca na faixa dela (`legenda.queimar = true` → topo em 82%; `legenda.faixa_pct`, padrão 18).
- **Um plano só:** `callout` e `zoom_foco` dentro de UM plano (`rosto_cenas.py` imprime `trocas`); com troca, a zona livre encolhe ao livre em todos.
- **Zoom:** `zoom_foco` amplia o vídeo base (draft: GSAP em `#video-base`; export: `zoompan` no `montar_final.py`). Textos só da fala; `quando` = palavra dita (inglês nos cortes) ou segundos desde o início da cena.
