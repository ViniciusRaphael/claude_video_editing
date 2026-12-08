# Prepara o estudio neste computador: cria o .venv e instala as dependencias de Python e Node.
# Uso, na raiz do repositorio:
#   powershell -ExecutionPolicy Bypass -File .claude\skills\produzir-video\scripts\instalar.ps1
#   (-Checar so mostra o que falta, sem instalar nada)
param([switch]$Checar)

$raiz = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..\..")).Path
$python = Join-Path $raiz ".venv\Scripts\python.exe"
$render = Join-Path $raiz "vinicius_tec\render"
$falta = @()

if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { $falta += "FFmpeg:      winget install Gyan.FFmpeg" }
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { $falta += "Node.js:     winget install OpenJS.NodeJS.LTS" }
$temPy311 = $false
if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3.11 -c "pass"
    $temPy311 = ($LASTEXITCODE -eq 0)
}
if (-not $temPy311 -and -not (Test-Path $python)) { $falta += "Python 3.11: winget install Python.Python.3.11" }

if ($falta.Count -gt 0) {
    Write-Host "Instale antes e abra outro terminal:"
    $falta | ForEach-Object { Write-Host "  $_" }
    exit 1
}

if ($Checar) {
    $ok = $true
    if (-not (Test-Path $python)) { Write-Host "Falta o ambiente Python (.venv)"; $ok = $false }
    if (-not (Test-Path (Join-Path $render "node_modules"))) { Write-Host "Faltam as dependencias de Node (vinicius_tec\render)"; $ok = $false }
    if ($ok) { Write-Host "Tudo pronto."; exit 0 }
    Write-Host "Rode este script sem -Checar para instalar."
    exit 1
}

if (-not (Test-Path $python)) {
    & py -3.11 -m venv (Join-Path $raiz ".venv")
    if ($LASTEXITCODE -ne 0) { Write-Host "Falha ao criar o .venv"; exit 1 }
}
& $python -m pip install -r (Join-Path $raiz "requirements.txt")
if ($LASTEXITCODE -ne 0) { Write-Host "Falha ao instalar as dependencias de Python"; exit 1 }
& npm install --prefix $render
if ($LASTEXITCODE -ne 0) { Write-Host "Falha ao instalar as dependencias de Node"; exit 1 }
Write-Host "Pronto. Abra o Claude Code nesta pasta e rode: /produzir-video <nome_do_video>"
