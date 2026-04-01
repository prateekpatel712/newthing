# Operator And Sales Guide

## What This System Is
Gym Growth System is a production-style lead conversion backend for gym businesses.

It is designed to help a gym respond to inbound leads faster, qualify them consistently, move strong leads toward a trial booking, enforce WhatsApp messaging policy, and give owners a clean operational view of leads, bookings, summaries, and metrics.

## What It Does Today
- Accepts inbound WhatsApp-style and web-form events through the orchestrator API.
- Classifies the event into one of five outcomes:
  - FAQ answer
  - qualification result
  - booking flow
  - follow-up plan
  - human escalation
- Uses typed schemas for every operational object.
- Exposes a `gym_ops` MCP server with policy-guarded business tools.
- Exposes an admin API for viewing leads, bookings, summaries, tasks, and metrics.
- Enforces WhatsApp opt-in, 24-hour service-window logic, and template fallback outside the window.
- Stores all data in seeded in-memory repositories for local development and demos.

## What It Does Not Do Yet
- It does not send real WhatsApp messages.
- It does not connect to a live CRM, telephony system, or payment provider.
- It does not persist data after a restart.
- It does not include a user-facing web dashboard yet.
- It does not include outbound campaigns.

Sell and demo it as a controlled AI-assisted lead conversion system, not as a fully deployed live customer-support stack.

## How It Works
The runtime path is:

1. A lead message arrives through `POST /v1/events/inbound` on the orchestrator.
2. The orchestrator loads lead history and business context from the local `gym_ops` service layer.
3. It determines intent from the inbound message.
4. It either:
   - uses the deterministic fallback model, or
   - uses the OpenAI Responses adapter if `OPENAI_API_KEY` is configured.
5. The model is only allowed to use approved `gym_ops` MCP tools for that intent.
6. All writes go through business-rule service functions.
7. WhatsApp policy is evaluated before any outbound reply or template can be queued.
8. The orchestrator returns one typed outcome.

## Services In This Repo
- `apps/orchestrator`
  Receives inbound events and returns typed outcomes.
- `apps/admin_api`
  Lets staff or managers view operational data and update approved business content.
- `services/gym_ops_mcp`
  Exposes approved business tools over MCP with bearer-token protection.
- `packages/common`
  Contains shared service-layer logic, policy checks, jobs, retries, and repositories.
- `packages/schemas`
  Contains typed Pydantic models and JSON Schema export.

## Quick Start
### 1. Install dependencies
On Windows + OneDrive, use copy mode first:

```powershell
$env:UV_LINK_MODE = "copy"
uv sync --all-packages --dev
```

### 2. Create local environment
```powershell
Copy-Item .env.example .env
```

Edit `.env` and set your dev secrets. The minimum usable local values are:

```env
OPENAI_API_KEY=
OPENAI_MODEL=gpt-5-mini
GYM_OPS_BEARER=dev-gym-ops-token
GYM_OPS_SERVER_URL=http://localhost:8002/mcp
ADMIN_API_BEARER=dev-admin-token
ORCHESTRATOR_INGEST_BEARER=dev-orchestrator-token
BUSINESS_TIMEZONE=Asia/Kolkata
```

If you leave `OPENAI_API_KEY` empty, the system still works with the deterministic fallback model.

### 3. Export schemas
```powershell
uv run python -m gym_schemas.export_json_schema
```

### 4. Start the services
Open three terminals, or use background jobs:

```powershell
uv run uvicorn gym_ops_mcp.main:app --host 127.0.0.1 --port 8002
uv run uvicorn gym_orchestrator.main:app --host 127.0.0.1 --port 8000
uv run uvicorn gym_admin_api.main:app --host 127.0.0.1 --port 8001
```

### 5. Check health
```powershell
Invoke-WebRequest http://127.0.0.1:8002/healthz -UseBasicParsing
Invoke-WebRequest http://127.0.0.1:8000/healthz -UseBasicParsing
Invoke-WebRequest http://127.0.0.1:8001/healthz -UseBasicParsing
```

## How To Use It
### Orchestrator API
Endpoint:

```text
POST http://127.0.0.1:8000/v1/events/inbound
Authorization: Bearer <ORCHESTRATOR_INGEST_BEARER>
Content-Type: application/json
```

Minimal example payload:

