# vidIQ: features e alternativas gratuitas/locais

Origem: lista de ferramentas do conector vidIQ (06/12/2026). Plano atual: 5 créditos, então nada aqui depende de chamar o vidIQ.
Legenda: ✅ já feito · 🔧 fácil (script) · 🔑 precisa de chave/OAuth do Vinicius · ⚠️ frágil/não oficial · ❌ sem equivalente gratuito.

| Feature vidIQ | Alternativa gratuita | Status |
|---|---|---|
| Nota de título (CTR) | Heurísticas locais (`otimizador_local.py titulo`); calibrar com os próprios vídeos (título x CTR do Analytics) | ✅ sem calibração |
| Nota de miniatura | Análise de imagem local (`otimizador_local.py thumb`); modelos abertos TubeCLIP/z03 (HF, licença **não comercial**: canal monetizado conta como comercial) | ✅ heurística; modelos ⚠️ licença |
| Pesquisa de palavras-chave (volume, concorrência) | Autocomplete do YouTube (endpoint não documentado) para variações/long-tail ⚠️; Google Trends via `pytrends` com `gprop=youtube` (interesse relativo, não volume absoluto) ⚠️; Data API `search.list` (100 unid./chamada, cota 10 mil/dia) para medir concorrência (views dos top 10) 🔑 | 🔧 |
| Palavras-chave da transcrição | `otimizador_local.py palavras` | ✅ (não testado: sem transcrição no repo) |
| Estatísticas de vídeo/canal, concorrentes, canais similares | Data API `videos.list`/`channels.list` (1 unid.) 🔑; concorrentes = lista fixa de canais | 🔧 |
| Outliers / vídeos em alta no nicho | `videos.list` com `chart=mostPopular` + `search.list` por nicho, razão views/inscritos do canal | 🔧 🔑 |
| Analytics próprio: CTR, impressões, retenção | YouTube Analytics API / Reporting API (reach reports têm impressões e CTR; autorizado pelo dono do canal) 🔑; ou export CSV do YouTube Studio | 🔧 🔑 |
| A/B de título/miniatura, histórico de mudanças | Teste "Testar e comparar" nativo do Studio (miniaturas); registrar mudanças em `metricas` do manifesto | 🔧 |
| Capítulos, títulos, descrição, tags | Já no pipeline (agente `seo-engajamento`) | ✅ |
| Gerar miniatura/B-roll/música/voz | Já no pipeline (miniatura Grafite e Aço, Pexels, CC0) | ✅ |
| Transcrição de vídeos de concorrentes | `yt-dlp` + faster-whisper (já no `requirements.txt`) | 🔧 |
| Comentários e insights de audiência | Data API `commentThreads.list` + resumo por LLM 🔑 | 🔧 |
| Estimativa de ganhos | Fórmula RPM x views (RPM real vem do Studio) | 🔧 |
| Preview ao lado de concorrentes | Montar mock do feed com PIL (miniatura + título ao lado de 5 reais, baixadas pela API) | 🔧 |
| Coach / auditoria de canal | Relatório local sobre os dados do Analytics | 🔧 |
| Dados de volume de busca absoluto, base de milhões de vídeos | ❌ proprietário | ❌ |

## Melhor retorno no canal (ordem sugerida)
1. **Dados próprios (🔑 OAuth do Analytics):** CTR, retenção e impressões por vídeo. É a calibração que faltava: com 10+ vídeos dá para correlacionar nota local x CTR real e ajustar os pesos do scorer.
2. **Pesquisa de palavras-chave** (autocomplete + Trends + concorrência via `search.list`) integrada ao agente de SEO, antes de escolher título.
3. **Outliers do nicho** (views/inscritos) para achar temas e embalagens que funcionam em tecnologia pt-BR.
4. **Preview de feed** e checagem de miniatura em 168 px antes de publicar.

## Pendências (precisam do Vinicius)
- Criar projeto no Google Cloud, ativar Data API v3 e Analytics API, gerar chave/OAuth (gratuito).
- Autorizar `pip install pytrends` e qualquer download de modelo (YuNet para rosto; TubeCLIP/z03).
- Decidir se usa modelos de licença não comercial.

Fontes: [cota da Data API](https://developers.google.com/youtube/v3/determine_quota_cost), [Analytics API](https://developers.google.com/youtube/analytics/api), [TubeCLIP](https://huggingface.co/Krudev/TubeCLIP), [z03](https://huggingface.co/Krudev/z03), [pytrends](https://github.com/xenova/pytrends).

## Modo 100% offline (sem API do Google) — `otimizador_local.py`
Decisão do Vinicius (06/12/2026): nada de conexão com API do Google. Comandos:
`titulo`, `ranking` (compara variantes), `thumb`, `gancho` (SRT: saudação nos 5 s, promessa, ritmo, muletas, pedido de inscrição), `palavras` (transcrição), `preview` (feed claro/escuro com referências locais), `calibrar` (CSV `titulo,ctr` digitado do Studio, mín. 8 vídeos).
Dados do Studio entram só à mão (copiar CTR/retenção). Limite: heurística, não prevê desempenho.
