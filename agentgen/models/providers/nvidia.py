from __future__ import annotations

import json
import os
import re

from pydantic import BaseModel

from agentgen.models.http import JsonTransport, UrllibJsonTransport
from agentgen.schemas.session import ModelConfig


class NVIDIAModelClient:
    """OpenAI-compatible chat-completions adapter for NVIDIA hosted endpoints."""

    DEFAULT_TIMEOUT_SECONDS = 180.0

    def __init__(self, transport: JsonTransport | None = None) -> None:
        self.transport = transport or UrllibJsonTransport()

    def generate_structured(
        self,
        model_config: ModelConfig,
        system_prompt: str,
        user_prompt: str,
        response_model: type[BaseModel],
    ) -> BaseModel:
        api_key = model_config.extra.get("api_key") or os.getenv("NVIDIA_API_KEY")
        if not api_key:
            raise ValueError("NVIDIA_API_KEY is required for provider=nvidia.")

        schema = response_model.model_json_schema()
        completion_prompt = (
            f"{user_prompt}\n\n"
            "Return only valid JSON matching this schema exactly.\n"
            f"{json.dumps(schema, indent=2)}"
        )
        payload = {
            "model": model_config.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": completion_prompt},
            ],
            "max_tokens": model_config.max_tokens,
            "temperature": model_config.temperature,
            "stream": False,
            "seed": int(model_config.extra.get("seed", 0)),
        }

        base_url = str(model_config.extra.get("base_url", "https://integrate.api.nvidia.com/v1")).rstrip("/")
        timeout = float(model_config.extra.get("request_timeout", self.DEFAULT_TIMEOUT_SECONDS))
        result = self.transport.post_json(
            url=f"{base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            payload=payload,
            timeout=timeout,
        )
        if result.status_code >= 400:
            raise ValueError(f"NVIDIA request failed with status {result.status_code}: {result.body}")
        response_payload = json.loads(result.body)
        content = response_payload.get("choices", [{}])[0].get("message", {}).get("content", "")
        if not content:
            raise ValueError(f"NVIDIA response did not contain message content: {response_payload}")
        return response_model.model_validate_json(self._normalize_json_payload(content))

    def _normalize_json_payload(self, content: str) -> str:
        stripped = content.strip()
        if stripped.startswith("```"):
            stripped = re.sub(r"^```(?:json)?\s*", "", stripped)
            stripped = re.sub(r"\s*```$", "", stripped)
            stripped = stripped.strip()

        if stripped and stripped[0] != "{":
            start = stripped.find("{")
            end = stripped.rfind("}")
            if start != -1 and end != -1 and end > start:
                stripped = stripped[start : end + 1]

        return stripped
