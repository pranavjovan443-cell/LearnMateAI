"""Configurable LLM Model Abstraction Layer.

Supports:
- OpenAI (fast + reasoning tiers, vision images, streaming)
- Google Gemini (fast + reasoning tiers, vision images, streaming)
- OpenAI-compatible custom endpoint / Ollama (CUSTOM_LLM_BASE_URL)
- Automatic provider fallback chain, exponential-backoff retries, timeouts,
  context-window trimming, and per-call token/latency telemetry.

Never fakes model inference: when no external API key / endpoint is configured,
reports `llm_configured=False` transparently.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Iterator, List, Optional

import httpx

from app.core.config import settings

logger = logging.getLogger("ai.model_client")


@dataclass
class LLMUsage:
    provider: str = "local_engine"
    model: str = "none"
    tier: str = "fast"
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    latency_ms: float = 0.0
    retries: int = 0
    fallback_used: bool = False


@dataclass
class LLMResponse:
    ok: bool
    text: str = ""
    parsed_json: Optional[Dict[str, Any]] = None
    usage: LLMUsage = field(default_factory=LLMUsage)
    error: Optional[str] = None


class TokenTracker:
    """Thread-safe in-memory telemetry tracker exposed via GET /api/ai/models."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.calls: int = 0
        self.prompt_tokens: int = 0
        self.completion_tokens: int = 0
        self.failures: int = 0
        self.last_provider: str = "local_engine"
        self.last_model: str = "none"

    def record(self, usage: LLMUsage, ok: bool) -> None:
        with self._lock:
            self.calls += 1
            self.prompt_tokens += usage.prompt_tokens
            self.completion_tokens += usage.completion_tokens
            if not ok:
                self.failures += 1
            self.last_provider = usage.provider
            self.last_model = usage.model

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "total_calls": self.calls,
                "prompt_tokens": self.prompt_tokens,
                "completion_tokens": self.completion_tokens,
                "total_tokens": self.prompt_tokens + self.completion_tokens,
                "failures": self.failures,
                "last_provider": self.last_provider,
                "last_model": self.last_model,
            }


token_tracker = TokenTracker()


def _estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4) if text else 0


def configured_providers() -> List[Dict[str, Any]]:
    """Returns ordered list of configured live LLM providers."""
    providers: List[Dict[str, Any]] = []
    has_openai = bool(settings.OPENAI_API_KEY and len(settings.OPENAI_API_KEY.strip()) > 10)
    has_gemini = bool(settings.GEMINI_API_KEY and len(settings.GEMINI_API_KEY.strip()) > 10)
    has_custom = bool(settings.CUSTOM_LLM_BASE_URL and settings.CUSTOM_LLM_BASE_URL.strip().startswith("http"))

    pref = (settings.AI_PROVIDER or "auto").lower().strip()
    catalog = {
        "openai": {
            "provider": "openai",
            "configured": has_openai,
            "fast_model": settings.AI_MODEL,
            "reasoning_model": settings.AI_REASONING_MODEL,
            "supports_vision": True,
            "supports_streaming": True,
        },
        "gemini": {
            "provider": "gemini",
            "configured": has_gemini,
            "fast_model": settings.GEMINI_MODEL,
            "reasoning_model": settings.GEMINI_REASONING_MODEL,
            "supports_vision": True,
            "supports_streaming": True,
        },
        "custom": {
            "provider": "custom",
            "configured": has_custom,
            "fast_model": settings.CUSTOM_LLM_MODEL,
            "reasoning_model": settings.CUSTOM_LLM_MODEL,
            "supports_vision": False,
            "supports_streaming": True,
        },
    }

    order = [pref] + [k for k in ("openai", "gemini", "custom") if k != pref] if pref in catalog else ["openai", "gemini", "custom"]
    for name in order:
        if catalog[name]["configured"]:
            providers.append(catalog[name])
    return providers


def model_status_summary() -> Dict[str, Any]:
    active = configured_providers()
    primary = active[0] if active else None
    return {
        "llm_configured": bool(primary),
        "provider": primary["provider"] if primary else "local_engine",
        "model": primary["fast_model"] if primary else "structured-local-rag-v3",
        "reasoning_model": primary["reasoning_model"] if primary else "structured-local-rag-v3",
        "available_providers": active,
        "fallback_chain": [p["provider"] for p in active] + ["local_engine"],
        "context_window_messages": settings.AI_CONTEXT_WINDOW_MSGS,
        "timeout_seconds": settings.AI_TIMEOUT_SECONDS,
        "max_retries": settings.AI_MAX_RETRIES,
        "telemetry": token_tracker.snapshot(),
    }


