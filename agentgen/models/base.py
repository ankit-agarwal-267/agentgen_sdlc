from __future__ import annotations

from typing import Protocol

from pydantic import BaseModel

from agentgen.schemas.session import ModelConfig


class ModelClient(Protocol):
    def generate_structured(
        self,
        model_config: ModelConfig,
        system_prompt: str,
        user_prompt: str,
        response_model: type[BaseModel],
    ) -> BaseModel:
        ...

