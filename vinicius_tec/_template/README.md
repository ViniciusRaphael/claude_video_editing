# <Nome do vídeo> (canal do Vinicius, tecnologia)

Pasta de um vídeo, criada por `python vinicius_tec/recursos/scripts_tratamento_video/novo_video.py <nome> <video_bruto.mp4>` a partir de `vinicius_tec/_template/`. O passo a passo está em `vinicius_tec/recursos/documentos/padroes_aprovados.md` (padrões e comandos) e `CLAUDE.md` (pipeline e agentes).

## Estrutura da pasta do projeto

```
vinicius_tec/<nome_do_video>/
├── timeline.json            fonte da verdade: camadas, tempos e cenas de B-roll
├── validacao.json           aprovação de cada cena (gravado pelo visualizador; não vai para o git)
├── README.md                este arquivo
├── video/
│   ├── <nome>.mp4           vídeo bruto SEM os espaços vazios da fala (cortar_silencios); o bruto original fica em video/original/
│   └── video_mudo.mp4       sem áudio, copiado sem recodificar
├── audio_voz/
│   ├── voz_original.m4a     áudio do bruto, sem recodificar
│   ├── voz_tratada.wav      voz tratada (-14 LUFS); apagar no fim do projeto
│   └── voz_tratada.m4a      mesma voz, para o visualizador
├── legenda/
│   ├── <nome>.srt           transcrição original (Whisper)
│   ├── legenda_youtube.srt  blocos de até 2 linhas, para subir no YouTube (não é gravada no vídeo)
│   └── estilo.json          estilo da prévia de legenda no visualizador
├── broll_revisao/v3/
│   ├── palavras.json        tempo de cada palavra nas janelas das cenas
│   └── clipes/*.mp4         cenas renderizadas (1920x1080, 30 fps)
├── som_fundo/
│   ├── musica_fundo.mp3     música CC0 montada na duração do vídeo
│   ├── sfx/*.wav            biblioteca de efeitos sintetizados
│   ├── sfx_eventos.json     onde cada efeito entra
│   ├── efeitos_sonoros.m4a  faixa de efeitos posicionada no tempo do vídeo
│   ├── mix_final.m4a        voz + música com ducking + efeitos
│   └── LICENCAS.md          fonte e licença da música
├── output/                  vídeo final em MP4 (só depois da aprovação), thumbnail_final.jpg (opção A), thumbnail_B.jpg, thumbnail_C.jpg (Teste A/B), titulo_e_descricao.md, e _dados/ (gerador da miniatura e apoio)
```

Os arquivos de mídia (`*.mp4`, `*.m4a`, `*.wav`, `*.mp3`) ficam fora do git: copie à parte para outro computador.

## Visualizador

Dois cliques em `vinicius_tec/abrir_viewer.bat` (ou `abrir_viewer.bat <nome_do_video>`). Mostra vídeo, voz, música, efeitos, legenda e B-roll juntos, com camadas ligáveis, volume por camada (salvo em `timeline.json`), ajuste da legenda e aprovar/reprovar por cena (salva em `validacao.json`). As cenas são desenhadas ao vivo, sem depender dos clipes.

## Legenda (YouTube)

A legenda **não é gravada no vídeo**. Subir `legenda/legenda_youtube.srt` em YouTube Studio > Legendas > Adicionar idioma > Carregar arquivo > "Com tempo".

## Exportação (output/)

`python vinicius_tec/recursos/scripts_tratamento_video/montar_final.py vinicius_tec/<nome> --saida vinicius_tec/<nome>/output/<nome>_final.mp4`

MP4 H.264 perfil alto, 1920x1080, 30 fps, cerca de 25 Mbps, AAC 48 kHz. Leva cerca de 45 min a 1 h para 15 min de vídeo. O arquivo só abre depois que a exportação termina.
