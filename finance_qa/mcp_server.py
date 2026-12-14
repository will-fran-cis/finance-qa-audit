"""MCP server exposing search_documents.

Local (default): stdio, started by Claude Code with `claude mcp add`.
Deployed: MCP_TRANSPORT=streamable-http listens on 0.0.0.0:$PORT and requires
"Authorization: Bearer <MCP_API_KEY>" on every request.
"""
import os
import secrets
from typing import Annotated

from dotenv import load_dotenv
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from .config import ConfigError
from .tools import search_documents

mcp = MCPServer("finance-qa")


@mcp.tool(name="search_documents")
def search_documents_mcp(query: Annotated[str, Field(min_length=1, max_length=200)]) -> dict:
    """Search official Canada.ca pages (TFSA, RRSP, FHSA rules and limits) and Bank of
    Canada pages (policy rate decisions). Returns the 3 most relevant passages with
    their URLs. Use it for any rule, limit, age or deadline. CRA pages call yearly
    maximums 'dollar limits': for a limit in a given year, search e.g.
    'TFSA dollar limit 2022'.
    """
    result = search_documents(query)
    if "error" in result:
        raise ToolError(f"There was an error with query {query!r}: {result['error']}")
    return result


class ApiKeyMiddleware(BaseHTTPMiddleware):
    """Reject any request without the right "Authorization: Bearer <key>" header."""

    def __init__(self, app, api_key: str):
        super().__init__(app)
        # Bytes, not str: compare_digest raises TypeError on non-ASCII strings,
        # which would turn a junk header into a 500 instead of a 401
        self.expected = f"Bearer {api_key}".encode()

    async def dispatch(self, request, call_next):
        sent = request.headers.get("authorization", "").encode()
        # Takes the same time however many characters match, so no timing attack
        if not secrets.compare_digest(sent, self.expected):
            return JSONResponse({"error": "unauthorized"}, status_code=401)
        return await call_next(request)


def run_http() -> None:
    """Serve over HTTP with API-key auth, on the port the platform gives us."""
    import uvicorn  # only needed in HTTP mode

    api_key = os.getenv("MCP_API_KEY")
    if not api_key:
        # Never run a public server without auth because a variable was missing
        raise ConfigError("MCP_API_KEY is not set: refusing to serve HTTP without auth")

    app = mcp.streamable_http_app(stateless_http=True, host="0.0.0.0")
    app.add_middleware(ApiKeyMiddleware, api_key=api_key)
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))


if __name__ == "__main__":
    load_dotenv()
    transport = os.getenv("MCP_TRANSPORT", "stdio")
    if transport == "streamable-http":
        run_http()
    else:
        mcp.run(transport=transport)
