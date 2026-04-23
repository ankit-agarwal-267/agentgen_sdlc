from __future__ import annotations

import os
from pathlib import Path

from agentgen.schemas.artifacts import GeneratedFile, ImplementationArtifact, RepoStructureArtifact
from agentgen.schemas.session import ProjectMemory, ProjectMemoryEntry


class WorkspaceManager:
    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir

    def prepare_session_paths(self, session_id: str) -> dict[str, Path]:
        session_dir = self.base_dir / session_id
        artifacts_dir = session_dir / "artifacts"
        logs_dir = session_dir / "logs"
        memory_dir = session_dir / "memory" / "agent"
        repo_dir = session_dir / "repo"
        for path in [session_dir, artifacts_dir, logs_dir, memory_dir, repo_dir]:
            path.mkdir(parents=True, exist_ok=True)
        (repo_dir / ".agentgen").mkdir(parents=True, exist_ok=True)
        return {
            "session_dir": session_dir,
            "artifacts_dir": artifacts_dir,
            "logs_dir": logs_dir,
            "memory_dir": memory_dir,
            "repo_dir": repo_dir,
        }

    def initialize_project_memory(self, repo_dir: Path, session_id: str, project_title: str) -> None:
        path = self.project_memory_path(repo_dir)
        if path.exists():
            return
        memory = ProjectMemory(session_id=session_id, project_title=project_title)
        path.write_text(memory.model_dump_json(indent=2), encoding="utf-8")

    def append_project_memory(self, repo_dir: Path, entry: ProjectMemoryEntry, session_id: str, project_title: str) -> None:
        path = self.project_memory_path(repo_dir)
        if path.exists():
            memory = ProjectMemory.model_validate_json(path.read_text(encoding="utf-8"))
        else:
            memory = ProjectMemory(session_id=session_id, project_title=project_title)
        memory.append(entry)
        path.write_text(memory.model_dump_json(indent=2), encoding="utf-8")

    def project_memory_path(self, repo_dir: Path) -> Path:
        return repo_dir / ".agentgen" / "project_memory.json"

    def apply_repo_plan(self, repo_dir: Path, plan: RepoStructureArtifact) -> None:
        for directory in plan.directories:
            self._resolve_safe_path(repo_dir, directory).mkdir(parents=True, exist_ok=True)
        for file_spec in plan.file_specs:
            path = self._resolve_safe_path(repo_dir, file_spec.path)
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists():
                path.write_text(f"# {file_spec.purpose}\n", encoding="utf-8")

    def apply_implementation(self, repo_dir: Path, artifact: ImplementationArtifact) -> None:
        for generated_file in artifact.generated_files:
            self._write_generated_file(repo_dir, generated_file)

    def _write_generated_file(self, repo_dir: Path, generated_file: GeneratedFile) -> None:
        path = self._resolve_safe_path(repo_dir, generated_file.path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(generated_file.content, encoding="utf-8")
        if generated_file.executable:
            path.chmod(path.stat().st_mode | os.X_OK)
    def _resolve_safe_path(self, repo_dir: Path, relative_path: str) -> Path:
        candidate = (repo_dir / relative_path).resolve()
        repo_root = repo_dir.resolve()
        if candidate != repo_root and repo_root not in candidate.parents:
            raise ValueError(f"Refusing to write outside repo root: {relative_path}")
        return candidate
