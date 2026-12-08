# Cortes, face zoom e gravação

- **Só silêncios, sem EDL:** `cortar_silencios.py` (pausas ≥ 0,45 s, respiro 0,22 s). Nenhum corte de conteúdo, reordenação ou descarte de fala sem o Vinicius aprovar cada corte.
- Cortes sugeridos: só pelo `feedback-retencao`, em fronteira natural de fala validada por `recursos/scripts_estudio/validar_cortes_sugeridos.py`, em `a_aprovar/0_feedback/`. Aprovados: `aplicar_cortes_aprovados.py` (`--lote N`).
- Remapeie tempos (B-roll, capítulos, legenda) na linha do tempo só com silêncios.
- Bruto lado a lado 3840x1080: esquerda = tela, direita = webcam. `cortar_silencios.py` no lado a lado → `separar_tela_webcam.py <projeto>` (já no `preparar_video.py`): `video/<nome>.mp4` = webcam com áudio (base), `video/tela.mp4` = tela sem áudio (entra como cena proposta em `a_aprovar/`), `video/lado_a_lado.mp4` guardado.
- **Face zoom** só na webcam, nunca na tela: `face_zoom.py <projeto> --entrada video/<nome>.mp4` (1,09x, corte seco, 3 s a cada 12 s, só em câmera cheia; 30 fps, não altere o `setpts`). Use `video/video_zoom.mp4` (1080p) no draft e no export.
- Antes do export: duração do vídeo com zoom = mix (±0,1 s).
- Velocidade **1,0x** (1,1 a 1,2x recusado).

## React: palestra/corte + webcam da GoPro (aprovado em 08/12/2026, _modelo11)
- Entradas: gravação de tela com o microfone bom + GoPro (palmas para sincronizar; confirmar por correlação de áudio). GoPro longa gera 2 arquivos (GX01, GX02).
- Áudio sempre o da gravação de tela; igualar voz e palestra a -14 LUFS (a palestra chega ~16 dB mais baixa).
- Imagem da palestra: o arquivo original, se existir (a gravação mostra a barra do player nas retomadas).
- Webcam: tela cheia quando ele fala; em falas longas alternar com miniatura sobre o quadro da palestra comentado (~40% do tempo). Cor neutra, enquadramento original.
- Trocas: faixa diagonal âmbar (0,5 s) entre palestra e tela cheia; fusão (0,35 s) nas demais.
- Falas sem legenda queimada: só `.srt` para o YouTube. Sem B-roll novo; animação de inscrição mantida. Música só sob as falas.
- Cor: forçar faixa `tv` em todas as peças (padrão 12).
- Exemplo: `exemplos/react_montar_unificado_modelo11.py` e `react_modelo11_quadros.jpg`.
