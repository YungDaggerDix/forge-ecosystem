<#
.SYNOPSIS
  Forge Ecosystem Home-PC Installer — Windows 11 Pro + Ryzen 7 9700X + NVIDIA RTX 5060 Ti 16GB (Roadmap #292, #294, #295, #296)
.DESCRIPTION
  Configures Ollama with 16GB GDDR7 VRAM-optimal quantizations (qwen2.5:14b-instruct-q4_K_M + qwen2.5-vl:7b for EyeHawk Vision),
  enables Docker Compose local $0/mo execution of AlphaDesk Quant + ForgeLaunch, and optionally installs Tailscale for secure
  MeshGPU tunneling from your laptop to your RTX 5060 Ti 16GB desktop.
#>
param(
  [switch]$PullVisionModel,
  [switch]$SetupTailscale
)

$ErrorActionPreference = "Stop"
Write-Host "=== Forge Ecosystem RTX 5060 Ti 16GB Setup ===" -ForegroundColor Cyan

# 1. Verify NVIDIA GPU
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
  nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
} else {
  Write-Warning "nvidia-smi not found. Install the latest NVIDIA Game Ready / Studio Driver for RTX 5060 Ti."
}

# 2. Check / Install Ollama
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
  Write-Host "Installing Ollama via winget..." -ForegroundColor Yellow
  winget install --id Ollama.Ollama -e --accept-source-agreements --accept-package-agreements
}

Write-Host "Pulling RTX 5060 Ti 16GB optimal quant model (qwen2.5:14b-instruct-q4_K_M ~9.0 GB VRAM)..." -ForegroundColor Green
ollama pull qwen2.5:14b-instruct-q4_K_M

if ($PullVisionModel) {
  Write-Host "Pulling EyeHawk Vision model (qwen2.5vl:7b ~6.0 GB VRAM)..." -ForegroundColor Green
  ollama pull qwen2.5vl:7b
}

# 3. Optional Tailscale MeshGPU Bridge (#292)
if ($SetupTailscale) {
  if (-not (Get-Command tailscale -ErrorAction SilentlyContinue)) {
    winget install --id Tailscale.Tailscale -e --accept-source-agreements --accept-package-agreements
  }
  Write-Host "Bind Ollama to Tailscale IP via: setx OLLAMA_HOST 0.0.0.0:11434" -ForegroundColor Cyan
}

# 4. Launch AlphaDesk Quant locally ($0/mo)
Write-Host "Starting local AlphaDesk Quant stack via Docker Compose..." -ForegroundColor Cyan
docker compose up --build -d
Write-Host "LIVE LOCAL TERMINAL: http://localhost:3000  |  API: http://localhost:8000" -ForegroundColor Green
