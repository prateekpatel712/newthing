# Build Log

## 2026-04-01
- Implemented the full `uv` workspace monorepo with these areas:
  - `apps/admin_api`
  - `apps/orchestrator`
  - `services/gym_ops_mcp`
  - `packages/common`
  - `packages/schemas`
  - `tests`
  - `docs`
- Added strict shared schemas, JSON schema export, typed service-layer logic, in-memory repositories, WhatsApp policy checks, reporting jobs, FastAPI apps, and the OpenAI Responses adapter.
- Added root docs and tooling: `AGENTS.md`, `README.md`, `.env.example`, `Makefile`, `docker-compose.yml`, `Dockerfile`, `.github/workflows/ci.yml`, `pyproject.toml`, and tracked `uv.lock`.

### Commands Run
- `python -m pip install --user uv`
- `uv sync --all-packages --dev`
- `uv run python -c "...FastMCP/OpenAI SDK inspection..."`
- `uv run ruff check .`
- `uv run mypy apps packages services tests`
- `uv run pytest`
- `uv run python -m gym_schemas.export_json_schema`
- `uv run python -c "from gym_orchestrator.main import app ..."`
- `Remove-Item -Recurse -Force .venv`
- `$env:UV_LINK_MODE='copy'; uv sync --all-packages --dev`

### Remaining Risks
- Persistence is still in-memory only; restarting a service resets operational state.
- The OpenAI adapter is implemented and tested with mocked Responses API calls, but no live API call was made because no real API key was provided.
- The `gym_ops` MCP server is real locally, but no external deployment or remote auth service is configured yet.
- On Windows + OneDrive workspaces, `uv sync` may require `UV_LINK_MODE=copy` because hardlink mode can fail.

## 2026-04-01 Guide Update
- Added a practical operator and sales guide in `docs/OPERATOR_SALES_GUIDE.md`.
- Linked the guide from `README.md`.

### Commands Run
- `uv run ruff check .` failed because `uv` was not on PATH in the current shell session
- `uv run mypy apps packages services tests` failed because `uv` was not on PATH in the current shell session
- `uv run pytest` failed because `uv` was not on PATH in the current shell session
- `.\.venv\Scripts\python.exe -m ruff check .`
- `.\.venv\Scripts\python.exe -m mypy apps packages services tests`
- `.\.venv\Scripts\python.exe -m pytest`

### Remaining Risks
- The guide is accurate to the current codebase, but the product is still backend-first and does not yet include a real operator UI.
- Sales positioning should remain explicit that this repo does not yet include live WhatsApp, CRM, or payment integrations.
