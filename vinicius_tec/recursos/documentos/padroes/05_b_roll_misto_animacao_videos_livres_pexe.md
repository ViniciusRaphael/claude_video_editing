## Vídeos livres Pexels
1. Escolha trechos que pedem imagem real (situação, emoção, analogia) e proponha com modelo `video` e o termo de busca.
2. Busque em `https://www.pexels.com/search/videos/<termo>/` (Browser pane): 8 a 15 s, ≥ 1080p, horizontal, sem marca legível.
3. Liste para autorizar (nome, página e id, duração, resolução, tamanho). Baixe só com autorização: `pexels.com/download/video/<id>/` (redireciona ao CDN; a página dá 403) e confira com `ffprobe`.
4. Original em `broll_stock/cena<N>_<desc>_<idPexels>.mp4`; licença em `broll_stock/LICENCAS.md` (uso livre, sem revender o clipe como está).
5. Monte `broll_stock/clipes/<id>.mp4` com `montar_clipe_broll.py --sem-texto`: 1920x1080, 30 fps, H.264, sem som, duração ≥ a da cena. Vertical: centralizado sobre fundo desfocado do próprio clipe (não usar em tela cheia).
6. `timeline.json`: `{"id": "s08", "inicio": 177.6, "duracao": 8.0, "arquivo": "broll_stock/clipes/s08.mp4", "clipe": "broll_stock/clipes/s08.mp4", "origem": "vídeo livre (Pexels)", "cena": {"modelo": "video"}}`. Duração fixa no `retimar_broll.py`; trilha 1 do draft.
