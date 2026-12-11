from fastmcp import FastMCP
import random
import json

# Create FastMCP server
mcp = FastMCP("Simple Calculator Server")


# =========================
# TOOL 1: Add two numbers
# =========================
@mcp.tool
def add(a: int, b: int) -> int:
    """
    Add two numbers together.

    Args:
        a: First number
        b: Second number

    Returns:
        Sum of a and b
    """
    return a + b


# =========================
# TOOL 2: Generate random number
# =========================
@mcp.tool
def random_number(
    min_val: int = 1,
    max_val: int = 100
) -> int:
    """
    Generate a random number within a range.

    Args:
        min_val: Minimum value
        max_val: Maximum value

    Returns:
        Random integer between min_val and max_val
    """
    return random.randint(min_val, max_val)


# =========================
# RESOURCE: Server information
# =========================
@mcp.resource("info://server")
def server_info() -> str:
    """
    Get information about this MCP server.
    """

    info = {
        "name": "Simple Calculator Server",
        "version": "1.0.0",
        "description": "A basic remote MCP server with math tools",
        "tools": [
            "add",
            "random_number"
        ],
        "author": "Md Arif Raza"
    }

    return json.dumps(info, indent=2)


# =========================
# RUN REMOTE MCP SERVER
# =========================
if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=8000
    )