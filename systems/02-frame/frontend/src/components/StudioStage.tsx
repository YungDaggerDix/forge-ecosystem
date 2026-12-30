"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Download, Film, Monitor, Pause, Play, RotateCcw, Server, Smartphone, Volume2, VolumeX } from "lucide-react";
import type { FrameProject, FrameScene } from "@/lib/types";

interface StudioTheme {
  id: string;
  label: string;
  bg: string;
  panel: string;
  fg: string;
  muted: string;
  accent: string;
  secondary: string;
}

const THEMES: StudioTheme[] = [
  { id: "obsidian_cinema", label: "Obsidian Cinema", bg: "#090a0f", panel: "#141824", fg: "#f1f5f9", muted: "#94a3b8", accent: "#f59e0b", secondary: "#10b981" },
  { id: "emerald_proof", label: "Emerald Proof", bg: "#07100d", panel: "#0f1e18", fg: "#ecfdf5", muted: "#86b5a1", accent: "#10b981", secondary: "#f59e0b" },
  { id: "amber_telemetry", label: "Amber Broadcast", bg: "#100c08", panel: "#1c150e", fg: "#fffbeb", muted: "#c4b093", accent: "#f59e0b", secondary: "#38bdf8" },
  { id: "alabaster_studio", label: "Alabaster Editorial", bg: "#f5f4f0", panel: "#ffffff", fg: "#111827", muted: "#5b6577", accent: "#b45309", secondary: "#047857" },
];

function wrapLines(ctx: CanvasRenderingContext2D, text: string, maxWidth: number): string[] {
  const words = text.split(/\s+/);
  const lines: string[] = [];
  let line = "";
  for (const w of words) {
    const test = line ? `${line} ${w}` : w;
    if (ctx.measureText(test).width > maxWidth && line) {
      lines.push(line);
      line = w;
    } else {
      line = test;
    }
  }
  if (line) lines.push(line);
  return lines;
}

