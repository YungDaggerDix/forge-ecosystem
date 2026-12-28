"""Tests for Purged K-Fold Quant ML Brain and Tool-Grounded AI Crypto Consultant."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from app.consultant.agent import CryptoQuantConsultant
from app.data.lakehouse import ParquetLakehouse
from app.journal.service import JournalService
from app.journal.store import AlphaDeskStore
from app.ml.quant_brain import QuantMLBrain, purged_kfold_indices
from packages.shared_llm.router import MeshGPURouter, RouterConfig
from packages.shared_schemas.alphadesk import ConsultantQueryRequest


def test_purged_kfold_enforces_strict_embargo_gap() -> None:
    embargo = 24
    splits = purged_kfold_indices(n_samples=400, n_splits=4, embargo=embargo)
    assert len(splits) == 4
    for train_idx, val_idx in splits:
        val_min, val_max = int(val_idx.min()), int(val_idx.max())
        # Zero overlap AND zero training indices within `embargo` bars of validation fold
        assert np.intersect1d(train_idx, val_idx).size == 0
        for tr in train_idx:
            assert tr < (val_min - embargo) or tr > (val_max + embargo)


def test_quant_ml_brain_trains_and_predicts_calibrated_probabilities(tmp_path: Path) -> None:
    ltf = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("BTCUSDT", "30m", days=60, seed=99)
    htf = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("BTCUSDT", "4h", days=60, seed=99)

    brain = QuantMLBrain(models_dir=tmp_path)
    status = brain.train_on_datasets([("BTCUSDT", ltf, htf)], horizon_bars=24, n_splits=4)
    assert status.trained is True
    assert status.samples_trained > 1000
    assert status.purged_cv_roc_auc is not None
    assert 0.0 <= status.purged_cv_roc_auc <= 1.0
    assert len(status.feature_importances) > 0

    prob = brain.predict_bar_confidence(ltf, htf, ltf.height - 1, direction="LONG")
    assert 0.05 <= prob <= 0.95

    # Reload from disk cleanly
    reloaded = QuantMLBrain(models_dir=tmp_path)
    assert reloaded.status.trained is True
    assert reloaded.status.model_version == status.model_version


@pytest.mark.asyncio
async def test_consultant_executes_deterministic_tools_without_api_key(tmp_path: Path) -> None:
    store = AlphaDeskStore(db_path=tmp_path / "test.sqlite")
    lh = ParquetLakehouse(data_dir=tmp_path)
    # Seed local parquet cache so consultant needs zero network in unit test
    ltf = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("BTCUSDT", "30m", days=35, seed=3)
    htf = ParquetLakehouse.generate_deterministic_synthetic_ohlcv("BTCUSDT", "4h", days=35, seed=3)
    lh.write_ohlcv("BTCUSDT", "30m", ltf)
    lh.write_ohlcv("BTCUSDT", "4h", htf)

    journal = JournalService(store, lh)
    brain = QuantMLBrain(models_dir=tmp_path)
    router = MeshGPURouter(config=RouterConfig(mode="deterministic_only"))

    async def no_net_ensure(symbol: str, timeframe: str = "30m", days: int = 30, refresh_tail: bool = True):
        return lh.query_ohlcv_duckdb(symbol, timeframe), "parquet_cache"

    lh.ensure_ohlcv = no_net_ensure  # type: ignore[method-assign]

    agent = CryptoQuantConsultant(store, lh, journal, brain, router)
    resp = await agent.answer(
        ConsultantQueryRequest(
            message="What is the current BTC 30m 12/21 EMA regime and position size for 1% risk?",
            symbol="BTCUSDT",
            timeframe="30m",
        )
    )
    assert resp.provider_used == "deterministic_quant_engine"
    assert "get_live_market_snapshot(BTCUSDT, 30m)" in resp.tools_executed
    assert "EMA Ribbon" in resp.reply
    assert "Position Sizing" in resp.reply
    assert len(resp.citations) >= 1
