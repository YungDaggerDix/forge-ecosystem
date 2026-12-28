"""Chaos and failover tests for System 4 (MeshGPU Core) v0.1 LLM router."""

import pytest

from packages.shared_llm.router import MeshGPURouter, RouterConfig


@pytest.mark.asyncio
async def test_gaming_pause_skips_local_and_falls_back_cleanly() -> None:
    router = MeshGPURouter(
        config=RouterConfig(
            mode="local_first_cloud_fallback",
            ollama_base_url="http://127.0.0.1:19999",  # unreachable
            local_probe_timeout_s=0.1,
        )
    )
    router.set_gaming_pause(True)
    assert await router.probe_local_ollama(force=True) is False

    res = await router.complete("System", [{"role": "user", "content": "hello"}])
    assert res.provider == "deterministic_quant_engine"
    assert res.used_fallback is True
    assert router.fallback_events >= 1


@pytest.mark.asyncio
async def test_cloud_fallback_when_local_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    router = MeshGPURouter(
        config=RouterConfig(
            mode="local_first_cloud_fallback",
            ollama_base_url="http://127.0.0.1:19999",
            gemini_api_key="test-key",
            local_probe_timeout_s=0.1,
        )
    )

    async def fake_gemini(system_prompt: str, messages: list[dict[str, str]], temperature: float) -> str:
        return "Cloud failover succeeded"

    monkeypatch.setattr(router, "_call_gemini", fake_gemini)

    res = await router.complete("System", [{"role": "user", "content": "analyze BTC"}])
    assert res.provider == "gemini_cloud"
    assert res.content == "Cloud failover succeeded"
    assert router.cloud_calls_today == 1


@pytest.mark.asyncio
async def test_daily_cloud_circuit_breaker(monkeypatch: pytest.MonkeyPatch) -> None:
    router = MeshGPURouter(
        config=RouterConfig(
            mode="cloud_free_tier",
            gemini_api_key="test-key",
            max_daily_cloud_calls=1,
        )
    )

    async def fake_gemini(system_prompt: str, messages: list[dict[str, str]], temperature: float) -> str:
        return "ok"

    monkeypatch.setattr(router, "_call_gemini", fake_gemini)

    r1 = await router.complete("Sys", [{"role": "user", "content": "1"}])
    r2 = await router.complete("Sys", [{"role": "user", "content": "2"}])
    assert r1.provider == "gemini_cloud"
    assert r2.provider == "deterministic_quant_engine"
