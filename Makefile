PYTHON ?= python
UV ?= uv

.PHONY: sync lint typecheck test schema-export orchestrator admin-api gym-ops demo-reset docs verify

sync:
	$(UV) sync --all-packages --dev

lint:
	$(UV) run ruff check .

typecheck:
	$(UV) run mypy apps packages services tests

test:
	$(UV) run pytest

schema-export:
	$(UV) run python -m gym_schemas.export_json_schema

orchestrator:
	$(UV) run uvicorn gym_orchestrator.main:app --reload --port 8000

admin-api:
	$(UV) run uvicorn gym_admin_api.main:app --reload --port 8001

gym-ops:
	$(UV) run uvicorn gym_ops_mcp.main:app --reload --port 8002

demo-reset:
	$(UV) run python -m gym_common.seed reset

docs:
	$(UV) run python -m gym_schemas.export_json_schema

verify: lint typecheck test

