# Build & Deploy Remote MCP Servers with FastMCP

Step-by-step build, deployment, and troubleshooting guide based on the CampusX video: **How to Build & Deploy Remote MCP Servers | MCP Trilogy | CampusX**.

- Video: https://youtu.be/GF7-ZzUausU?si=MwYe5RSdZ938dvvg
- Reference Repo: https://github.com/campusx-official/test-remote-mcp-server
- Quick Revision Doc: https://docs.google.com/document/d/1QyQKI8s23L3QQQwaq6sabsw4dqbYJngXswK-94tsL78/edit?usp=sharing
- MindMap: https://whimsical.com/remote-mcp-servers-XvEKLRbGEZU8wEUPzmSBgo

---

## 1. Local vs. Remote MCP Architecture

```mermaid
flowchart LR
    subgraph Direct["Option A: Direct Remote Connection (Claude Pro)"]
        C1[Claude Desktop] <-->|Streamable HTTP| R1[FastMCP Cloud Server]
    end

    subgraph Proxy["Option B: Free-Plan Local Proxy Bridge"]
        C2[Claude Desktop] <-->|stdio| P1[Local Proxy FastMCP.as_proxy]
        P1 <-->|Streamable HTTP| R2[FastMCP Cloud Server]
    end

    R1 --> DB1[(Writable SQLite /tmp/expenses.db)]
    R2 --> DB2[(Writable SQLite /tmp/expenses.db)]
```

| Dimension | Local MCP Server (`stdio`) | Remote MCP Server (`http`) |
| --- | --- | --- |
| Where it runs | Same machine as Claude Desktop | Hosted server on the internet (`fastmcp.cloud`) |
| Transport | `stdio` (`mcp.run()`) | Streamable HTTP (`mcp.run(transport="http", ...)`) |
| Latency | Fastest (local IPC) | Network round-trip latency |
| Multi-client & Compute | Single local user | Shared URL across many clients + cloud compute |

---

## 2. Step 1: Scaffold a Simple Remote MCP Server

1. Install `uv` and create a project directory:

```bash
pip install uv
mkdir test-remote-mcp-server
cd test-remote-mcp-server
```

2. Initialize `uv` and install `fastmcp`:

```bash
uv init .
uv add fastmcp
```

3. Replace `main.py` with a minimal HTTP-enabled MCP server (the only code difference from a local server is `transport="http"`, `host`, and `port`):

```python
import random
from fastmcp import FastMCP

mcp = FastMCP(name="Simple Calculator Server")


@mcp.tool
def add(a: float, b: float) -> float:
    """Add two numbers."""
    return a + b


@mcp.tool
def random_number(min_val: int = 1, max_val: int = 100) -> int:
    """Generate a random integer within an inclusive range."""
    return random.randint(min_val, max_val)


@mcp.resource("info://server")
def server_info() -> str:
    """Return basic metadata about this remote MCP server."""
    return "Simple Calculator Remote MCP Server powered by FastMCP"


if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8000)
```

---

## 3. Step 2: Run & Debug Locally with MCP Inspector

1. Start the HTTP server:

```bash
uv run main.py
```

2. Open a second terminal and launch **MCP Inspector**:

```bash
uv run fastmcp dev main.py
```

3. In MCP Inspector:
   - Set **Transport** to **Streamable HTTP**.
   - Click **Connect**.
   - Verify **Resources** (`info://server`) and **Tools** (`add`, `random_number`) execute cleanly.

---

## 4. Step 3: Push to GitHub & Deploy on FastMCP Cloud

```mermaid
sequenceDiagram
    participant Dev as Local VS Code
    participant GH as GitHub Repo
    participant Cloud as FastMCP Cloud
    participant Client as Claude Desktop

    Dev->>GH: git push origin main
    GH->>Cloud: Webhook triggers auto-build
    Cloud-->>Client: Exposes hosted HTTPS /mcp URL
```

1. Push your folder to GitHub:

```bash
git init
git add .
git commit -m "Initial remote MCP server"
git branch -M main
git remote add origin https://github.com/<YOUR_USERNAME>/test-remote-mcp-server.git
git push -u origin main
```

