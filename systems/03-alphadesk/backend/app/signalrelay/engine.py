"""M6 SignalRelay — tiered Telegram/Discord signal rooms (Free = delayed + redacted, Pro = instant + full).

$0 infra: Telegram Bot API + Discord webhooks. Pro room access is gated by ForgeLaunch license keys
(verified offline with the GateKeeper Ed25519 public key). Free-room posts are queued and released after
`free_delay_min`, with entry/stop/targets redacted so the paid tier keeps its edge.
"""

from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path
from typing import Any

import httpx

from packages.shared_licensing.license import verify_license


def format_signal(alert: dict[str, Any], tier: str) -> str:
    sym = alert.get("symbol", "?")
    tf = alert.get("timeframe", "")
    direction = alert.get("direction", "?")
    name = alert.get("strategy_name", "Strategy")
    head = f"{'⚡ PRO' if tier == 'pro' else '🕒 FREE (delayed)'} | {sym} {tf} {direction} — {name}"
    if tier != "pro":
        return (
            f"{head}\n"
            f"Regime: {alert.get('regime', '?')} | Backtest EV: {float(alert.get('backtest_ev_r', 0)):+.2f}R\n"
            "Entry / stop / targets are reserved for Pro members.\n"
            "Not financial advice."
        )
    tps = " / ".join(f"{float(t):,.2f}" for t in alert.get("take_profits", []) or [])
    return (
        f"{head}\n"
        f"Entry {float(alert.get('entry_price', 0)):,.2f} | Stop {float(alert.get('stop_loss', 0)):,.2f}\n"
        f"Targets {tps or '-'} | R:R {float(alert.get('risk_reward_primary', 0)):.2f}\n"
        f"EV {float(alert.get('backtest_ev_r', 0)):+.2f}R | ML {float(alert.get('ml_confidence', 0)) * 100:.0f}%\n"
        "Not financial advice."
    )


class SignalRelay:
    def __init__(self, data_dir: Path) -> None:
        self.queue_file = data_dir / "db" / "signalrelay_queue.json"
        self.free_delay_min = int(os.getenv("SIGNALRELAY_FREE_DELAY_MIN", "30"))
        self.channels = {
            "pro": {
                "telegram_chat_id": os.getenv("SIGNALRELAY_PRO_TELEGRAM_CHAT_ID", "").strip(),
                "discord_webhook": os.getenv("SIGNALRELAY_PRO_DISCORD_WEBHOOK", "").strip(),
                "invite_url": os.getenv("SIGNALRELAY_PRO_INVITE_URL", "").strip(),
            },
            "free": {
                "telegram_chat_id": os.getenv("SIGNALRELAY_FREE_TELEGRAM_CHAT_ID", "").strip(),
                "discord_webhook": os.getenv("SIGNALRELAY_FREE_DISCORD_WEBHOOK", "").strip(),
                "invite_url": os.getenv("SIGNALRELAY_FREE_INVITE_URL", "").strip(),
            },
        }
        self.bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        self.license_public_key = os.getenv("FORGELAUNCH_LICENSE_PUBLIC_KEY", "").strip()
        self.queue: list[dict[str, Any]] = []
        self.sent_log: list[dict[str, Any]] = []
        try:
            if self.queue_file.exists():
                self.queue = json.loads(self.queue_file.read_text(encoding="utf-8"))
        except Exception:
            self.queue = []

    def _persist(self) -> None:
        try:
            self.queue_file.parent.mkdir(parents=True, exist_ok=True)
            self.queue_file.write_text(json.dumps(self.queue), encoding="utf-8")
        except Exception:
            pass

    def status(self) -> dict[str, Any]:
        def configured(t: str) -> list[str]:
            c = self.channels[t]
            out = []
            if c["telegram_chat_id"] and self.bot_token:
                out.append("telegram")
            if c["discord_webhook"]:
                out.append("discord")
            return out

        return {
            "free_delay_min": self.free_delay_min,
            "pro_channels": configured("pro"),
            "free_channels": configured("free"),
            "queued_free": len(self.queue),
            "license_gate": bool(self.license_public_key),
            "recent": self.sent_log[-10:],
            "mode": "live" if (configured("pro") or configured("free")) else "dry_run (no channel env vars set)",
        }

    async def _send(self, tier: str, text: str) -> list[str]:
        sent: list[str] = []
        c = self.channels[tier]
        async with httpx.AsyncClient(timeout=8.0) as client:
            if c["telegram_chat_id"] and self.bot_token:
                try:
                    r = await client.post(
                        f"https://api.telegram.org/bot{self.bot_token}/sendMessage", json={"chat_id": c["telegram_chat_id"], "text": text}
                    )
                    r.raise_for_status()
                    sent.append("telegram")
                except Exception:
                    pass
            if c["discord_webhook"]:
                try:
                    r = await client.post(c["discord_webhook"], json={"content": text[:1900]})
                    r.raise_for_status()
                    sent.append("discord")
                except Exception:
                    pass
        return sent

    async def broadcast(self, alert: dict[str, Any], now: float | None = None) -> dict[str, Any]:
        now = now or time.time()
        pro_text = format_signal(alert, "pro")
        pro_sent = await self._send("pro", pro_text)
        item = {
            "id": uuid.uuid4().hex[:10],
            "release_at": now + self.free_delay_min * 60,
            "text": format_signal(alert, "free"),
            "symbol": alert.get("symbol"),
        }
        self.queue.append(item)
        self._persist()
        self.sent_log.append({"tier": "pro", "symbol": alert.get("symbol"), "at": int(now), "channels": pro_sent})
        return {"pro": {"text": pro_text, "channels": pro_sent}, "free_queued": item}

    async def flush_due(self, now: float | None = None) -> dict[str, Any]:
        now = now or time.time()
        due = [q for q in self.queue if q["release_at"] <= now]
        self.queue = [q for q in self.queue if q["release_at"] > now]
        released = []
        for q in due:
            ch = await self._send("free", q["text"])
            released.append({"id": q["id"], "channels": ch})
            self.sent_log.append({"tier": "free", "symbol": q.get("symbol"), "at": int(now), "channels": ch})
        self._persist()
        return {"released": released, "remaining": len(self.queue)}

    def join(self, license_key: str | None) -> dict[str, Any]:
        """Return the room invite the caller is entitled to. Free room is always available."""
        free = {"tier": "free", "invite_url": self.channels["free"]["invite_url"] or None, "delay_min": self.free_delay_min}
        if not license_key:
            return free
        pub_key = self.license_public_key or os.getenv("FORGELAUNCH_LICENSE_PUBLIC_KEY", "").strip()
        if not pub_key:
            return {**free, "note": "License gate not configured (FORGELAUNCH_LICENSE_PUBLIC_KEY unset)."}
        chk = verify_license(pub_key, license_key)
        if chk.grants("alphadesk", "pro") or chk.grants("signalrelay", "pro"):
            return {"tier": "pro", "invite_url": self.channels["pro"]["invite_url"] or None, "delay_min": 0}
        return {**free, "note": f"License not valid for Pro: {chk.reason}"}
