# Uso: python montar_clipe_broll.py <original.mp4> <saida.mp4> <duracao_s> "<texto>" [--ss S] [--cropy FRAC] [--sem-texto]
# Monta o clipe de B-roll de video livre: 1920x1080, 30 fps, H.264, sem som, texto solto embaixo (sombra suave).
# Horizontal: preenche a tela (cover). Vertical: preenche a largura e recorta 16:9; --cropy (0 a 1) = posicao vertical do recorte.
import subprocess, sys, os, json, tempfile
a = sys.argv[1:]
src, out, dur, texto = a[0], a[1], float(a[2]), a[3]
ss = float(a[a.index("--ss") + 1]) if "--ss" in a else 0.0
cy = float(a[a.index("--cropy") + 1]) if "--cropy" in a else 0.5
info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", src], capture_output=True, text=True).stdout)["streams"][0]
w, h = info["width"], info["height"]
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fonte = os.path.join(RAIZ, "font_roboto", "Roboto-Bold.ttf").replace("\\", "/").replace(":", "\:")
tf = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8"); tf.write(texto); tf.close()
tfp = tf.name.replace("\\", "/").replace(":", "\:")
if w / h >= 1.7:
    vf = "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080"
else:
    vf = "scale=1920:-2,crop=1920:1080:0:'(ih-1080)*%.3f'" % cy
vf += ",fps=30"
if "--sem-texto" not in a:
    vf += ",drawtext=fontfile='%s':textfile='%s':fontsize=66:fontcolor=white:x=(w-text_w)/2:y=h-150:shadowcolor=black@0.55:shadowx=3:shadowy=3" % (fonte, tfp)
vf += ",format=yuv420p"
subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-ss", str(ss), "-i", src, "-t", str(dur), "-an", "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-movflags", "+faststart", out], check=True)
os.unlink(tf.name)
