# Connecting MCP Servers to Claude Desktop

Study guide and step-by-step setup reference based on the CampusX video: **Model Context Protocol | The How | How to connect MCP Servers to Claude Desktop**.

- Video: https://youtu.be/y-uPv3ltOTY?si=5PNjoGvxtPUjU1BR
- Claude Desktop: https://claude.ai/download
- Manim MCP Server: https://github.com/abhiemj/manim-mcp-server
- Twitter (X) MCP Server: https://github.com/EnesCinr/twitter-mcp
- Weather MCP Server: https://github.com/adhikasp/mcp-weather
- Server Directory: https://github.com/punkpeye/awesome-mcp-servers

## 1. Roadmap for the "How" Series

| Part | Client | Server | Goal |
| --- | --- | --- | --- |
| Part 1 | Claude Desktop | Ready-made servers | Experience client-server tool calls |
| Part 2 | Claude Desktop | Custom server | Build and wire your own MCP server |
| Part 3 | Custom client | Custom server | Own both sides of the MCP connection |

## 2. Connectors vs. JSON Config File

```mermaid
flowchart LR
    host[Claude Desktop] --> conn[Connectors]
    host --> cfg[claude_desktop_config.json]
    conn --> saas[Curated local and SaaS tools]
    cfg --> custom[Community, internal, and custom servers]
```

| Dimension | Connectors | JSON Config File |
| --- | --- | --- |
| Setup | Built-in UI toggle | Manual JSON editing |
| Auth and keys | Managed in the UI | Pasted into config |
| Reliability | More consistent | Sensitive to paths and syntax |
| Coverage | Popular curated tools | Any MCP server |

Why connectors do not replace JSON config files:

- **Maintenance cost:** Wrappers need hosting, OAuth flows, security patches, and rate limiting.
- **Open standard:** Requiring central review before connecting would close the ecosystem.

## 3. Step 0: Install Claude Desktop

1. Download the macOS or Windows installer from https://claude.ai/download.
2. Install Claude Desktop and sign in.
3. Fully quit and restart Claude Desktop after every MCP server change.

Config file path:

- **macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

## 4. Server Setup Procedures

### 4.1 File System (Local — Connector)

1. Open **Search and tools** -> **Add Connectors** -> **Desktop Extensions**.
2. Install **File System**.
3. Allow only specific folders (for example `Desktop` or a project folder).
4. Save, enable the toggle, and restart Claude Desktop.
5. Test with a prompt such as listing PDFs or writing a small `.py` script, and approve the permission prompt.

### 4.2 Manim (Local — JSON Config)

1. Install Python dependencies:

```bash
pip install manim
pip install mcp
```

2. Clone the repository into an accessible folder:

```bash
cd ~/Desktop
git clone https://github.com/abhiemj/manim-mcp-server.git
```

3. Find the exact paths (`which` on macOS/Linux, `where` on Windows):

```bash
which python3
which manim
cd ~/Desktop/manim-mcp-server/src && pwd
```

4. Open **Settings -> Developer -> Edit Config** in Claude Desktop and point the server entry to your `python3` binary, `manim` binary, and `manim_server.py`.
5. Save and restart Claude Desktop.
6. Note: LaTeX (~10-15 GB) is optional; without it, math labels use fallback text.

### 4.3 Google Drive (Remote — Connector)

1. Open **Search and tools** -> **Drive search**.
2. Complete Google sign-in and grant access.
3. Confirm **Drive search** is enabled, then ask Claude to summarize a document.
4. Limit: read-only access (no file creation or editing).

### 4.4 X / Twitter (`npx` — JSON Config)

1. Open the X Developer Portal -> your project -> **Keys and tokens**.
2. Copy **API Key**, **API Key Secret**, **Access Token**, and **Access Token Secret**.
3. Copy the `npx` server block from https://github.com/EnesCinr/twitter-mcp and add it inside `mcpServers`.
4. Ensure Node.js and `npm` are installed, then save and restart Claude Desktop.
5. Gotcha: `npx` downloads and runs the server locally even though it calls a remote API.
6. Gotcha: if posting fails with an auth error, switch app permissions to **Read and write** and regenerate tokens.

### 4.5 Weather (`uvx` — JSON Config)

1. Install `uv` and locate `uvx`:

```bash
pip install uv
which uvx
```

2. Create an AccuWeather developer account and copy your API key.
3. Copy the server block from https://github.com/adhikasp/mcp-weather into `mcpServers`.
4. Replace `"uvx"` with the full path from `which uvx` (or `where uvx`) and add your API key.
5. Save and restart Claude Desktop.
6. Gotcha: `uvx` fetches the package from GitHub, then runs the server process locally. If the tool errors out, Claude may fall back to web search.

## 5. Combined `claude_desktop_config.json` Template

Keep all servers inside one top-level `mcpServers` object:

```json
{
  "mcpServers": {
    "manim-server": {
      "command": "/ABSOLUTE/PATH/TO/python3",
      "args": [
        "/ABSOLUTE/PATH/TO/manim-mcp-server/src/manim_server.py"
      ],
      "env": {
        "MANIM_EXECUTABLE": "/ABSOLUTE/PATH/TO/manim"
      }
    },
    "twitter-mcp": {
      "command": "npx",
      "args": [
        "-y",
        "twitter-mcp"
      ],
      "env": {
        "API_KEY": "YOUR_X_API_KEY",
        "API_SECRET_KEY": "YOUR_X_API_SECRET",
        "ACCESS_TOKEN": "YOUR_X_ACCESS_TOKEN",
        "ACCESS_TOKEN_SECRET": "YOUR_X_ACCESS_TOKEN_SECRET"
      }
    },
    "weather": {
      "command": "/ABSOLUTE/PATH/TO/uvx",
      "args": [
        "--from",
        "git+https://github.com/adhikasp/mcp-weather",
        "mcp-weather"
      ],
      "env": {
        "ACCUWEATHER_API_KEY": "YOUR_ACCUWEATHER_API_KEY"
      }
    }
  }
}
```

Verify exact argument names and environment variable keys against each repo's README before saving.

## 6. Troubleshooting Checklist

- Validate JSON syntax: commas between entries, no trailing comma on the last entry.
- Restart Claude Desktop completely after every config edit.
- Use full binary paths (`python3`, `manim`, `uvx`, `npx`) because GUI apps often miss shell `PATH` entries.
- Keep secrets out of Git commits.
- Explore more servers at https://github.com/punkpeye/awesome-mcp-servers.
