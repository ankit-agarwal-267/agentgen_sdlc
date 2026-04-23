from __future__ import annotations

from agentgen.agents.base import BaseAgent
from agentgen.schemas.artifacts import ImplementationArtifact
from agentgen.schemas.common import AgentResultStatus, AgentRole, StateName
from agentgen.schemas.messages import AgentContext, AgentResult, AgentTask


class EngineerAgent(BaseAgent):
    role = AgentRole.ENGINEER
    supported_states = {StateName.IMPLEMENTATION}

    def run(self, context: AgentContext, task: AgentTask) -> AgentResult:
        model_config = self.resolve_model_config(context)
        system_prompt, user_prompt = self.build_prompts(context, task)
        artifact = self.model_client.generate_structured(
            model_config=model_config,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=ImplementationArtifact,
        )
        return AgentResult(
            task_id=task.task_id,
            role=self.role,
            status=AgentResultStatus.SUCCESS,
            summary=artifact.summary,
            artifacts=[artifact],
        )
