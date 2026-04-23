from __future__ import annotations

from abc import ABC, abstractmethod

from agentgen.models.base import ModelClient
from agentgen.prompts.templates import build_prompts
from agentgen.schemas.messages import AgentContext, AgentResult, AgentTask
from agentgen.schemas.session import ModelConfig


class BaseAgent(ABC):
    role: object
    supported_states: set[object]

    def __init__(self, model_client: ModelClient) -> None:
        self.model_client = model_client

    def resolve_model_config(self, context: AgentContext) -> ModelConfig:
        return context.runtime.agent_models.get_override(self.role) or context.runtime.default_model

    def build_prompts(self, context: AgentContext, task: AgentTask) -> tuple[str, str]:
        return build_prompts(context, task)

    @abstractmethod
    def run(self, context: AgentContext, task: AgentTask) -> AgentResult:
        raise NotImplementedError
