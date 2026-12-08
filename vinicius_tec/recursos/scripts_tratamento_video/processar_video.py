# Uso: python processar_video.py "caminho/do/video.mp4"
# Roda, em sequencia, a legenda (gerar_legendas.py) e a limpeza de voz (tratar_voz.py).
# Se o video estiver na pasta video/ de um projeto (<projeto>/video/<nome>.mp4), as saidas vao para:
#   <projeto>/legenda/<nome>.srt                 legendas
#   <projeto>/audio_voz/<nome>_voz_tratada.wav   trilha de voz tratada
# Fora dessa estrutura, as saidas ficam na mesma pasta do video.
import os, subprocess, sys, time

PASTA_SCRIPTS = os.path.dirname(os.path.abspath(__file__))
PYTHON = sys.executable

def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)

def rodar(script, *args):
    caminho = os.path.join(PASTA_SCRIPTS, script)
    r = subprocess.run([PYTHON, "-u", caminho, *args])
    if r.returncode != 0:
        sys.exit("Erro em %s (codigo %d)" % (script, r.returncode))

def destinos(video):
    pasta_video = os.path.dirname(video)
    nome = os.path.splitext(os.path.basename(video))[0]
    if os.path.basename(pasta_video).lower() == "video":
        projeto = os.path.dirname(pasta_video)
        srt = os.path.join(projeto, "legenda", nome + ".srt")
        voz = os.path.join(projeto, "audio_voz", nome + "_voz_tratada.wav")
    else:
        srt = os.path.join(pasta_video, nome + ".srt")
        voz = os.path.join(pasta_video, nome + "_voz_tratada.wav")
    for arquivo in (srt, voz):
        os.makedirs(os.path.dirname(arquivo), exist_ok=True)
    return srt, voz

def main():
    if len(sys.argv) < 2:
        sys.exit('Informe o video. Ex.: python processar_video.py "video.mp4"')
    video = os.path.abspath(sys.argv[1])
    if not os.path.exists(video):
        sys.exit("Arquivo nao encontrado: " + video)
    srt, voz = destinos(video)

    t0 = time.time()
    log("[EM DESENVOLVIMENTO] Etapa 1a: transcricao e legendas -> " + srt)
    rodar("gerar_legendas.py", video, srt)
    log("[CONCLUIDO] Legendas geradas")

    log("[EM DESENVOLVIMENTO] Etapa 1b: limpeza de voz -> " + voz)
    rodar("tratar_voz.py", video, "--saida", voz)
    log("[CONCLUIDO] Limpeza de voz concluida")

    log("Tempo total: %.0f s" % (time.time() - t0))

if __name__ == "__main__":
    main()
