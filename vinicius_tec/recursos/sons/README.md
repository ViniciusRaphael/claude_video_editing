# Sons de fundo: referência para os próximos vídeos

Aprovados pelo Vinicius nos vídeos abaixo. Usar como ponto de partida e inspiração nos próximos vídeos.

## Música de fundo (`musica/`)

Faixas de **Holizna**, licença **CC0** (domínio público: uso livre, sem atribuição), todas de `chill_beats.zip` (https://opengameart.org/content/chill-beats-collection). Fontes e licença em `LICENCAS.md`.

| Arquivo | Aprovada em |
|---|---|
| `03 HoliznaCC0 - Families.mp3` | entrevista área de dados |
| `05 HoliznaCC0 - Opinions.mp3` | entrevista área de dados |
| `28 HoliznaCC0 - Autumn.mp3` | entrevista área de dados |
| `06 HoliznaCC0 - Old Age.mp3` | 9 Soft Skills (escolhida entre Old Age, City In The Rearview e Dream Pop) |

Estilo aprovado: instrumental calmo (lo-fi/chill; **preferência atual: lo-fi alinhada ao tema**, faixas novas em `musica_lofi_novas/`, ver `LICENCAS.md`), sem vocais, sem destaque melódico forte, para a voz sobressair. Ainda não usadas (do mesmo pacote): `01 City In The Rearview`, `08 Dream Pop`. Outras faixas CC0 do autor: `relaxing_instrumentals.zip` em https://opengameart.org/node/161811 (65,6 MB).

**Processo a cada vídeo novo:** gerar prévias de 60 s com a voz tratada (3 faixas novas e a atual, no ajuste padrão), colocá-las em `<video>/som_fundo/opcoes_musica/` e esperar a escolha do Vinicius **antes** de montar o mix. Depois da escolha: copiar a faixa para `musica/`, acrescentar uma linha na tabela acima e em "Registro de aprovações", e guardar a prévia aprovada como referência.

Para montar o fundo de um vídeo (crossfade de 4 s, repete as faixas até cobrir a duração): `montar_audio.py <projeto> --faixas "<faixa1.mp3>" ["<faixa2.mp3>" ...] --refazer-musica`.

## Registro de aprovações

| Vídeo | Música aprovada | Ajuste | Referência |
|---|---|---|---|
| entrevista área de dados | Families, Opinions, Autumn | -8 dB, ducking, EQ de espaço para a voz; efeitos -9 dB | `referencia_mix_aprovado_30s.m4a` |
| 9 Soft Skills para se destacar em dados e tecnologia | Old Age (repetida com crossfade) | -8 dB, ducking, EQ; efeitos -9 dB; música ≈23 dB abaixo da voz com ducking | `referencia_old_age_com_voz_60s.m4a` (voz + música, sem efeitos) |
| Mercado de Trabalho: Não é Rodízio, é Self-Service | Chill Lofi Inspired (omfgdude, CC0; lo-fi, preferência atual), escolhida entre prévias | mesmo ajuste (-8 dB, ducking, EQ, efeitos -9 dB) | `referencia_lofi_F_com_voz_60s.m4a` (voz + música) |

## Efeitos sonoros (`sfx/`)

Sintetizados por `gerar_sfx.py` (sem amostras de terceiros, logo sem copyright). São curtos e suaves.

| Arquivo | Uso |
|---|---|
| `whoosh_entrada.wav`, `whoosh_saida.wav` | entrada e saída de cada cena de B-roll |
| `pop.wav` | cada texto novo que aparece |
| `tecla.wav` | digitação nas janelas de código |
| `tique.wav` | abas e contadores |
| `blip.wav` | ícones que saem (churn) |
| `ding.wav` | momento-chave (ex.: "1 positiva") |

## Equilíbrio do mix aprovado

O que importa: **música sempre suave e efeitos discretos, com a voz sobressaindo**.

| Camada | Ajuste | Resultado medido |
|---|---|---|
| Voz tratada | -14 LUFS desde o `_modelo4` (antes -16), pico -1,5 dBFS (`tratar_voz.py`) | referência |
| Música | ganho -8 dB no mix; corte de graves abaixo de 120 Hz, recuo de 3 dB em 1 kHz e de 5 dB em 3 kHz, corte acima de 10 kHz (abre espaço para a voz) | ≈ -34 LUFS nas pausas e ≈ -39 LUFS com ducking (≈ 23 dB abaixo da voz) |
| Ducking da música | sidechain: limiar 0,08, razão 4, ataque 30 ms, soltura 500 ms | a música abaixa quando você fala |
| Efeitos | ganho -9 dB no mix | pico em ≈ -18 dBFS |
| Mix final | `montar_mix.py` com `--musica-db -8 --sfx-db -9` | -16,0 LUFS, pico ≈ -2,8 dBFS, variação 1,7 LU |

Comando usado:

```
python vinicius_tec/recursos/scripts_tratamento_video/montar_mix.py <voz.wav> <musica.mp3> <saida.m4a> --sfx <efeitos_sonoros.m4a> --musica-db -8 --sfx-db -9
```

`referencia_mix_aprovado_30s.m4a` é um trecho de 30 s do mix aprovado (voz + música + efeitos da cena de SQL e Python) para comparar o equilíbrio de ouvido.

Observação: o volume da música no visualizador é salvo em `timeline.json`. Se o Vinicius ajustar o controle, o valor equivale a `20·log10(volume)` dB sobre a música original (volume 0,2 = -14 dB).

## Git

Os `.wav` de `sfx/` entram no repositório (pequenos). A música (`*.mp3`) e a referência (`*.m4a`) ficam só neste computador, como os demais arquivos de mídia: baixe de novo pelos links acima em outra máquina.
