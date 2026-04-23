from __future__ import annotations

from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from agentgen.schemas.artifacts import Artifact
from agentgen.schemas.common import AgentResultStatus, AgentRole, StateName
from agentgen.schemas.session import ArtifactPointer, ProjectBrief, RuntimeConfig


class AgentContext(BaseModel):
    session_id: str
    state: StateName
    project: ProjectBrief
    runtime: RuntimeConfig
    available_artifacts: list[ArtifactPointer]
    resolved_artifacts: list[Artifact] = Field(default_factory=list)
    working_directory: str
    agent_memory: dict[str, Any] = Field(default_factory=dict)


class AgentTask(BaseModel):
    task_id: str = Field(default_factory=lambda: uuid4().hex)
    role: AgentRole
    goal: str
    instructions: list[str] = Field(default_factory=list)
    inputs: dict[str, Any] = Field(default_factory=dict)


class AgentResult(BaseModel):
    task_id: str
    role: AgentRole
    status: AgentResultStatus
    summary: str
    artifacts: list[Artifact] = Field(default_factory=list)
    next_actions: list[str] = Field(default_factory=list)
    diagnostics: dict[str, Any] = Field(default_factory=dict)
