from __future__ import annotations

from typing import Any

from agentgen.schemas.common import AgentRole, ModelProvider
from agentgen.schemas.session import AgentModelOverrides, ModelConfig, RuntimeConfig


def parse_agent_model_overrides(values: list[str] | None) -> AgentModelOverrides:
    overrides = AgentModelOverrides()
    for raw in values or []:
        role_part, model_part = raw.split("=", 1)
        provider_part, model_name = model_part.split(":", 1)
        role = AgentRole(role_part.strip().lower())
        overrides.set_override(
            role,
            ModelConfig(
                provider=ModelProvider(provider_part.strip().lower()),
                model=model_name.strip(),
            ),
        )
    return overrides


def build_runtime_config(
    workspace_root: str,
    provider: str,
    model: str,
    temperature: float = 0.0,
    max_tokens: int = 2000,
    max_iterations: int = 6,
    agent_model: list[str] | None = None,
    extra: dict[str, Any] | None = None,
) -> RuntimeConfig:
    return RuntimeConfig(
        workspace_root=workspace_root,
        default_model=ModelConfig(
            provider=ModelProvider(provider.lower()),
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            extra=extra or {},
        ),
        agent_models=parse_agent_model_overrides(agent_model),
        max_iterations=max_iterations,
    )


def merge_runtime_config(
    base: RuntimeConfig,
    provider: str | None = None,
    model: str | None = None,
    temperature: float | None = None,
    max_tokens: int | None = None,
    max_iterations: int | None = None,
    agent_model: list[str] | None = None,
) -> RuntimeConfig:
    merged = base.model_copy(deep=True)
    if provider is not None:
        merged.default_model.provider = ModelProvider(provider.lower())
    if model is not None:
        merged.default_model.model = model
    if temperature is not None:
        merged.default_model.temperature = temperature
    if max_tokens is not None:
        merged.default_model.max_tokens = max_tokens
    if max_iterations is not None:
        merged.max_iterations = max_iterations
    if agent_model:
        merged.agent_models = parse_agent_model_overrides(agent_model)
    return merged
