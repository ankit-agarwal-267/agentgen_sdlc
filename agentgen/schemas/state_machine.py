from __future__ import annotations

from pydantic import BaseModel

from agentgen.schemas.common import StateName


class GuardEvaluation(BaseModel):
    name: str
    passed: bool
    details: str


class TransitionDecision(BaseModel):
    from_state: StateName
    to_state: StateName
    reason: str
    guard_results: list[GuardEvaluation]

