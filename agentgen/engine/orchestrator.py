from __future__ import annotations

from pathlib import Path

from agentgen.agents.architect import ArchitectAgent
from agentgen.agents.engineer import EngineerAgent
from agentgen.agents.infra import InfraAgent
from agentgen.agents.qa import QAAgent
from agentgen.agents.registry import AgentRegistry
from agentgen.engine.guards import GuardEvaluator
from agentgen.engine.session import SessionStore
from agentgen.engine.state_machine import StateMachine
from agentgen.models.router import ModelRouter
from agentgen.runtime.commands import CommandRunner
from agentgen.runtime.workspace import WorkspaceManager
from agentgen.schemas.artifacts import ImplementationArtifact, RepoStructureArtifact, TestReportArtifact
from agentgen.schemas.common import AgentRole, SessionStatus, StateName
from agentgen.schemas.messages import AgentContext, AgentTask
from agentgen.schemas.session import EventRecord, ProjectBrief, ProjectMemoryEntry, RuntimeConfig, SessionSnapshot


class Orchestrator:
    def __init__(self, base_dir: Path) -> None:
        self.base_dir = Path(base_dir)
        self.store = SessionStore(self.base_dir)
        self.workspace = WorkspaceManager(self.base_dir)
        self.state_machine = StateMachine()
        self.model_router = ModelRouter()
        self.command_runner = CommandRunner()

    def create(self, project: ProjectBrief, runtime: RuntimeConfig) -> SessionSnapshot:
        snapshot = SessionSnapshot(project=project, runtime=runtime)
        paths = self.workspace.prepare_session_paths(snapshot.session_id)
        self.workspace.initialize_project_memory(paths["repo_dir"], snapshot.session_id, snapshot.project.title)
        self.store.save_snapshot(snapshot)
        self.store.append_event(
            snapshot.session_id,
            EventRecord(state=snapshot.current_state, actor="orchestrator", event_type="session_created", message="Session created"),
        )
        self._append_project_memory(
            repo_dir=paths["repo_dir"],
            snapshot=snapshot,
            kind="session_created",
            actor="orchestrator",
            summary="Session created for generated project",
            details={"workspace_root": snapshot.runtime.workspace_root},
        )
        return self._run_until_terminal(snapshot.session_id)

    def resume(self, session_id: str, runtime_override: RuntimeConfig | None = None) -> SessionSnapshot:
        snapshot = self.store.load_snapshot(session_id)
        if runtime_override is not None:
            snapshot.runtime = runtime_override.model_copy(update={"workspace_root": snapshot.runtime.workspace_root})
            self.store.save_snapshot(snapshot)
        return self._run_until_terminal(session_id)

    def status(self, session_id: str) -> SessionSnapshot:
        return self.store.load_snapshot(session_id)

    def step(self, session_id: str) -> SessionSnapshot:
        snapshot = self.store.load_snapshot(session_id)
        paths = self.workspace.prepare_session_paths(snapshot.session_id)

        if snapshot.current_state == StateName.INIT:
            decision = self.state_machine.decide(snapshot, latest_result=None, guard_results=[])
            snapshot.current_state = decision.to_state
            snapshot.status = self.state_machine.derive_status(snapshot.current_state)
            self.store.append_event(
                snapshot.session_id,
                EventRecord(state=decision.from_state, actor="orchestrator", event_type="transition_applied", message=decision.reason),
            )
            self._append_project_memory(
                repo_dir=paths["repo_dir"],
                snapshot=snapshot,
                kind="transition",
                actor="orchestrator",
                summary=decision.reason,
                details={"from_state": decision.from_state.value, "to_state": decision.to_state.value},
            )
            self.store.save_snapshot(snapshot)
            return snapshot

        registry = self._build_registry(snapshot.runtime)
        agent = registry.get_for_state(snapshot.current_state)
        role = registry.role_for_state(snapshot.current_state)
        resolved_artifacts = [self.store.load_artifact(pointer) for pointer in snapshot.artifact_index]
        context = AgentContext(
            session_id=snapshot.session_id,
            state=snapshot.current_state,
            project=snapshot.project,
            runtime=snapshot.runtime,
            available_artifacts=snapshot.artifact_index,
            resolved_artifacts=resolved_artifacts,
            working_directory=str(paths["repo_dir"]),
            agent_memory=self.store.load_agent_memory(snapshot.session_id, role.value),
        )
        task = AgentTask(
            role=role,
            goal=f"Complete workflow state {snapshot.current_state.value}",
            instructions=[f"Operate deterministically as the {role.value} agent."],
        )
        try:
            result = agent.run(context, task)
        except Exception as exc:
            snapshot.current_state = StateName.BLOCKED
            snapshot.status = SessionStatus.BLOCKED
            snapshot.last_error = str(exc)
            self.store.append_event(
                snapshot.session_id,
                EventRecord(state=context.state, actor=role.value, event_type="agent_failed", message=str(exc)),
            )
            self._append_project_memory(
                repo_dir=paths["repo_dir"],
                snapshot=snapshot,
                kind="agent_failed",
                actor=role.value,
                summary=str(exc),
                details={"state": context.state.value},
            )
            self.store.save_snapshot(snapshot)
            return snapshot
        self.store.append_event(
            snapshot.session_id,
            EventRecord(state=snapshot.current_state, actor=role.value, event_type="agent_dispatched", message=result.summary),
        )
        self._append_project_memory(
            repo_dir=paths["repo_dir"],
            snapshot=snapshot,
            kind="agent_result",
            actor=role.value,
            summary=result.summary,
            details={"state": snapshot.current_state.value, "status": result.status.value},
        )
        for artifact in result.artifacts:
            pointer = self.store.save_artifact(snapshot.session_id, artifact)
            snapshot.artifact_index.append(pointer)
            self.store.append_event(
                snapshot.session_id,
                EventRecord(state=snapshot.current_state, actor=role.value, event_type="artifact_persisted", payload_ref=pointer.path, message=artifact.summary),
            )
            self._append_project_memory(
                repo_dir=paths["repo_dir"],
                snapshot=snapshot,
                kind="artifact_persisted",
                actor=role.value,
                summary=artifact.summary,
                details={"artifact_type": artifact.type.value, "artifact_path": pointer.path},
            )
        self.store.save_agent_memory(
            snapshot.session_id,
            role.value,
            {"last_summary": result.summary, "next_actions": result.next_actions, "status": result.status.value},
        )

        if snapshot.current_state == StateName.REPO_BOOTSTRAP:
            repo_plan = next((artifact for artifact in result.artifacts if isinstance(artifact, RepoStructureArtifact)), None)
            if repo_plan is not None:
                try:
                    self.workspace.apply_repo_plan(paths["repo_dir"], repo_plan)
                except Exception as exc:
                    snapshot.current_state = StateName.BLOCKED
                    snapshot.status = SessionStatus.BLOCKED
                    snapshot.last_error = str(exc)
                    self._append_project_memory(
                        repo_dir=paths["repo_dir"],
                        snapshot=snapshot,
                        kind="workspace_error",
                        actor="orchestrator",
                        summary=str(exc),
                        details={"state": snapshot.current_state.value},
                    )
                    self.store.save_snapshot(snapshot)
                    return snapshot

        if snapshot.current_state == StateName.IMPLEMENTATION:
            implementation = next((artifact for artifact in result.artifacts if isinstance(artifact, ImplementationArtifact)), None)
            if implementation is not None:
                try:
                    self.workspace.apply_implementation(paths["repo_dir"], implementation)
                    self._append_project_memory(
                        repo_dir=paths["repo_dir"],
                        snapshot=snapshot,
                        kind="implementation_applied",
                        actor="engineer",
                        summary="Generated files written into the target repository",
                        details={"files": implementation.changed_files},
                    )
                except Exception as exc:
                    snapshot.current_state = StateName.BLOCKED
                    snapshot.status = SessionStatus.BLOCKED
                    snapshot.last_error = str(exc)
                    self._append_project_memory(
                        repo_dir=paths["repo_dir"],
                        snapshot=snapshot,
                        kind="workspace_error",
                        actor="orchestrator",
                        summary=str(exc),
                        details={"state": snapshot.current_state.value},
                    )
                    self.store.save_snapshot(snapshot)
                    return snapshot

        if snapshot.current_state == StateName.TESTING:
            test_report = next((artifact for artifact in result.artifacts if isinstance(artifact, TestReportArtifact)), None)
            if test_report is not None:
                self._append_project_memory(
                    repo_dir=paths["repo_dir"],
                    snapshot=snapshot,
                    kind="test_report",
                    actor="qa",
                    summary=test_report.summary,
                    details={
                        "commands": test_report.test_commands,
                        "passed": test_report.passed,
                        "failed": [failure.model_dump(mode="json") for failure in test_report.failed],
                    },
                )

        guards = GuardEvaluator(self.store.load_artifact).for_state(snapshot)
        decision = self.state_machine.decide(snapshot, latest_result=result, guard_results=guards)
        previous_state = snapshot.current_state
        snapshot.current_state = decision.to_state
        if decision.to_state in {StateName.IMPLEMENTATION, StateName.TESTING} and previous_state in {StateName.TESTING, StateName.REVIEW}:
            snapshot.iteration += 1
        snapshot.status = self.state_machine.derive_status(snapshot.current_state)
        snapshot.last_error = None if snapshot.status != SessionStatus.BLOCKED else decision.reason
        self.store.append_event(
            snapshot.session_id,
            EventRecord(state=previous_state, actor="orchestrator", event_type="transition_applied", message=decision.reason),
        )
        self._append_project_memory(
            repo_dir=paths["repo_dir"],
            snapshot=snapshot,
            kind="transition",
            actor="orchestrator",
            summary=decision.reason,
            details={
                "from_state": previous_state.value,
                "to_state": decision.to_state.value,
                "guards": [guard.model_dump(mode="json") for guard in decision.guard_results],
            },
        )
        self.store.save_snapshot(snapshot)
        return snapshot

    def _run_until_terminal(self, session_id: str) -> SessionSnapshot:
        snapshot = self.store.load_snapshot(session_id)
        while snapshot.current_state not in {StateName.DONE, StateName.BLOCKED}:
            snapshot = self.step(session_id)
        return snapshot

    def _build_registry(self, runtime: RuntimeConfig) -> AgentRegistry:
        registry = AgentRegistry()
        architect_client = self.model_router.resolve_client(self.model_router.resolve_config(runtime, AgentRole.ARCHITECT))
        infra_client = self.model_router.resolve_client(self.model_router.resolve_config(runtime, AgentRole.INFRA))
        engineer_client = self.model_router.resolve_client(self.model_router.resolve_config(runtime, AgentRole.ENGINEER))
        qa_client = self.model_router.resolve_client(self.model_router.resolve_config(runtime, AgentRole.QA))
        registry.register(ArchitectAgent(architect_client))
        registry.register(InfraAgent(infra_client))
        registry.register(EngineerAgent(engineer_client))
        registry.register(QAAgent(qa_client, self.command_runner))
        return registry

    def _append_project_memory(
        self,
        repo_dir: Path,
        snapshot: SessionSnapshot,
        kind: str,
        actor: str,
        summary: str,
        details: dict,
    ) -> None:
        self.workspace.append_project_memory(
            repo_dir=repo_dir,
            session_id=snapshot.session_id,
            project_title=snapshot.project.title,
            entry=ProjectMemoryEntry(
                kind=kind,
                state=snapshot.current_state,
                actor=actor,
                summary=summary,
                details=details,
            ),
        )
