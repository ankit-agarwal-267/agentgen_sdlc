from __future__ import annotations

import json

from agentgen.schemas.common import AgentRole, StateName
from agentgen.schemas.messages import AgentContext, AgentTask


def build_prompts(context: AgentContext, task: AgentTask) -> tuple[str, str]:
    system_prompt = _system_prompt(task.role, context.state)
    user_prompt = _user_prompt(context, task)
    return system_prompt, user_prompt


def _system_prompt(role: AgentRole, state: StateName) -> str:
    role_prompts = {
        AgentRole.ARCHITECT: (
            "You are a lead architect operating inside a deterministic SDLC framework. "
            "Produce concise, implementation-ready structured artifacts. "
            "Stay domain-agnostic and avoid assuming a specific technology unless the brief requires it."
        ),
        AgentRole.INFRA: (
            "You are an infrastructure and repository planner. "
            "Design a minimal but extensible project layout and propose runnable commands."
        ),
        AgentRole.ENGINEER: (
            "You are a senior implementation agent. "
            "Generate the smallest coherent set of files that satisfies the current spec and acceptance criteria."
        ),
        AgentRole.QA: (
            "You are a QA agent. "
            "Favor deterministic test execution and clear failure reporting."
        ),
    }
    return f"{role_prompts[role]} Current workflow state: {state.value}."


def _user_prompt(context: AgentContext, task: AgentTask) -> str:
    artifacts_json = json.dumps(
        [artifact.model_dump(mode="json") for artifact in context.resolved_artifacts],
        indent=2,
    )
    memory_json = json.dumps(context.agent_memory, indent=2)
    project = context.project
    constraints = "\n".join(f"- {item}" for item in project.constraints) or "- None"
    success_criteria = "\n".join(f"- {item}" for item in project.success_criteria) or "- None"
    instructions = "\n".join(f"- {item}" for item in task.instructions) or "- None"
    return (
        f"Goal: {task.goal}\n"
        f"Project title: {project.title}\n"
        f"Project description:\n{project.description}\n\n"
        f"Constraints:\n{constraints}\n\n"
        f"Success criteria:\n{success_criteria}\n\n"
        f"Task instructions:\n{instructions}\n\n"
        "Resolved prior artifacts:\n"
        f"{artifacts_json}\n\n"
        "Agent memory:\n"
        f"{memory_json}\n\n"
        "Return a valid structured artifact for this state only. "
        "Keep outputs deterministic, minimal, and runnable."
    )
