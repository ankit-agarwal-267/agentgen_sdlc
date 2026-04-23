from __future__ import annotations

from datetime import datetime, UTC
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from agentgen.schemas.common import AgentRole, ArtifactType, ModelProvider, SessionStatus, StateName


def utc_now() -> datetime:
    return datetime.now(UTC)


class ProjectBrief(BaseModel):
    title: str
    description: str
    constraints: list[str] = Field(default_factory=list)
    success_criteria: list[str] = Field(default_factory=list)

    @classmethod
    def from_description(cls, description: str) -> "ProjectBrief":
        first_line = description.strip().splitlines()[0] if description.strip() else "Untitled project"
        title = first_line[:80]
        return cls(
            title=title,
            description=description.strip(),
            constraints=["Remain domain-agnostic", "Use iterative delivery through deterministic states"],
            success_criteria=["Produce runnable project scaffold", "Produce tests and review artifacts"],
        )


class ModelConfig(BaseModel):
    provider: ModelProvider
    model: str
    temperature: float = 0.0
    max_tokens: int = 2000
    extra: dict[str, Any] = Field(default_factory=dict)


class AgentModelOverrides(BaseModel):
    architect: ModelConfig | None = None
    engineer: ModelConfig | None = None
    qa: ModelConfig | None = None
    infra: ModelConfig | None = None

    def set_override(self, role: AgentRole, config: ModelConfig) -> None:
        setattr(self, role.value, config)

    def get_override(self, role: AgentRole) -> ModelConfig | None:
        return getattr(self, role.value)


class RuntimeConfig(BaseModel):
    default_model: ModelConfig
    agent_models: AgentModelOverrides = Field(default_factory=AgentModelOverrides)
    max_iterations: int = 6
    workspace_root: str


class ArtifactPointer(BaseModel):
    artifact_id: str
    type: ArtifactType
    path: str


class SessionTimestamps(BaseModel):
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class SessionSnapshot(BaseModel):
    session_id: str = Field(default_factory=lambda: f"sess_{uuid4().hex[:10]}")
    status: SessionStatus = SessionStatus.RUNNING
    current_state: StateName = StateName.INIT
    iteration: int = 0
    project: ProjectBrief
    runtime: RuntimeConfig
    artifact_index: list[ArtifactPointer] = Field(default_factory=list)
    last_error: str | None = None
    timestamps: SessionTimestamps = Field(default_factory=SessionTimestamps)

    def touch(self) -> None:
        self.timestamps.updated_at = utc_now()


class EventRecord(BaseModel):
    timestamp: datetime = Field(default_factory=utc_now)
    state: StateName
    actor: str
    event_type: str
    payload_ref: str | None = None
    message: str


class ProjectMemoryEntry(BaseModel):
    timestamp: datetime = Field(default_factory=utc_now)
    kind: str
    state: StateName | None = None
    actor: str
    summary: str
    details: dict[str, Any] = Field(default_factory=dict)


class ProjectMemory(BaseModel):
    session_id: str
    project_title: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    entries: list[ProjectMemoryEntry] = Field(default_factory=list)

    def append(self, entry: ProjectMemoryEntry) -> None:
        self.entries.append(entry)
        self.updated_at = utc_now()
