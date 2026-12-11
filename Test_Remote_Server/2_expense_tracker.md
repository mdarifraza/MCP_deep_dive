# Build a Local MCP Server with FastMCP (Expense Tracker)

Step-by-step build guide based on the CampusX video: **How to Build Local MCP Servers | MCP Trilogy | CampusX**.

- Video: https://youtu.be/tc2oOznpdE0?si=xTBGZicYU1vMgYe-
- Reference Code: https://github.com/campusx-official/expense-tracker-mcp-server
- Quick Revision Doc: https://docs.google.com/document/d/1xLHPVi07Jy3vZUjDNnC7BivUpN1Ro0aYDxP09yD3pzs/edit?usp=sharing

## 1. Architecture Overview

```mermaid
flowchart LR
    user[User Prompt] --> host[Claude Desktop]
    host <-->|stdio JSON-RPC| mcp[FastMCP Server main.py]
    mcp --> db[(SQLite expenses.db)]
    mcp --> res[categories.json Resource]
```

## 2. Official MCP SDK vs. FastMCP 2.0

| Dimension | Official MCP SDK (`mcp[cli]`) | FastMCP 2.0 (`fastmcp`) |
| --- | --- | --- |
| Role | Low-level protocol SDK (`mcp.server`, `mcp.client`, `mcp.cli`) | Developer-friendly layer built for fast server authoring |
| FastMCP version | Bundles FastMCP 1.0 (`mcp.server.fastmcp`) | Standalone FastMCP 2.0 package |
| Install | `pip install "mcp[cli]"` | `pip install fastmcp` or `uv add fastmcp` |
| Analogy | TensorFlow / WSGI | Keras / Flask |

## 3. Step 1: Set Up Project with `uv`

1. Install `uv`:

```bash
pip install uv
```

2. Create a project folder and open it in VS Code:

```bash
mkdir expense-tracker-mcp-server
cd expense-tracker-mcp-server
```

3. Initialize the project and add `fastmcp`:

```bash
uv init .
uv add fastmcp
```

4. Verify the installation:

```bash
uv run fastmcp version
```

## 4. Step 2: Build a Smoke-Test Server

Replace `main.py` with two small tools to verify the workflow before adding SQLite:

```python
import random
from fastmcp import FastMCP

mcp = FastMCP(name="Demo Server")


@mcp.tool
def roll_dice(n_dice: int = 1) -> list[int]:
    """Roll n_dice 6-sided dice and return the results."""
    return [random.randint(1, 6) for _ in range(n_dice)]


@mcp.tool
def add_numbers(a: float, b: float) -> float:
    """Add two numbers together."""
    return a + b


if __name__ == "__main__":
    mcp.run()
```

## 5. Step 3: Debug with MCP Inspector

Test tools before wiring Claude Desktop:

```bash
uv run fastmcp dev main.py
```

1. Confirm transport is `STDIO` and click **Connect**.
2. Open **Tools** -> **List Tools** (`tools/list`).
3. Run `add_numbers` or `roll_dice` and inspect the JSON-RPC history.

Optional direct run check:

```bash
uv run fastmcp run main.py
```

## 6. Step 4: Connect to Claude Desktop

1. Install your server into Claude Desktop:

```bash
uv run fastmcp install claude-desktop main.py
```

2. Fully quit and restart Claude Desktop.
3. If Claude Desktop fails to connect:
   - Open **Settings -> Developer -> Edit Config**.
   - Find the full `uv` binary path (`which uv` on macOS/Linux, `where uv` on Windows).
   - Replace `"command": "uv"` with that absolute path.
   - Save, fully quit, and restart Claude Desktop.

Config file locations:

- **macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

## 7. Step 5: Build the SQLite Expense Tracker

### 7.1 Table Schema

