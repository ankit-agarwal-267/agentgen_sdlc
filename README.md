# agentgen

`agentgen` is a deterministic, file-backed multi-agent SDLC framework that takes a free-form project description and drives a generated project through specification, repository planning, implementation, testing, and review.

## What this repo gives you

- Deterministic state machine orchestration
- Modular agent abstraction
- Pydantic-based typed schemas
- File-based persistent memory
- Domain-agnostic workflow
- Model-agnostic runtime configuration
- Typer CLI with `create`, `status`, and `resume`

## Repository layout

```text
agentgen/
  agents/        # agent implementations
  engine/        # orchestrator, guards, state machine, persistence
  models/        # provider adapters and routing
  prompts/       # prompt assembly
  runtime/       # workspace and command execution
  schemas/       # Pydantic models
tests/           # unit tests
```

## Installation

1. Create and activate a virtual environment.

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install the repository in editable mode.

```bash
pip install -e .
```

3. Verify the installation.

```bash
agentgen --help
python -m unittest discover -s tests -v
```

## Using a `.env` file

The CLI now loads a local `.env` file automatically before running `create`, `status`, or `resume`.

Example `.env`:

```bash
OPENAI_API_KEY=your-openai-key
NVIDIA_API_KEY=your-nvidia-key
OLLAMA_HOST=http://127.0.0.1:11434
```

Behavior:

- `.env` is read from the current working directory
- blank lines and `# comments` are ignored
- `export KEY=value` is supported
- existing shell environment variables are not overwritten

So if you already exported `OPENAI_API_KEY` in your shell, that value takes precedence over `.env`.

Safety note:

- the loader does not execute shell code
- it only parses plain `KEY=value` lines
- it does not evaluate command substitutions or arbitrary scripts

## Supported providers

Built in now:

- `mock`
- `openai`
- `ollama`
- `local`

`local` currently uses the Ollama adapter.

Not implemented yet:

- `anthropic`
- `gemini`

Those can be added without changing the state machine, CLI shape, or persistence model. You only need a new provider adapter and router registration.

## Provider setup

### Mock

Use this for deterministic offline verification.

```bash
agentgen create "Build a generic ingestion pipeline" --provider mock --model deterministic-v1
```

### OpenAI

1. Set your API key either in `.env` or in your shell.

```bash
export OPENAI_API_KEY="your-key"
```

2. Run the CLI.

```bash
agentgen create "Build a backend service for invoice management" --provider openai --model gpt-4.1
```

### Ollama

1. Make sure your Ollama server is running.
2. If it is not on the default host, set `OLLAMA_HOST` in `.env` or in your shell.

```bash
export OLLAMA_HOST="http://127.0.0.1:11434"
```

3. Run the CLI.

```bash
agentgen create "Build a local data quality pipeline" --provider ollama --model llama3.1
```

You can also use:

```bash
agentgen create "Build a local data quality pipeline" --provider local --model llama3.1
```

### NVIDIA

1. Create an NVIDIA account if you do not already have one.
2. Go to `https://build.nvidia.com/models`.
3. Choose a model that exposes a `Free Endpoint`.
4. Click `Get API Key`.
5. Set `NVIDIA_API_KEY` in `.env` or in your shell.

Example:

```bash
NVIDIA_API_KEY=your-nvidia-key
```

Run:

```bash
agentgen create "Build a coding agent framework" --provider nvidia --model openai/gpt-oss-20b
```

## CLI commands

### Create a new generated project

```bash
agentgen create "Build an ML feature engineering pipeline"
```

Useful flags:

```bash
agentgen create "Build an ML feature engineering pipeline" \
  --workspace-root ./sessions \
  --provider openai \
  --model gpt-4.1 \
  --temperature 0.0 \
  --max-tokens 3000 \
  --max-iterations 8
```

Per-agent model overrides:

