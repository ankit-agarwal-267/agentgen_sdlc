from __future__ import annotations

from agentgen.models.base import ModelClient
from agentgen.models.providers.mock import MockModelClient
from agentgen.models.providers.nvidia import NVIDIAModelClient
from agentgen.models.providers.ollama import OllamaModelClient
from agentgen.models.providers.openai import OpenAIModelClient
from agentgen.schemas.common import AgentRole, ModelProvider
from agentgen.schemas.session import ModelConfig, RuntimeConfig


class ModelRouter:
    def __init__(self) -> None:
        self._clients: dict[ModelProvider, ModelClient] = {
            ModelProvider.MOCK: MockModelClient(),
            ModelProvider.OPENAI: OpenAIModelClient(),
            ModelProvider.NVIDIA: NVIDIAModelClient(),
            ModelProvider.OLLAMA: OllamaModelClient(),
            ModelProvider.LOCAL: OllamaModelClient(),
        }

    def resolve_config(self, runtime: RuntimeConfig, role: AgentRole) -> ModelConfig:
        return runtime.agent_models.get_override(role) or runtime.default_model

    def resolve_client(self, model_config: ModelConfig) -> ModelClient:
        if model_config.provider not in self._clients:
            raise ValueError(
                f"Provider '{model_config.provider}' is not registered. "
                "Use mock, openai, nvidia, ollama, or local."
            )
        return self._clients[model_config.provider]
