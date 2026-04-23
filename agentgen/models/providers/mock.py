from __future__ import annotations

import re
from textwrap import dedent

from pydantic import BaseModel

from agentgen.schemas.session import ModelConfig


class MockModelClient:
    """Deterministic offline backend used for local verification."""

    def generate_structured(
        self,
        model_config: ModelConfig,
        system_prompt: str,
        user_prompt: str,
        response_model: type[BaseModel],
    ) -> BaseModel:
        payload = self._build_payload(response_model, user_prompt, model_config.model)
        return response_model.model_validate(payload)

    def _build_payload(
        self,
        response_model: type[BaseModel],
        user_prompt: str,
        model_name: str,
    ) -> dict:
        brief = _extract_brief(user_prompt)
        project_kind = _detect_project_kind(brief)
        package_name = _package_name(brief)
        title = _title(brief)
        name = response_model.__name__

        if name == "SpecificationArtifact":
            return {
                "created_by": "architect",
                "state": "spec_planning",
                "summary": f"{project_kind.title()} specification drafted by {model_name}",
                "requirements": [
                    f"Support the requested {project_kind} workflow",
                    "Keep orchestration deterministic and resumable",
                    "Persist artifacts and generated files on disk",
                ],
                "assumptions": [
                    "The offline mock backend should produce a minimal runnable Python repo",
                    "Real providers may choose a different technology stack based on the brief",
                ],
                "milestones": [
                    "Capture specification and acceptance criteria",
                    "Create project structure and runnable commands",
                    "Implement core workflow and smoke tests",
                ],
                "acceptance_criteria": [
                    "Generated repo contains source files, tests, and documentation",
                    "Default test command passes",
                    "Implementation reflects the project brief at a high level",
                ],
            }

        if name == "RepoStructureArtifact":
            return {
                "created_by": "infra",
                "state": "repo_bootstrap",
                "summary": f"Repository plan created for a {project_kind} project",
                "directories": [f"src/{package_name}", "tests", "docs"],
                "files": [
                    "README.md",
                    "src/{}/__init__.py".format(package_name),
                    "src/{}/core.py".format(package_name),
                    "src/{}/main.py".format(package_name),
                    "tests/test_smoke.py",
                ],
                "rationale": [
                    "Use a package layout to keep implementation extensible",
                    "Separate tests from source code",
                    "Provide a simple entrypoint and a core module",
                ],
                "file_specs": [
                    {"path": "README.md", "purpose": "Project overview and usage"},
                    {"path": f"src/{package_name}/core.py", "purpose": "Core domain behavior"},
                    {"path": f"src/{package_name}/main.py", "purpose": "Executable entrypoint"},
                    {"path": "tests/test_smoke.py", "purpose": "Smoke tests for the generated project"},
                ],
                "test_commands": ["PYTHONPATH=src python3 -m unittest discover -s tests -v"],
                "run_commands": [f"PYTHONPATH=src python3 -m {package_name}.main"],
            }

        if name == "ImplementationArtifact":
            readme = dedent(
                f"""\
                # {title}

                This generated project is a minimal {project_kind} scaffold produced by agentgen's deterministic mock backend.

                ## Brief

                {brief.strip()}

                ## Run

                `PYTHONPATH=src python3 -m {package_name}.main`

                ## Test

                `python3 -m unittest discover -s tests -v`
                """
            )
            core_code = dedent(
                f"""\
                from __future__ import annotations

                from dataclasses import dataclass


                @dataclass(slots=True)
                class ProjectSummary:
                    name: str
                    category: str
                    description: str


                def build_summary() -> ProjectSummary:
                    return ProjectSummary(
                        name={title!r},
                        category={project_kind!r},
                        description={brief.strip()!r},
                    )


                def describe_project() -> str:
                    summary = build_summary()
                    return f"{{summary.name}}: {{summary.category}}"
                """
            )
            main_code = dedent(
                f"""\
                from __future__ import annotations

                from {package_name}.core import build_summary, describe_project


                def main() -> str:
                    summary = build_summary()
                    return f"{{describe_project()}} | {{summary.description}}"


                if __name__ == "__main__":
                    print(main())
                """
            )
            test_code = dedent(
                f"""\
                from __future__ import annotations

                import unittest

                from {package_name}.core import build_summary
                from {package_name}.main import main


                class SmokeTest(unittest.TestCase):
                    def test_summary_contains_category(self) -> None:
                        summary = build_summary()
                        self.assertEqual(summary.category, {project_kind!r})

                    def test_main_mentions_description(self) -> None:
                        output = main()
                        self.assertIn({project_kind!r}, output)
                        self.assertIn({title!r}, output)


                if __name__ == "__main__":
                    unittest.main()
                """
            )
            return {
                "created_by": "engineer",
                "state": "implementation",
                "summary": f"Generated runnable files for a {project_kind} project",
                "changed_files": [
                    "README.md",
                    f"src/{package_name}/__init__.py",
                    f"src/{package_name}/core.py",
                    f"src/{package_name}/main.py",
                    "tests/test_smoke.py",
                ],
                "tasks_completed": [
                    "Created package skeleton",
                    "Implemented a minimal project summary flow",
                    "Added smoke tests",
                ],
                "remaining_work": [],
                "ready_for_test": True,
                "generated_files": [
                    {"path": "README.md", "content": readme},
                    {"path": f"src/{package_name}/__init__.py", "content": ""},
                    {"path": f"src/{package_name}/core.py", "content": core_code},
                    {"path": f"src/{package_name}/main.py", "content": main_code},
                    {"path": "tests/test_smoke.py", "content": test_code},
                ],
            }

        if name == "ReviewArtifact":
            return {
                "created_by": "architect",
                "state": "review",
                "summary": f"Review completed for {title}",
                "findings": [
                    "Generated files map to the planned repository structure",
                    "Smoke tests exercise the core entrypoint",
                ],
                "blocking_issues": [],
                "recommended_next_state": "done",
            }
        raise ValueError(f"Unsupported response model for mock provider: {name}")


def _detect_project_kind(description: str) -> str:
    lower = description.lower()
    if any(token in lower for token in ["ml", "model training", "inference", "feature store"]):
        return "machine-learning"
    if any(token in lower for token in ["pipeline", "etl", "ingestion", "stream"]):
        return "data-pipeline"
    if any(token in lower for token in ["api", "backend", "service", "microservice"]):
        return "backend-service"
    return "software-project"


def _package_name(description: str) -> str:
    words = re.findall(r"[a-zA-Z0-9]+", description.lower())
    selected = [word for word in words if len(word) > 2][:3] or ["generated", "project"]
    return "_".join(selected)


def _title(description: str) -> str:
    stripped = description.strip()
    return stripped[:80] if stripped else "Generated Project"


def _extract_brief(prompt: str) -> str:
    marker = "Project description:\n"
    if marker not in prompt:
        return prompt
    remaining = prompt.split(marker, 1)[1]
    brief, _, _ = remaining.partition("\n\nConstraints:")
    return brief.strip() or prompt
