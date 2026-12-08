# Guia de layout: canal Vinicius (tecnologia e dados)

**Identidade vigente desde 22/10/2026 (prioridade revisada no mesmo dia): claro = Paleta B (Dados claros), escuro = Paleta C (Terminal verde); Paleta A (Circuito) é a segunda opção.** Fonte da verdade: `recursos/identidade/identidade_visual.md`, `paleta.json` e `imagens/` (`B_dados_claros.png`, `C_terminal_verde.png`, `A_circuito_claro.png`, `A_circuito_noturno.png`). Os vídeos anteriores (`_modelo` a `_modelo3`, e o `_modelo4` em produção) seguem a identidade antiga (verde `#2C3531`/`#116466`, areia `#D9B08C`, Roboto) até serem re-renderizados.

## Paletas e quando usar cada uma

- **Padrão (sem o campo `paleta`): B no tema `claro` e C no tema `escuro`.** Use claro em conteúdo com gráficos, tabelas e explicações; escuro em aberturas, transições, títulos de seção e trechos de código. Alterne entre cenas vizinhas.
- **Segunda opção, Paleta A (Circuito):** só quando o briefing ou o Vinicius pedir outro visual. Ative com `"paleta": "circuito"` na cena (`cena.paleta`) ou no projeto inteiro (`timeline.paleta`); `claro` e `escuro` passam a usar A clara e A escura. **Não misture paletas num mesmo vídeo.**
- `tema: "verde"` (timelines antigos) vale como `"escuro"`. Os campos de dados do `timeline.json` não mudam.

| Uso | B, tema claro | C, tema escuro | A (circuito): clara / escura |
|---|---|---|---|
| Fundo (chapado) | `#F8FAFC` | `#0D1117` | `#F5F7FF` / `#0B1020` |
| Título / secundário | `#0F172A` / `#64748B` | `#C9D1D9` / `#8B949E` | `#0B1020` / `#475569` · `#E2E8F0` / `#94A3B8` |
| Rótulo (caixa-alta) | `#0D9488` verde-água | `#3FB950` verde | `#0891B2` / `#22D3EE` |
| Destaque (1 palavra do título, pílulas, série principal, número-chave) | `#F97316` laranja | `#58A6FF` azul | título e pílulas `#7C3AED` / `#A78BFA`; série `#0891B2` / `#22D3EE`; ênfase `#D97706` / `#FBBF24` |
| Cartão de etapas e dataviz | `#FFFFFF`, borda `#0D9488`, sombra suave | `#010409`, borda `#3FB950` | `#FFFFFF`, borda `#0891B2` / `#0F1629`, borda `#22D3EE` |
| Cartão de código | `#0F172A`, borda `#0D9488` | `#010409`, borda `#3FB950` | `#EEF2FF` / `#0F1629` |
| Código: texto / palavra-chave / string / número e função | `#E2E8F0` / `#5EEAD4` / `#A7F3D0` / `#FDBA74` | `#C9D1D9` / `#FF7B72` / `#A5D6FF` / `#D2A8FF` | ver `paleta.json` |
| Séries secundárias do dataviz | `#64748B` | `#8B949E` | `#94A3B8` / `#475569` |

Fontes: Inter (texto) e Cascadia Code (código), em `recursos/fonts_identidade/`. Roboto só em vídeos antigos.
Linguagem visual (igual nas três paletas): alinhamento à esquerda (margem de 140 px), rótulo pequeno em caixa-alta com espaçamento no topo, título grande e curto com **um destaque por cena**, cartões com borda, pílulas só com borda e texto na cor de destaque (sem preenchimento). O modelo `codigo` aceita pílulas de rodapé (`cena.itens: [{texto, quando}]`) e, com `titulo`, usa o código compacto da referência.

## Legendas (identidade antiga, até decisão nova)

Roboto, inferior centralizada (y = -0.7), caixa `#2C3531` a 80%, texto branco com palavras-chave em `#D9B08C`, máximo de 2 linhas, fade. Legenda, miniatura e publicação ainda não migraram para a identidade nova.

