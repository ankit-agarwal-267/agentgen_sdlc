from __future__ import annotations

from agentgen.agents.base import BaseAgent
from agentgen.schemas.common import AgentRole, StateName


class AgentRegistry:
    def __init__(self) -> None:
        self._by_role: dict[AgentRole, BaseAgent] = {}
        self._by_state: dict[StateName, AgentRole] = {
            StateName.SPEC_PLANNING: AgentRole.ARCHITECT,
            StateName.REPO_BOOTSTRAP: AgentRole.INFRA,
            StateName.IMPLEMENTATION: AgentRole.ENGINEER,
            StateName.TESTING: AgentRole.QA,
            StateName.REVIEW: AgentRole.ARCHITECT,
        }

    def register(self, agent: BaseAgent) -> None:
        self._by_role[agent.role] = agent

    def get_for_role(self, role: AgentRole) -> BaseAgent:
        return self._by_role[role]

    def get_for_state(self, state: StateName) -> BaseAgent:
        role = self._by_state[state]
        return self.get_for_role(role)

    def role_for_state(self, state: StateName) -> AgentRole:
        return self._by_state[state]