function drawFrame(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  project: FrameProject,
  scene: FrameScene,
  currentSec: number,
  theme: StudioTheme,
  aspect: "16:9" | "9:16"
) {
  const isVert = aspect === "9:16";
  const localT = Math.max(0, Math.min(1, (currentSec - scene.start_sec) / Math.max(0.5, scene.duration_sec)));

  // Background fill + subtle vignette
  ctx.fillStyle = theme.bg;
  ctx.fillRect(0, 0, width, height);
  const grad = ctx.createRadialGradient(width * 0.5, height * 0.42, 40, width * 0.5, height * 0.5, Math.max(width, height) * 0.72);
  grad.addColorStop(0, theme.panel);
  grad.addColorStop(1, theme.bg);
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, width, height);

  // Subtle viewfinder corner brackets (Frame brand signature)
  const m = isVert ? 34 : 38;
  const bLen = isVert ? 30 : 34;
  ctx.strokeStyle = theme.fg;
  ctx.globalAlpha = 0.28;
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(m, m + bLen); ctx.lineTo(m, m); ctx.lineTo(m + bLen, m);
  ctx.moveTo(width - m - bLen, m); ctx.lineTo(width - m, m); ctx.lineTo(width - m, m + bLen);
  ctx.moveTo(m, height - m - bLen); ctx.lineTo(m, height - m); ctx.lineTo(m + bLen, height - m);
  ctx.moveTo(width - m - bLen, height - m); ctx.lineTo(width - m, height - m); ctx.lineTo(width - m, height - m - bLen);
  ctx.stroke();
  ctx.globalAlpha = 1;

  // Top metadata bar
  ctx.font = `700 ${isVert ? 20 : 18}px Inter, system-ui, sans-serif`;
  ctx.fillStyle = theme.accent;
  ctx.fillText(`●  ${scene.label.toUpperCase()}`, m + 20, m + 38);

  const timeLabel = `${currentSec.toFixed(1)}s / ${project.total_duration_sec.toFixed(1)}s`;
  ctx.font = `600 ${isVert ? 18 : 16}px monospace`;
  ctx.fillStyle = theme.muted;
  ctx.textAlign = "right";
  ctx.fillText(timeLabel, width - m - 20, m + 38);
  ctx.textAlign = "left";

  // Animated Metric Hero Card
  const cardW = isVert ? width - 96 : Math.min(540, width * 0.44);
  const cardH = isVert ? 240 : 210;
  const cardX = isVert ? 48 : 80;
  const cardY = isVert ? 210 : 165;
  const slideOffset = (1 - Math.min(1, localT * 3.5)) * 22;

  ctx.save();
  ctx.translate(0, slideOffset);
  ctx.fillStyle = theme.panel;
  ctx.strokeStyle = theme.accent;
  ctx.globalAlpha = 0.94;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.roundRect(cardX, cardY, cardW, cardH, 18);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = theme.muted;
  ctx.font = `700 ${isVert ? 18 : 16}px Inter, system-ui, sans-serif`;
  ctx.fillText((scene.on_screen_metric?.label || "LIVE PROOF").toUpperCase(), cardX + 28, cardY + 50);

  ctx.fillStyle = theme.fg;
  ctx.font = `800 ${isVert ? 78 : 74}px Inter, system-ui, sans-serif`;
  ctx.fillText(scene.on_screen_metric?.value || "100%", cardX + 28, cardY + (isVert ? 142 : 132));

  if (scene.on_screen_metric?.delta) {
    ctx.fillStyle = theme.secondary;
    ctx.font = `700 ${isVert ? 22 : 20}px monospace`;
    ctx.fillText(scene.on_screen_metric.delta, cardX + 28, cardY + (isVert ? 196 : 178));
  }
  ctx.restore();

  // Animated Audio Waveform Bars
  const barCount = isVert ? 24 : 32;
  const waveX = isVert ? 60 : width - 560;
  const waveY = isVert ? 545 : 320;
  const waveW = isVert ? width - 120 : 470;
  const barGap = waveW / barCount;
  for (let i = 0; i < barCount; i++) {
    const phase = currentSec * 5.2 + i * 0.55;
    const hVal = 14 + Math.abs(Math.sin(phase) * Math.cos(phase * 0.43)) * (isVert ? 72 : 84);
    ctx.fillStyle = i / barCount <= localT ? theme.accent : theme.muted;
    ctx.globalAlpha = i / barCount <= localT ? 0.92 : 0.25;
    ctx.beginPath();
    ctx.roundRect(waveX + i * barGap, waveY - hVal / 2, Math.max(4, barGap * 0.58), hVal, 4);
    ctx.fill();
  }
  ctx.globalAlpha = 1;

  // Scene Retention Loop tag on widescreen right panel
  if (!isVert) {
    ctx.fillStyle = theme.muted;
    ctx.font = "600 15px monospace";
    ctx.fillText("RETENTION LOOP", width - 560, 210);
    ctx.fillStyle = theme.fg;
    ctx.font = "600 22px Inter, system-ui, sans-serif";
    const loopLines = wrapLines(ctx, scene.retention_loop || "Direct proof payoff", 470);
    loopLines.slice(0, 2).forEach((ln, idx) => ctx.fillText(ln, width - 560, 244 + idx * 30));
  }

  // Kinetic Word-by-Word Highlighted Captions
  const words = scene.narration.split(/\s+/).filter(Boolean);
  const activeWordIdx = Math.min(words.length - 1, Math.floor(localT * words.length));
  const chunkSize = isVert ? 5 : 8;
  const chunkStart = Math.floor(activeWordIdx / chunkSize) * chunkSize;
  const chunk = words.slice(chunkStart, chunkStart + chunkSize);

  const capY = isVert ? height - 300 : height - 128;
  ctx.font = `800 ${isVert ? 42 : 34}px Inter, system-ui, sans-serif`;
  const spacedWidths = chunk.map((w) => ctx.measureText(w).width);
  const spaceW = 14;
  const totalCapW = spacedWidths.reduce((a, b) => a + b, 0) + Math.max(0, chunk.length - 1) * spaceW;

  // Caption container if it fits on one line, else centered wrap
  if (totalCapW <= width - 110) {
    let cx = (width - totalCapW) / 2;
    chunk.forEach((word, i) => {
      const globalIdx = chunkStart + i;
      const isCurrent = globalIdx === activeWordIdx;
      const wWidth = spacedWidths[i];
      if (isCurrent) {
        ctx.fillStyle = theme.accent;
        ctx.beginPath();
        ctx.roundRect(cx - 10, capY - (isVert ? 42 : 35), wWidth + 20, isVert ? 56 : 48, 10);
        ctx.fill();
        ctx.fillStyle = "#0b0803";
      } else {
        ctx.fillStyle = theme.fg;
      }
      ctx.fillText(word, cx, capY);
      cx += wWidth + spaceW;
    });
  } else {
    ctx.textAlign = "center";
    const lines = wrapLines(ctx, chunk.join(" "), width - 120);
    lines.forEach((ln, idx) => {
      ctx.fillStyle = idx === 0 ? theme.accent : theme.fg;
      ctx.fillText(ln, width / 2, capY + idx * (isVert ? 50 : 42));
    });
    ctx.textAlign = "left";
  }

  // Bottom progress rail + Frame watermark
  const progPct = Math.max(0, Math.min(1, currentSec / Math.max(1, project.total_duration_sec)));
  ctx.fillStyle = "rgba(255,255,255,0.12)";
  ctx.fillRect(m, height - m - 8, width - m * 2, 6);
  ctx.fillStyle = theme.accent;
  ctx.fillRect(m, height - m - 8, (width - m * 2) * progPct, 6);

  ctx.fillStyle = theme.muted;
  ctx.font = `600 ${isVert ? 16 : 14}px monospace`;
  ctx.fillText(`FRAME STUDIO  //  ${project.product_name.toUpperCase()}`, m, height - m - 22);
}