2. Go to [fastmcp.cloud](https://fastmcp.cloud) and sign in with GitHub.
3. Click **Deploy from your own code** -> select `test-remote-mcp-server`.
4. Set the entrypoint to `main.py` and click **Deploy**.
5. Copy the generated hosted MCP endpoint URL (for example `https://<project>.fastmcp.app/mcp`).

---

## 5. Step 4: Connect to Claude Desktop

### Option A: Custom Connector (Claude Pro)

1. Open **Claude Desktop** -> **Settings** -> **Connectors**.
2. Scroll down and click **Add custom connector**.
3. Enter a display name and paste your FastMCP Cloud URL.
4. Click **Add**, then fully quit and restart Claude Desktop.

### Option B: Free-Plan Workaround (`FastMCP.as_proxy`)

If **Add custom connector** is unavailable on your plan, run a tiny local `stdio` proxy that forwards calls to your hosted server:

1. Create a new folder `proxy-server`, initialize `uv`, and add `fastmcp`:

```bash
mkdir proxy-server
cd proxy-server
uv init .
uv add fastmcp
```

2. Put this in `proxy-server/main.py`:

```python
from fastmcp import FastMCP

mcp = FastMCP.as_proxy(
    "https://<YOUR_PROJECT>.fastmcp.app/mcp",
    name="Remote Expense Tracker Proxy",
)

if __name__ == "__main__":
    mcp.run()
```

3. Test in MCP Inspector (`STDIO` transport):

```bash
uv run fastmcp dev main.py
```

4. Install into Claude Desktop:

```bash
uv run fastmcp install claude-desktop main.py
```

5. If Claude Desktop reports a startup error, open **Settings -> Developer -> Edit Config** and replace `"command": "uv"` with the full path from `which uv` (macOS/Linux) or `where uv` (Windows), then restart Claude Desktop.

---

## 6. Step 5: Convert the Expense Tracker to an Async, Cloud-Writable Remote Server

Deploying the local SQLite Expense Tracker directly to FastMCP Cloud exposes two runtime issues, plus one architectural limitation:

| Issue | Symptom | Fix |
| --- | --- | --- |
| Read-only filesystem | `attempt to write a readonly database` when adding expenses | Store `expenses.db` in a writable directory (such as `/tmp/expenses.db`) |
| Blocking concurrency | Synchronous `sqlite3` blocks other remote clients during DB calls | Use `aiosqlite` + `async def` tools |
| Shared multi-user table | All remote users read/write the same unauthenticated table | Add authentication + `user_id` scoping in production |

1. Add `aiosqlite` and keep `expenses.db` out of Git:

```bash
uv add aiosqlite
echo "expenses.db" >> .gitignore
```

2. Keep `categories.json` in the repo root (read-only resource):

```json
{
  "Transport": ["Cab", "Metro", "Fuel", "Flight"],
  "Food": ["Groceries", "Dining", "Coffee"],
  "Education": ["Courses", "Books"],
  "Health": ["Pharmacy", "Doctor"],
  "Entertainment": ["Streaming", "Movies"]
}
```

3. Update `main.py` with async database operations and a writable DB directory:

```python
import os
import tempfile
import aiosqlite
from fastmcp import FastMCP

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CATEGORIES_PATH = os.path.join(BASE_DIR, "categories.json")

DATA_DIR = os.path.join(tempfile.gettempdir(), "expense_tracker_mcp")
os.makedirs(DATA_DIR, exist_ok=True)
DB_PATH = os.path.join(DATA_DIR, "expenses.db")

mcp = FastMCP(name="Remote Expense Tracker")


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                subcategory TEXT DEFAULT '',
                note TEXT DEFAULT ''
            )
            """
        )
        await db.commit()


@mcp.tool
async def add_expense(
    date: str,
    amount: float,
    category: str,
    subcategory: str = "",
    note: str = "",
) -> dict:
    """Add a new expense entry to the database."""
    await init_db()
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            """
            INSERT INTO expenses (date, amount, category, subcategory, note)
            VALUES (?, ?, ?, ?, ?)
            """,
            (date, amount, category, subcategory, note),
        )
        await db.commit()
        return {"status": "ok", "id": cur.lastrowid}


@mcp.tool
async def list_expenses(start_date: str, end_date: str) -> list[dict]:
    """List expenses within an inclusive YYYY-MM-DD date range."""
    await init_db()
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """
            SELECT id, date, amount, category, subcategory, note
            FROM expenses
            WHERE date BETWEEN ? AND ?
            ORDER BY date ASC, id ASC
            """,
            (start_date, end_date),
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]


@mcp.tool
async def summarize(
    start_date: str,
    end_date: str,
    category: str | None = None,
) -> list[dict]:
    """Summarize expenses by category within an inclusive date range."""
    await init_db()
    query = """
        SELECT category, SUM(amount) AS total_amount
        FROM expenses
        WHERE date BETWEEN ? AND ?
    """
    params: list = [start_date, end_date]

    if category:
        query += " AND category = ?"
        params.append(category)

    query += " GROUP BY category ORDER BY category ASC"

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(query, params) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]


@mcp.resource("expense://categories", mime_type="application/json")
def categories() -> str:
    """Return allowed expense categories and subcategories."""
    with open(CATEGORIES_PATH, "r", encoding="utf-8") as f:
        return f.read()


if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8000)
```

4. Push to GitHub to trigger an automatic FastMCP Cloud redeploy:

```bash
git add .
git commit -m "Convert Expense Tracker to async remote server"
git push origin main
```

---

## 7. Production Checklist & Next Steps

- Ephemeral storage note: `/tmp` makes SQLite writable on FastMCP Cloud, but container restarts can reset local temp files; use hosted Postgres or Turso/LibSQL for durable multi-session storage.
- Multi-tenant security: add authentication (OAuth / API tokens) and a `user_id` column before sharing a single remote Expense Tracker URL across real users.
- Next in the trilogy: build your own custom MCP client and implement authentication, sessions, sampling, and elicitation.
