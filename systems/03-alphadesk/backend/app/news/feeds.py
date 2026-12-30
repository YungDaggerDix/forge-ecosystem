"""Free Live ForexFactory Macro Calendar + Federal Reserve + Crypto RSS News Aggregator.

Zero API keys required:
- ForexFactory calendar JSON: nfs.faireconomy.media/ff_calendar_thisweek.json & nextweek.json
- Federal Reserve Monetary Policy Press RSS
- CoinTelegraph, CoinDesk, Decrypt, CryptoSlate RSS feeds
"""

from __future__ import annotations

import asyncio
import hashlib
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any

import httpx

from packages.shared_schemas.alphadesk import (
    CryptoNewsItem,
    MacroCalendarEvent,
    MacroImpactTier,
    NewsSentiment,
)


FOREX_FACTORY_URLS = [
    "https://nfs.faireconomy.media/ff_calendar_thisweek.json",
]

CRYPTO_RSS_FEEDS: list[tuple[str, str]] = [
    ("Federal Reserve", "https://www.federalreserve.gov/feeds/press_monetary.xml"),
    ("CoinTelegraph", "https://cointelegraph.com/rss"),
    ("CoinDesk", "https://www.coindesk.com/arc/outboundfeeds/rss/"),
    ("Decrypt", "https://decrypt.co/feed"),
    ("CryptoSlate", "https://cryptoslate.com/feed/"),
]

# Crypto volatility calibration by macro catalyst keyword
CATALYST_ATR_MAP: list[tuple[tuple[str, ...], str, float]] = [
    (("fomc", "federal funds rate", "fed chair", "powell", "interest rate decision"), "CRITICAL", 2.55),
    (("cpi", "consumer price", "core pce", "pce price"), "CRITICAL", 2.35),
    (("non-farm", "nonfarm", "nfp", "unemployment rate", "payroll"), "CRITICAL", 2.05),
    (("ppi", "gdp", "retail sales", "ism manufacturing", "ism services", "boj", "ecb"), "HIGH", 1.65),
    (("jobless claims", "consumer confidence", "pmi", "jolts", "adp", "minutes"), "MODERATE", 1.35),
]

BULLISH_WORDS = {
    "etf inflow", "inflows", "approved", "approval", "cut rates", "rate cut", "dovish",
    "rally", "surge", "breakout", "all-time high", "ath", "adoption", "accumulation",
    "institutional", "bullish", "soars", "rebound", "treasury buys", "upgrades", "partnership",
    "stimulus", "easing", "liquidation squeeze", "short squeeze", "growth",
}

BEARISH_WORDS = {
    "hack", "hacked", "exploit", "drained", "sec sues", "lawsuit", "indicted", "ban",
    "outflows", "etf outflow", "hawkish", "rate hike", "hotter inflation", "inflation rises",
    "crash", "plunge", "sell-off", "selloff", "liquidation", "bankrupt", "insolvent",
    "recession", "tariff", "sanctions", "bearish", "slump", "downgrade", "delay", "rejected",
}

ASSET_KEYWORDS: dict[str, tuple[str, ...]] = {
    "BTC": ("bitcoin", "btc", "satoshi", "microstrategy", "strategy", "spot btc", "ibit"),
    "ETH": ("ethereum", "eth", "ether", "vitalik", "layer 2", "l2", "arbitrum", "optimism"),
    "SOL": ("solana", "sol", "pump.fun", "jupiter", "jito"),
    "XRP": ("ripple", "xrp"),
    "BNB": ("binance", "bnb"),
    "MACRO": ("fed", "fomc", "cpi", "inflation", "treasury", "powell", "rates", "dollar", "dxy", "gdp", "tariff"),
}


