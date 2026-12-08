"""Narração com a voz clonada (Chatterbox Multilingual). Rodar com .venv_voz.

Uso: python narrar_voz.py roteiro.txt amostra.wav saida.wav [--cfg 0.5] [--exag 0.5] [--seed 7]
Uma linha do roteiro = uma frase; os tempos de cada uma saem em saida.json.
"""
import argparse
import json
import time

import soundfile as sf
import torch
from chatterbox.mtl_tts import ChatterboxMultilingualTTS

ap = argparse.ArgumentParser()
ap.add_argument("roteiro")
ap.add_argument("amostra")
ap.add_argument("saida")
ap.add_argument("--cfg", type=float, default=0.5)
ap.add_argument("--exag", type=float, default=0.5)
ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--pausa", type=float, default=0.25)
a = ap.parse_args()

frases = [l.strip() for l in open(a.roteiro, encoding="utf-8") if l.strip()]
device = "cuda" if torch.cuda.is_available() else "cpu"
modelo = ChatterboxMultilingualTTS.from_pretrained(device=device)
torch.manual_seed(a.seed)

t0, pos, partes, tempos = time.time(), 0.0, [], []
silencio = torch.zeros(1, int(a.pausa * modelo.sr))
for frase in frases:
    wav = modelo.generate(
        frase, language_id="pt", audio_prompt_path=a.amostra,
        cfg_weight=a.cfg, exaggeration=a.exag,
    ).cpu()
    dur = wav.shape[1] / modelo.sr
    tempos.append({"inicio": round(pos, 2), "fim": round(pos + dur, 2), "texto": frase})
    partes += [wav, silencio]
    pos += dur + a.pausa

sf.write(a.saida, torch.cat(partes, dim=1).squeeze(0).numpy(), modelo.sr)
json.dump(tempos, open(a.saida.rsplit(".", 1)[0] + ".json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
pico = torch.cuda.max_memory_allocated() / 2**30 if device == "cuda" else 0
print(f"{device} | audio {pos:.1f}s | geracao {time.time() - t0:.0f}s | pico VRAM {pico:.1f} GB")
