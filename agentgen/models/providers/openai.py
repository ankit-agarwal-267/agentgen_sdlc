from __future__ import annotations

import json
import os
from typing import Any

from pydantic import BaseModel

from agentgen.models.http import JsonTransport, UrllibJsonTransport
from agentgen.schemas.session import ModelConfig


class OpenAIModelClient:
    def __init__(self, transport: JsonTransport | None = None) -> None:
        self.transport = transport or UrllibJsonTransport()

    def generate_structured(
        self,
        model_config: ModelConfig,
        system_prompt: str,
        user_prompt: str,
        response_model: type[BaseModel],
    ) -> BaseModel:
        api_key = model_config.extra.get("api_key") or os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY is required for provider=openai.")

        payload = {
            "model": model_config.model,
            "input": [
                {"role": "system", "content": [{"type": "input_text", "text": system_prompt}]},
                {"role": "user", "content": [{"type": "input_text", "text": user_prompt}]},
            ],
            "max_output_tokens": model_config.max_tokens,
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": response_model.__name__,
                    "strict": True,
                    "schema": response_model.model_json_schema(),
                }
            },
        }
        if model_config.temperature:
            payload["temperature"] = model_config.temperature

        base_url = str(model_config.extra.get("base_url", "https://api.openai.com/v1")).rstrip("/")
        result = self.transport.post_json(
            url=f"{base_url}/responses",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            payload=payload,
        )
        if result.status_code >= 400:
            raise ValueError(f"OpenAI request failed with status {result.status_code}: {result.body}")
        response_payload = json.loads(result.body)
        text = self._extract_text(response_payload)
        return response_model.model_validate_json(text)

    def _extract_text(self, payload: dict[str, Any]) -> str:
        fragments: list[str] = []
        for item in payload.get("output", []):
            for content in item.get("content", []):
                if content.get("type") == "output_text" and content.get("text"):
                    fragments.append(content["text"])
        if fragments:
            return "\n".join(fragments)
        output_text = payload.get("output_text")
        if isinstance(output_text, str) and output_text.strip():
            return output_text
        raise ValueError(f"OpenAI response did not contain structured text output: {payload}")

