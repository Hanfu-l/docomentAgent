from __future__ import annotations

import json
from typing import Any, Optional

import httpx


class SiliconFlowError(Exception):
    pass


class SiliconFlowClient:
    def __init__(self, base_url: str, api_key: str) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key

    async def chat_completion(
        self,
        model: str,
        messages: list[dict[str, Any]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        timeout_s: float = 60.0,
    ) -> tuple[str, dict[str, Any]]:
        url = f"{self._base_url}/chat/completions"
        headers = {"Authorization": f"Bearer {self._api_key}", "Content-Type": "application/json"}
        payload: dict[str, Any] = {"model": model, "messages": messages, "stream": False}
        if temperature is not None:
            payload["temperature"] = temperature
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens

        async with httpx.AsyncClient(timeout=timeout_s) as client:
            resp = await client.post(url, headers=headers, json=payload)
        if resp.status_code >= 400:
            raise SiliconFlowError(f"Provider error: {resp.status_code} {resp.text}")
        data = resp.json()
        content = (((data.get("choices") or [{}])[0].get("message") or {}).get("content")) or ""
        usage = data.get("usage") or {}
        return content, usage


def parse_params(default_params_json: str, overrides_json: str) -> dict[str, Any]:
    base = json.loads(default_params_json or "{}")
    overrides = json.loads(overrides_json or "{}")
    if not isinstance(base, dict):
        base = {}
    if not isinstance(overrides, dict):
        overrides = {}
    merged = {**base, **overrides}
    return merged
