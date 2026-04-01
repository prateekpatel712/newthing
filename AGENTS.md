# AGENTS.md

## Project
Gym Growth System

## Mission
Build a production-ready gym lead conversion system for Indian gym owners.

## Working Rules
- Read this file before coding.
- Inspect the existing module before changing it.
- Prefer simple, auditable designs over clever ones.
- Do not add dependencies unless they are clearly necessary.
- Every new module must include tests.
- Every public function must have type hints and a docstring.
- Update `README.md` and `docs/BUILD_LOG.md` when behavior changes.

## OpenAI And MCP Rules
- Read the bundled OpenAI developer docs or official OpenAI docs MCP guidance before changing Responses API, tool calling, structured outputs, or Codex MCP configuration.
- Keep all OpenAI-specific code isolated in one adapter module.
- Use the Responses API plus the remote `gym_ops` MCP server at runtime.
- Pass only approved MCP tools to the model for the current task.
- Never expose dangerous tools unless explicitly requested.

## Data And Schema Rules
- Every model-generated operational object must use typed Pydantic schemas.
- Use strict validation and forbid unexpected fields.
- Do not place business logic in schema modules.
- Keep pricing and money values as integer paise fields when relevant.

## Business Write Rules
- The model must never write directly to third-party services.
- All business writes must flow through business-rule service functions and then through `gym_ops` tools.
- Enforce WhatsApp policy server-side: opt-in state, 24-hour service window, approved templates outside the window, and explicit audit logging.
- Reject unsafe writes with explicit typed errors.

## Scope Rules
- First version is limited to inbound messages, FAQ answers, lead qualification, trial booking, follow-up scheduling, and owner summaries.
- Do not implement payments, refunds, custom discounts beyond policy, or outbound campaigns without explicit opt-in logic.
- Do not invent pricing, schedules, trainer availability, branch details, telephony APIs, or CRM APIs.

## Verification Rules
- After each major implementation step, run lint, typecheck, and the relevant tests.
- Do not claim a live integration unless credentials, configuration, and tested code are actually present.
- If something is ambiguous, choose the simplest enterprise-style implementation and document the tradeoff.

