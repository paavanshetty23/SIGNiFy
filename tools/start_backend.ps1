param([switch]$Stub)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
$pythonPath = Join-Path $projectRoot '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) {
    throw 'Create .venv and install the backend dependencies first. See README.md.'
}
$portableBlender = Join-Path $projectRoot '.tools/blender-4.5.1-windows-x64/blender.exe'
if (-not $env:BLENDER_PATH -and (Test-Path -LiteralPath $portableBlender)) {
    $env:BLENDER_PATH = $portableBlender
}
if (-not $env:FFMPEG_PATH -and -not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
    $ffmpegPath = & $pythonPath -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())'
    if ($LASTEXITCODE -ne 0) { throw 'Install ffmpeg or set FFMPEG_PATH.' }
    $env:FFMPEG_PATH = $ffmpegPath
}
if ($Stub) { $env:STUB_MODE = 'true' }
& $pythonPath -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
