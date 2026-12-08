## Estrutura de pastas

```
claude_video_editing/
├── CLAUDE.md  .claude/agents/ (10 subagentes)  .claude/skills/produzir-video/  .claude/commands/ (produzir-corte, status-video)
├── .venv/  requirements.txt
└── vinicius_tec/
    ├── abrir_viewer.bat [nome]   abrir_hyperframes.bat <nome>
    ├── _template/      modelo VAZIO de vídeo (nunca editar um vídeo aqui)
    ├── <nome>/         uma pasta por vídeo (abaixo)
    ├── recursos/       documentos/, identidade/, fonts_identidade/, font_roboto/, scripts_tratamento_video/ (motor), scripts_estudio/, modelos_face/, sons/ (índice: recursos/README.md)
    ├── render/         renderizar_cenas.mjs, exemplo_cena.mjs
    ├── viewer/         index.html, cenas.js (motor das cenas), servidor.py
    └── hyperframes/    composições do draft (geradas por gerar_hyperframes.py)
```

Vídeo `vinicius_tec/<nome>/` (sem espaços nem acentos):

```
├── manifesto.json  contexto_minimo.md  timeline.json (fonte da verdade das cenas)  validacao.json  README.md
├── video/        <nome>.mp4 (webcam sem silêncios), tela.mp4, lado_a_lado.mp4, video_zoom.mp4, video_mudo.mp4, cortes_silencio.json, capitulos.json, face_zoom_plano.json, original/ (bruto, nunca apagar)
├── audio_voz/    voz_original.m4a, voz_tratada.m4a (.wav até o fim)
├── legenda/      <nome>.srt (Whisper, nunca editar), legenda_youtube.srt (final), transcricao.json, transcricao_compacta.txt, correcoes_sugeridas.md
├── broll_revisao/ v3/palavras.json, v3/clipes/ (cenas renderizadas e 3D), motion3d/
├── broll_stock/  cena<N>_<desc>_<idPexels>.mp4 (originais), clipes/<id>.mp4, LICENCAS.md
├── som_fundo/    musica/, sfx/, sfx_eventos.json, efeitos_sonoros.m4a, mix_final.m4a, LICENCAS.md
├── output/       <nome>_final.mp4, thumbnail_final.jpg, titulo_e_descricao.md, legenda .srt, _dados/ (geradores, qa/)
└── a_aprovar/    0_feedback/ 1_broll/ 2_musica/ 3_legenda/ 5_publicacao/ + LEIA-ME.md
```

`a_aprovar/`: tudo que espera decisão do Vinicius (modelo em `_template/a_aprovar/`). Aprovado → copiar para a pasta definitiva; o resto só se apaga após listar nome, data e tamanho.
