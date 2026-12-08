# Uso: python palavras_janelas.py <audio> <saida.json> <inicio_s:fim_s> [<inicio_s:fim_s> ...]
# Transcreve so as janelas pedidas (Whisper local) e grava o tempo de cada palavra, em segundos do video.
import json, os, subprocess, sys, tempfile
from faster_whisper import WhisperModel

def main():
    if len(sys.argv) < 4:
        sys.exit("Uso: python palavras_janelas.py <audio> <saida.json> <inicio:fim> [<inicio:fim> ...]")
    audio, saida = sys.argv[1], sys.argv[2]
    janelas = [tuple(float(x) for x in j.split(":")) for j in sys.argv[3:]]
    modelo = WhisperModel("small", device="cpu", compute_type="int8")
    resultado = []
    with tempfile.TemporaryDirectory() as tmp:
        for ini, fim in janelas:
            wav = os.path.join(tmp, "j.wav")
            subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-ss", str(ini), "-t", str(fim - ini),
                            "-i", audio, "-ac", "1", "-ar", "16000", wav], check=True)
            segs, _ = modelo.transcribe(wav, language="pt", word_timestamps=True, beam_size=5, vad_filter=False)
            palavras = [{"t": round(ini + w.start, 2), "fim": round(ini + w.end, 2), "w": w.word.strip()}
                        for s in segs for w in s.words if w.word.strip()]
            resultado.append({"inicio": ini, "fim": fim, "palavras": palavras})
            print("%.1f-%.1f: %d palavras" % (ini, fim, len(palavras)), flush=True)
    with open(saida, "w", encoding="utf-8") as f:
        json.dump(resultado, f, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
