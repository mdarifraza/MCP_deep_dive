# Model Context Protocol (MCP) Trilogy — Complete Playlist Guide

Comprehensive study guide and step-by-step reference covering the entire **CampusX MCP Playlist** (Trailer -> Why -> What -> How).

- **Playlist:** https://youtube.com/playlist?list=PLKnIA16_Rmva_oZ9F4ayUu9qcWgF7Fyc0
- **Local Expense Tracker Repo:** https://github.com/campusx-official/expense-tracker-mcp-server
- **Remote MCP Server Repo:** https://github.com/campusx-official/test-remote-mcp-server
- **MCP Client Repo:** https://github.com/campusx-official/mcp-client
- **Community Server Directory:** https://github.com/punkpeye/awesome-mcp-servers

---

## 1. Playlist Map (8 Videos)

| # | Video | Phase | Core Focus |
| --- | --- | --- | --- |
| 1 | Model Context Protocol \| Mini Playlist | Trailer | Motivation and end-to-end newsletter workflow demo |
| 2 | Model Context Protocol — The Why | Why | Solving the $N \times M$ integration problem with an open standard |
| 3 | MCP Architecture | What | Host, Client, Server, transports (`stdio` vs. HTTP), and primitives |
| 4 | The MCP Lifecycle | What | Initialization, capability negotiation, JSON-RPC operation, and shutdown |
| 5 | How to Connect MCP Servers to Claude Desktop | How (1) | Connectors vs. `claude_desktop_config.json` (File System, Manim, Drive, X, Weather) |
| 6 | How to Build Local MCP Servers | How (2) | FastMCP, MCP Inspector, SQLite Expense Tracker, JSON resources, `FastMCP.from_fastapi` |
| 7 | How to Build & Deploy Remote MCP Servers | How (3) | Streamable HTTP, FastMCP Cloud, `aiosqlite`, writable temp DB, `FastMCP.as_proxy` |
| 8 | How to Build MCP Clients | How (4) | `MultiServerMCPClient`, `ChatOpenAI.bind_tools`, `ToolMessage` loop, Streamlit GUI |

---

## 2. Part I & II: Why MCP, Architecture & Lifecycle

### 2.1 Why MCP Exists ($N \times M \rightarrow N + M$)

Without a shared protocol, connecting $N$ AI applications (Claude, IDEs, custom agents) to $M$ tools/data sources requires $N \times M$ custom glue integrations. MCP standardizes the boundary so each client implements MCP once and each tool exposes an MCP server once.

### 2.2 Core Architecture

```mermaid
flowchart LR
    subgraph Host["AI Host (Claude Desktop / Custom App)"]
        LLM[LLM]
        C1[MCP Client 1]
        C2[MCP Client 2]
        LLM <--> C1
        LLM <--> C2
    end

    C1 <-->|stdio JSON-RPC 2.0| S1[Local MCP Server]
    C2 <-->|Streamable HTTP| S2[Remote MCP Server]

    S1 --> FS[(Local Files / SQLite)]
    S2 --> API[(Cloud DB / SaaS APIs)]
```

| Role | Responsibility |
| --- | --- |
| **Host** | User-facing AI application managing LLM calls, permissions, and client instances |
| **Client** | Protocol connector inside the host maintaining a 1:1 stateful session with one server |
| **Server** | Lightweight program exposing capabilities over JSON-RPC 2.0 |

### 2.3 Server Primitives

| Primitive | Controlled By | Purpose | Example |
| --- | --- | --- | --- |
| **Tools** | Model (with user approval) | Executable functions with side effects or queries | `add_expense`, `summarize`, `roll_dice` |
| **Resources** | Application / User | Read-only structured context attached to prompts | `expense://categories` (`categories.json`) |
| **Prompts** | User | Reusable prompt templates exposed by the server | Pre-built analysis or workflow templates |

### 2.4 MCP Lifecycle (JSON-RPC 2.0)