## B-roll de texto/animação (`viewer/cenas.js`)

Exemplos em `exemplos_broll/` (quadros 1920x1080 no estado final da cena, regenerados em 22/10/2026 nas Paletas B e C). `tema: "verde"` nos `timeline.json` antigos vale como `"escuro"`.

| Exemplo | Modelo (`cena.modelo`) | Quando usar |
|---|---|---|
| `etapas_foco_claro` | `etapas` com `foco` | uma etapa de um processo em destaque |
| `etapas_resumo_claro` | `etapas` sem `foco` | resumo de etapas, com chips que entram quando a palavra é dita |
| `frase_destaque_escuro`, `frase_tres_linhas_escuro` | `frase` (escuro) | ideia central, com 1 linha em destaque (azul no C) |
| `skill_titulo_escuro` | `frase` (escuro, rótulo "SOFT SKILL n DE N") | abertura de cada item de uma lista numerada: nome grande em destaque + 1 linha de apoio |
| `tres_linhas_claro`, `tres_linhas_destaque_claro` | `frase` (claro) | 3 linhas que entram na fala, última ou uma delas em destaque |
| `lista_quatro_itens_claro` | `frase` (claro, 4 linhas) | enumeração de 4 itens (o motor reduz o espaçamento) |
| `chamada_final_escuro` | `frase` (escuro) | encerramento: curtir, compartilhar, comentar |
| `blocos_sql_python_escuro` | `blocos` | duas janelas de código lado a lado, digitação sincronizada com a fala |
| `churn_claro` | `churn` | definição de um termo com ícones |
| `contador_escuro` | `contador` | número que sobe até um valor-chave (aqui, a comparação 20 a 1) |
| `dataviz_funil_escuro` | `dataviz`, `tipo: "funil"` | etapas que diminuem (ex.: vagas, nãos, entrevistas) |
| `dataviz_barras_claro` | `dataviz`, `tipo: "barras"` | comparação de valores (eixo em zero) |
| `dataviz_linha_claro` | `dataviz`, `tipo: "linha"` | evolução ou linha do tempo de números |
| (sem quadro; clipes em `broll_stock/clipes/`) | `video` | **vídeo livre do Pexels** que reforça a fala; texto na parte inferior |

Os 3 quadros de dataviz usam os valores de `exemplo_dataviz.json` (ilustrativos, não são dados reais). Para gerar um quadro de uma cena de projeto: `node vinicius_tec/render/exemplo_cena.mjs <projeto> <id> <saida.png> [segundos] [--tema=claro|escuro] [--paleta=circuito]`.

### Regra de dataviz
- Só quando a fala trouxer número, comparação ou sequência (ex.: "500 vagas, 200 nãos, 4 entrevistas" = funil; "média de tempo" = barras; "evolução em anos" = linha). Não forçar gráfico em opinião.
- **Valores só da fala** (ou números já confirmados). Nunca inventar; sem números, usar proporção qualitativa e avisar.
- Série principal na cor de destaque da paleta (`destaque` = índice do item; laranja em B, azul em C), demais em cinza (`texto_secundario`), número-chave em destaque; um destaque por cena. Funil em tema escuro, barras e linha em tema claro (confira o quadro). No funil, o número da barra em destaque usa a cor de fundo (contraste).
- Campos do modelo e exemplos: `recursos/identidade/layout/exemplo_dataviz.json`.

### Regras que funcionaram
- Alternar escura e clara entre cenas vizinhas; escura em aberturas e títulos de seção, clara em código, gráficos e tabelas.
- Pouco texto: 2 a 3 linhas ou chips curtos, sempre tirados da fala. Cada texto entra na palavra em que é dito.
- Máximo de 4 linhas por cena `frase`; código com no máximo 6 a 8 linhas, sem números de linha nem texto explicativo embaixo das janelas.
- Entrada e saída com whoosh suave e "pop" em cada texto novo (efeitos em -9 dB no mix, sempre abaixo da voz).
- Vídeos em lista ("9 soft skills"): uma cena de abertura por item (`frase` com rótulo "SOFT SKILL n DE N") e cenas de apoio entre elas; cobertura de cerca de 26% funcionou bem.
- Antes de renderizar, confira um quadro de cada cena nova com `exemplo_cena.mjs`.

