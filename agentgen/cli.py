from __future__ import annotations

from pathlib import Path

import typer

from agentgen.config import build_runtime_config, merge_runtime_config
from agentgen.engine.orchestrator import Orchestrator
from agentgen.env import load_dotenv
from agentgen.schemas.session import ProjectBrief

app = typer.Typer(help="Deterministic multi-agent SDLC framework.")


def _render_snapshot(snapshot: object) -> None:
    typer.echo(snapshot)


def _bootstrap_environment() -> None:
    load_dotenv()


@app.command()
def create(
    description: str = typer.Argument(..., help="Project description."),
    workspace_root: Path = typer.Option(Path("./sessions"), "--workspace-root"),
    provider: str = typer.Option("mock", "--provider"),
    model: str = typer.Option("deterministic-v1", "--model"),
    temperature: float = typer.Option(0.0, "--temperature"),
    max_tokens: int = typer.Option(2000, "--max-tokens"),
    max_iterations: int = typer.Option(6, "--max-iterations"),
    agent_model: list[str] = typer.Option(None, "--agent-model"),
) -> None:
    _bootstrap_environment()
    orchestrator = Orchestrator(base_dir=workspace_root)
    runtime = build_runtime_config(
        workspace_root=str(workspace_root),
        provider=provider,
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
        max_iterations=max_iterations,
        agent_model=agent_model,
    )
    snapshot = orchestrator.create(ProjectBrief.from_description(description), runtime)
    _render_snapshot(snapshot.model_dump_json(indent=2))


@app.command()
def status(
    session_id: str = typer.Argument(..., help="Session identifier."),
    workspace_root: Path = typer.Option(Path("./sessions"), "--workspace-root"),
) -> None:
    _bootstrap_environment()
    orchestrator = Orchestrator(base_dir=workspace_root)
    snapshot = orchestrator.status(session_id)
    _render_snapshot(snapshot.model_dump_json(indent=2))


@app.command()
def resume(
    session_id: str = typer.Argument(..., help="Session identifier."),
    workspace_root: Path = typer.Option(Path("./sessions"), "--workspace-root"),
    provider: str | None = typer.Option(None, "--provider"),
    model: str | None = typer.Option(None, "--model"),
    temperature: float | None = typer.Option(None, "--temperature"),
    max_tokens: int | None = typer.Option(None, "--max-tokens"),
    max_iterations: int | None = typer.Option(None, "--max-iterations"),
    agent_model: list[str] = typer.Option(None, "--agent-model"),
) -> None:
    _bootstrap_environment()
    orchestrator = Orchestrator(base_dir=workspace_root)
    runtime_override = (
        merge_runtime_config(
            base=orchestrator.status(session_id).runtime,
            provider=provider,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            max_iterations=max_iterations,
            agent_model=agent_model,
        )
        if provider or model or temperature is not None or max_tokens is not None or max_iterations is not None or agent_model
        else None
    )
    snapshot = orchestrator.resume(session_id, runtime_override=runtime_override)
    _render_snapshot(snapshot.model_dump_json(indent=2))


if __name__ == "__main__":
    app()
