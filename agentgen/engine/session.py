from __future__ import annotations

import json
from pathlib import Path

from pydantic import TypeAdapter

from agentgen.schemas.artifacts import Artifact
from agentgen.schemas.session import ArtifactPointer, EventRecord, SessionSnapshot


ARTIFACT_ADAPTER = TypeAdapter(Artifact)


class SessionStore:
    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir

    def session_dir(self, session_id: str) -> Path:
        return self.base_dir / session_id

    def state_path(self, session_id: str) -> Path:
        return self.session_dir(session_id) / "state.json"

    def save_snapshot(self, snapshot: SessionSnapshot) -> None:
        snapshot.touch()
        path = self.state_path(snapshot.session_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(snapshot.model_dump_json(indent=2), encoding="utf-8")

    def load_snapshot(self, session_id: str) -> SessionSnapshot:
        return SessionSnapshot.model_validate_json(self.state_path(session_id).read_text(encoding="utf-8"))

    def append_event(self, session_id: str, event: EventRecord) -> None:
        path = self.session_dir(session_id) / "logs" / "events.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(event.model_dump_json() + "\n")

    def save_artifact(self, session_id: str, artifact: Artifact) -> ArtifactPointer:
        path = self.session_dir(session_id) / "artifacts" / f"{artifact.type.value}_{artifact.artifact_id}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(artifact.model_dump(mode="json"), indent=2), encoding="utf-8")
        return ArtifactPointer(artifact_id=artifact.artifact_id, type=artifact.type, path=str(path))

    def load_artifact(self, pointer: ArtifactPointer) -> Artifact:
        return ARTIFACT_ADAPTER.validate_json(Path(pointer.path).read_text(encoding="utf-8"))

    def save_agent_memory(self, session_id: str, agent_name: str, payload: dict) -> None:
        path = self.session_dir(session_id) / "memory" / "agent" / f"{agent_name}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def load_agent_memory(self, session_id: str, agent_name: str) -> dict:
        path = self.session_dir(session_id) / "memory" / "agent" / f"{agent_name}.json"
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))

