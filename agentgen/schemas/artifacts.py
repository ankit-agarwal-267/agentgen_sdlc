from __future__ import annotations

from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

from agentgen.schemas.common import AgentRole, ArtifactType, StateName


class PlannedFile(BaseModel):
    path: str
    purpose: str


class GeneratedFile(BaseModel):
    path: str
    content: str
    executable: bool = False


class BaseArtifact(BaseModel):
    artifact_id: str = Field(default_factory=lambda: uuid4().hex)
    type: ArtifactType
    version: int = 1
    created_by: AgentRole
    state: StateName
    summary: str


class SpecificationArtifact(BaseArtifact):
    type: Literal[ArtifactType.SPEC] = ArtifactType.SPEC
    requirements: list[str]
    assumptions: list[str]
    milestones: list[str]
    acceptance_criteria: list[str]


class RepoStructureArtifact(BaseArtifact):
    type: Literal[ArtifactType.REPO_PLAN] = ArtifactType.REPO_PLAN
    directories: list[str]
    files: list[str]
    rationale: list[str]
    file_specs: list[PlannedFile] = Field(default_factory=list)
    test_commands: list[str] = Field(default_factory=list)
    run_commands: list[str] = Field(default_factory=list)


class ImplementationArtifact(BaseArtifact):
    type: Literal[ArtifactType.IMPLEMENTATION] = ArtifactType.IMPLEMENTATION
    changed_files: list[str]
    tasks_completed: list[str]
    remaining_work: list[str]
    ready_for_test: bool = True
    generated_files: list[GeneratedFile] = Field(default_factory=list)


class TestFailure(BaseModel):
    test_name: str
    message: str


class TestReportArtifact(BaseArtifact):
    type: Literal[ArtifactType.TEST_REPORT] = ArtifactType.TEST_REPORT
    test_commands: list[str]
    passed: list[str]
    failed: list[TestFailure]
    output_summary: str


class ReviewArtifact(BaseArtifact):
    type: Literal[ArtifactType.REVIEW_REPORT] = ArtifactType.REVIEW_REPORT
    findings: list[str]
    blocking_issues: list[str]
    recommended_next_state: StateName


Artifact = (
    SpecificationArtifact
    | RepoStructureArtifact
    | ImplementationArtifact
    | TestReportArtifact
    | ReviewArtifact
)
