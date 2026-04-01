# Gym Growth System

Gym Growth System is a Python monorepo for a production-style gym lead conversion workflow. The first version focuses on inbound lead handling, FAQ answers, lead qualification, trial booking, follow-up planning, owner digests, and policy-safe WhatsApp messaging.

## Stack
- `uv` workspace for package management
- FastAPI for HTTP services
- Pydantic v2 strict schemas for all operational objects
- OpenAI Responses API for orchestration runtime
- Remote `gym_ops` MCP server for approved business tools
- pytest, Ruff, and mypy for verification

## Services
- `apps/orchestrator`: inbound event processor and OpenAI runtime adapter
- `apps/admin_api`: internal admin API with placeholder RBAC
- `services/gym_ops_mcp`: remote MCP server with policy-guarded tools
- `packages/schemas`: shared strict Pydantic models
- `packages/common`: shared policies, repositories, logging, retries, and service layer

## Bootstrap
```bash
uv sync --all-packages --dev
copy .env.example .env
uv run python -m gym_schemas.export_json_schema
uv run uvicorn gym_ops_mcp.main:app --port 8002
uv run uvicorn gym_orchestrator.main:app --port 8000
uv run uvicorn gym_admin_api.main:app --port 8001
```

On Windows workspaces backed by OneDrive, `uv` hardlinking can fail. If that happens, set copy mode before syncing:

```powershell
$env:UV_LINK_MODE = "copy"
uv sync --all-packages --dev
```

## Verification
```bash
uv run ruff check .
uv run mypy apps packages services tests
uv run pytest
```

## Local MCP And Codex Setup
Add the following to `~/.codex/config.toml`:

```toml
[mcp_servers.openai_docs]
url = "https://developers.openai.com/mcp"
required = true

[mcp_servers.gym_ops]
url = "http://localhost:8002/mcp"
bearer_token_env_var = "GYM_OPS_BEARER"
required = true
enabled_tools = [
  "get_business_profile",
  "list_membership_plans",
  "get_class_schedule",
  "find_available_trial_slots",
  "get_faq_answer",
  "search_lead_history",
  "create_or_update_lead",
  "set_lead_stage",
  "create_trial_booking",
  "create_staff_task",
  "queue_whatsapp_reply",
  "queue_whatsapp_template",
  "log_conversation_summary",
  "write_daily_metrics",
]
```

## Notes
- Runtime writes are routed through `gym_ops` service functions and tool handlers.
- In-memory repositories are used for v1, behind interfaces so persistent stores can replace them later.
- No direct third-party telephony, CRM, payment, or outbound-campaign integrations are included.

## Guide
- Operator and sales guide: [docs/OPERATOR_SALES_GUIDE.md](C:\Users\techb\OneDrive\Desktop\newthing\docs\OPERATOR_SALES_GUIDE.md)
