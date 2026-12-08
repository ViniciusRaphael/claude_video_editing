# Uso: python preparar_video.py <pasta_do_projeto> [--refazer] [--sem-cortes]
# Etapas automaticas, em sequencia (uma de cada vez, para nao disputar CPU). Cada etapa e pulada se a saida ja existe:
#   0. remocao de espacos vazios na fala (cortar_silencios.py; o bruto vai para video/original/). --sem-cortes pula.
#   0b. gravacao lado a lado 3840x1080 (tela a esquerda, webcam a direita): separar_tela_webcam.py gera
#       video/<nome>.mp4 (webcam), video/tela.mp4 (tela) e guarda video/lado_a_lado.mp4
#   1. video/video_mudo.mp4           video sem audio (copia, sem recodificar)
#   2. audio_voz/voz_original.m4a     audio do bruto (copia, sem recodificar)
#   3. legenda/<nome>.srt             transcricao (Whisper small, CPU)
#   4. legenda/legenda_youtube.srt    blocos de ate 2 linhas para o YouTube
#   5. audio_voz/voz_tratada.wav/.m4a voz tratada (-14 LUFS, pico -1,5 dBFS)
# Com --refazer, todas as etapas sao refeitas. Precisa de ffmpeg no PATH.
import argparse, glob, os, subprocess, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable

def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)

def rodar(cmd):
    if subprocess.run(cmd, stdin=subprocess.DEVNULL).returncode != 0:
        sys.exit("Erro ao rodar: " + " ".join(str(c) for c in cmd))

def etapa(nome, saida, refazer, fazer):
    if os.path.isfile(saida) and not refazer:
        log("[CONCLUIDO] %s (ja existe, pulando): %s" % (nome, os.path.basename(saida)))
        return
    log("[EM DESENVOLVIMENTO] " + nome)
    t0 = time.time()
    fazer()
    log("[CONCLUIDO] %s (%.0f s)" % (nome, time.time() - t0))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("projeto"); ap.add_argument("--refazer", action="store_true"); ap.add_argument("--sem-cortes", action="store_true")
    a = ap.parse_args()
    p = os.path.abspath(a.projeto)
    if not a.sem_cortes and not os.path.isdir(os.path.join(p, "video", "original")):
        log("[EM DESENVOLVIMENTO] 0/5 remocao de espacos vazios na fala")
        rodar([PY, os.path.join(AQUI, "cortar_silencios.py"), p])
        log("[CONCLUIDO] 0/5 remocao de espacos vazios (original guardado em video/original/)")
    if not os.path.isfile(os.path.join(p, "video", "tela.mp4")):
        rodar([PY, os.path.join(AQUI, "separar_tela_webcam.py"), p])
    brutos = [f for f in glob.glob(os.path.join(p, "video", "*.mp4")) if os.path.basename(f) not in ("video_mudo.mp4", "video_zoom.mp4", "tela.mp4", "lado_a_lado.mp4")]
    if len(brutos) != 1:
        sys.exit("Esperava exatamente 1 video bruto em %s\\video (achei %d)." % (p, len(brutos)))
    bruto = brutos[0]; nome = os.path.splitext(os.path.basename(bruto))[0]
    mudo = os.path.join(p, "video", "video_mudo.mp4")
    voz_o = os.path.join(p, "audio_voz", "voz_original.m4a")
    srt = os.path.join(p, "legenda", nome + ".srt")
    srt_yt = os.path.join(p, "legenda", "legenda_youtube.srt")
    wav = os.path.join(p, "audio_voz", "voz_tratada.wav")
    m4a = os.path.join(p, "audio_voz", "voz_tratada.m4a")
    for pasta in ("legenda", "audio_voz"):
        os.makedirs(os.path.join(p, pasta), exist_ok=True)

    etapa("1/5 video mudo", mudo, a.refazer,
          lambda: rodar(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", bruto, "-an", "-c:v", "copy", mudo]))

    def voz_original():
        if subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", bruto, "-vn", "-c:a", "copy", voz_o]).returncode != 0:
            log("audio nao e AAC: recodificando para AAC 256 kbps")
            rodar(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", bruto, "-vn", "-c:a", "aac", "-b:a", "256k", voz_o])
    etapa("2/5 voz original", voz_o, a.refazer, voz_original)

    etapa("3/5 transcricao (Whisper)", srt, a.refazer, lambda: rodar([PY, "-u", os.path.join(AQUI, "gerar_legendas.py"), bruto, srt]))
    etapa("4/5 legenda para o YouTube", srt_yt, a.refazer, lambda: rodar([PY, os.path.join(AQUI, "agrupar_legendas.py"), srt, srt_yt]))

    def voz_tratada():
        rodar([PY, "-u", os.path.join(AQUI, "tratar_voz.py"), voz_o, "--saida", wav])
        rodar(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", wav, "-c:a", "aac", "-b:a", "256k", m4a])
    etapa("5/5 voz tratada", wav, a.refazer, voz_tratada)
    if not os.path.isfile(m4a):
        rodar(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", wav, "-c:a", "aac", "-b:a", "256k", m4a])

    log("Pronto. Proximo: propor as cenas de B-roll lendo legenda/legenda_youtube.srt (mostrar rascunho e esperar aprovacao).")

if __name__ == "__main__":
    main()
