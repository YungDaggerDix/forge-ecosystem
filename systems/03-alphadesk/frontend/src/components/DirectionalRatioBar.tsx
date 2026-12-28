"use client";

interface DirectionalRatioBarProps {
  /** Raw long percentage (0-100) or probability (0-1) */
  longValue: number;
  /** Optional raw short percentage (0-100) or probability (0-1); auto-normalized so Long + Short === 100.0% */
  shortValue?: number;
  convictionPct?: number;
  label?: string;
  compact?: boolean;
}

/**
 * Dual-color emerald-green (LONG) vs crimson-red (SHORT) ratio bar strictly summing to 100.0%.
 */
export default function DirectionalRatioBar({
  longValue,
  shortValue,
  convictionPct,
  label,
  compact = false,
}: DirectionalRatioBarProps) {
  // Normalize whether caller passes 0..1 fractions or 0..100 percentages
  let rawL = Number.isFinite(longValue) ? longValue : 50;
  let rawS = shortValue !== undefined && Number.isFinite(shortValue) ? shortValue : -1;

  if (rawL <= 1.0 && rawS <= 1.0) {
    rawL = rawL * 100;
    if (rawS >= 0) rawS = rawS * 100;
  }

  let longPct: number;
  if (rawS >= 0) {
    const denom = Math.max(rawL + rawS, 1e-6);
    longPct = Math.round(Math.max(1, Math.min(99, (rawL / denom) * 100)) * 10) / 10;
  } else {
    longPct = Math.round(Math.max(1, Math.min(99, rawL)) * 10) / 10;
  }
  const shortPct = Math.round((100 - longPct) * 10) / 10;
  const edge = convictionPct !== undefined ? convictionPct : Math.round(Math.abs(longPct - 50) * 20) / 10;

  return (
    <div className="ratio-bar-wrap" data-testid="directional-ratio-bar">
      {label && <div className="kpi-label">{label}</div>}
      <div
        className="mono"
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "8px",
          marginTop: label ? "4px" : "0",
          fontSize: compact ? "11px" : "12.5px",
          fontVariantNumeric: "tabular-nums",
        }}
      >
        <span className="text-bull" style={{ fontWeight: 700 }}>
          LONG {longPct.toFixed(1)}%
        </span>
        {!compact && (
          <span className="text-muted" style={{ fontSize: "10px", letterSpacing: "0.06em" }}>
            EDGE {edge.toFixed(0)}%
          </span>
        )}
        <span className="text-bear" style={{ fontWeight: 700 }}>
          SHORT {shortPct.toFixed(1)}%
        </span>
      </div>
      <div
        className="ratio-bar-track"
        style={{ height: compact ? "5px" : "7px", marginTop: compact ? "4px" : "6px" }}
        role="img"
        aria-label={`Long ${longPct.toFixed(1)}% versus Short ${shortPct.toFixed(1)}%`}
      >
        <div className="ratio-bar-long" style={{ width: `${longPct}%` }} />
        <div className="ratio-bar-divider" />
        <div className="ratio-bar-short" style={{ width: `${shortPct}%` }} />
      </div>
    </div>
  );
}
