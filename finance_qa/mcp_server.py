from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from typing import Annotated
from pydantic import Field
from dotenv import load_dotenv
import os

from .tools import search_documents

mcp = MCPServer("finance-qa")

@mcp.tool(name="search_documents")
def search_documents_mcp(query: Annotated[str, Field(min_length=1, max_length=200)]) -> dict: 

    """ Search official Canada.ca pages (TFSA, RRSP, FHSA rules and limits) and Bank of 
        Canada pages (policy rate decisions). Returns the 3 most relevant passages with 
        their URLs. Use it for any rule, limit, age or deadline. CRA pages call yearly 
        maximums 'dollar limits': for a limit in a given year, search e.g. 
        'TFSA dollar limit 2022'.
        """

    result = search_documents(query)

    if "error" in result: 
        raise ToolError(f"There was an error with query {query!r}: {result["error"]}")

    return result

if __name__ == "__main__": 
    load_dotenv()

    if os.getenv("MCP_TRANSPORT") == "streamable-http": 
        mcp.run(transport=os.getenv("MCP_TRANSPORT"), host="0.0.0.0", port=int(os.getenv("PORT", "8000")), stateless_http=True)
    else: 
        mcp.run(transport=os.getenv("MCP_TRANSPORT", "stdio"))