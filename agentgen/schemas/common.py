from __future__ import annotations

from enum import StrEnum


class AgentRole(StrEnum):
    ARCHITECT = "architect"
    ENGINEER = "engineer"
    QA = "qa"
    INFRA = "infra"


class SessionStatus(StrEnum):
    RUNNING = "running"
    PAUSED = "paused"
    DONE = "done"
    BLOCKED = "blocked"
    FAILED = "failed"


class StateName(StrEnum):
    INIT = "init"
    SPEC_PLANNING = "spec_planning"
    REPO_BOOTSTRAP = "repo_bootstrap"
    IMPLEMENTATION = "implementation"
    TESTING = "testing"
    REVIEW = "review"
    DONE = "done"
    BLOCKED = "blocked"


class ArtifactType(StrEnum):
    SPEC = "spec"
    REPO_PLAN = "repo_plan"
    IMPLEMENTATION = "implementation"
    TEST_REPORT = "test_report"
    REVIEW_REPORT = "review_report"


class ModelProvider(StrEnum):
    MOCK = "mock"
    OPENAI = "openai"
    NVIDIA = "nvidia"
    ANTHROPIC = "anthropic"
    OLLAMA = "ollama"
    LOCAL = "local"
    CUSTOM = "custom"


class AgentResultStatus(StrEnum):
    SUCCESS = "success"
    NEEDS_REVISION = "needs_revision"
    FAILED = "failed"