```bash
agentgen create "Build a backend service" \
  --provider openai \
  --model gpt-4.1 \
  --agent-model architect=openai:gpt-4.1 \
  --agent-model engineer=ollama:deepseek-coder
```

### Check session status

```bash
agentgen status <session-id> --workspace-root ./sessions
```

### Resume a session

```bash
agentgen resume <session-id> --workspace-root ./sessions
```

Override the model on resume:

```bash
agentgen resume <session-id> \
  --workspace-root ./sessions \
  --provider ollama \
  --model llama3.1
```

Override only one agent on resume:

```bash
agentgen resume <session-id> \
  --workspace-root ./sessions \
  --agent-model engineer=ollama:deepseek-coder
```

## Recommended way to use this repo

1. Install the repo in a virtual environment.
2. Pick your provider and set its environment variables if required.
3. Run `agentgen create "<your project description>"`.
4. Note the returned `session_id`.
5. Inspect the generated files under `sessions/<session-id>/repo/`.
6. Inspect the typed artifacts under `sessions/<session-id>/artifacts/`.
7. Inspect the session state in `sessions/<session-id>/state.json`.
8. If you want to continue with a different model, run `agentgen resume <session-id> ...`.
9. If a run blocks or tests fail, inspect the memory and logs described below.

## What gets created when you run it

For each session:

```text
sessions/<session-id>/
  state.json
  artifacts/
  logs/events.jsonl
  memory/agent/
  repo/
```

Inside the generated repo:

```text
sessions/<session-id>/repo/
  .agentgen/project_memory.json
  ...
```

## Project memory and debugging

This repo now maintains two kinds of persistent history.

### Session-level framework history

Location:

```text
sessions/<session-id>/logs/events.jsonl
sessions/<session-id>/memory/agent/
```

Use this to inspect orchestrator events and per-agent summaries.

### Repo-level project memory

Location:

```text
sessions/<session-id>/repo/.agentgen/project_memory.json
```

This file is meant to stay close to the generated codebase and records:

- session creation
- agent outputs
- persisted artifacts
- applied implementation writes
- test reports
- state transitions
- failures or blocked states

This is the file to inspect if you want a running history of what happened while the code repo was being built and what issues arose during testing or generation.

## How to inspect a generated project run

1. Open `sessions/<session-id>/state.json`
   This shows current state, status, iteration count, model config, and artifact pointers.

2. Open `sessions/<session-id>/artifacts/*.json`
   These are the typed outputs from architect, infra, engineer, QA, and review phases.

3. Open `sessions/<session-id>/logs/events.jsonl`
   This is the orchestrator event stream.

4. Open `sessions/<session-id>/repo/.agentgen/project_memory.json`
   This is the project-facing memory file for the generated codebase.

5. Open `sessions/<session-id>/repo/`
   This is the generated project repository itself.

## Switching keys and models

If you change the key or model for an already supported provider, no code changes are required.

Examples:

- change `OPENAI_API_KEY`
- change `--model gpt-4.1` to another OpenAI model
- switch from one Ollama model to another
- override only the engineer or architect model

That works because model selection is runtime configuration, not hardcoded orchestration logic.

## Adding Anthropic or Gemini later

No framework refactor should be required.

The expected steps are:

1. Add a provider client under `agentgen/models/providers/`
2. Read the provider key from env vars or `ModelConfig.extra`
3. Implement `generate_structured(...)` against that provider's API
4. Register the provider in `agentgen/models/router.py`
5. Add unit tests similar to `tests/test_providers.py`
6. Add usage docs to this README

The state machine, CLI, agent abstractions, schemas, memory files, and persistence design do not need to change for that.

## Running tests for this repo

```bash
python -m unittest discover -s tests -v
```

## Notes

- The orchestration engine is deterministic. State transitions depend on persisted artifacts and guard evaluation, not on hidden agent behavior.
- OpenAI requests use structured outputs through the Responses API.
- Ollama requests use schema-based structured output through `/api/chat`.
- Live provider validation still depends on your local keys and provider availability.
