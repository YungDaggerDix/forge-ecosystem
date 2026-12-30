# Frame Local GPU NVENC AV1 Worker Setup (Windows 11)
# Verifies ffmpeg NVENC availability, creates an isolated Python environment,
# and prints ready-to-run commands for offline mastering or cloud queue polling.

param(
  [string]$ApiUrl = "https://alphadesk-api-547694679981.europe-west2.run.app",
  [string]$OutputDir = "$HOME\Videos\FrameRenders",
  [switch]$InstallOptionalTTS
)

$ErrorActionPreference = "Stop"
Write-Host "==> Checking ffmpeg & NVENC encoders..." -ForegroundColor Cyan
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
  Write-Warning "ffmpeg not found. Install via: winget install Gyan.FFmpeg"
} else {
  $encs = ffmpeg -hide_banner -encoders 2>$null
  if ($encs -match "av1_nvenc") {
    Write-Host "    [OK] Hardware av1_nvenc detected." -ForegroundColor Green
  } elseif ($encs -match "h264_nvenc") {
    Write-Host "    [OK] Hardware h264_nvenc detected." -ForegroundColor Green
  } else {
    Write-Warning "NVENC not reported by ffmpeg. Worker will fall back to libx264."
  }
}

$RepoRoot = Resolve-Path "$PSScriptRoot\.."
$VenvDir = Join-Path $RepoRoot ".venv-frame-worker"
if (-not (Test-Path $VenvDir)) {
  Write-Host "==> Creating worker virtualenv at $VenvDir" -ForegroundColor Cyan
  python -m venv $VenvDir
}

$Py = Join-Path $VenvDir "Scripts\python.exe"
& $Py -m pip install --upgrade pip httpx | Out-Null

if ($InstallOptionalTTS) {
  Write-Host "==> Installing optional neural TTS / alignment tools..." -ForegroundColor Cyan
  & $Py -m pip install edge-tts faster-whisper | Out-Null
}

New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null
$WorkerScript = Join-Path $RepoRoot "systems\02-frame\worker\nvenc_worker.py"

Write-Host ""
Write-Host "Frame Local GPU Worker is ready!" -ForegroundColor Green
Write-Host "Poll cloud queue:" -ForegroundColor Yellow
Write-Host "  `"$Py`" `"$WorkerScript`" --api-url `"$ApiUrl`" --poll --output-dir `"$OutputDir`" --codec auto"
Write-Host "Render a downloaded .frame-job.json offline:" -ForegroundColor Yellow
Write-Host "  `"$Py`" `"$WorkerScript`" --job-file path\to\job.frame-job.json --output-dir `"$OutputDir`" --codec auto"
