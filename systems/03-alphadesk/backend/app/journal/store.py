"""Zero-dependency SQLite + JSON-fallback persistence layer for AlphaDesk Quant.

Uses SQLite on standard Python installs (local Windows 11 / WSL2 / Linux) and
automatically falls back to a thread-safe JSON store on minimal serverless
runtimes (e.g. Cloud Run python313 without libsqlite3.so.0).
"""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import sqlite3  # type: ignore[import-not-found]
except Exception:  # pragma: no cover - minimal serverless runtimes without libsqlite3
    sqlite3 = None  # type: ignore[assignment]

from app.config import settings
from app.strategy.dsl import get_builtin_strategies
from packages.shared_schemas.alphadesk import (
    BacktestReport,
    StrategySpec,
    TradeSetupAlert,
    TraderProfile,
    WatchlistItem,
)


DEFAULT_WATCHLIST: list[tuple[str, str, str]] = [
    ("BTCUSDT", "Core Majors", "Primary 30m/4h intraday trend & continuation focus"),
    ("ETHUSDT", "Core Majors", "High-beta BTC follower; watch ETH/BTC relative strength"),
    ("SOLUSDT", "High Momentum", "Strong intraday trend continuation volatility"),
    ("BNBUSDT", "Core Majors", "Exchange token; tight structure & clean EMA trends"),
    ("XRPUSDT", "High Momentum", "Event-driven liquidity sweeps & range expansions"),
    ("LINKUSDT", "DeFi / Infra", "Clean 4H key-level breakouts"),
    ("AVAXUSDT", "High Momentum", "High-ATR continuation setups"),
    ("SUIUSDT", "High Momentum", "Strong intraday momentum beta"),
]


