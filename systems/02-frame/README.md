# Frame — Automated Video Scripting, Assembly & USD Attribution Studio

System 2 of the Forge Ecosystem operates in **Dual-Mode Hybrid Architecture**:

1. **Cloud / Browser Live Studio (`$0/mo`, zero server `ffmpeg` required)**
   - **Outlier Desk (S2.1):** Public YouTube RSS/oEmbed + HN breakout scanner & Title CTR grader (`0–100`).
   - **Scriptroom (S2.2):** Retention-engineered multi-scene scripts imported from **Foundry** product briefs with 3 Hook A/B variants and projected retention curves.
   - **Shotlist & Credit Planner (S2.3):** Copy-ready prompts for Google Flow, Gemini Omni & ComfyUI plus credit savings tracking.
   - **Studio Stage (S2.4):** Live HTML5 `<canvas>` compositor (`16:9` & `9:16`) with kinetic captions, animated metric cards, Web Speech preview, and **1-click `.webm` export**.
   - **Caption & Cut Engine (S2.5):** `.srt` & styled `.ass` kinetic karaoke export + automatic top-3 `9:16` Shorts slicer.
   - **Thumbnail Lab (S2.6):** 3 high-CTR concepts, live `168px` mobile feed preview, WCAG 2.1 contrast math, and **`1280×720` PNG export**.
   - **Channel Analytics & Publish Pack (S2.8):** Retention curve diagnostics vs. niche top-10% benchmark + SEO chapters, tags, and description pack.
   - **Revenue Attribution Bridge (S2.9):** Unique UTM links joined directly to **Foundry `PulseMetrics`** for live USD revenue & `RPM-SaaS`.
   - **Foundry Storefront Listing & ForgeGate (S2.10):** USD-only `/p/frame` listing and Ed25519 license gating (`frame`, `flowforge`, and `*` wildcard keys).

2. **Local GPU NVENC AV1 Worker (`systems/02-frame/worker/nvenc_worker.py`)**
   - Polls queued render jobs or ingests `.frame-job.json` manifests offline.
   - Auto-selects `av1_nvenc` → `h264_nvenc` → `libx264`, burns kinetic `.ass` captions, and masters audio to `-14 LUFS`.
   - On Windows 11, run `infra/frame-local-worker.ps1`.
