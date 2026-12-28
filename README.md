# Forge Ecosystem — Free & Open-Source Hybrid Cloud + Local RTX 5060 Ti Autonomous Systems

A modular open-source monorepo designed to run **completely free locally** on consumer GPU workstations (tuned for **Windows 11 Pro + WSL2 + AMD Ryzen 7 9700X + NVIDIA RTX 5060 Ti 16 GB + 32 GB DDR5 + 1 TB NVMe**) while also running smoothly in **low-power cloud dev environments**.

## Portfolio Roadmap

| Phase | System | Status | Description |
| :--- | :--- | :--- | :--- |
| **Phase 0** | `packages/shared-schemas` & `shared-llm` (`MeshGPU Core` v0.1) | **Implemented** | Canonical Pydantic contracts + Unified Local Ollama (5060 Ti 16 GB) / Free Cloud LLM Router with automatic failover & zero-key fallback |
| **Phase 1 / 1.5** | `systems/03-alphadesk` (**AlphaDesk Quant v2**) | **Implemented** | Alien Obsidian Black/Silver & Black/Gold hover-dock multi-tab HUD, live ForexFactory macro calendar + crypto RSS wire, entered/upcoming trade outcome & stop-sweep estimator, 21-criteria AND/OR anti-lookahead backtester + multi-pair portfolio & 2D parameter sensitivity heatmaps, missed-trade shadow-PnL journal, Dual-Brain Purged-CV ML + news-aware AI Consultant |
| **Phase 2** | `systems/01-apexaudit` (**ApexAudit / FixForge**) | Planned | B2B business flaw scanner, POPIA/GDPR-compliant outreach & plug-in remediation factory |
| **Phase 3** | `systems/02-flowforge` (**FlowForge Studio**) | Planned | Google Flow Pro credit-budget video factory, 9th-Gen NVENC assembly & VidIQ-aligned YouTube optimizer |
| **Phase 4** | `systems/06-nexusos` & `07-sentinelpr` | Planned | Unified approval inbox, private RAG second-brain, P&L ledger & automated code/security PR auditor |
| **Phase 5** | `systems/05-nichepulse` & `08-omnireach` | Planned | Micro-SaaS pain-point radar & WhisperX/NVENC omnichannel content repurposing |

---

## Quick Start (Cloud Dev / Any Linux Machine — $0/mo)

### 1. Backend (AlphaDesk Quant API)
```bash
cd forge-ecosystem
source .venv/bin/activate
PYTHONPATH=.:systems/03-alphadesk/backend uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. Frontend (AlphaDesk Quant Terminal)
```bash
cd forge-ecosystem/systems/03-alphadesk/frontend
pnpm install
pnpm dev
```

Open `http://localhost:3000`.

---

## Home PC Deployment (Windows 11 Pro + Ryzen 7 9700X + RTX 5060 Ti 16 GB)

### 1. Tune WSL2 for 32 GB DDR5 RAM + Plex Coexistence
Copy `infra/wsl2/.wslconfig.template` to `C:\Users\<YourUser>\.wslconfig`, then run `wsl --shutdown` in PowerShell.
This caps WSL2 at **20 GB RAM** and **12 CPU threads**, leaving 12 GB RAM and 4 threads free for Windows 11 and Plex.

### 2. Enable Local 14B LLM + CUDA Training on RTX 5060 Ti 16 GB
```bash
docker compose -f infra/docker-compose.yml --profile gpu-5060ti up -d --build
# Pull recommended 16 GB VRAM models into local Ollama (zero API cost):
docker exec forge-ollama ollama pull qwen2.5:14b
docker exec forge-ollama ollama pull nomic-embed-text
```

### 3. Train Full Multi-Year Quant ML Models Locally on 5060 Ti
```bash
# Downloads compressed multi-year historical data from data.binance.vision (free)
# and trains Purged-CV LightGBM + Regime HMM models within your NVMe storage cap:
python systems/03-alphadesk/backend/scripts/train_5060ti_full.py \
  --symbols BTCUSDT ETHUSDT SOLUSDT \
  --months 24 \
  --max-lakehouse-gb 40
```

### 4. Remote Access From Laptop Anywhere ($0)
Install [Tailscale](https://tailscale.com/) (Free Personal tier) on both your home Windows 11 PC and your travel laptop, then point your browser to `http://<home-pc-tailscale-ip>:3000`.

---

## Non-Advisory Disclaimer
AlphaDesk Quant is open-source quantitative research, backtesting, and execution-journaling software. It does **not** provide financial advice or guarantee trading profits. Automated live order execution is disabled by default.