class AlphaDeskStore:
    """Thread-safe local SQLite store with automatic JSON fallback on slim runtimes."""

    def __init__(self, db_path: Path | None = None, force_json: bool = False) -> None:
        self.db_path = db_path or settings.sqlite_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._use_sqlite = (sqlite3 is not None) and (not force_json)
        self._lock = threading.RLock()
        self._json_path = self.db_path.with_suffix(".json")
        self._state: dict[str, Any] = {}
        if self._use_sqlite:
            self._init_db()
        else:
            self._init_json_store()

    # ------------------------------------------------------------------
    # SQLite backend
    # ------------------------------------------------------------------
    def _connect(self) -> Any:
        assert sqlite3 is not None
        conn = sqlite3.connect(self.db_path.as_posix(), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS watchlist (
                    symbol TEXT PRIMARY KEY,
                    exchange TEXT NOT NULL DEFAULT 'auto',
                    group_name TEXT NOT NULL DEFAULT 'Core Majors',
                    notes TEXT NOT NULL DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS strategies (
                    strategy_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS trader_profiles (
                    profile_id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS trade_alerts (
                    alert_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    candle_time_ms INTEGER NOT NULL,
                    strategy_id TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    timeframe TEXT NOT NULL,
                    status TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_alerts_symbol_time ON trade_alerts(symbol, candle_time_ms);

                CREATE TABLE IF NOT EXISTS backtest_runs (
                    run_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    strategy_id TEXT NOT NULL,
                    ev_r REAL NOT NULL,
                    payload_json TEXT NOT NULL
                );
                """
            )
            count = conn.execute("SELECT COUNT(*) FROM watchlist").fetchone()[0]
            if count == 0:
                conn.executemany(
                    "INSERT OR IGNORE INTO watchlist(symbol, group_name, notes) VALUES (?, ?, ?)",
                    DEFAULT_WATCHLIST,
                )

            for sid, spec in get_builtin_strategies().items():
                conn.execute(
                    "INSERT OR IGNORE INTO strategies(strategy_id, name, payload_json) VALUES (?, ?, ?)",
                    (sid, spec.name, spec.model_dump_json()),
                )

            p_count = conn.execute("SELECT COUNT(*) FROM trader_profiles").fetchone()[0]
            if p_count == 0:
                default_profile = TraderProfile()
                conn.execute(
                    "INSERT INTO trader_profiles(profile_id, payload_json) VALUES (?, ?)",
                    (default_profile.profile_id, default_profile.model_dump_json()),
                )

    # ------------------------------------------------------------------
    # Pure-Python JSON fallback backend (for slim serverless runtimes)
    # ------------------------------------------------------------------
    def _init_json_store(self) -> None:
        with self._lock:
            if self._json_path.exists():
                try:
                    self._state = json.loads(self._json_path.read_text(encoding="utf-8"))
                except Exception:
                    self._state = {}
            self._state.setdefault("watchlist", [])
            self._state.setdefault("strategies", {})
            self._state.setdefault("trader_profiles", {})
            self._state.setdefault("trade_alerts", {})
            self._state.setdefault("backtest_runs", {})

            if not self._state["watchlist"]:
                self._state["watchlist"] = [
                    {
                        "symbol": sym,
                        "exchange": "auto",
                        "group_name": grp,
                        "notes": notes,
                    }
                    for sym, grp, notes in DEFAULT_WATCHLIST
                ]

            now_iso = datetime.now(timezone.utc).isoformat()
            for sid, spec in get_builtin_strategies().items():
                if sid not in self._state["strategies"]:
                    self._state["strategies"][sid] = {
                        "name": spec.name,
                        "payload_json": spec.model_dump_json(),
                        "updated_at": now_iso,
                    }

            if not self._state["trader_profiles"]:
                default_profile = TraderProfile()
                self._state["trader_profiles"][default_profile.profile_id] = {
                    "payload_json": default_profile.model_dump_json(),
                    "updated_at": now_iso,
                }
            self._flush_json()

    def _flush_json(self) -> None:
        tmp = self._json_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self._state), encoding="utf-8")
        tmp.replace(self._json_path)

    # --- Watchlist ---
    def list_watchlist(self) -> list[WatchlistItem]:
        if self._use_sqlite:
            with self._connect() as conn:
                rows = conn.execute(
                    "SELECT symbol, exchange, group_name, notes FROM watchlist ORDER BY rowid ASC"
                ).fetchall()
            return [
                WatchlistItem(
                    symbol=r["symbol"],
                    exchange=r["exchange"],
                    group_name=r["group_name"],
                    notes=r["notes"],
                )
                for r in rows
            ]
        with self._lock:
            return [WatchlistItem(**row) for row in self._state["watchlist"]]

    def upsert_watchlist_item(self, item: WatchlistItem) -> WatchlistItem:
        sym = item.symbol.upper().replace("-", "").replace("/", "")
        item.symbol = sym
        if self._use_sqlite:
            with self._connect() as conn:
                conn.execute(
                    "INSERT INTO watchlist(symbol, exchange, group_name, notes) VALUES (?, ?, ?, ?) "
                    "ON CONFLICT(symbol) DO UPDATE SET exchange=excluded.exchange, group_name=excluded.group_name, notes=excluded.notes",
                    (sym, item.exchange, item.group_name, item.notes),
                )
            return item
        with self._lock:
            entry = {
                "symbol": sym,
                "exchange": item.exchange,
                "group_name": item.group_name,
                "notes": item.notes,
            }
            wl = self._state["watchlist"]
            for idx, existing in enumerate(wl):
                if existing["symbol"] == sym:
                    wl[idx] = entry
                    break
            else:
                wl.append(entry)
            self._flush_json()
            return item

    def delete_watchlist_item(self, symbol: str) -> bool:
        sym = symbol.upper()
        if self._use_sqlite:
            with self._connect() as conn:
                cur = conn.execute("DELETE FROM watchlist WHERE symbol = ?", (sym,))
                return cur.rowcount > 0
        with self._lock:
            before = len(self._state["watchlist"])
            self._state["watchlist"] = [
                row for row in self._state["watchlist"] if row["symbol"] != sym
            ]
            changed = len(self._state["watchlist"]) < before
            if changed:
                self._flush_json()
            return changed

    # --- Strategies ---
    def list_strategies(self) -> list[StrategySpec]:
        if self._use_sqlite:
            with self._connect() as conn:
                rows = conn.execute(
                    "SELECT payload_json FROM strategies ORDER BY updated_at DESC"
                ).fetchall()
            return [StrategySpec.model_validate_json(r["payload_json"]) for r in rows]
        with self._lock:
            items = sorted(
                self._state["strategies"].values(),
                key=lambda x: x.get("updated_at", ""),
                reverse=True,
            )
            return [StrategySpec.model_validate_json(x["payload_json"]) for x in items]

    def get_strategy(self, strategy_id: str) -> StrategySpec | None:
        if self._use_sqlite:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT payload_json FROM strategies WHERE strategy_id = ?", (strategy_id,)
                ).fetchone()
            return StrategySpec.model_validate_json(row["payload_json"]) if row else None
        with self._lock:
            row = self._state["strategies"].get(strategy_id)
            return StrategySpec.model_validate_json(row["payload_json"]) if row else None

    def save_strategy(self, spec: StrategySpec) -> StrategySpec:
        if self._use_sqlite:
            with self._connect() as conn:
                conn.execute(
                    "INSERT INTO strategies(strategy_id, name, payload_json, updated_at) VALUES (?, ?, ?, CURRENT_TIMESTAMP) "
                    "ON CONFLICT(strategy_id) DO UPDATE SET name=excluded.name, payload_json=excluded.payload_json, updated_at=CURRENT_TIMESTAMP",
                    (spec.strategy_id, spec.name, spec.model_dump_json()),
                )
            return spec
        with self._lock:
            self._state["strategies"][spec.strategy_id] = {
                "name": spec.name,
                "payload_json": spec.model_dump_json(),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
            self._flush_json()
            return spec

    def delete_strategy(self, strategy_id: str) -> bool:
        if self._use_sqlite:
            with self._connect() as conn:
                cur = conn.execute("DELETE FROM strategies WHERE strategy_id = ?", (strategy_id,))
                return cur.rowcount > 0
        with self._lock:
            if strategy_id in self._state["strategies"]:
                del self._state["strategies"][strategy_id]
                self._flush_json()
                return True
            return False

    # --- Trader Profile ---
    def get_profile(self, profile_id: str = "default") -> TraderProfile:
        if self._use_sqlite:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT payload_json FROM trader_profiles WHERE profile_id = ?", (profile_id,)
                ).fetchone()
            if not row:
                p = TraderProfile(profile_id=profile_id)
                self.save_profile(p)
                return p
            return TraderProfile.model_validate_json(row["payload_json"])
        with self._lock:
            row = self._state["trader_profiles"].get(profile_id)
            if not row:
                p = TraderProfile(profile_id=profile_id)
                self.save_profile(p)
                return p
            return TraderProfile.model_validate_json(row["payload_json"])

    def save_profile(self, profile: TraderProfile) -> TraderProfile:
        if self._use_sqlite:
            with self._connect() as conn:
                conn.execute(
                    "INSERT INTO trader_profiles(profile_id, payload_json, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP) "
                    "ON CONFLICT(profile_id) DO UPDATE SET payload_json=excluded.payload_json, updated_at=CURRENT_TIMESTAMP",
                    (profile.profile_id, profile.model_dump_json()),
                )
            return profile
        with self._lock:
            self._state["trader_profiles"][profile.profile_id] = {
                "payload_json": profile.model_dump_json(),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
            self._flush_json()
            return profile

    # --- Alerts / Trade Journal ---
    def save_alert(self, alert: TradeSetupAlert) -> TradeSetupAlert:
        if self._use_sqlite:
            with self._connect() as conn:
                conn.execute(
                    "INSERT INTO trade_alerts(alert_id, created_at, candle_time_ms, strategy_id, symbol, timeframe, status, payload_json) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
                    "ON CONFLICT(alert_id) DO UPDATE SET status=excluded.status, payload_json=excluded.payload_json",
                    (
                        alert.alert_id,
                        alert.created_at.isoformat(),
                        alert.candle_time_ms,
                        alert.strategy_id,
                        alert.symbol.upper(),
                        alert.timeframe,
                        alert.status,
                        alert.model_dump_json(),
                    ),
                )
            return alert
        with self._lock:
            self._state["trade_alerts"][alert.alert_id] = {
                "alert_id": alert.alert_id,
                "created_at": alert.created_at.isoformat(),
                "candle_time_ms": alert.candle_time_ms,
                "strategy_id": alert.strategy_id,
                "symbol": alert.symbol.upper(),
                "timeframe": alert.timeframe,
                "status": alert.status,
                "payload_json": alert.model_dump_json(),
            }
            self._flush_json()
            return alert

    def get_alert(self, alert_id: str) -> TradeSetupAlert | None:
        if self._use_sqlite:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT payload_json FROM trade_alerts WHERE alert_id = ?", (alert_id,)
                ).fetchone()
            return TradeSetupAlert.model_validate_json(row["payload_json"]) if row else None
        with self._lock:
            row = self._state["trade_alerts"].get(alert_id)
            return TradeSetupAlert.model_validate_json(row["payload_json"]) if row else None

    def list_alerts(self, limit: int = 100, symbol: str | None = None) -> list[TradeSetupAlert]:
        if self._use_sqlite:
            with self._connect() as conn:
                if symbol:
                    rows = conn.execute(
                        "SELECT payload_json FROM trade_alerts WHERE symbol = ? ORDER BY candle_time_ms DESC LIMIT ?",
                        (symbol.upper(), limit),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT payload_json FROM trade_alerts ORDER BY candle_time_ms DESC LIMIT ?",
                        (limit,),
                    ).fetchall()
            return [TradeSetupAlert.model_validate_json(r["payload_json"]) for r in rows]
        with self._lock:
            rows = list(self._state["trade_alerts"].values())
            if symbol:
                sym = symbol.upper()
                rows = [r for r in rows if r["symbol"] == sym]
            rows.sort(key=lambda r: r.get("candle_time_ms", 0), reverse=True)
            return [TradeSetupAlert.model_validate_json(r["payload_json"]) for r in rows[:limit]]

    def alert_exists_for_candle(self, strategy_id: str, symbol: str, candle_time_ms: int) -> bool:
        sym = symbol.upper()
        if self._use_sqlite:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT 1 FROM trade_alerts WHERE strategy_id = ? AND symbol = ? AND candle_time_ms = ? LIMIT 1",
                    (strategy_id, sym, candle_time_ms),
                ).fetchone()
            return row is not None
        with self._lock:
            return any(
                r["strategy_id"] == strategy_id
                and r["symbol"] == sym
                and r["candle_time_ms"] == candle_time_ms
                for r in self._state["trade_alerts"].values()
            )

    # --- Backtest History ---
    def save_backtest(self, report: BacktestReport) -> BacktestReport:
        if self._use_sqlite:
            with self._connect() as conn:
                conn.execute(
                    "INSERT INTO backtest_runs(run_id, created_at, symbol, strategy_id, ev_r, payload_json) "
                    "VALUES (?, ?, ?, ?, ?, ?) "
                    "ON CONFLICT(run_id) DO UPDATE SET payload_json=excluded.payload_json",
                    (
                        report.run_id,
                        report.created_at.isoformat(),
                        report.symbol,
                        report.strategy.strategy_id,
                        report.expected_value_r,
                        report.model_dump_json(),
                    ),
                )
            return report
        with self._lock:
            self._state["backtest_runs"][report.run_id] = {
                "run_id": report.run_id,
                "created_at": report.created_at.isoformat(),
                "symbol": report.symbol,
                "strategy_id": report.strategy.strategy_id,
                "ev_r": report.expected_value_r,
                "payload_json": report.model_dump_json(),
            }
            self._flush_json()
            return report

    def list_backtests(self, limit: int = 20) -> list[dict[str, Any]]:
        if self._use_sqlite:
            with self._connect() as conn:
                rows = conn.execute(
                    "SELECT run_id, created_at, symbol, strategy_id, ev_r, payload_json "
                    "FROM backtest_runs ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            row_dicts = [dict(r) for r in rows]
        else:
            with self._lock:
                row_dicts = sorted(
                    self._state["backtest_runs"].values(),
                    key=lambda r: r.get("created_at", ""),
                    reverse=True,
                )[:limit]

        summaries: list[dict[str, Any]] = []
        for r in row_dicts:
            data = json.loads(r["payload_json"])
            summaries.append(
                {
                    "run_id": r["run_id"],
                    "created_at": r["created_at"],
                    "symbol": r["symbol"],
                    "strategy_id": r["strategy_id"],
                    "strategy_name": data.get("strategy", {}).get("name", r["strategy_id"]),
                    "execution_timeframe": data.get("execution_timeframe"),
                    "htf_timeframe": data.get("htf_timeframe"),
                    "total_trades": data.get("total_trades", 0),
                    "win_rate_pct": data.get("win_rate_pct", 0.0),
                    "expected_value_r": data.get("expected_value_r", 0.0),
                    "profit_factor": data.get("profit_factor", 0.0),
                    "max_drawdown_pct": data.get("max_drawdown_pct", 0.0),
                    "ev_grade": data.get("ev_grade", "C"),
                }
            )
        return summaries

    def get_latest_backtest(self, symbol: str | None = None) -> BacktestReport | None:
        if self._use_sqlite:
            with self._connect() as conn:
                if symbol:
                    row = conn.execute(
                        "SELECT payload_json FROM backtest_runs WHERE symbol = ? ORDER BY created_at DESC LIMIT 1",
                        (symbol.upper(),),
                    ).fetchone()
                else:
                    row = conn.execute(
                        "SELECT payload_json FROM backtest_runs ORDER BY created_at DESC LIMIT 1"
                    ).fetchone()
            return BacktestReport.model_validate_json(row["payload_json"]) if row else None
        with self._lock:
            rows = list(self._state["backtest_runs"].values())
            if symbol:
                sym = symbol.upper()
                rows = [r for r in rows if r["symbol"] == sym]
            if not rows:
                return None
            rows.sort(key=lambda r: r.get("created_at", ""), reverse=True)
            return BacktestReport.model_validate_json(rows[0]["payload_json"])

    def get_backtest(self, run_id: str) -> BacktestReport | None:
        if self._use_sqlite:
            with self._connect() as conn:
                row = conn.execute("SELECT payload_json FROM backtest_runs WHERE run_id = ?", (run_id,)).fetchone()
            return BacktestReport.model_validate_json(row["payload_json"]) if row else None
        with self._lock:
            row = self._state["backtest_runs"].get(run_id)
            return BacktestReport.model_validate_json(row["payload_json"]) if row else None
