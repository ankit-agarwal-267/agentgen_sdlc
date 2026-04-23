from __future__ import annotations

from agentgen.schemas.artifacts import (
    ImplementationArtifact,
    RepoStructureArtifact,
    ReviewArtifact,
    SpecificationArtifact,
    TestReportArtifact,
)
from agentgen.schemas.common import ArtifactType, StateName
from agentgen.schemas.session import ArtifactPointer, SessionSnapshot
from agentgen.schemas.state_machine import GuardEvaluation


class GuardEvaluator:
    def __init__(self, artifact_loader) -> None:
        self.artifact_loader = artifact_loader

    def for_state(self, snapshot: SessionSnapshot) -> list[GuardEvaluation]:
        if snapshot.iteration >= snapshot.runtime.max_iterations:
            return [GuardEvaluation(name="iteration_limit_not_exceeded", passed=False, details="Maximum iteration count reached")]

        if snapshot.current_state == StateName.SPEC_PLANNING:
            artifact = self._latest(snapshot.artifact_index, ArtifactType.SPEC)
            spec = self.artifact_loader(artifact) if artifact else None
            return [
                GuardEvaluation(
                    name="spec_artifact_exists",
                    passed=spec is not None,
                    details="Specification artifact present" if spec else "Missing specification",
                ),
                GuardEvaluation(
                    name="spec_has_acceptance_criteria",
                    passed=isinstance(spec, SpecificationArtifact) and bool(spec.acceptance_criteria),
                    details="Acceptance criteria present"
                    if isinstance(spec, SpecificationArtifact) and spec.acceptance_criteria
                    else "Missing acceptance criteria",
                ),
            ]

        if snapshot.current_state == StateName.REPO_BOOTSTRAP:
            artifact = self._latest(snapshot.artifact_index, ArtifactType.REPO_PLAN)
            repo = self.artifact_loader(artifact) if artifact else None
            return [
                GuardEvaluation(
                    name="repo_plan_exists",
                    passed=repo is not None,
                    details="Repository plan present" if repo else "Missing repository plan",
                ),
                GuardEvaluation(
                    name="repo_structure_written",
                    passed=isinstance(repo, RepoStructureArtifact) and bool(repo.files),
                    details="Repository scaffold declared"
                    if isinstance(repo, RepoStructureArtifact) and repo.files
                    else "Missing scaffold declaration",
                ),
            ]

        if snapshot.current_state == StateName.IMPLEMENTATION:
            artifact = self._latest(snapshot.artifact_index, ArtifactType.IMPLEMENTATION)
            implementation = self.artifact_loader(artifact) if artifact else None
            return [
                GuardEvaluation(
                    name="implementation_artifact_exists",
                    passed=implementation is not None,
                    details="Implementation artifact present" if implementation else "Missing implementation artifact",
                ),
                GuardEvaluation(
                    name="implementation_ready_for_test",
                    passed=isinstance(implementation, ImplementationArtifact) and implementation.ready_for_test,
                    details="Implementation marked ready for test"
                    if isinstance(implementation, ImplementationArtifact) and implementation.ready_for_test
                    else "Implementation not ready for test",
                ),
            ]

        if snapshot.current_state == StateName.TESTING:
            artifact = self._latest(snapshot.artifact_index, ArtifactType.TEST_REPORT)
            report = self.artifact_loader(artifact) if artifact else None
            return [
                GuardEvaluation(
                    name="test_report_exists",
                    passed=report is not None,
                    details="Test report present" if report else "Missing test report",
                ),
                GuardEvaluation(
                    name="tests_passed",
                    passed=isinstance(report, TestReportArtifact) and not report.failed,
                    details="All tests passed"
                    if isinstance(report, TestReportArtifact) and not report.failed
                    else "Tests failed",
                ),
            ]

        if snapshot.current_state == StateName.REVIEW:
            artifact = self._latest(snapshot.artifact_index, ArtifactType.REVIEW_REPORT)
            review = self.artifact_loader(artifact) if artifact else None
            return [
                GuardEvaluation(
                    name="review_artifact_exists",
                    passed=review is not None,
                    details="Review artifact present" if review else "Missing review artifact",
                ),
                GuardEvaluation(
                    name="no_blocking_issues",
                    passed=isinstance(review, ReviewArtifact) and not review.blocking_issues,
                    details="No blocking issues"
                    if isinstance(review, ReviewArtifact) and not review.blocking_issues
                    else "Blocking issues remain",
                ),
            ]

        return [GuardEvaluation(name="state_supported", passed=True, details="No guards required")]

    def _latest(self, pointers: list[ArtifactPointer], artifact_type: ArtifactType) -> ArtifactPointer | None:
        matches = [pointer for pointer in pointers if pointer.type == artifact_type]
        return matches[-1] if matches else None
