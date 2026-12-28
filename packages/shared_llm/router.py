"""System 4 (MeshGPU Core) v0.1 — Hybrid Local RTX 5060 Ti <-> Free Cloud LLM Router."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from typing import Any, Literal

import httpx


RoutingMode = Literal[
    "local_first_cloud_fallback",
    "local_ollama",
    "cloud_free_tier",
    "deterministic_only",
]


@dataclass
class RouterConfig:
    mode: RoutingMode = "local_first_cloud_fallback"
    vram_profile: str = "PROFILE_16GB"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:14b"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    openrouter_api_key: str = ""
    openrouter_model: str = "meta-llama/llama-3.3-70b-instruct:free"
    local_probe_timeout_s: float = 1.2
    request_timeout_s: float = 35.0
    max_daily_cloud_calls: int = 500

    @classmethod
    def from_env(cls) -> "RouterConfig":
        mode_raw = os.getenv("MESHGPU_MODE", "local_first_cloud_fallback")
        if mode_raw not in (
            "local_first_cloud_fallback",
            "local_ollama",
            "cloud_free_tier",
            "deterministic_only",
        ):
            mode_raw = "local_first_cloud_fallback"
        return cls(
            mode=mode_raw,  # type: ignore[arg-type]
            vram_profile=os.getenv("MESHGPU_VRAM_PROFILE", "PROFILE_16GB"),
            ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/"),
            ollama_model=os.getenv("OLLAMA_MODEL", "qwen2.5:14b"),
            gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
            groq_model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            openrouter_api_key=os.getenv("OPENROUTER_API_KEY", "").strip(),
            openrouter_model=os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct:free"),
        )


@dataclass
class LLMResult:
    content: str | None
    provider: str
    model: str
    latency_ms: int
    used_fallback: bool = False
    error: str | None = None


@dataclass
class MeshGPURouter:
    """Routes AI calls between the user's home RTX 5060 Ti (Ollama) and free-tier cloud APIs."""

    config: RouterConfig = field(default_factory=RouterConfig.from_env)
    gaming_pause_active: bool = False
    cloud_calls_today: int = 0
    local_calls_today: int = 0
    fallback_events: int = 0
    _last_ollama_ok: bool | None = None
    _last_ollama_probe_ts: float = 0.0

    def set_gaming_pause(self, paused: bool) -> dict[str, Any]:
        self.gaming_pause_active = paused
        return self.status_snapshot()

    async def probe_local_ollama(self, force: bool = False) -> bool:
        if self.gaming_pause_active:
            return False
        now = time.monotonic()
        if not force and self._last_ollama_ok is not None and (now - self._last_ollama_probe_ts) < 30.0:
            return self._last_ollama_ok
        try:
            async with httpx.AsyncClient(timeout=self.config.local_probe_timeout_s) as client:
                resp = await client.get(f"{self.config.ollama_base_url}/api/tags")
                ok = resp.status_code == 200
        except Exception:
            ok = False
        self._last_ollama_ok = ok
        self._last_ollama_probe_ts = now
        return ok

    def status_snapshot(self) -> dict[str, Any]:
        return {
            "mode": self.config.mode,
            "vram_profile": self.config.vram_profile,
            "gaming_pause_active": self.gaming_pause_active,
            "local_ollama_url": self.config.ollama_base_url,
            "local_ollama_model": self.config.ollama_model,
            "local_ollama_online": bool(self._last_ollama_ok and not self.gaming_pause_active),
            "cloud_providers_configured": [
                name
                for name, key in [
                    ("gemini", self.config.gemini_api_key),
                    ("groq", self.config.groq_api_key),
                    ("openrouter", self.config.openrouter_api_key),
                ]
                if key
            ],
            "local_calls_today": self.local_calls_today,
            "cloud_calls_today": self.cloud_calls_today,
            "fallback_events": self.fallback_events,
            "max_daily_cloud_calls": self.config.max_daily_cloud_calls,
        }

    async def _call_ollama(self, system_prompt: str, messages: list[dict[str, str]], temperature: float) -> str:
        payload = {
            "model": self.config.ollama_model,
            "messages": [{"role": "system", "content": system_prompt}, *messages],
            "stream": False,
            "options": {"temperature": temperature},
        }
        async with httpx.AsyncClient(timeout=self.config.request_timeout_s) as client:
            resp = await client.post(f"{self.config.ollama_base_url}/api/chat", json=payload)
            resp.raise_for_status()
            data = resp.json()
            return str(data["message"]["content"]).strip()

    async def _call_gemini(self, system_prompt: str, messages: list[dict[str, str]], temperature: float) -> str:
        contents = []
        for msg in messages:
            role = "model" if msg.get("role") == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": msg.get("content", "")}]})
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.config.gemini_model}:generateContent?key={self.config.gemini_api_key}"
        )
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
            "generationConfig": {"temperature": temperature},
        }
        async with httpx.AsyncClient(timeout=self.config.request_timeout_s) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return str(data["candidates"][0]["content"]["parts"][0]["text"]).strip()

    async def _call_openai_compat(
        self,
        url: str,
        api_key: str,
        model: str,
        system_prompt: str,
        messages: list[dict[str, str]],
        temperature: float,
    ) -> str:
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        payload = {
            "model": model,
            "messages": [{"role": "system", "content": system_prompt}, *messages],
            "temperature": temperature,
        }
        async with httpx.AsyncClient(timeout=self.config.request_timeout_s) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return str(data["choices"][0]["message"]["content"]).strip()

    async def complete(
        self,
        system_prompt: str,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
    ) -> LLMResult:
        t0 = time.monotonic()

        if self.config.mode == "deterministic_only":
            return LLMResult(
                content=None,
                provider="deterministic_quant_engine",
                model="tool-grounded-v1",
                latency_ms=int((time.monotonic() - t0) * 1000),
                used_fallback=True,
            )

        # 1. Try local RTX 5060 Ti Ollama if policy permits
        tried_local = False
        if self.config.mode in ("local_first_cloud_fallback", "local_ollama"):
            if await self.probe_local_ollama():
                tried_local = True
                try:
                    text = await self._call_ollama(system_prompt, messages, temperature)
                    self.local_calls_today += 1
                    return LLMResult(
                        content=text,
                        provider="local_ollama_5060ti",
                        model=self.config.ollama_model,
                        latency_ms=int((time.monotonic() - t0) * 1000),
                        used_fallback=False,
                    )
                except Exception:
                    self._last_ollama_ok = False
                    self.fallback_events += 1
            else:
                if self.config.mode == "local_first_cloud_fallback":
                    self.fallback_events += 1

        if self.config.mode == "local_ollama":
            return LLMResult(
                content=None,
                provider="deterministic_quant_engine",
                model="tool-grounded-v1",
                latency_ms=int((time.monotonic() - t0) * 1000),
                used_fallback=True,
                error="Local Ollama unavailable or paused in Gaming Mode",
            )

        # 2. Try configured free-tier cloud APIs under daily circuit-breaker cap
        if self.cloud_calls_today < self.config.max_daily_cloud_calls:
            cloud_chain = [
                ("gemini_cloud", self.config.gemini_api_key, self.config.gemini_model),
                ("groq_cloud", self.config.groq_api_key, self.config.groq_model),
                ("openrouter_cloud", self.config.openrouter_api_key, self.config.openrouter_model),
            ]
            for provider_name, api_key, model_name in cloud_chain:
                if not api_key:
                    continue
                try:
                    if provider_name == "gemini_cloud":
                        text = await self._call_gemini(system_prompt, messages, temperature)
                    elif provider_name == "groq_cloud":
                        text = await self._call_openai_compat(
                            "https://api.groq.com/openai/v1/chat/completions",
                            api_key,
                            model_name,
                            system_prompt,
                            messages,
                            temperature,
                        )
                    else:
                        text = await self._call_openai_compat(
                            "https://openrouter.ai/api/v1/chat/completions",
                            api_key,
                            model_name,
                            system_prompt,
                            messages,
                            temperature,
                        )
                    self.cloud_calls_today += 1
                    return LLMResult(
                        content=text,
                        provider=provider_name,
                        model=model_name,
                        latency_ms=int((time.monotonic() - t0) * 1000),
                        used_fallback=tried_local or self.gaming_pause_active,
                    )
                except Exception:
                    self.fallback_events += 1
                    continue

        # 3. Clean zero-cost deterministic fallback
        return LLMResult(
            content=None,
            provider="deterministic_quant_engine",
            model="tool-grounded-v1",
            latency_ms=int((time.monotonic() - t0) * 1000),
            used_fallback=True,
        )
