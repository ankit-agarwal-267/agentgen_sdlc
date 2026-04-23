from __future__ import annotations

import json
import os
from typing import Any

from pydantic import BaseModel

from agentgen.models.http import JsonTransport, UrllibJsonTransport
from agentgen.schemas.session import ModelConfig


class OllamaModelClient:
    def __init__(self, transport: JsonTransport | None = None) -> None:
        self.transport = transport or UrllibJsonTransport()

    def generate_structured(
        self,
        model_config: ModelConfig,
        system_prompt: str,
        user_prompt: str,
        response_model: type[BaseModel],
    ) -> BaseModel:
        base_url = (
            str(model_config.extra.get("base_url"))
            if model_config.extra.get("base_url")
            else os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
        ).rstrip("/")
        schema = response_model.model_json_schema()
        prompt = (
            f"{user_prompt}\n\n"
            "Return only JSON that matches this schema exactly.\n"
            f"{json.dumps(schema, indent=2)}"
        )
        payload = {
            "model": model_config.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "format": schema,
            "options": {
                "temperature": model_config.temperature,
                "num_predict": model_config.max_tokens,
            },
        }
        result = self.transport.post_json(
            url=f"{base_url}/api/chat",
            headers={"Content-Type": "application/json"},
            payload=payload,
        )
        if result.status_code >= 400:
            raise ValueError(f"Ollama request failed with status {result.status_code}: {result.body}")
        response_payload = json.loads(result.body)
        content = response_payload.get("message", {}).get("content", "")
        if not content:
            raise ValueError(f"Ollama response did not contain message content: {response_payload}")
        return response_model.model_validate_json(content)

