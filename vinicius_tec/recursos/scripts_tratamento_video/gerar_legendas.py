# Uso: python -u gerar_legendas.py "caminho/do/video.mp4" ["caminho/do/legenda.srt"]
import subprocess, sys, os, logging, time
from faster_whisper import WhisperModel

sys.stdout.reconfigure(line_buffering=True)
sys.stderr.reconfigure(line_buffering=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
    stream=sys.stdout,
    force=True,
)
log = logging.getLogger("legendas")

log.info("Script iniciado")
if len(sys.argv) < 2:
    log.error("Informe o vídeo. Ex.: python gerar_legendas.py \"video.mp4\"")
    sys.exit(1)

video = sys.argv[1]
if not os.path.exists(video):
    log.error("Arquivo não encontrado: %s (rode 'dir' para conferir o nome)", video)
    sys.exit(1)

base = os.path.splitext(video)[0]
wav = base + "_audio.wav"
t0 = time.time()

log.info("Etapa 1/3: extraindo áudio de %s", os.path.basename(video))
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
log.info("Áudio extraído em %.0f s", time.time() - t0)

log.info("Etapa 2/3: carregando modelo Whisper (na primeira vez baixa ~500 MB)")
model = WhisperModel("small", device="cpu", compute_type="int8")
log.info("Modelo carregado. Transcrevendo...")

segments, info = model.transcribe(
    wav, language="pt", vad_filter=True, word_timestamps=True, beam_size=5,
)
log.info("Duração do áudio: %.0f s", info.duration)

words = []
last_bucket = -1
for seg in segments:
    bucket = int(seg.end / info.duration * 10)
    if bucket > last_bucket:
        log.info("Transcrição: %d%% (%.0f s de %.0f s)", bucket * 10, seg.end, info.duration)
        last_bucket = bucket
    for w in seg.words:
        t = w.word.strip()
        if t:
            words.append((w.start, w.end, t))
os.remove(wav)
log.info("Transcrição concluída: %d palavras", len(words))

log.info("Etapa 3/3: montando blocos de legenda")
blocks, cur = [], []
for w in words:
    if cur and (w[0] - cur[-1][1] > 0.5 or len(" ".join(c[2] for c in cur + [w])) > 42):
        blocks.append(cur)
        cur = []
    cur.append(w)
    if w[2].endswith((".", "?", "!")):
        blocks.append(cur)
        cur = []
if cur:
    blocks.append(cur)

def ts(t):
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h):02}:{int(m):02}:{s:06.3f}".replace(".", ",")

out = sys.argv[2] if len(sys.argv) > 2 else base + ".srt"
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
with open(out, "w", encoding="utf-8") as f:
    for i, b in enumerate(blocks, 1):
        text = " ".join(c[2] for c in b)
        f.write(f"{i}\n{ts(b[0][0])} --> {ts(b[-1][1])}\n{text}\n\n")

log.info("SRT salvo em: %s (%d blocos, tempo total %.0f s)", out, len(blocks), time.time() - t0)
