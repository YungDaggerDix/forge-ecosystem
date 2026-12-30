"""M1 MacroPulse — clean-room sovereign ForexFactory-class economic calendar + crypto volatility matrix.

Pure functions (parsing, beat/miss with inverse-indicator inversion, surprise z-score, recurring
schedule, zero-lookahead reaction matrix) are kept side-effect free so they are trivially testable.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal
from zoneinfo import ZoneInfo

import numpy as np
import polars as pl

BeatMiss = Literal["BEAT", "MISS", "INLINE", "PENDING"]

NY = ZoneInfo("America/New_York")

# Indicators where a LOWER print is BETTER for the currency (ForexFactory-style colour inversion).
INVERSE_INDICATOR_PATTERNS: tuple[str, ...] = (
    r"unemployment rate",
    r"unemployment claims",
    r"jobless claims",
    r"continuing claims",
    r"claimant count",
    r"trade deficit",
    r"budget deficit",
)

SUFFIX_MULT = {"K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}

# Published FOMC statement days (UTC 18:00/19:00 depending on DST — derived from 14:00 New York).
FOMC_DATES: tuple[str, ...] = (
    "2025-01-29", "2025-03-19", "2025-05-07", "2025-06-18", "2025-07-30", "2025-09-17", "2025-10-29", "2025-12-10",
    "2026-01-28", "2026-03-18", "2026-04-29", "2026-06-17", "2026-07-29", "2026-09-16", "2026-10-28", "2026-12-09",
    "2027-01-27", "2027-03-17",
)


def parse_macro_number(raw: str | None) -> float | None:
    """Normalize '3.2%', '256K', '-1.1B', '<0.1%', '1.25|1.30' → float (None if unparseable)."""
    if raw is None:
        return None
    s = str(raw).strip().replace(",", "")
    if not s:
        return None
    s = s.split("|")[0].strip().lstrip("<>~≈").strip()
    m = re.match(r"^([+-]?\d+(?:\.\d+)?)\s*([KMBT])?\s*%?$", s, flags=re.IGNORECASE)
    if not m:
        return None
    val = float(m.group(1))
    suf = (m.group(2) or "").upper()
    return val * SUFFIX_MULT.get(suf, 1.0)


def is_inverse_indicator(title: str) -> bool:
    t = title.lower()
    return any(re.search(p, t) for p in INVERSE_INDICATOR_PATTERNS)


def event_key(country: str, title: str) -> str:
    """Stable grouping key across weeks: strip months/periods so 'CPI m/m (Nov)' == 'CPI m/m (Dec)'."""
    t = re.sub(r"\(.*?\)", "", title.lower())
    t = re.sub(r"[^a-z0-9/ ]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return f"{country.upper()}:{t}"


def classify_beat_miss(
    actual: float | None,
    forecast: float | None,
    previous: float | None = None,
    inverse: bool = False,
    rel_tol: float = 0.005,
) -> tuple[BeatMiss, float | None]:
    """Return (label, signed_delta) where a positive signed delta is ALWAYS good for the currency."""
    if actual is None:
        return "PENDING", None
    ref = forecast if forecast is not None else previous
    if ref is None:
        return "PENDING", None
    delta = actual - ref
    signed = -delta if inverse else delta
    tol = max(1e-9, abs(ref) * rel_tol)
    if abs(delta) <= tol:
        return "INLINE", 0.0
    return ("BEAT" if signed > 0 else "MISS"), signed


def surprise_zscore(signed_delta: float | None, history_signed: list[float], forecast: float | None) -> float | None:
    """z = signed_delta / σ(historical signed surprises); scale prior when history is thin; clamp ±6."""
    if signed_delta is None:
        return None
    hist = [h for h in history_signed if h is not None and math.isfinite(h)]
    if len(hist) >= 3:
        sigma = float(np.std(hist, ddof=1))
    else:
        sigma = 0.0
    if sigma <= 1e-12:
        sigma = max(abs(forecast or 0.0) * 0.1, 1e-6)
    z = signed_delta / sigma
    return round(max(-6.0, min(6.0, z)), 3)


# ---------------------------------------------------------------------------
# Recurring schedule (sovereign fallback + historical event timestamps for the reaction matrix)
# ---------------------------------------------------------------------------
def _ny_to_utc_ms(d: date, hour: int, minute: int) -> int:
    dt = datetime(d.year, d.month, d.day, hour, minute, tzinfo=NY)
    return int(dt.astimezone(timezone.utc).timestamp() * 1000)


def _first_weekday(year: int, month: int, weekday: int) -> date:
    d = date(year, month, 1)
    while d.weekday() != weekday:
        d += timedelta(days=1)
    return d


def recurring_us_schedule(start: date, end: date) -> list[dict[str, Any]]:
    """Deterministic approximation of the core US crypto-moving release schedule.

    NFP: first Friday 08:30 NY. CPI: ~2nd Wednesday 08:30 NY (approx). Claims: every Thursday 08:30 NY.
    FOMC: published statement dates 14:00 NY. Core PCE: last Friday 08:30 NY (approx).
    """
    out: list[dict[str, Any]] = []
    y, m = start.year, start.month
    while date(y, m, 1) <= end:
        nfp = _first_weekday(y, m, 4)
        cpi = _first_weekday(y, m, 2) + timedelta(days=7)
        last_day = (date(y + (m // 12), (m % 12) + 1, 1) - timedelta(days=1))
        pce = last_day
        while pce.weekday() != 4:
            pce -= timedelta(days=1)
        for d, title, impact in (
            (nfp, "Non-Farm Employment Change", "High"),
            (nfp, "Unemployment Rate", "High"),
            (cpi, "CPI m/m", "High"),
            (pce, "Core PCE Price Index m/m", "High"),
        ):
            if start <= d <= end:
                out.append({"title": title, "country": "USD", "impact": impact, "ts_ms": _ny_to_utc_ms(d, 8, 30), "approx": title != "Non-Farm Employment Change"})
        m += 1
        if m > 12:
            m, y = 1, y + 1

    d = start
    while d <= end:
        if d.weekday() == 3:
            out.append({"title": "Unemployment Claims", "country": "USD", "impact": "High", "ts_ms": _ny_to_utc_ms(d, 8, 30), "approx": False})
        d += timedelta(days=1)

    for ds in FOMC_DATES:
        fd = date.fromisoformat(ds)
        if start <= fd <= end:
            out.append({"title": "FOMC Statement / Federal Funds Rate", "country": "USD", "impact": "High", "ts_ms": _ny_to_utc_ms(fd, 14, 0), "approx": False})

    out.sort(key=lambda r: r["ts_ms"])
    return out


# ---------------------------------------------------------------------------
# Zero-lookahead reaction / volatility matrix
# ---------------------------------------------------------------------------
@dataclass
class ReactionStats:
    event: str
    n: int
    mean_ret_1h: float
    mean_ret_4h: float
    mean_ret_24h: float
    mean_abs_1h: float
    mean_abs_4h: float
    up_rate_4h: float
    vol_expansion_1h: float  # |1h move| ÷ baseline median |1h move|


def compute_reaction_matrix(df_1h: pl.DataFrame, events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """For each event type: forward returns from the last 1h close at/before the release (no lookahead)."""
    if df_1h.height < 30 or not events:
        return []
    ts = df_1h["timestamp"].to_numpy().astype(np.int64)
    closes = df_1h["close"].to_numpy().astype(np.float64)
    hour_ms = 3_600_000
    close_ts = ts + hour_ms  # bar close time
    abs_1h = np.abs(np.diff(closes) / closes[:-1])
    baseline = float(np.median(abs_1h)) if abs_1h.size else 0.0

    groups: dict[str, list[tuple[float, float, float]]] = {}
    for ev in events:
        t = int(ev["ts_ms"])
        base_idx = int(np.searchsorted(close_ts, t, side="right")) - 1  # last bar CLOSED at/before t
        if base_idx < 0:
            continue
        base = closes[base_idx]
        rets: list[float] = []
        for h in (1, 4, 24):
            j = base_idx + h
            if j >= closes.size:
                break
            rets.append((closes[j] - base) / base * 100.0)
        if len(rets) < 3:
            continue
        groups.setdefault(ev["title"], []).append((rets[0], rets[1], rets[2]))

    rows: list[dict[str, Any]] = []
    for title, vals in groups.items():
        arr = np.array(vals)
        mean_abs_1h = float(np.mean(np.abs(arr[:, 0])))
        rows.append(
            {
                "event": title,
                "n": int(arr.shape[0]),
                "mean_ret_1h": round(float(arr[:, 0].mean()), 3),
                "mean_ret_4h": round(float(arr[:, 1].mean()), 3),
                "mean_ret_24h": round(float(arr[:, 2].mean()), 3),
                "mean_abs_1h": round(mean_abs_1h, 3),
                "mean_abs_4h": round(float(np.mean(np.abs(arr[:, 1]))), 3),
                "up_rate_4h": round(float((arr[:, 1] > 0).mean() * 100.0), 1),
                "vol_expansion_1h": round(mean_abs_1h / (baseline * 100.0), 2) if baseline > 0 else 0.0,
            }
        )
    rows.sort(key=lambda r: -r["vol_expansion_1h"])
    return rows


# ---------------------------------------------------------------------------
# Sessions
# ---------------------------------------------------------------------------
SESSIONS_UTC = (
    ("Sydney", 21, 6),
    ("Tokyo", 0, 9),
    ("London", 7, 16),
    ("New York", 12, 21),
)


def session_status(now: datetime | None = None) -> list[dict[str, Any]]:
    now = now or datetime.now(timezone.utc)
    h = now.hour + now.minute / 60.0
    out = []
    for name, start, end in SESSIONS_UTC:
        is_open = (start <= h < end) if start < end else (h >= start or h < end)
        out.append({"session": name, "open_utc": start, "close_utc": end, "is_open": is_open})
    return out


# ---------------------------------------------------------------------------
# Enrichment + history store
# ---------------------------------------------------------------------------
class MacroPulseEngine:
    """Enriches raw calendar items with actual/beat-miss/z-score and persists observed prints for history."""

    def __init__(self, data_dir: Path) -> None:
        self.history_file = data_dir / "db" / "macropulse_history.json"
        self.history: dict[str, list[dict[str, Any]]] = {}
        try:
            if self.history_file.exists():
                self.history = json.loads(self.history_file.read_text(encoding="utf-8"))
        except Exception:
            self.history = {}

    def _persist(self) -> None:
        try:
            self.history_file.parent.mkdir(parents=True, exist_ok=True)
            self.history_file.write_text(json.dumps(self.history), encoding="utf-8")
        except Exception:
            pass

    def enrich(self, raw_items: list[dict[str, Any]], now_ms: int | None = None) -> list[dict[str, Any]]:
        now_ms = now_ms or int(datetime.now(timezone.utc).timestamp() * 1000)
        out: list[dict[str, Any]] = []
        changed = False
        seen: set[str] = set()
        for item in raw_items:
            title = str(item.get("title") or "").strip()
            country = str(item.get("country") or "USD").upper()
            date_str = str(item.get("date") or "").strip()
            if not title or not date_str:
                continue
            try:
                dt = datetime.fromisoformat(date_str)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                ts_ms = int(dt.astimezone(timezone.utc).timestamp() * 1000)
            except Exception:
                continue
            eid = hashlib.md5(f"{country}:{title}:{ts_ms}".encode()).hexdigest()[:12]
            if eid in seen:
                continue
            seen.add(eid)
            impact_raw = str(item.get("impact") or "Low").upper()
            impact = "HIGH" if "HIGH" in impact_raw else "MEDIUM" if "MED" in impact_raw else "HOLIDAY" if "HOL" in impact_raw else "LOW"
            actual_s = str(item.get("actual") or "").strip()
            forecast_s = str(item.get("forecast") or "").strip()
            previous_s = str(item.get("previous") or "").strip()
            inv = is_inverse_indicator(title)
            a, f, p = parse_macro_number(actual_s), parse_macro_number(forecast_s), parse_macro_number(previous_s)
            label, signed = classify_beat_miss(a, f, p, inverse=inv)
            key = event_key(country, title)
            hist = self.history.get(key, [])
            z = surprise_zscore(signed, [h["signed"] for h in hist if h.get("eid") != eid], f)
            if signed is not None and not any(h.get("eid") == eid for h in hist):
                hist.append({"eid": eid, "ts_ms": ts_ms, "signed": signed, "actual": a, "forecast": f})
                self.history[key] = hist[-60:]
                changed = True
            out.append(
                {
                    "event_id": eid,
                    "event_key": key,
                    "title": title,
                    "country": country,
                    "impact": impact,
                    "timestamp_ms": ts_ms,
                    "iso_time": datetime.fromtimestamp(ts_ms / 1000, tz=timezone.utc).isoformat(),
                    "minutes_until": int((ts_ms - now_ms) // 60_000),
                    "actual": actual_s,
                    "forecast": forecast_s,
                    "previous": previous_s,
                    "inverse_indicator": inv,
                    "beat_miss": label,
                    "signed_surprise": signed,
                    "surprise_z": z,
                    "history_n": len(self.history.get(key, [])),
                    "is_crypto_critical": country == "USD" and impact == "HIGH",
                    "source": str(item.get("_source") or "ForexFactory weekly export"),
                }
            )
        if changed:
            self._persist()
        out.sort(key=lambda e: e["timestamp_ms"])
        return out


def to_ics(events: list[dict[str, Any]]) -> str:
    """RFC 5545 VCALENDAR export so the calendar drops into Google/Outlook/Apple calendars for free."""
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Forge Ecosystem//MacroPulse//EN", "CALSCALE:GREGORIAN"]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for ev in events:
        start = datetime.fromtimestamp(ev["timestamp_ms"] / 1000, tz=timezone.utc)
        end = start + timedelta(minutes=15)
        summary = f"[{ev['impact']}] {ev['country']} {ev['title']}".replace(",", "\\,")
        lines += [
            "BEGIN:VEVENT",
            f"UID:{ev['event_id']}@macropulse.forge",
            f"DTSTAMP:{stamp}",
            f"DTSTART:{start.strftime('%Y%m%dT%H%M%SZ')}",
            f"DTEND:{end.strftime('%Y%m%dT%H%M%SZ')}",
            f"SUMMARY:{summary}",
            f"DESCRIPTION:Forecast {ev.get('forecast') or '-'} | Previous {ev.get('previous') or '-'}",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