```json
{
  "event_id": "event_001",
  "channel": "whatsapp",
  "source": "whatsapp",
  "received_at": "2026-04-01T09:00:00Z",
  "customer_name": "Priya Sharma",
  "phone_number": "+919999000111",
  "branch_id": "branch_delhi",
  "message_text": "What are your monthly fees?",
  "lead_id": "lead_001",
  "metadata": {
    "campaign": "meta_ads"
  }
}
```

Example call:

```powershell
$headers = @{
  Authorization = "Bearer dev-orchestrator-token"
  "Content-Type" = "application/json"
}

$body = @"
{
  "event_id": "event_001",
  "channel": "whatsapp",
  "source": "whatsapp",
  "received_at": "2026-04-01T09:00:00Z",
  "customer_name": "Priya Sharma",
  "phone_number": "+919999000111",
  "branch_id": "branch_delhi",
  "message_text": "What are your monthly fees?",
  "lead_id": "lead_001",
  "metadata": {
    "campaign": "meta_ads"
  }
}
"@

Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/v1/events/inbound `
  -Headers $headers `
  -Body $body
```

Expected outcome kinds:
- `faq_answer`
- `qualification`
- `booking_flow`
- `followup_plan`
- `human_escalation`

### Useful demo messages
Use these exact message patterns to exercise the main flows:

- FAQ:
  `What are your monthly fees?`
- Qualification:
  `I want to lose weight and can come today evening.`
- Booking:
  `Can I book a trial slot?`
- Follow-up:
  `Please follow up tomorrow.`
- Escalation:
  `Can you give me a medical discount exception?`