## Vídeos livres (Pexels) no B-roll: regra nova

O B-roll **mistura cenas de texto/animação e vídeos livres** (licença Pexels) que reforçam o que é dito. Clipe pré-montado em `broll_stock/clipes/<id>.mp4` (1920x1080, 30 fps, sem som, duração da cena), com **texto na parte inferior** (solto, sem caixa, Inter na identidade nova, sombra suave, frase curta da fala); original vertical: centralizado sobre fundo desfocado do próprio clipe. Cena no `timeline.json` com `cena.modelo: "video"` e `clipe`. Busca no navegador interno (pexels.com/search/videos), baixar só com autorização explícita (nome, fonte, tamanho) e registrar em `broll_stock/LICENCAS.md`. Procedimento completo no `vinicius_tec/recursos/documentos/padroes_aprovados.md`. Alterne com cenas de texto e evite dois vídeos livres seguidos.

## Como esta pasta evolui (padrão de qualidade)

Sempre que o Vinicius aprovar um B-roll novo (modelo, tema ou composição), faça no mesmo dia:
1. Salvar um quadro de exemplo em `exemplos_broll/` com `exemplo_cena.mjs` (nome `<modelo>_<descrição>_<tema>.png`).
2. Acrescentar a linha na tabela acima e as regras novas em "Regras que funcionaram".
3. Registrar a aprovação na tabela abaixo.
4. Se algo deu errado e foi corrigido (sobreposição, contraste, tempo), anotar em "O que evitar".

| Vídeo | O que foi aprovado | Exemplos salvos |
|---|---|---|
| entrevista área de dados (identidade antiga) | modelos `etapas`, `frase`, `blocos`, `churn`, `contador`; cobertura de 21% | `etapas_*`, `frase_*`, `blocos_sql_python_escuro`, `churn_claro`, `contador_escuro` |
| 9 Soft Skills (identidade antiga) | cenas de abertura numeradas, listas de 3 e 4 linhas, chamada final; 27 cenas, 26% | `skill_titulo_escuro`, `tres_linhas_*`, `lista_quatro_itens_claro`, `chamada_final_escuro` |
| Mercado de Trabalho: Não é Rodízio, é Self-Service (identidade antiga) | 24 cenas (32%) com `frase`, `etapas`, `blocos` e 4 vídeos livres Pexels | clipes em `_modelo3/broll_stock/clipes/` |
| 22/10/2026: identidade Circuito + dataviz | motor e exemplos na Paleta A; novo modelo `dataviz` (funil, barras, linha) | `dataviz_funil_escuro`, `dataviz_barras_claro`, `dataviz_linha_claro` |
| 22/10/2026 (mais tarde): nova prioridade | motor com as paletas B (claro), C (escuro) e A (`paleta: "circuito"`); os 17 exemplos e as 23 cenas do `_modelo` re-renderizados em B/C | todos os `exemplos_broll/` |

## Thumbnails e publicação

Ferramenta em `_template/output/_dados/gerar_thumbnails.mjs` (exemplo pronto em `output/_dados/` do primeiro vídeo): 1280x720, JPG abaixo de 2 MB, rosto à direita, bloco escuro à esquerda, título curto, sem sensacionalismo. Segue o aprovado por vídeo (identidade antiga) até o Vinicius decidir a migração.

## O que evitar

- Mais de um destaque por cena; misturar paletas num mesmo vídeo; âmbar (Paleta A) em fundo grande
- Gradientes, círculos decorativos e texto centralizado (a identidade nova é chapada e alinhada à esquerda)
- Textos pequenos em fundo escuro
- Mais de 4 linhas numa cena `frase` (confira o quadro)
- Gatilhos (`quando`) com palavras que o Whisper não reconhece ou que vêm antes da cena: rode a verificação de palavras e troque o gatilho
