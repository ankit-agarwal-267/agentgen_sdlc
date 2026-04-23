from __future__ import annotations

from agentgen.schemas.common import AgentResultStatus, SessionStatus, StateName
from agentgen.schemas.messages import AgentResult
from agentgen.schemas.session import SessionSnapshot
from agentgen.schemas.state_machine import GuardEvaluation, TransitionDecision


class StateMachine:
    def decide(
        self,
        snapshot: SessionSnapshot,
        latest_result: AgentResult | None,
        guard_results: list[GuardEvaluation],
    ) -> TransitionDecision:
        current = snapshot.current_state

        if current == StateName.INIT:
            return TransitionDecision(from_state=current, to_state=StateName.SPEC_PLANNING, reason="Session initialized", guard_results=guard_results)

        if not all(guard.passed for guard in guard_results):
            if current == StateName.TESTING and latest_result and latest_result.status == AgentResultStatus.NEEDS_REVISION:
                return TransitionDecision(
                    from_state=current,
                    to_state=StateName.IMPLEMENTATION,
                    reason="Tests reported failures requiring another implementation cycle",
                    guard_results=guard_results,
                )
            if current == StateName.REVIEW and latest_result and latest_result.status != AgentResultStatus.FAILED:
                return TransitionDecision(
                    from_state=current,
                    to_state=StateName.IMPLEMENTATION,
                    reason="Review found issues requiring another implementation cycle",
                    guard_results=guard_results,
                )
            return TransitionDecision(from_state=current, to_state=StateName.BLOCKED, reason="Required guards failed", guard_results=guard_results)

        next_state_map = {
            StateName.SPEC_PLANNING: StateName.REPO_BOOTSTRAP,
            StateName.REPO_BOOTSTRAP: StateName.IMPLEMENTATION,
            StateName.IMPLEMENTATION: StateName.TESTING,
            StateName.TESTING: StateName.REVIEW,
            StateName.REVIEW: StateName.DONE,
        }
        next_state = next_state_map.get(current, StateName.BLOCKED)
        reason = "Workflow advanced after successful guard evaluation"
        return TransitionDecision(from_state=current, to_state=next_state, reason=reason, guard_results=guard_results)

    def derive_status(self, state: StateName) -> SessionStatus:
        if state == StateName.DONE:
            return SessionStatus.DONE
        if state == StateName.BLOCKED:
            return SessionStatus.BLOCKED
        return SessionStatus.RUNNING

