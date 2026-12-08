@echo off
rem Abre o Studio do HyperFrames (timeline e estrutura de elementos) no navegador.
rem Uso: abrir_hyperframes.bat <nome_do_projeto>   (a composicao e criada por gerar_hyperframes.py)
rem Feche esta janela (ou Ctrl+C) para parar o servidor.
set PROJETO=%1
if "%PROJETO%"=="" (
  echo Informe o projeto. Ex.: abrir_hyperframes.bat meu_video
  pause
  exit /b 1
)
set HYPERFRAMES_SKIP_SKILLS=1
cd /d "%~dp0hyperframes\%PROJETO%"
npx --yes hyperframes preview
pause
