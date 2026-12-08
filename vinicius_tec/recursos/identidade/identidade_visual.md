# Identidade visual do B-roll

Canal de dados, IA e tecnologia; visual tecnológico e sério. Cores completas em `paleta.json`; layouts e transparente em `recursos/documentos/padroes/17_...`; receita de uso em `padroes/18_...`. Miniaturas: `recursos/documentos/thumbnails_estilos.md` (não seguem esta paleta, só suas cores).

## Padrão: Paleta D Gradiente (`timeline.paleta = "gradiente"`)
| Elemento | Regra |
|---|---|
| Fundo | gradiente diagonal da cor do assunto (`cena.fundo`) + brilho no canto superior direito + vinheta + grão 5% |
| Título | Inter **Black (900)**, tracking -3,5%, branco; última palavra em destaque: âmbar `#FBB024` (roxo, azul, verde), `#FFD166` (rosa), `#FFF1C2` (laranja); no fundo âmbar, título escuro com destaque `#B4370F` |
| Rótulo | Cascadia Code caixa-alta, 30 px, espaçamento 5 |
| Cartão | creme `#F6F0E6`, borda `#E6DCCB`, sombra; texto `#141414` |
| Pílula | preenchida `#141414`, texto branco |
| Acento no cartão | azul `#2B5BE6` (seleção, série principal); número-chave laranja `#E8722E` |
| Código | cartão `#16161D` com cores da Paleta C |
| Transparente | ver padrão 17 (texto branco + âmbar, halo escuro) |

- Um destaque por cena; título curto; código ≤ 6 a 8 linhas.
- Fontes: Inter (texto) e Cascadia Code (código) em `recursos/fonts_identidade/`.

## Dataviz
- Quando a fala tiver número, comparação, proporção, funil ou sequência, inclua uma cena de dataviz (`dataviz`, `contador`, `comparacao`, `linha_tempo`). Ex.: "500 vagas, 200 nãos, 4 entrevistas" = funil.
- Dados só da fala ou confirmados; sem números, formas qualitativas (e diga isso). Não force gráfico em opinião.
- Série principal no destaque, demais em cinza, número-chave em destaque.

## Opções (só quando o Vinicius ou o briefing pedirem; vídeos até o `_modelo8` sem `paleta` usam B/C)
Não misturar paletas num vídeo. Estrutura: rótulo caixa-alta sem caixa, título à esquerda com uma palavra em destaque, subtítulo, cartão com borda, pílulas só com borda, fundo chapado. Claro para gráficos e explicações; escuro para aberturas, transições e código.

| Paleta | Fundo | Título | Secundário | Rótulo | Destaque | Código (cartão / borda / texto / palavra-chave / string / número) |
|---|---|---|---|---|---|---|
| B Dados claros (`claro`) | `#F8FAFC` | `#0F172A` | `#64748B` | `#0D9488` | `#F97316` | `#0F172A` / `#0D9488` / `#E2E8F0` / `#5EEAD4` / `#A7F3D0` / `#FDBA74` |
| C Terminal verde (`escuro`) | `#0D1117` | `#C9D1D9` | `#8B949E` | `#3FB950` | `#58A6FF` | `#010409` / `#3FB950` / `#C9D1D9` / `#FF7B72` / `#A5D6FF` / `#D2A8FF` |
| A Circuito escura (`paleta: "circuito"`) | `#0B1020` | `#E2E8F0` | `#94A3B8` | — | `#22D3EE`, 2º `#A78BFA`, ênfase `#FBBF24` | cartão `#0F1629`, borda `#22D3EE` |
| A Circuito clara | `#F5F7FF` | `#0B1020` | `#475569` | — | `#0891B2`, 2º `#7C3AED`, ênfase `#D97706` | cartão `#FFFFFF`, bloco `#EEF2FF`, borda `#0891B2` |

Identidade anterior a 22/10/2026 (só para retocar vídeos antigos): `#2C3531`, `#116466`, `#D9B08C`, `#F4F8F4`, Roboto.
