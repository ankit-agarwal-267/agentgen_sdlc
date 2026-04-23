from __future__ import annotations

from pathlib import Path

from agentgen.agents.base import BaseAgent
from agentgen.runtime.commands import CommandRunner
from agentgen.schemas.artifacts import RepoStructureArtifact, TestFailure, TestReportArtifact
from agentgen.schemas.common import AgentResultStatus, AgentRole, StateName
from agentgen.schemas.messages import AgentContext, AgentResult, AgentTask


class QAAgent(BaseAgent):
    role = AgentRole.QA
    supported_states = {StateName.TESTING}

    def __init__(self, model_client, command_runner: CommandRunner) -> None:
        super().__init__(model_client)
        self.command_runner = command_runner

    def run(self, context: AgentContext, task: AgentTask) -> AgentResult:
        repo_dir = Path(context.working_directory)
        repo_plan = next(
            (artifact for artifact in reversed(context.resolved_artifacts) if isinstance(artifact, RepoStructureArtifact)),
            None,
        )
        command_string = (
            repo_plan.test_commands[0]
            if isinstance(repo_plan, RepoStructureArtifact) and repo_plan.test_commands
            else (
                "PYTHONPATH=src python3 -m unittest discover -s tests -v"
                if (repo_dir / "src").exists()
                else "python3 -m unittest discover -s tests -v"
            )
        )
        result = self.command_runner.run(command=command_string, cwd=repo_dir)
        artifact = TestReportArtifact(
            created_by=self.role,
            state=StateName.TESTING,
            summary="Executed unit tests against generated repository",
            test_commands=[command_string],
            passed=result.passed_tests,
            failed=[TestFailure(test_name=name, message=msg) for name, msg in result.failed_tests],
            output_summary=result.stdout.strip() or result.stderr.strip(),
        )
        status = AgentResultStatus.SUCCESS if result.returncode == 0 else AgentResultStatus.NEEDS_REVISION
        next_actions = [] if status == AgentResultStatus.SUCCESS else ["Address failing tests and rerun QA"]
        return AgentResult(
            task_id=task.task_id,
            role=self.role,
            status=status,
            summary=artifact.summary,
            artifacts=[artifact],
            next_actions=next_actions,
            diagnostics={"returncode": result.returncode},
        )