export default function StudioStage({
  project,
  onQueueWorkerJob,
}: {
  project: FrameProject;
  onQueueWorkerJob: (aspect: "16:9" | "9:16", encoder: string) => Promise<void>;
}) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const rafRef = useRef<number | null>(null);
  const lastTsRef = useRef<number>(0);

  const [aspect, setAspect] = useState<"16:9" | "9:16">(project.format_mode === "9:16" ? "9:16" : "16:9");
  const [themeId, setThemeId] = useState("obsidian_cinema");
  const [playing, setPlaying] = useState(false);
  const [currentSec, setCurrentSec] = useState(0.8);
  const [speechOn, setSpeechOn] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [exportProgress, setExportProgress] = useState(0);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [encoder, setEncoder] = useState("auto");
  const [audioName, setAudioName] = useState<string | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const theme = useMemo(() => THEMES.find((t) => t.id === themeId) || THEMES[0], [themeId]);
  const width = aspect === "9:16" ? 720 : 1280;
  const height = aspect === "9:16" ? 1280 : 720;

  const activeScene = useMemo(() => {
    const scs = project.scenes || [];
    return scs.find((s) => currentSec >= s.start_sec && currentSec < s.end_sec) || scs[scs.length - 1];
  }, [project.scenes, currentSec]);

  const paint = useCallback(
    (sec: number) => {
      const c = canvasRef.current;
      if (!c) return;
      const ctx = c.getContext("2d");
      if (!ctx) return;
      const sc =
        (project.scenes || []).find((s) => sec >= s.start_sec && sec < s.end_sec) ||
        project.scenes[project.scenes.length - 1];
      if (!sc) return;
      drawFrame(ctx, width, height, project, sc, sec, theme, aspect);
    },
    [aspect, height, project, theme, width]
  );

  useEffect(() => {
    paint(currentSec);
  }, [paint, currentSec]);

  useEffect(() => {
    if (!playing) {
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
      lastTsRef.current = 0;
      return;
    }
    const tick = (ts: number) => {
      if (!lastTsRef.current) lastTsRef.current = ts;
      const dt = (ts - lastTsRef.current) / 1000;
      lastTsRef.current = ts;
      setCurrentSec((prev) => {
        const next = prev + dt;
        if (next >= project.total_duration_sec) {
          setPlaying(false);
          return 0;
        }
        return next;
      });
      rafRef.current = requestAnimationFrame(tick);
    };
    rafRef.current = requestAnimationFrame(tick);
    return () => {
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
    };
  }, [playing, project.total_duration_sec]);

  // Optional Web Speech preview synced on scene change
  useEffect(() => {
    if (!speechOn || !playing || !activeScene || typeof window === "undefined" || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(activeScene.narration);
    u.rate = 1.05;
    window.speechSynthesis.speak(u);
    return () => window.speechSynthesis.cancel();
  }, [activeScene?.id, speechOn, playing]);

  function handleAudioUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    const url = URL.createObjectURL(file);
    if (audioRef.current) {
      audioRef.current.src = url;
    }
    setAudioName(file.name);
    setStatusMsg(`Loaded voiceover track: ${file.name}`);
  }

  function exportManifestJson() {
    const payload = {
      version: "1.0",
      project_id: project.id,
      title: project.title,
      aspect,
      encoder,
      theme: themeId,
      loudness_lufs: -14.0,
      scenes: project.scenes,
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${project.id}.frame-job.json`;
    a.click();
    setStatusMsg(`Downloaded ${project.id}.frame-job.json for local GPU mastering.`);
  }

  async function exportWebm() {
    const c = canvasRef.current;
    if (!c) return;
    if (typeof MediaRecorder === "undefined" || !c.captureStream) {
      setStatusMsg("Your browser does not support MediaRecorder .webm capture. Download .frame-job.json instead.");
      return;
    }
    setPlaying(false);
    setExporting(true);
    setExportProgress(0);
    setStatusMsg("Recording real .webm video straight from Studio Stage canvas...");

    const mime = MediaRecorder.isTypeSupported("video/webm;codecs=vp9")
      ? "video/webm;codecs=vp9"
      : MediaRecorder.isTypeSupported("video/webm;codecs=vp8")
      ? "video/webm;codecs=vp8"
      : "video/webm";

    const stream = c.captureStream(30);
    const recorder = new MediaRecorder(stream, { mimeType: mime });
    const chunks: BlobPart[] = [];
    recorder.ondataavailable = (ev) => {
      if (ev.data && ev.data.size > 0) chunks.push(ev.data);
    };

    const done = new Promise<void>((resolve) => {
      recorder.onstop = () => {
        const blob = new Blob(chunks, { type: "video/webm" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = `${project.id}-${aspect.replace(":", "x")}.webm`;
        a.click();
        resolve();
      };
    });

    recorder.start(120);
    // Export crisp real-time preview (capped at 12s for snappy browser UX)
    const exportDuration = Math.min(12, Math.max(4, project.total_duration_sec));
    const startWall = performance.now();
    await new Promise<void>((resolve) => {
      function step(now: number) {
        const elapsed = (now - startWall) / 1000;
        const pct = Math.min(100, (elapsed / exportDuration) * 100);
        setExportProgress(Math.round(pct));
        const mappedSec = (elapsed / exportDuration) * Math.min(project.total_duration_sec, exportDuration * 1.6);
        paint(mappedSec);
        if (elapsed < exportDuration) {
          requestAnimationFrame(step);
        } else {
          resolve();
        }
      }
      requestAnimationFrame(step);
    });

    recorder.stop();
    await done;
    setExporting(false);
    setStatusMsg(`Exported ${project.id}-${aspect.replace(":", "x")}.webm directly in browser ($0 cloud cost).`);
  }

  return (
    <div className="fr-grid-stage">
      {/* Live Canvas Stage */}
      <div className="fr-card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px", marginBottom: "12px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <Film size={16} style={{ color: "var(--fr-amber)" }} />
            <span className="fr-h2">Live Studio Stage</span>
            <span className="fr-badge fr-badge-amber">{aspect} · {width}×{height}</span>
          </div>
          <div style={{ display: "flex", gap: "6px" }}>
            <button
              id="btn-stage-16x9"
              type="button"
              onClick={() => setAspect("16:9")}
              className={`fr-btn fr-btn-sm ${aspect === "16:9" ? "fr-btn-amber" : ""}`}
            >
              <Monitor size={13} /> 16:9
            </button>
            <button
              id="btn-stage-9x16"
              type="button"
              onClick={() => setAspect("9:16")}
              className={`fr-btn fr-btn-sm ${aspect === "9:16" ? "fr-btn-amber" : ""}`}
            >
              <Smartphone size={13} /> 9:16
            </button>
          </div>
        </div>

        <div className="fr-canvas-frame">
          <canvas
            ref={canvasRef}
            width={width}
            height={height}
            style={{ maxHeight: aspect === "9:16" ? "440px" : "390px", width: "auto" }}
            aria-label="Frame live video studio compositor canvas"
          />
        </div>

        {/* Transport Controls */}
        <div style={{ display: "flex", alignItems: "center", gap: "10px", marginTop: "14px", flexWrap: "wrap" }}>
          <button
            id="btn-stage-play"
            type="button"
            onClick={() => {
              if (!playing && audioRef.current && audioName) audioRef.current.play().catch(() => {});
              if (playing && audioRef.current) audioRef.current.pause();
              setPlaying((p) => !p);
            }}
            className="fr-btn fr-btn-amber fr-btn-sm"
          >
            {playing ? <Pause size={14} /> : <Play size={14} />}
            {playing ? "Pause" : "Play Preview"}
          </button>
          <button
            type="button"
            onClick={() => {
              setPlaying(false);
              setCurrentSec(0);
              if (audioRef.current) audioRef.current.currentTime = 0;
            }}
            className="fr-btn fr-btn-sm"
          >
            <RotateCcw size={13} /> Reset
          </button>
          <button
            type="button"
            onClick={() => setSpeechOn((v) => !v)}
            className={`fr-btn fr-btn-sm ${speechOn ? "fr-btn-emerald" : ""}`}
            title="Preview spoken script with browser voice synthesis"
          >
            {speechOn ? <Volume2 size={13} /> : <VolumeX size={13} />}
            Voice Preview
          </button>
          <input
            type="range"
            min={0}
            max={Math.max(1, project.total_duration_sec)}
            step={0.1}
            value={currentSec}
            onChange={(e) => {
              setPlaying(false);
              setCurrentSec(Number(e.target.value));
            }}
            style={{ flex: 1, minWidth: "120px", accentColor: "var(--fr-amber)" }}
            aria-label="Timeline playhead scrubber"
          />
          <span className="fr-mono" style={{ fontSize: "12px", color: "var(--fr-muted)" }}>
            {currentSec.toFixed(1)}s / {project.total_duration_sec.toFixed(1)}s
          </span>
        </div>

        {/* Scene Timeline Blocks */}
        <div className="fr-timeline">
          {project.scenes.map((sc) => {
            const isActive = activeScene?.id === sc.id;
            const riskDot = sc.retention_risk === "high" ? "var(--fr-rose)" : sc.retention_risk === "medium" ? "var(--fr-amber)" : "var(--fr-emerald)";
            return (
              <button
                key={sc.id}
                type="button"
                className={`fr-timeline-seg ${isActive ? "active" : ""}`}
                style={{ flex: Math.max(1, sc.duration_sec) }}
                onClick={() => {
                  setPlaying(false);
                  setCurrentSec(sc.start_sec + 0.4);
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "4px" }}>
                  <span style={{ fontSize: "10.5px", fontWeight: 700, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                    {sc.index}. {sc.label}
                  </span>
                  <span style={{ width: "6px", height: "6px", borderRadius: "99px", background: riskDot, flexShrink: 0 }} />
                </div>
                <div className="fr-mono" style={{ fontSize: "10px", color: "var(--fr-muted)", marginTop: "2px" }}>
                  {sc.duration_sec}s
                </div>
              </button>
            );
          })}
        </div>

        <audio ref={audioRef} hidden />
      </div>

      {/* Export & Studio Controls */}
      <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
        <div className="fr-card">
          <div className="fr-h2" style={{ marginBottom: "10px" }}>Export &amp; Rendering</div>
          <p className="fr-muted" style={{ marginBottom: "14px" }}>
            Export a real playable <strong>.webm</strong> straight from this browser tab at <strong>$0 cloud cost</strong>, or queue the full manifest to your local GPU NVENC worker for AV1/H.264 mastering.
          </p>

          <button
            id="btn-export-webm"
            type="button"
            disabled={exporting}
            onClick={exportWebm}
            className="fr-btn fr-btn-amber"
            style={{ width: "100%", marginBottom: "10px" }}
          >
            <Download size={15} />
            {exporting ? `Recording .webm (${exportProgress}%)...` : `Export Browser .webm (${aspect})`}
          </button>

          {exporting && (
            <div style={{ height: "6px", borderRadius: "99px", background: "var(--fr-elevated)", overflow: "hidden", marginBottom: "10px" }}>
              <div style={{ width: `${exportProgress}%`, height: "100%", background: "var(--fr-amber)", transition: "width 0.1s linear" }} />
            </div>
          )}

          <div className="fr-grid-2" style={{ gap: "8px", marginBottom: "10px" }}>
            <button type="button" onClick={exportManifestJson} className="fr-btn fr-btn-sm">
              <Download size={13} /> .frame-job.json
            </button>
            <button
              type="button"
              onClick={async () => {
                await onQueueWorkerJob(aspect, encoder);
                setStatusMsg(`Queued ${project.title} (${aspect}, ${encoder}) to Local GPU Worker queue.`);
              }}
              className="fr-btn fr-btn-sm fr-btn-emerald"
            >
              <Server size={13} /> Queue GPU Job
            </button>
          </div>

          <div style={{ marginTop: "8px" }}>
            <label className="fr-label">Local GPU Worker Encoder</label>
            <select className="fr-select" value={encoder} onChange={(e) => setEncoder(e.target.value)}>
              <option value="auto">Auto (AV1 NVENC → H.264 NVENC → x264)</option>
              <option value="av1_nvenc">Hardware AV1 (av1_nvenc)</option>
              <option value="h264_nvenc">Hardware H.264 (h264_nvenc)</option>
              <option value="libx264">CPU Fallback (libx264)</option>
            </select>
          </div>

          {statusMsg && (
            <div className="fr-card-flat" style={{ marginTop: "12px", fontSize: "12px", color: "var(--fr-emerald)" }}>
              {statusMsg}
            </div>
          )}
        </div>

        <div className="fr-card">
          <div className="fr-h2" style={{ marginBottom: "10px" }}>Visual Theme &amp; Audio Track</div>
          <label className="fr-label">Stage Palette</label>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(2, 1fr)", gap: "8px", marginBottom: "14px" }}>
            {THEMES.map((t) => (
              <button
                key={t.id}
                type="button"
                onClick={() => setThemeId(t.id)}
                className={`fr-btn fr-btn-sm ${themeId === t.id ? "fr-btn-amber" : ""}`}
                style={{ justifyContent: "flex-start" }}
              >
                <span style={{ width: "10px", height: "10px", borderRadius: "99px", background: t.accent, flexShrink: 0 }} />
                {t.label}
              </button>
            ))}
          </div>

          <label className="fr-label">Optional Voiceover Audio (.mp3 / .wav)</label>
          <input type="file" accept="audio/*" onChange={handleAudioUpload} className="fr-input" style={{ fontSize: "12px" }} />
          {audioName && <div className="fr-mono" style={{ fontSize: "11px", color: "var(--fr-emerald)", marginTop: "6px" }}>Attached: {audioName}</div>}
        </div>
      </div>
    </div>
  );
}
