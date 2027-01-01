"""mena_verify as an MCP server, so other agents and MCP clients can use its tools.

    python -m mena_verify.mcp_server

Tools are read from mena_verify's own commands (mena_verify.claims_cli); commands that serve,
send, publish or delete are not offered. See agent_mcp.py.
"""

from __future__ import annotations

from .agent_mcp import serve, tools_for

ENTRIES = ["mena_verify.claims_cli:main"]
NAME = "mena_verify"
VERSION = "0.2.0"


def main() -> None:
    serve(NAME, VERSION, ENTRIES[0], tools_for(ENTRIES))


if __name__ == "__main__":
    main()