```mermaid
sequenceDiagram
    participant Client as MCP Client
    participant Server as MCP Server

    Note over Client,Server: 1. Initialization
    Client->>Server: initialize (protocolVersion, clientInfo, capabilities)
    Server-->>Client: InitializeResult (serverInfo, capabilities)
    Client->>Server: notifications/initialized

    Note over Client,Server: 2. Operation
    Client->>Server: tools/list & resources/list
    Server-->>Client: Available tools & resources
    Client->>Server: tools/call (name, arguments)
    Server-->>Client: Tool result

    Note over Client,Server: 3. Shutdown
    Client->>Server: Close stdio pipe / HTTP session
```

---

## 3. Part III-A: Connecting Existing Servers to Claude Desktop

### 3.1 Connectors vs. `claude_desktop_config.json`

| Feature | Built-in Connectors | JSON Config File |
| --- | --- | --- |
| Setup | One-click UI toggle + OAuth | Manual JSON entry + restart |
| Best for | Curated tools (File System, Google Drive, Slack) | Custom, local, and community GitHub servers |
| Trade-off | Easy & managed, limited catalog | Universal coverage, sensitive to paths & syntax |

Config file locations:
- **macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

### 3.2 Sample `claude_desktop_config.json`

```json
{
  "mcpServers": {
    "manim-server": {
      "command": "/ABSOLUTE/PATH/TO/python3",
      "args": ["/ABSOLUTE/PATH/TO/manim-mcp-server/src/manim_server.py"],
      "env": {
        "MANIM_EXECUTABLE": "/ABSOLUTE/PATH/TO/manim"
      }
    },
    "twitter-mcp": {
      "command": "npx",
      "args": ["-y", "twitter-mcp"],
      "env": {
        "API_KEY": "YOUR_X_API_KEY",
        "API_SECRET_KEY": "YOUR_X_API_SECRET",
        "ACCESS_TOKEN": "YOUR_X_ACCESS_TOKEN",
        "ACCESS_TOKEN_SECRET": "YOUR_X_ACCESS_TOKEN_SECRET"
      }
    },
    "weather": {
      "command": "/ABSOLUTE/PATH/TO/uvx",
      "args": ["--from", "git+https://github.com/adhikasp/mcp-weather", "mcp-weather"],
      "env": {
        "ACCUWEATHER_API_KEY": "YOUR_ACCUWEATHER_API_KEY"
      }
    }
  }
}
```

Key rules:
- Fully quit and restart Claude Desktop after every config edit.
- Always use full binary paths (`which python3`, `which uv`, `which uvx` on macOS/Linux; `where` on Windows).
- For File System connector, grant access only to specific folders (such as `Desktop`).

---

## 4. Part III-B: Building a Local MCP Server with FastMCP

### 4.1 Official SDK vs. FastMCP 2.0

- **`mcp[cli]`**: Official low-level Python SDK (`mcp.server`, `mcp.client`, `mcp.cli`), bundling FastMCP 1.0.
- **`fastmcp`**: Standalone FastMCP 2.0 library (`uv add fastmcp`) that removes boilerplate via `@mcp.tool` and `@mcp.resource` decorators.

### 4.2 Setup & Debug Workflow

```bash
pip install uv
mkdir expense-tracker-mcp-server && cd expense-tracker-mcp-server
uv init .
uv add fastmcp

# Debug tools & inspect raw JSON-RPC messages
uv run fastmcp dev main.py

# Register in Claude Desktop
uv run fastmcp install claude-desktop main.py
```

### 4.3 Local Expense Tracker (`main.py`)

- Uses SQLite (`expenses.db`) with columns: `id`, `date`, `amount`, `category`, `subcategory`, `note`.
- Exposes three tools (`add_expense`, `list_expenses`, `summarize`) plus a JSON resource (`expense://categories`) so Claude selects consistent category/subcategory names instead of drifting across synonyms.
- Existing FastAPI apps can also be converted in two lines using `FastMCP.from_fastapi(app=app, name="...")`.

---

## 5. Part III-C: Deploying a Remote MCP Server (FastMCP Cloud)

### 5.1 Local (`stdio`) vs. Remote (`http`)