| Column | Type | Purpose |
| --- | --- | --- |
| `id` | `INTEGER PRIMARY KEY AUTOINCREMENT` | Unique row ID |
| `date` | `TEXT NOT NULL` | ISO date (`YYYY-MM-DD`) |
| `amount` | `REAL NOT NULL` | Expense amount |
| `category` | `TEXT NOT NULL` | Top-level category |
| `subcategory` | `TEXT DEFAULT ''` | Optional sub-category |
| `note` | `TEXT DEFAULT ''` | Short description |

### 7.2 Create `categories.json`

```json
{
  "Transport": ["Cab", "Metro", "Fuel", "Flight"],
  "Food": ["Groceries", "Dining", "Coffee"],
  "Education": ["Courses", "Books"],
  "Health": ["Pharmacy", "Doctor"],
  "Entertainment": ["Streaming", "Movies"]
}
```

### 7.3 Write `main.py` (Tools + Resource)

```python
import os
import sqlite3
from fastmcp import FastMCP

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "expenses.db")
CATEGORIES_PATH = os.path.join(BASE_DIR, "categories.json")

mcp = FastMCP(name="Expense Tracker")


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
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


init_db()


@mcp.tool
def add_expense(
    date: str,
    amount: float,
    category: str,
    subcategory: str = "",
    note: str = "",
) -> dict:
    """Add a new expense entry to the database."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            """
            INSERT INTO expenses (date, amount, category, subcategory, note)
            VALUES (?, ?, ?, ?, ?)
            """,
            (date, amount, category, subcategory, note),
        )
        return {"status": "ok", "id": cur.lastrowid}


@mcp.tool
def list_expenses(start_date: str, end_date: str) -> list[dict]:
    """List all expense entries within an inclusive YYYY-MM-DD date range."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT id, date, amount, category, subcategory, note
            FROM expenses
            WHERE date BETWEEN ? AND ?
            ORDER BY date ASC, id ASC
            """,
            (start_date, end_date),
        ).fetchall()
        return [dict(row) for row in rows]


@mcp.tool
def summarize(
    start_date: str,
    end_date: str,
    category: str | None = None,
) -> list[dict]:
    """Summarize expenses by category within an inclusive date range."""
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

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]


@mcp.resource("expense://categories", mime_type="application/json")
def categories() -> str:
    """Return allowed expense categories and subcategories."""
    with open(CATEGORIES_PATH, "r", encoding="utf-8") as f:
        return f.read()


if __name__ == "__main__":
    mcp.run()
```

### 7.4 Restart and Enforce Categories

1. Save `main.py` and `categories.json`, then restart Claude Desktop.
2. Test adding, listing by date range, and summarizing by category.
3. To stop drift like `Transport` vs. `Transportation`, click `+` in Claude Desktop -> **Add from Expense Tracker** -> select `categories`.
4. Tell Claude to pick `category` and `subcategory` from that attached resource.

## 8. Step 6: Reuse an Existing FastAPI App

If your product already exposes a FastAPI backend (`app` in `api.py`), wrap it instead of duplicating logic:

```python
from fastmcp import FastMCP
from api import app

mcp = FastMCP.from_fastapi(app=app, name="Expense Tracker API")

if __name__ == "__main__":
    mcp.run()
```

1. Inspect it first:

```bash
uv run fastmcp dev server.py
```

2. Remove the older duplicate Expense Tracker entry from `claude_desktop_config.json`.
3. Install `server.py` into Claude Desktop:

```bash
uv run fastmcp install claude-desktop server.py
```

4. Fix `"uv"` to its full path if needed, then restart Claude Desktop.

## 9. Troubleshooting & Next Extensions

- Use `BASE_DIR`-relative paths for `expenses.db` and `categories.json` so Claude Desktop's working directory never creates a stray empty DB.
- Keep docstrings clear on every `@mcp.tool`; clients rely on them plus type hints to fill arguments.
- Restart Claude Desktop whenever you add, rename, or change tool signatures.
- Good next tools: `edit_expense`, `delete_expense`, `add_credit`, and monthly budget checks.
- Next step in the series: convert this local `stdio` server into a hosted remote MCP server.
