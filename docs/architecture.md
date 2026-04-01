# Architecture

## Overview
The Gym Growth System monorepo contains three deployable FastAPI services and two shared packages. The runtime path is: inbound event -> orchestrator -> OpenAI Responses adapter -> approved `gym_ops` MCP tools -> business-rule service layer -> in-memory repositories.

## Boundaries
- The model never writes directly to repositories or external services.
- All business writes flow through service-layer command functions.
- WhatsApp policy checks happen before queueing any outbound message.
- Admin writes also use the same business-rule functions as MCP tools.

## Packages
- `gym_schemas`: strict operational models and JSON schema export
- `gym_common`: repositories, errors, retries, logging helpers, policy checks, reporting jobs, and service layer
- `gym_ops_mcp`: bearer-protected MCP server mounted at `/mcp`
- `gym_orchestrator`: inbound processor plus OpenAI Responses adapter
- `gym_admin_api`: internal API for views and controlled updates

## Persistence
v1 uses in-memory repositories behind typed interfaces. Future persistence changes should replace repository implementations without changing service-layer contracts or API schemas.