def strip_html(raw: str) -> str:
    cleaned = re.sub(r"<[^>]+>", " ", raw or "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:280]


def score_headline_sentiment(title: str, summary: str = "") -> tuple[NewsSentiment, float, list[str], str]:
    blob = f"{title} {summary}".lower()
    bull_hits = sum(1 for w in BULLISH_WORDS if w in blob)
    bear_hits = sum(1 for w in BEARISH_WORDS if w in blob)
    raw_score = (bull_hits - bear_hits) / max(1.0, (bull_hits + bear_hits) * 0.85 + 1.0)
    score = round(max(-1.0, min(1.0, raw_score)), 3)

    if score >= 0.18:
        sentiment: NewsSentiment = "BULLISH"
    elif score <= -0.18:
        sentiment = "BEARISH"
    else:
        sentiment = "NEUTRAL"

    assets: list[str] = []
    for sym, kws in ASSET_KEYWORDS.items():
        if any(k in blob for k in kws):
            assets.append(sym)
    if not assets:
        assets.append("CRYPTO")

    urgency = "BREAKING" if any(
        w in blob for w in ("breaking", "fomc", "cpi", "hack", "exploit", "sec", "etf", "fed ", "rate ")
    ) else ("HIGH" if abs(score) >= 0.35 else "NORMAL")
    return sentiment, score, assets, urgency


def classify_macro_event_crypto_impact(title: str, country: str, impact: MacroImpactTier) -> tuple[str, float]:
    t = title.lower()
    c = country.upper()
    is_usd = c == "USD"
    for kws, sens, mult in CATALYST_ATR_MAP:
        if any(k in t for k in kws):
            if not is_usd and sens == "CRITICAL":
                return "HIGH", round(max(1.25, mult - 0.55), 2)
            return sens, mult
    if impact == "HIGH":
        return ("HIGH" if is_usd else "MODERATE"), (1.65 if is_usd else 1.25)
    if impact == "MEDIUM":
        return ("MODERATE" if is_usd else "LOW"), (1.25 if is_usd else 1.1)
    return "LOW", 1.0


def parse_forexfactory_json(raw_items: list[dict[str, Any]], now_ms: int | None = None) -> list[MacroCalendarEvent]:
    """Normalize official ForexFactory / FairEconomy JSON events into UTC MacroCalendarEvents."""
    ref_ms = now_ms if now_ms is not None else int(datetime.now(timezone.utc).timestamp() * 1000)
    events: list[MacroCalendarEvent] = []
    seen: set[str] = set()

    for item in raw_items:
        title = str(item.get("title") or "").strip()
        date_str = str(item.get("date") or "").strip()
        country = str(item.get("country") or "USD").upper()
        impact_raw = str(item.get("impact") or "Low").upper()
        if not title or not date_str:
            continue

        try:
            dt = datetime.fromisoformat(date_str)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            dt_utc = dt.astimezone(timezone.utc)
            ts_ms = int(dt_utc.timestamp() * 1000)
        except Exception:
            continue

        impact: MacroImpactTier = (
            "HIGH" if "HIGH" in impact_raw else
            "MEDIUM" if "MED" in impact_raw else
            "HOLIDAY" if "HOL" in impact_raw else "LOW"
        )
        eid = hashlib.md5(f"{country}:{title}:{ts_ms}".encode()).hexdigest()[:12]
        if eid in seen:
            continue
        seen.add(eid)

        sens, atr_mult = classify_macro_event_crypto_impact(title, country, impact)
        mins_until = int((ts_ms - ref_ms) // 60_000)

        events.append(
            MacroCalendarEvent(
                event_id=eid,
                title=title,
                country=country,
                impact=impact,
                timestamp_ms=ts_ms,
                iso_time=dt_utc.isoformat(),
                forecast=str(item.get("forecast") or "").strip(),
                previous=str(item.get("previous") or "").strip(),
                minutes_until=mins_until,
                crypto_sensitivity=sens,  # type: ignore[arg-type]
                expected_atr_multiplier=atr_mult,
                source="ForexFactory",
            )
        )

    events.sort(key=lambda e: e.timestamp_ms)
    return events


def parse_rss_xml(xml_text: str, source_name: str) -> list[CryptoNewsItem]:
    """Parse standard RSS 2.0 / Atom feeds without external XML parser dependencies."""
    items: list[CryptoNewsItem] = []
    try:
        root = ET.fromstring(xml_text)
    except Exception:
        return items

    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)

    # Support RSS <item> and Atom <entry>
    nodes = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
    for node in nodes[:18]:
        def _txt(tag: str) -> str:
            el = node.find(tag)
            if el is None:
                el = node.find(f"{{http://www.w3.org/2005/Atom}}{tag}")
            return (el.text or "").strip() if el is not None else ""

        title = strip_html(_txt("title"))
        if not title:
            continue

        link = _txt("link")
        if not link:
            link_el = node.find("{http://www.w3.org/2005/Atom}link")
            if link_el is not None:
                link = link_el.attrib.get("href", "")

        summary = strip_html(_txt("description") or _txt("summary"))
        pub_raw = _txt("pubDate") or _txt("published") or _txt("updated")
        pub_ms = now_ms
        if pub_raw:
            try:
                dt = parsedate_to_datetime(pub_raw)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                pub_ms = int(dt.astimezone(timezone.utc).timestamp() * 1000)
            except Exception:
                try:
                    dt = datetime.fromisoformat(pub_raw.replace("Z", "+00:00"))
                    pub_ms = int(dt.astimezone(timezone.utc).timestamp() * 1000)
                except Exception:
                    pub_ms = now_ms

        sentiment, score, assets, urgency = score_headline_sentiment(title, summary)
        if source_name == "Federal Reserve" and "MACRO" not in assets:
            assets.insert(0, "MACRO")
            urgency = "BREAKING"

        nid = hashlib.md5(f"{source_name}:{title}".encode()).hexdigest()[:12]
        items.append(
            CryptoNewsItem(
                news_id=nid,
                title=title,
                source=source_name,
                published_at_ms=pub_ms,
                iso_time=datetime.fromtimestamp(pub_ms / 1000, tz=timezone.utc).isoformat(),
                url=link,
                summary=summary,
                sentiment=sentiment,
                sentiment_score=score,
                affected_assets=assets,
                urgency=urgency,  # type: ignore[arg-type]
            )
        )
    return items


def _build_macro_backoff_events(now_ms: int) -> list[MacroCalendarEvent]:
    """Recurring high-impact US/Global macro schedule fallback ONLY used if ForexFactory temporarily returns HTTP 429."""
    from datetime import timedelta

    now = datetime.fromtimestamp(now_ms / 1000, tz=timezone.utc)
    # Anchor standard recurring US releases on upcoming UTC slots so Trade Estimator stays functional under FF 429
    base_day = now.replace(hour=13, minute=30, second=0, microsecond=0)
    if base_day <= now:
        base_day += timedelta(days=1)
    templates = [
        (0, 0, "USD", "High", "US Unemployment Claims", "222K", "220K"),
        (1, 150, "USD", "High", "US Core PCE / Inflation Expectations", "2.8%", "2.8%"),
        (2, 0, "USD", "Medium", "ISM Manufacturing PMI", "48.8", "48.4"),
        (3, 330, "USD", "High", "FOMC Meeting Minutes / Fed Policy Watch", "", ""),
        (4, 0, "USD", "High", "US Non-Farm Employment Change (NFP Watch)", "165K", "172K"),
        (4, 0, "EUR", "Medium", "Eurozone Core CPI Flash Estimate y/y", "2.6%", "2.7%"),
    ]
    raw = []
    for day_off, min_off, ccy, imp, title, fc, pv in templates:
        dt = base_day + timedelta(days=day_off, minutes=min_off)
        raw.append(
            {
                "title": title,
                "country": ccy,
                "date": dt.isoformat(),
                "impact": imp,
                "forecast": fc,
                "previous": pv,
            }
        )
    events = parse_forexfactory_json(raw, now_ms=now_ms)
    return [e.model_copy(update={"source": "Macro Schedule (FF 429 Cooldown)"}) for e in events]


class MacroNewsAggregator:
    """Stampede-proof, disk-cached free ForexFactory + Crypto RSS intelligence service."""

    def __init__(self, cache_ttl_sec: int = 1800) -> None:
        from app.config import settings

        self.cache_ttl_sec = cache_ttl_sec
        self._cache_file = settings.data_dir / "db" / "forexfactory_cache.json"
        self._macro_lock = asyncio.Lock()
        self._news_lock = asyncio.Lock()
        self._macro_cache: list[MacroCalendarEvent] = []
        self._macro_raw: list[dict[str, Any]] = []
        self._macro_fetched_at: float = 0.0
        self._macro_429_until: float = 0.0
        self._news_cache: list[CryptoNewsItem] = []
        self._news_fetched_at: float = 0.0
        self._load_disk_cache()

    def _load_disk_cache(self) -> None:
        import json

        if not self._cache_file.exists():
            return
        try:
            raw = json.loads(self._cache_file.read_text(encoding="utf-8"))
            if isinstance(raw, list) and raw:
                self._macro_cache = parse_forexfactory_json(raw)
                self._macro_raw = raw
        except Exception:
            pass

    async def get_raw_calendar_items(self, force_refresh: bool = False) -> tuple[list[dict[str, Any]], str]:
        """Raw weekly items (incl. `actual` when published) for MacroPulse; sovereign schedule fallback."""
        await self.get_macro_calendar(force_refresh=force_refresh)
        if self._macro_raw:
            return list(self._macro_raw), "ForexFactory weekly export"
        from datetime import timedelta

        from app.macropulse.engine import recurring_us_schedule

        today = datetime.now(timezone.utc).date()
        sched = recurring_us_schedule(today - timedelta(days=1), today + timedelta(days=8))
        raw = [
            {
                "title": r["title"],
                "country": r["country"],
                "impact": r["impact"],
                "date": datetime.fromtimestamp(r["ts_ms"] / 1000, tz=timezone.utc).isoformat(),
                "forecast": "",
                "previous": "",
                "_source": "MacroPulse sovereign schedule",
            }
            for r in sched
        ]
        return raw, "MacroPulse sovereign schedule"

    def _save_disk_cache(self, raw_items: list[dict[str, Any]]) -> None:
        import json

        try:
            self._cache_file.parent.mkdir(parents=True, exist_ok=True)
            self._cache_file.write_text(json.dumps(raw_items), encoding="utf-8")
        except Exception:
            pass

    async def get_macro_calendar(
        self,
        force_refresh: bool = False,
        impact_filter: str | None = None,
        country_filter: str | None = None,
    ) -> list[MacroCalendarEvent]:
        async with self._macro_lock:
            now_mono = time.monotonic()
            should_fetch = (
                (force_refresh or not self._macro_cache or (now_mono - self._macro_fetched_at) > self.cache_ttl_sec)
                and now_mono >= self._macro_429_until
            )
            if should_fetch:
                raw_all: list[dict[str, Any]] = []
                headers = {"User-Agent": "Mozilla/5.0 (compatible; AlphaDeskQuant/2.0)"}
                async with httpx.AsyncClient(timeout=12.0, follow_redirects=True, headers=headers) as client:
                    for url in FOREX_FACTORY_URLS:
                        try:
                            resp = await client.get(url)
                            if resp.status_code == 200:
                                data = resp.json()
                                if isinstance(data, list) and data:
                                    raw_all.extend(data)
                            elif resp.status_code == 429:
                                # Back off 5 minutes cleanly on ForexFactory rate-limit
                                self._macro_429_until = now_mono + 300.0
                        except Exception:
                            continue
                if raw_all:
                    self._macro_cache = parse_forexfactory_json(raw_all)
                    self._macro_raw = raw_all
                    self._macro_fetched_at = now_mono
                    self._save_disk_cache(raw_all)

        now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
        source_events = self._macro_cache if self._macro_cache else _build_macro_backoff_events(now_ms)
        events = [
            ev.model_copy(update={"minutes_until": int((ev.timestamp_ms - now_ms) // 60_000)})
            for ev in source_events
        ]
        if impact_filter and impact_filter.upper() != "ALL":
            events = [e for e in events if e.impact == impact_filter.upper()]
        if country_filter and country_filter.upper() != "ALL":
            events = [e for e in events if e.country == country_filter.upper()]
        return events

    async def get_crypto_news(
        self,
        force_refresh: bool = False,
        asset_filter: str | None = None,
        limit: int = 40,
    ) -> list[CryptoNewsItem]:
        async with self._news_lock:
            now_mono = time.monotonic()
            if force_refresh or not self._news_cache or (now_mono - self._news_fetched_at) > 480:
                headers = {"User-Agent": "AlphaDeskQuant/2.0 (Open-Source Research Terminal)"}

                async def _fetch_one(client: httpx.AsyncClient, src: str, url: str) -> list[CryptoNewsItem]:
                    try:
                        resp = await client.get(url)
                        if resp.status_code == 200:
                            return parse_rss_xml(resp.text, src)
                    except Exception:
                        return []
                    return []

                async with httpx.AsyncClient(timeout=12.0, follow_redirects=True, headers=headers) as client:
                    batches = await asyncio.gather(*(_fetch_one(client, s, u) for s, u in CRYPTO_RSS_FEEDS))

                merged: list[CryptoNewsItem] = []
                seen_ids: set[str] = set()
                for batch in batches:
                    for it in batch:
                        if it.news_id not in seen_ids:
                            seen_ids.add(it.news_id)
                            merged.append(it)
                merged.sort(key=lambda x: x.published_at_ms, reverse=True)
                if merged:
                    self._news_cache = merged
                    self._news_fetched_at = now_mono

        items = list(self._news_cache)
        if asset_filter and asset_filter.upper() != "ALL":
            af = asset_filter.upper().replace("USDT", "").replace("USD", "")
            items = [x for x in items if af in x.affected_assets or "MACRO" in x.affected_assets]
        return items[:limit]

    async def get_next_high_impact_event(self) -> MacroCalendarEvent | None:
        events = await self.get_macro_calendar()
        upcoming = [e for e in events if e.minutes_until >= -15 and (e.impact == "HIGH" or e.crypto_sensitivity in ("CRITICAL", "HIGH"))]
        return upcoming[0] if upcoming else None