def trim_history(history: Optional[List[Dict[str, str]]], max_messages: Optional[int] = None, max_chars: int = 12000) -> List[Dict[str, str]]:
    """Keeps the most recent messages (including prior code snippets!) within budget."""
    if not history:
        return []
    limit = max_messages or settings.AI_CONTEXT_WINDOW_MSGS
    window = list(history[-limit:])
    selected: List[Dict[str, str]] = []
    used = 0
    for msg in reversed(window):
        content = (msg.get("content") or "")[:2000]
        code = msg.get("code_snippet")
        if code and "```" not in content:
            numbered = "\n".join(f"{i+1}: {ln}" for i, ln in enumerate(str(code).splitlines()[:120]))
            content = f"{content}\n\n[Previous Code]\n```\n{numbered}\n```"
        if used + len(content) > max_chars and selected:
            break
        selected.append({"sender": msg.get("sender", "user"), "content": content})
        used += len(content)
    selected.reverse()
    return selected


def _try_parse_json(text: str) -> Optional[Dict[str, Any]]:
    raw = (text or "").strip()
    if not raw:
        return None
    try:
        return json.loads(raw)
    except Exception:
        pass
    # Strip markdown ```json ... ``` fences if model wrapped output
    if raw.startswith("```"):
        stripped = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        try:
            return json.loads(stripped)
        except Exception:
            pass
    start, end = raw.find("{"), raw.rfind("}")
    if start != -1 and end > start:
        try:
            return json.loads(raw[start : end + 1])
        except Exception:
            pass
    return None


