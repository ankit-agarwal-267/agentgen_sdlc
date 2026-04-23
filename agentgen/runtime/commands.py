from __future__ import annotations

import os
import shlex
import subprocess
from pathlib import Path

from pydantic import BaseModel, Field


class CommandResult(BaseModel):
    command: list[str]
    returncode: int
    stdout: str
    stderr: str
    passed_tests: list[str] = Field(default_factory=list)
    failed_tests: list[tuple[str, str]] = Field(default_factory=list)


class CommandRunner:
    def run(self, command: list[str] | str, cwd: Path) -> CommandResult:
        env = os.environ.copy()
        argv = self._normalize_command(command, env)
        completed = subprocess.run(
            argv,
            cwd=str(cwd),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        passed, failed = self._parse_unittest_output(completed.stdout + "\n" + completed.stderr)
        return CommandResult(
            command=argv,
            returncode=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
            passed_tests=passed,
            failed_tests=failed,
        )

    def _normalize_command(self, command: list[str] | str, env: dict[str, str]) -> list[str]:
        tokens = shlex.split(command) if isinstance(command, str) else list(command)
        while tokens and "=" in tokens[0] and not tokens[0].startswith("-"):
            key, value = tokens.pop(0).split("=", 1)
            env[key] = value
        return tokens

    def _parse_unittest_output(self, output: str) -> tuple[list[str], list[tuple[str, str]]]:
        passed: list[str] = []
        failed: list[tuple[str, str]] = []
        for line in output.splitlines():
            stripped = line.strip()
            if stripped.endswith(" ... ok"):
                passed.append(stripped[:-6])
            elif stripped.endswith(" ... FAIL") or stripped.endswith(" ... ERROR"):
                failed.append((stripped.rsplit(" ... ", 1)[0], stripped.rsplit(" ... ", 1)[1]))
        return passed, failed