- **Local (`stdio`):** `mcp.run()` — launched as a child process by the client.
- **Remote (`http`):** `mcp.run(transport="http", host="0.0.0.0", port=8000)` — runs over Streamable HTTP and scales to multiple clients.

### 5.2 Deployment Steps

1. Push `main.py` and `categories.json` to GitHub (keep `.db` files in `.gitignore`).
2. Sign in at [fastmcp.cloud](https://fastmcp.cloud) -> **Deploy from your own code** -> select repo & `main.py`.
3. Copy the hosted endpoint URL (`https://<project>.fastmcp.app/mcp`).
4. Connect in Claude Desktop via **Settings -> Connectors -> Add custom connector** (Pro), or run a local `stdio` bridge on the Free plan:

```python
from fastmcp import FastMCP

mcp = FastMCP.as_proxy("https://<YOUR_PROJECT>.fastmcp.app/mcp", name="Expense Proxy")

if __name__ == "__main__":
    mcp.run()
```

### 5.3 Remote Production Fixes

- **Read-only container storage:** Write SQLite to a writable temp path (`tempfile.gettempdir()`) or use an external managed database (Postgres / Turso) for durable persistence.
- **Non-blocking concurrency:** Convert tools to `async def` and replace `sqlite3` with `aiosqlite` (`uv add aiosqlite`).
- **Multi-user isolation:** Add authentication and a `user_id` column before sharing a single remote URL across multiple users.

---

## 6. Part III-D: Building a Custom Multi-Server MCP Client

### 6.1 Setup

```bash
mkdir mcp-client && cd mcp-client
uv init .
uv add langchain langchain-openai langchain-mcp-adapters python-dotenv streamlit
```

### 6.2 Client Execution Pattern (`MultiServerMCPClient`)

```python
import asyncio
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_openai import ChatOpenAI

load_dotenv()

SERVERS = {
    "math": {
        "transport": "stdio",
        "command": "/ABSOLUTE/PATH/TO/uv",
        "args": ["run", "fastmcp", "run", "/ABSOLUTE/PATH/TO/mcp-math-server/main.py"],
    },
    "expense": {
        "transport": "streamable_http",
        "url": "https://<YOUR_PROJECT>.fastmcp.app/mcp",
    },
}


async def run_chat(prompt: str) -> str:
    client = MultiServerMCPClient(SERVERS)
    tools = await client.get_tools()
    named_tools = {t.name: t for t in tools}

    llm_with_tools = ChatOpenAI(model="gpt-5").bind_tools(tools)
    messages = [HumanMessage(content=prompt)]

    first = await llm_with_tools.ainvoke(messages)
    if not getattr(first, "tool_calls", None):
        return first.content

    messages.append(first)
    for tc in first.tool_calls:
        res = await named_tools[tc["name"]].ainvoke(tc.get("args") or {})
        messages.append(ToolMessage(tool_call_id=tc["id"], content=str(res)))

    final = await llm_with_tools.ainvoke(messages)
    return final.content


if __name__ == "__main__":
    print(asyncio.run(run_chat("What is 231423 mod 7?")))
```

Run the Streamlit UI version with:

```bash
uv run streamlit run client2.py
```

---

## 7. Master Troubleshooting Checklist

| Symptom | Cause | Fix |
| --- | --- | --- |
| Server fails to start in Claude Desktop | GUI app cannot resolve bare `uv` / `python3` | Use full binary paths from `which` / `where` |
| JSON config ignored | Trailing comma or malformed JSON | Validate JSON and place all servers under one `"mcpServers"` key |
| Remote SQLite write fails | Hosting container root directory is read-only | Store `.db` in a writable directory or external DB |
| Client crashes on normal chat | `response.tool_calls` is empty | Check `if not getattr(response, "tool_calls", None):` before looping |
| OpenAI `ToolMessage` error | Missing `tool_call_id` or prior `AIMessage` | Append `first` (`AIMessage`) then `ToolMessage(tool_call_id=tc["id"], ...)` |