class ModelClient:
    """Unified provider-agnostic LLM client with retries, tier routing, and fallback."""

    def __init__(self) -> None:
        self.timeout = settings.AI_TIMEOUT_SECONDS
        self.max_retries = max(0, settings.AI_MAX_RETRIES)

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        history: Optional[List[Dict[str, str]]] = None,
        tier: str = "fast",
        json_mode: bool = True,
        temperature: float = 0.25,
        image_base64: Optional[str] = None,
        image_mime: str = "image/png",
    ) -> LLMResponse:
        providers = configured_providers()
        if not providers:
            return LLMResponse(
                ok=False,
                error="No live LLM API key configured (OPENAI_API_KEY, GEMINI_API_KEY, or CUSTOM_LLM_BASE_URL).",
                usage=LLMUsage(provider="local_engine", model="none", tier=tier),
            )

        trimmed = trim_history(history)
        last_err = ""
        for idx, prov in enumerate(providers):
            if image_base64 and not prov.get("supports_vision"):
                continue
            model = prov["reasoning_model"] if tier == "reasoning" else prov["fast_model"]
            resp = self._call_with_retries(
                provider=prov["provider"],
                model=model,
                tier=tier,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                history=trimmed,
                json_mode=json_mode,
                temperature=temperature,
                image_base64=image_base64,
                image_mime=image_mime,
            )
            resp.usage.fallback_used = idx > 0
            token_tracker.record(resp.usage, resp.ok)
            if resp.ok:
                return resp
            last_err = resp.error or "Unknown provider error"
            logger.warning("Provider %s (%s) failed, trying fallback: %s", prov["provider"], model, last_err)

        return LLMResponse(
            ok=False,
            error=last_err or "All configured LLM providers failed.",
            usage=LLMUsage(provider="local_engine", model="none", tier=tier),
        )

    def stream_text(
        self,
        system_prompt: str,
        user_prompt: str,
        history: Optional[List[Dict[str, str]]] = None,
        tier: str = "fast",
    ) -> Iterator[str]:
        """Streams token chunks when a live provider is available; falls back to single chunk."""
        providers = configured_providers()
        if providers and providers[0]["provider"] in ("openai", "custom"):
            prov = providers[0]
            model = prov["reasoning_model"] if tier == "reasoning" else prov["fast_model"]
            base = (settings.CUSTOM_LLM_BASE_URL or "https://api.openai.com/v1").rstrip("/")
            key = settings.CUSTOM_LLM_API_KEY if prov["provider"] == "custom" else settings.OPENAI_API_KEY
            messages = [{"role": "system", "content": system_prompt}]
            for h in trim_history(history):
                messages.append({"role": "assistant" if h["sender"] == "assistant" else "user", "content": h["content"]})
            messages.append({"role": "user", "content": user_prompt})
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    with client.stream(
                        "POST",
                        f"{base}/chat/completions",
                        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                        json={"model": model, "messages": messages, "stream": True},
                    ) as stream:
                        stream.raise_for_status()
                        for line in stream.iter_lines():
                            if not line.startswith("data:"):
                                continue
                            payload = line[5:].strip()
                            if payload == "[DONE]":
                                break
                            try:
                                delta = json.loads(payload)["choices"][0]["delta"].get("content", "")
                                if delta:
                                    yield delta
                            except Exception:
                                continue
                return
            except Exception as exc:
                logger.warning("Streaming failed (%s); falling back to buffered call.", exc)

        buffered = self.generate(system_prompt, user_prompt, history=history, tier=tier, json_mode=False)
        if buffered.ok and buffered.text:
            for i in range(0, len(buffered.text), 48):
                yield buffered.text[i : i + 48]

    def _call_with_retries(
        self,
        provider: str,
        model: str,
        tier: str,
        system_prompt: str,
        user_prompt: str,
        history: List[Dict[str, str]],
        json_mode: bool,
        temperature: float,
        image_base64: Optional[str],
        image_mime: str,
    ) -> LLMResponse:
        attempt = 0
        last_error = ""
        while attempt <= self.max_retries:
            t0 = time.perf_counter()
            try:
                if provider in ("openai", "custom"):
                    resp = self._invoke_openai_compatible(
                        provider, model, system_prompt, user_prompt, history, json_mode, temperature, image_base64, image_mime
                    )
                elif provider == "gemini":
                    resp = self._invoke_gemini(
                        model, system_prompt, user_prompt, history, json_mode, temperature, image_base64, image_mime
                    )
                else:
                    return LLMResponse(ok=False, error=f"Unsupported provider '{provider}'")

                resp.usage.tier = tier
                resp.usage.latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
                resp.usage.retries = attempt
                return resp
            except httpx.HTTPStatusError as exc:
                code = exc.response.status_code
                last_error = f"HTTP {code}: {exc.response.text[:240]}"
                if code in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                    time.sleep(0.5 * (2 ** attempt))
                    attempt += 1
                    continue
                break
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                if attempt < self.max_retries:
                    time.sleep(0.5 * (2 ** attempt))
                    attempt += 1
                    continue
                break
            except Exception as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                break

        return LLMResponse(
            ok=False,
            error=last_error,
            usage=LLMUsage(provider=provider, model=model, tier=tier, retries=attempt),
        )

    def _invoke_openai_compatible(
        self,
        provider: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
        history: List[Dict[str, str]],
        json_mode: bool,
        temperature: float,
        image_base64: Optional[str],
        image_mime: str,
    ) -> LLMResponse:
        base = (settings.CUSTOM_LLM_BASE_URL or "https://api.openai.com/v1").rstrip("/")
        api_key = settings.CUSTOM_LLM_API_KEY if provider == "custom" else settings.OPENAI_API_KEY
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        messages: List[Dict[str, Any]] = [{"role": "system", "content": system_prompt}]
        for h in history:
            messages.append({"role": "assistant" if h["sender"] == "assistant" else "user", "content": h["content"]})

        if image_base64:
            messages.append({
                "role": "user",
                "content": [
                    {"type": "text", "text": user_prompt},
                    {"type": "image_url", "image_url": {"url": f"data:{image_mime};base64,{image_base64}"}},
                ],
            })
        else:
            messages.append({"role": "user", "content": user_prompt})

        body: Dict[str, Any] = {"model": model, "messages": messages, "temperature": temperature}
        if json_mode:
            body["response_format"] = {"type": "json_object"}

        with httpx.Client(timeout=self.timeout) as client:
            r = client.post(f"{base}/chat/completions", headers=headers, json=body)
            r.raise_for_status()
            data = r.json()

        text = data["choices"][0]["message"]["content"] or ""
        usage_raw = data.get("usage") or {}
        pt = int(usage_raw.get("prompt_tokens") or _estimate_tokens(system_prompt + user_prompt))
        ct = int(usage_raw.get("completion_tokens") or _estimate_tokens(text))
        return LLMResponse(
            ok=True,
            text=text,
            parsed_json=_try_parse_json(text) if json_mode else None,
            usage=LLMUsage(provider=provider, model=model, prompt_tokens=pt, completion_tokens=ct, total_tokens=pt + ct),
        )

    def _invoke_gemini(
        self,
        model: str,
        system_prompt: str,
        user_prompt: str,
        history: List[Dict[str, str]],
        json_mode: bool,
        temperature: float,
        image_base64: Optional[str],
        image_mime: str,
    ) -> LLMResponse:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        headers = {"x-goog-api-key": settings.GEMINI_API_KEY, "Content-Type": "application/json"}
        contents: List[Dict[str, Any]] = []
        for h in history:
            contents.append({
                "role": "model" if h["sender"] == "assistant" else "user",
                "parts": [{"text": h["content"]}],
            })
        user_parts: List[Dict[str, Any]] = [{"text": user_prompt}]
        if image_base64:
            user_parts.append({"inline_data": {"mime_type": image_mime, "data": image_base64}})
        contents.append({"role": "user", "parts": user_parts})

        gen_cfg: Dict[str, Any] = {"temperature": temperature}
        if json_mode:
            gen_cfg["responseMimeType"] = "application/json"

        payload: Dict[str, Any] = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
            "generationConfig": gen_cfg,
        }
        with httpx.Client(timeout=self.timeout) as client:
            r = client.post(url, headers=headers, json=payload)
            r.raise_for_status()
            data = r.json()

        text = data["candidates"][0]["content"]["parts"][0]["text"] or ""
        meta = data.get("usageMetadata") or {}
        pt = int(meta.get("promptTokenCount") or _estimate_tokens(system_prompt + user_prompt))
        ct = int(meta.get("candidatesTokenCount") or _estimate_tokens(text))
        return LLMResponse(
            ok=True,
            text=text,
            parsed_json=_try_parse_json(text) if json_mode else None,
            usage=LLMUsage(provider="gemini", model=model, prompt_tokens=pt, completion_tokens=ct, total_tokens=pt + ct),
        )


