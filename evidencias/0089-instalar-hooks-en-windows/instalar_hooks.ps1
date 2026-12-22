# --8<-- encabezado-grupo
# Archivo: tools/instalar_hooks.ps1
# Objetivo: Dejar los hooks activos en ESTE clon, desde PowerShell en Windows.
# Proyecto: Recetario para Servicios de Catering.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# --8<-- fin-encabezado-grupo
#
# POR QUE ESTE ARCHIVO NO INSTALA NADA
# Es un LANZADOR, a proposito. Toda la logica —que claves de git se declaran, con que valores
# y por que— vive en tools/instalar_hooks.sh, y aqui NO se repite. Dos instaladores que hacen
# lo mismo divergen: se corrige uno, el otro sigue declarando lo anterior, y nadie se entera
# hasta que un clon queda a medias. Este proyecto ya pago por esa forma (dos listas de
# exclusiones del despliegue) y por eso el CI lee .githooks/comprobaciones en vez de copiarlo.
#
# Lo unico que resuelve este archivo es que, desde PowerShell, `bash` suele no estar en el PATH
# aunque Git para Windows lo traiga instalado. Lo busca y le pasa el script de verdad.
#
# Uso:  powershell -ExecutionPolicy Bypass -File tools\instalar_hooks.ps1
#
# NOTA SOBRE EL ENTORNO, que en Windows no es cosmetica: antes de correr esto, crea el entorno
# (`uv sync`). El instalador busca .venv\Scripts\python.exe y declara `ingenieria.python`; sin
# esa clave, los hooks encuentran los alias de Python de la Microsoft Store —que estan antes en
# el PATH y FALLAN al ejecutarse—, las comprobaciones devuelven NO SE y no frenan. Un push sin
# comprobar no se distingue de uno comprobado si nadie lee el aviso.

$ErrorActionPreference = 'Stop'

# La raiz del repositorio, preguntandosela a git y no adivinandola desde la ruta del script.
$raiz = (& git rev-parse --show-toplevel 2>$null)
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($raiz)) {
    Write-Host "No estas dentro de un clon de git (o git no esta en el PATH)." -ForegroundColor Red
    exit 1
}
$raiz = $raiz.Trim()
$instalador = Join-Path $raiz 'tools/instalar_hooks.sh'
if (-not (Test-Path -LiteralPath $instalador)) {
    Write-Host "No encontre $instalador. Este lanzador no instala nada por si mismo:" -ForegroundColor Red
    Write-Host "toda la logica vive en ese archivo." -ForegroundColor Red
    exit 1
}

# bash.exe: el del PATH si esta, y si no los lugares donde Git para Windows lo deja.
$bash = $null
$enRuta = Get-Command bash.exe -ErrorAction SilentlyContinue
if ($enRuta) {
    $bash = $enRuta.Source
} else {
    $candidatos = @(
        "$env:ProgramFiles\Git\bin\bash.exe",
        "${env:ProgramFiles(x86)}\Git\bin\bash.exe",
        "$env:LOCALAPPDATA\Programs\Git\bin\bash.exe",
        "$env:ProgramW6432\Git\bin\bash.exe"
    )
    foreach ($c in $candidatos) {
        if (-not [string]::IsNullOrWhiteSpace($c) -and (Test-Path -LiteralPath $c)) { $bash = $c; break }
    }
}
if (-not $bash) {
    Write-Host "No encontre bash.exe." -ForegroundColor Red
    Write-Host "Viene con Git para Windows (https://git-scm.com/download/win). Si ya lo tienes," -ForegroundColor Yellow
    Write-Host "abre 'Git Bash' y corre ahi:  bash tools/instalar_hooks.sh" -ForegroundColor Yellow
    exit 1
}

Write-Host "Usando $bash" -ForegroundColor DarkGray
Push-Location -LiteralPath $raiz
try {
    & $bash 'tools/instalar_hooks.sh'
    $codigo = $LASTEXITCODE
} finally {
    Pop-Location
}
if ($codigo -ne 0) {
    Write-Host "El instalador termino con codigo $codigo." -ForegroundColor Red
}
exit $codigo