### Admin API
OpenAPI docs:
- [http://127.0.0.1:8001/docs](http://127.0.0.1:8001/docs)

Headers:
- `Authorization: Bearer <ADMIN_API_BEARER>`
- `X-Role: owner | manager | staff | readonly`

Read endpoints:
- `GET /v1/leads`
- `GET /v1/conversation-summaries`
- `GET /v1/bookings`
- `GET /v1/staff-tasks`
- `GET /v1/metrics/daily`
- `GET /v1/metrics/weekly`

Write endpoints:
- `PUT /v1/faq`
- `PUT /v1/offers`
- `PUT /v1/business-profile`

Example:

```powershell
Invoke-RestMethod `
  -Method Get `
  -Uri http://127.0.0.1:8001/v1/leads `
  -Headers @{
    Authorization = "Bearer dev-admin-token"
    "X-Role" = "manager"
  }
```

### MCP Server
Health:
- [http://127.0.0.1:8002/healthz](http://127.0.0.1:8002/healthz)

MCP endpoint:
- `http://127.0.0.1:8002/mcp`

Approved tools:
- `get_business_profile`
- `list_membership_plans`
- `get_class_schedule`
- `find_available_trial_slots`
- `get_faq_answer`
- `search_lead_history`
- `create_or_update_lead`
- `set_lead_stage`
- `create_trial_booking`
- `create_staff_task`
- `queue_whatsapp_reply`
- `queue_whatsapp_template`
- `log_conversation_summary`
- `write_daily_metrics`

## Demo Flow You Can Use
### 5-minute technical demo
1. Start all three services.
2. Open the admin docs at [http://127.0.0.1:8001/docs](http://127.0.0.1:8001/docs).
3. Call `GET /v1/leads` to show the seeded lead dataset.
4. Send an inbound FAQ event to the orchestrator.
5. Send a qualification event to the orchestrator.
6. Send a booking event and show the offered trial slots in the typed response.
7. Send a follow-up event and show the policy-aware delivery mode.
8. Call `GET /v1/bookings` or `GET /v1/metrics/daily` to show downstream operational data.

### 10-minute buyer demo
1. Start with the business problem:
   gyms lose hot leads because replies are slow, inconsistent, and hard to track.
2. Show one inbound lead event.
3. Show that the system does not guess prices or availability.
4. Show a qualification result.
5. Show a booking flow with real available trial slots from approved tools.
6. Show a policy-safe follow-up plan.
7. Show owner-facing metrics and conversation summaries.
8. Close by explaining that the current version is safe-by-design and can be connected to real systems later.

## How To Sell It
### The core promise
Sell this as:

`An AI-assisted lead conversion and follow-up system for gyms that helps staff respond faster, qualify leads consistently, and book more trials without losing control of policy or pricing.`

Do not sell it as:
- a fully autonomous sales closer
- a live WhatsApp automation platform
- a CRM replacement
- a guaranteed booking engine

### Who to sell to first
Best first customers:
- single-location gyms with 30 to 300 inbound leads per month
- gym owners handling WhatsApp manually
- operators already spending on Meta ads or Google leads
- businesses with slow response times and no follow-up discipline

### Pain points to lead with
- Leads go cold because nobody replies in the first 5 to 15 minutes.
- Staff answers are inconsistent across shifts.
- Trial booking follow-up is manual and gets missed.
- Owners do not know which leads need human attention.
- Reporting is scattered across chat threads and spreadsheets.

### What value to emphasize
- Faster first response.
- More consistent qualification.
- Better trial-booking discipline.
- Safer messaging policy enforcement.
- Cleaner owner reporting.
- Easier handoff when a human must step in.

### Honest positioning
This product is strongest when positioned as:

`Your AI front desk for inbound gym leads, with manager guardrails.`

That framing is strong because it promises leverage, not magic.

### A simple sales script
Use this structure in calls:

1. Problem
   `Most gyms are paying for leads but still losing them in chat because the reply is late, the answer is inconsistent, or nobody follows up.`

2. Outcome
   `This system helps your team answer faster, qualify better, and move serious leads into trial bookings with less manual chasing.`

3. Trust
   `It does not invent pricing or availability. It only uses approved business information and keeps a human in the loop when needed.`

4. Proof
   `Here is an inbound lead, here is the qualification result, here is the trial slot suggestion, and here is the manager view of what happened.`

5. Offer
   `We start with one branch, one lead channel, and a tightly controlled inbound workflow.`

### Objection handling
- `Will it replace my sales staff?`
  No. It handles repetitive inbound work and makes staff more consistent.

- `Will it send wrong pricing or promises?`
  The system is built specifically to avoid that. It only answers from approved business data and tools.

- `Can it message anyone automatically?`
  Only within the enforced policy rules. Outside the allowed window it requires approved templates.

- `Can it connect to my CRM or WhatsApp?`
  Not in this repo yet. The current version is the safe backend foundation and demo layer.

### How to package it
Recommended packaging:
- Pilot
  one branch, one lead channel, local or private deployment, operator training
- Growth
  multiple staff users, reporting workflows, business-data updates, monitored prompts
- Custom
  CRM integration, real messaging connector, hosted environment, analytics expansion

### How to price the first deals
For the first few customers, sell an implementation plus monthly support rather than pure usage pricing.

A sensible early packaging model is:
- setup fee for onboarding, business rules, FAQs, templates, and deployment
- monthly platform fee for support and updates
- optional services fee for custom integrations later

This is easier to sell than per-message pricing when the system is still being operationalized.

## How To Run A Good Internal Demo
- Use seeded leads and fixed example messages.
- Show one success path and one escalation path.
- Show that policy blocks unsafe outbound behavior.
- Show the admin API docs to prove the data model is typed and inspectable.
- Keep the story around conversion and control, not AI novelty.

## Recommended Next Steps Before Selling Aggressively
- Replace in-memory repositories with durable storage.
- Add a simple internal web UI for operators and owners.
- Connect one real inbound source.
- Connect one real outbound channel with policy-safe delivery.
- Add deployment, monitoring, and audit retention.

## Current Risks And Limitations
- State resets when services restart.
- No live third-party integration is present in this repo.
- The OpenAI path is optional and requires a real API key.
- The admin API uses placeholder RBAC, not production identity.

## Where To Look In The Code
- Orchestrator entrypoint: [apps/orchestrator/src/gym_orchestrator/main.py](C:\Users\techb\OneDrive\Desktop\newthing\apps\orchestrator\src\gym_orchestrator\main.py)
- OpenAI adapter: [apps/orchestrator/src/gym_orchestrator/openai_adapter.py](C:\Users\techb\OneDrive\Desktop\newthing\apps\orchestrator\src\gym_orchestrator\openai_adapter.py)
- Shared business rules: [packages/common/src/gym_common/service_layer.py](C:\Users\techb\OneDrive\Desktop\newthing\packages\common\src\gym_common\service_layer.py)
- WhatsApp policy: [packages/common/src/gym_common/policy.py](C:\Users\techb\OneDrive\Desktop\newthing\packages\common\src\gym_common\policy.py)
- Admin API: [apps/admin_api/src/gym_admin_api/main.py](C:\Users\techb\OneDrive\Desktop\newthing\apps\admin_api\src\gym_admin_api\main.py)
- MCP server: [services/gym_ops_mcp/src/gym_ops_mcp/mcp_server.py](C:\Users\techb\OneDrive\Desktop\newthing\services\gym_ops_mcp\src\gym_ops_mcp\mcp_server.py)
