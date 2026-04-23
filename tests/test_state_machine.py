from __future__ import annotations

import tempfile
import unittest
import json
from pathlib import Path

from agentgen.config import build_runtime_config
from agentgen.engine.orchestrator import Orchestrator
from agentgen.schemas.common import SessionStatus, StateName
from agentgen.schemas.session import ProjectBrief


class OrchestratorTest(unittest.TestCase):
    def test_full_workflow_reaches_done(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            orchestrator = Orchestrator(base_dir=Path(temp_dir))
            runtime = build_runtime_config(
                workspace_root=temp_dir,
                provider="mock",
                model="deterministic-v1",
            )
            snapshot = orchestrator.create(
                ProjectBrief.from_description("Build a domain-agnostic analytics pipeline"),
                runtime,
            )
            self.assertEqual(snapshot.status, SessionStatus.DONE)
            self.assertEqual(snapshot.current_state, StateName.DONE)
            repo_dir = Path(temp_dir) / snapshot.session_id / "repo"
            self.assertTrue((repo_dir / "tests" / "test_smoke.py").exists())
            project_memory = json.loads((repo_dir / ".agentgen" / "project_memory.json").read_text())
            self.assertTrue(project_memory["entries"])
            self.assertEqual(project_memory["entries"][0]["kind"], "session_created")

    def test_resume_can_override_model(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            orchestrator = Orchestrator(base_dir=Path(temp_dir))
            runtime = build_runtime_config(
                workspace_root=temp_dir,
                provider="mock",
                model="deterministic-v1",
            )
            snapshot = orchestrator.create(
                ProjectBrief.from_description("Build a resumable project"),
                runtime,
            )
            resumed = orchestrator.resume(
                snapshot.session_id,
                runtime_override=build_runtime_config(
                    workspace_root=temp_dir,
                    provider="mock",
                    model="deterministic-v2",
                ),
            )
            self.assertEqual(resumed.runtime.default_model.model, "deterministic-v2")


if __name__ == "__main__":
    unittest.main()