def verify_provider_connectivity(provider: Optional[str] = None) -> Dict[str, Any]:
    """Actively verifies HTTP connectivity & API key validity before declaring a provider active."""
    providers = configured_providers()
    if provider:
        providers = [p for p in providers if p["provider"] == provider.lower()]
    if not providers:
        return {
            "verified": False,
            "provider": provider or "none",
            "status": "no_api_key_configured",
            "detail": "Set OPENAI_API_KEY, GEMINI_API_KEY, or CUSTOM_LLM_BASE_URL in backend/.env.",
        }

    results = []
    for prov in providers:
        name = prov["provider"]
        t0 = time.perf_counter()
        try:
            with httpx.Client(timeout=8.0) as client:
                if name == "openai":
                    r = client.get(
                        "https://api.openai.com/v1/models",
                        headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                    )
                    ok = r.status_code == 200
                    detail = "Connected and authenticated." if ok else f"HTTP {r.status_code}: {r.text[:160]}"
                elif name == "gemini":
                    r = client.get(
                        "https://generativelanguage.googleapis.com/v1beta/models",
                        headers={"x-goog-api-key": settings.GEMINI_API_KEY},
                    )
                    ok = r.status_code == 200
                    detail = "Connected and authenticated." if ok else f"HTTP {r.status_code}: {r.text[:160]}"
                else:
                    base = (settings.CUSTOM_LLM_BASE_URL or "").rstrip("/")
                    hdrs = {"Authorization": f"Bearer {settings.CUSTOM_LLM_API_KEY}"} if settings.CUSTOM_LLM_API_KEY else {}
                    r = client.get(f"{base}/models", headers=hdrs)
                    ok = r.status_code == 200
                    detail = "Custom endpoint reachable." if ok else f"HTTP {r.status_code}: {r.text[:160]}"
            results.append({
                "provider": name,
                "model": prov["fast_model"],
                "verified": ok,
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "detail": detail,
            })
        except Exception as exc:
            results.append({
                "provider": name,
                "model": prov["fast_model"],
                "verified": False,
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "detail": f"{type(exc).__name__}: {exc}",
            })
    any_ok = any(x["verified"] for x in results)
    active = next((x for x in results if x["verified"]), results[0])
    return {
        "verified": any_ok,
        "active_provider": active["provider"] if any_ok else "local_engine",
        "status": "verified" if any_ok else "verification_failed",
        "providers": results,
    }


model_client = ModelClient()
