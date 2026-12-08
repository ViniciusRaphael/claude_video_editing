@echo off
rem Abre o visualizador de edicao. Uso: abrir_viewer.bat [nome_do_video]
rem Sem argumento, abre o video mais recente (a pasta de video modificada por ultimo).
set PROJETO=%1
cd /d "%~dp0viewer"
if "%PROJETO%"=="" (
  "..\..\.venv\Scripts\python.exe" servidor.py
) else (
  "..\..\.venv\Scripts\python.exe" servidor.py --projeto %PROJETO%
)
pause
