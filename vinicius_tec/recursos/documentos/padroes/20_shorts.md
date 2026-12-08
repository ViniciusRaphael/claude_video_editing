# Shorts: receita aprovada (29/11/2026; _modelo8 e _modelo9)

Após aprovar o longo, à parte. Fluxo: propor trechos → render → folha → feedback do Vinicius → refazer só os reprovados → aprovados em `output/shorts/` → `output/PUBLICAR_SHORTS.md`.

## 1. Escolha do trecho e chamada (o que mais pesa)
- Quantidade livre, só trechos fortes. Por vídeo, um agente Sonnet lê `transcricao_compacta.txt` e propõe `{id, inicio, fim, linha1, linha2, gancho, motivo, texto, cand_3d}`.
- **O trecho entrega valor:** dor, erro comum, número, revelação ou dica prática. 25 a 55 s.
- **Abre sem contexto anterior:** a 1ª frase já é o gancho, sem "isso", "naquele", "como eu falei" ou "o próximo passo".
- **Fecha** com conclusão ou frase de impacto. Sem pedido de inscrição.
- **Fronteira de fala:** início = 1ª palavra − 0,10 s, fim = última palavra + 0,25 s, sem cortar palavra (conferir no `palavras.json`). Palavras coladas: começar no `t` da 1ª palavra.
- **Chamada que converte o clique:** 2 linhas em maiúsculas, ≤ 18 caracteres cada.
  - Entendida sozinha por quem nunca viu o canal: tema + promessa de valor ou curiosidade.
  - Fiel à fala (o número e a palavra que ele usou; "500 empresas" não vira "500 vagas"). Sem sensacionalismo.
  - Tema do longo na chamada quando for o atrativo (ex.: "QUER VAGA LÁ FORA? / MUDE O CURRÍCULO").
  - Aprovadas: "TI NÃO SABE SE / COMUNICAR?", "NÃO É RODÍZIO, / É SELF SERVICE", "TRAVA PRA PUXAR / CONVERSA?", "O QUE NÃO FALAR / NA ENTREVISTA", "FRUSTRADO AO / FALAR INGLÊS?".
  - Rejeitadas (avulsas, sem tema): "POR QUE PRATICAR / COM QUEM TREINA?", "NÃO ADIANTA / MOSTRAR TUDO", "NÃO TEM TODAS / AS HABILIDADES?".
- Correções de transcrição em `correcoes` (aceita expressão com espaço: "Vou na adianta" → "Não adianta").

## 2. Render
- **Com projeto** (webcam e B-roll separados): `python vinicius_tec/recursos/scripts_tratamento_video/gerar_shorts.py vinicius_tec/<projeto> --etapas prep,capa,video,folha` (`--ids`, `--sem-broll`, `--saida`).
  - `shorts.json`: `{"shorts": [{id, inicio, fim, linha1, linha2, t_capa?}], "correcoes": {...}}`. Exemplo: `_modelo8`.
  - Fonte `video/<nome>.mp4` 1080p.
  - **0 a 2,8 s:** título sobre a webcam cheia, sem B-roll.
  - **Depois do título:** painel 16:9 de 1080x608 **no topo** (y=0) com o B-roll do longo (3D incluído) e a webcam de 1080x1312 embaixo.
  - Cenas transparentes: só o texto, sobre a webcam cheia, acima da testa. Cena que sobraria com < 2 s depois do título é pulada.
  - Se houver `.mov` e `.mp4` da mesma cena, vale o mais recente.
  - Rejeitado: espaço reservado ao título que fica vazio e encolhe o resto.
- **Vídeo já finalizado, sem projeto** (export com B-roll, telas e PiP queimados): `python vinicius_tec/recursos/scripts_tratamento_video/gerar_shorts_finalizado.py vinicius_tec/<projeto> [--videos v1,v3] [--ids v1s01] [--etapas prep,capa,video,folha]`. Exemplo: `_modelo9`.
  - `shorts.json`: `{"videos": {"vN": {"arquivo", "palavras", "correcoes", "shorts": [{id, inicio, fim, linha1, linha2, t_capa?, broll3d?: [{arquivo, a, dur}]}]}}}`.
  - Transcrição: faster-whisper small com palavras (`fontes/vN/palavras.json` e `transcricao_compacta.txt`).
  - Webcam cheia (rosto YuNet ≥ 7,5% da largura e centralizado): recorte 9:16 no rosto.
  - Slide, tela ou B-roll queimado: quadro 16:9 inteiro (1080x608) no centro, sobre o próprio quadro desfocado e escurecido.
  - Resto de slide do assunto anterior (< 2,8 s, no começo): congela o 1º quadro da webcam sob o título.
  - Short sem webcam cheia: a capa usa o quadro de webcam mais próximo.
- **Nunca palestra/entrevista em quadro 16:9 no meio do Short** (rejeitado no `_modelo11`, 08/12/2026: ilegível). Trecho de palestra: baixar só o trecho original (pedir antes), recortar em 9:16 de verdade e queimar a legenda pt-BR grande. Aprovado em 08/12/2026 ("ficou perfeito"): close recortado no palestrante; plano geral em tela dividida (palestrante em cima, telão embaixo, legenda fora do rosto); crédito CC BY na tela depois do título. Exemplo: `exemplos/short_palestra_vertical_h01.png` e `exemplos/short_palestra_vertical_preparar.py` (cópia de `_modelo11/a_aprovar/6_shorts/preparar_h01.py`).
- Comum: 1080x1920, 30 fps, legenda palavra a palavra com destaque âmbar, capa com texto 3D (branco + âmbar, traço âmbar), loudnorm em 2 passes `I=-14:TP=-2.0` (medido: -14,3 a -13,9 LUFS; TP ≤ -1,6 dBTP).

## 3. B-roll 3D nos Shorts
- Só onde a fala explica um mecanismo e nada queimado já mostra a ideia (ex.: o globo já aparecia em "abre para o mundo" → sem 3D). Útil em Short só de webcam.
- Opus + `motion-reel:motion-reel` (padrão 16), 1920x1080, rótulos curtos da fala, legível a 1080x608, nada vazio no 1º segundo. Entra no painel central em `a` (s do Short), ~0,5 s antes do gatilho. Clipes em `<projeto>/broll3d/`.

## 4. Conferência e entrega
- Uma folha por vídeo (`folha_vN.png`: título, painel, meio, fim, capa) e medição de LUFS/TP/duração. Dizer o que não foi ouvido.
- Feedback: refazer só os reprovados (agente Sonnet com o feedback literal), copiar os aprovados para `output/shorts/` (`short_<id>.mp4` + `capa_<id>.jpg`).
- **`output/PUBLICAR_SHORTS.md`** (agente `seo-engajamento`, sem busca web):
  - Topo: checklist ("Vídeo relacionado" = o longo, não é para crianças, Ciência e tecnologia, Português (Brasil)).
  - Uma seção por longo (título + URL).
  - Por Short: `### <id>: <tema> (<dur> s)`, linha `Vídeo:`/`Capa:` com caminhos, TÍTULO ≤ 70 caracteres terminando em `#Shorts` e coerente com a chamada, DESCRIÇÃO (2 frases + "Vídeo completo: <URL>" + 3-4 hashtags com `#Shorts`), TAGS (4-6).
  - Conferir por script: duração por ffprobe, capas existentes, tamanho dos títulos, fidelidade dos números.
