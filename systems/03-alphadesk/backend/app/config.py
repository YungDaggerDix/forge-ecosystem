"""AlphaDesk Quant runtime configuration tuned for both Cloud Dev and RTX 5060 Ti 16GB Home PC."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _default_data_dir() -> Path:
    env_dir = os.getenv("ALPHADESK_DATA_DIR")
    if env_dir:
        return Path(env_dir)
    resolved = Path(__file__).resolve()
    root = resolved.parents[4] if len(resolved.parents) > 4 else resolved.parents[-1]
    return root / "data" / "alphadesk"


@dataclass
class Settings:
    env: str = field(default_factory=lambda: os.getenv("ALPHADESK_ENV", "cloud-dev"))
    data_dir: Path = field(default_factory=_default_data_dir)
    max_lakehouse_gb: float = field(
        default_factory=lambda: float(os.getenv("ALPHADESK_MAX_LAKEHOUSE_GB", "45.0"))
    )
    exchange_priority: list[str] = field(
        default_factory=lambda: [
            x.strip().lower()
            for x in os.getenv("EXCHANGE_PRIORITY", "binance,okx,hyperliquid,coinbase,kraken").split(",")
            if x.strip()
        ]
    )
    live_execution_enabled: bool = field(
        default_factory=lambda: os.getenv("ALPHADESK_LIVE_EXECUTION_ENABLED", "false").lower() == "true"
    )
    telegram_bot_token: str = field(default_factory=lambda: os.getenv("TELEGRAM_BOT_TOKEN", "").strip())
    telegram_chat_id: str = field(default_factory=lambda: os.getenv("TELEGRAM_CHAT_ID", "").strip())
    discord_webhook_url: str = field(default_factory=lambda: os.getenv("DISCORD_WEBHOOK_URL", "").strip())

    def ensure_dirs(self) -> None:
        (self.data_dir / "lakehouse" / "ohlcv").mkdir(parents=True, exist_ok=True)
        (self.data_dir / "lakehouse" / "aggtrades").mkdir(parents=True, exist_ok=True)
        (self.data_dir / "models").mkdir(parents=True, exist_ok=True)
        (self.data_dir / "db").mkdir(parents=True, exist_ok=True)

    @property
    def sqlite_path(self) -> Path:
        self.ensure_dirs()
        return self.data_dir / "db" / "alphadesk.sqlite"

    @property
    def ohlcv_dir(self) -> Path:
        self.ensure_dirs()
        return self.data_dir / "lakehouse" / "ohlcv"

    @property
    def aggtrades_dir(self) -> Path:
        self.ensure_dirs()
        return self.data_dir / "lakehouse" / "aggtrades"

    @property
    def models_dir(self) -> Path:
        self.ensure_dirs()
        return self.data_dir / "models"


settings = Settings()
settings.ensure_dirs()
