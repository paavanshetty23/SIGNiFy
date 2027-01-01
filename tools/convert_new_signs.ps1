# Download a batch of ISLRTC clips and turn them into avatar signs.
# Works from any folder. Safe to stop and run again: finished clips are skipped.
param([int]$Count = 100, [string]$Words = '', [string]$Name = 'everyday-1', [int]$Workers = 3, [switch]$SkipDownload, [ValidateSet('youtube', 'dictionary')][string]$Source = 'youtube')
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
$web = Join-Path $projectRoot '.venv/Scripts/python.exe'
$motion = Join-Path $projectRoot '.tools/motion-env/Scripts/python.exe'
foreach ($path in $web, $motion) { if (-not (Test-Path -LiteralPath $path)) { Write-Host "Missing $path. See docs/AUTO_MOTION.md."; exit 1 } }
if (-not $SkipDownload) {
    Write-Host '1/4 Downloading clips'
    $script = if ($Source -eq 'dictionary') { 'tools/fetch_dictionary_batch.py' } else { 'tools/fetch_sign_batch.py' }
    $options = @($script, '--count', $Count, '--name', $Name)
    if ($Words -and $Source -eq 'youtube') { $options += @('--words', $Words) }
    & $web @options
    if ($LASTEXITCODE -ne 0) { Write-Host 'No clips were downloaded. See the messages above.'; exit 1 }
}
Write-Host '2/4 Tracking hands, body and face'
# A clip that cannot be tracked is listed and skipped; the rest continue.
& $motion tools/track_signs.py --videos "data/isl_references/batches/$Name" --workers $Workers
# Faces are tracked separately, enlarged, for expressions. Signs without one still convert.
& $motion tools/track_faces.py --workers $Workers
Write-Host '3/4 Converting and grading'
& $motion tools/convert_signs.py
& $motion tools/score_signs.py
if ($LASTEXITCODE -ne 0) { Write-Host 'Grading failed. See the messages above.'; exit 1 }
Write-Host '4/4 Exporting avatar motion'
& $motion tools/export_motion.py
& $motion tools/batch_report.py --name $Name
