# Prompt: identidade visual do canal (análise de dados + IA/tecnologia)

Crie slides 1920×1080 (16:9) para um canal de YouTube de análise de dados que também trata de IA e tecnologia em geral. Use a paleta abaixo de forma consistente. Escreva os textos em português do Brasil.

## Paleta A: Circuito (escura)
- Fundo: #0B1020
- Cartões/bloco de código: #0F1629 (borda ciano #22D3EE)
- Texto principal: #E2E8F0
- Texto secundário: #94A3B8
- Destaque principal (rótulo, borda): #22D3EE
- Destaque secundário (título em ênfase, tags): #A78BFA
- Destaque de ênfase (números, rodapé): #FBBF24
- Código: palavras-chave #A78BFA, funções #22D3EE, strings #86EFAC, números #FBBF24

## Paleta A: Circuito (clara)
- Fundo: #F5F7FF
- Cartões: #FFFFFF
- Bloco de código: #EEF2FF (borda #0891B2)
- Texto principal: #0B1020
- Texto secundário: #475569
- Destaque principal: #0891B2
- Destaque secundário: #7C3AED
- Destaque de ênfase: #D97706
- Código: palavras-chave #7C3AED, funções #0891B2, strings #059669, números #D97706

## Regras de uso
- Use a versão escura em aberturas, transições e títulos de seção; a clara em conteúdo com código, gráficos e tabelas.
- Um destaque por slide (uma palavra do título em cor de destaque, no máximo).
- Âmbar só para ênfase pontual, nunca para fundo grande.
- Fonte sem serifa (ex.: Inter) para textos; monoespaçada (ex.: Cascadia Code, Consolas) para código.
- Título grande e curto; subtítulo com uma frase; código com no máximo 6–8 linhas.

## Estrutura de exemplo (slide de código)
1. Rótulo pequeno em caixa-alta: "ANÁLISE DE DADOS · PYTHON"
2. Título: "Média móvel em 7 dias" (com "7 dias" em destaque)
3. Subtítulo: "Suavize a série temporal com uma linha de código."
4. Bloco de código:
```python
import pandas as pd

df = pd.read_csv("vendas.csv", parse_dates=["data"])
df["media_7d"] = df["receita"].rolling(7).mean()
print(df.tail())
```
5. Tags de rodapé: "pandas", "séries temporais"

## Pedido
Gere o próximo slide com o tema: [descreva o assunto]. Use a versão [escura/clara], mantenha a estrutura acima e devolva como HTML 1920×1080 pronto para captura em PNG.
