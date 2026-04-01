"""ASGI entry point for the gym_ops MCP server."""

from gym_ops_mcp.mcp_server import create_app

app = create_app()

