"""100% Free Alert Dispatcher: Telegram Bot (with Taken/Missed inline buttons) + Discord Webhooks."""

from __future__ import annotations

from typing import Any

import httpx

from app.config import settings
from packages.shared_schemas.alphadesk import TradeSetupAlert


class FreeAlertNotifier:
    """Dispatches formatted trade setups to Telegram and/or Discord at $0 cost."""

    async def dispatch_alert(self, alert: TradeSetupAlert) -> dict[str, Any]:
        sent_channels: list[str] = ["in_app"]
        errors: list[str] = []

        tp_str = " / ".join(f"${p:,.2f}" for p in alert.take_profits)
        text = (
            f"AlphaDesk Quant Setup | {alert.symbol} ({alert.timeframe} / {alert.htf_timeframe})\n"
            f"Strategy: {alert.strategy_name}\n"
            f"Direction: {alert.direction} | Regime: {alert.regime}\n"
            f"Entry: ${alert.entry_price:,.2f} (Zone ${alert.entry_zone_low:,.2f} - ${alert.entry_zone_high:,.2f})\n"
            f"Stop Loss: ${alert.stop_loss:,.2f}\n"
            f"Targets: {tp_str} (Primary {alert.risk_reward_primary:.2f}R)\n"
            f"Position Size: {alert.recommended_position_units:.4f} units (${alert.recommended_notional_usd:,.2f} | Max Risk ${alert.max_risk_usd:,.2f})\n"
            f"Backtest EV: {alert.backtest_ev_r:+.2f}R | ML Confidence: {alert.ml_confidence * 100:.0f}%"
        )

        if settings.telegram_bot_token and settings.telegram_chat_id:
            try:
                url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
                payload = {
                    "chat_id": settings.telegram_chat_id,
                    "text": text,
                    "reply_markup": {
                        "inline_keyboard": [
                            [
                                {"text": "Took Trade", "callback_data": f"journal:{alert.alert_id}:TAKEN"},
                                {"text": "Missed Trade", "callback_data": f"journal:{alert.alert_id}:MISSED_TRADE"},
                                {"text": "Didn't Take", "callback_data": f"journal:{alert.alert_id}:DIDNT_TAKE"},
                            ]
                        ]
                    },
                }
                async with httpx.AsyncClient(timeout=8.0) as client:
                    resp = await client.post(url, json=payload)
                    resp.raise_for_status()
                sent_channels.append("telegram")
            except Exception as exc:
                errors.append(f"telegram: {exc}")

        if settings.discord_webhook_url:
            try:
                async with httpx.AsyncClient(timeout=8.0) as client:
                    resp = await client.post(settings.discord_webhook_url, json={"content": f"```\n{text}\n```"})
                    resp.raise_for_status()
                sent_channels.append("discord")
            except Exception as exc:
                errors.append(f"discord: {exc}")

        return {"channels": sent_channels, "errors": errors}
