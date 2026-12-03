# Launcher de homologacao do MediaForge (nao altera politicas do sistema)
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$PackagedExe = Join-Path $RepoRoot "dist\MediaForge\MediaForge.exe"
$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"

if (Test-Path $PackagedExe) {
    Write-Host "Iniciando MediaForge empacotado: $PackagedExe" -ForegroundColor Cyan
    Start-Process -FilePath $PackagedExe -WorkingDirectory (Split-Path -Parent $PackagedExe)
} elseif (Test-Path $VenvPython) {
    Write-Host "Executavel empacotado nao encontrado; iniciando via ambiente virtual..." -ForegroundColor Yellow
    Start-Process -FilePath $VenvPython -ArgumentList "-m", "mediaforge" -WorkingDirectory $RepoRoot
} else {
    Write-Error "Nem dist\MediaForge\MediaForge.exe nem .venv\Scripts\python.exe foram encontrados."
    exit 1
}
