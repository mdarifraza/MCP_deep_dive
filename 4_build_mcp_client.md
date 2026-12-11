# Build a Multi-Server MCP Client with LangChain & Streamlit

Step-by-step build guide based on the CampusX video: **How to build MCP Clients | MCP Trilogy | CampusX**.

- Video: https://youtu.be/o4ajsc-tSBc?si=Lqc3F8Fmxk5QSAFP
- Reference Repo: https://github.com/campusx-official/mcp-client
- Quick Revision Doc: https://docs.google.com/document/d/1I26xHGosv0B7zgDl0sM_GZtlX20rPWYBPZHEcoREN7A/edit?usp=sharing
- Python `asyncio` Guide: https://realpython.com/async-io-python/

---

## 1. Architecture & Tool-Calling Flow

```mermaid
flowchart LR
    UI[Streamlit GUI / CLI] --> Client[MultiServerMCPClient]
    Client --> LLM[ChatOpenAI bound with MCP Tools]
    Client <-->|stdio| Math[Local Math MCP Server]
    Client <-->|Streamable HTTP| Expense[Remote Expense Tracker MCP]
    Client <-->|stdio| Manim[Local Manim MCP Server]
```

```mermaid
sequenceDiagram
    participant User
    participant App as MCP Client (Python)
    participant LLM as ChatOpenAI
    participant Server as MCP Server (stdio / HTTP)

    User->>App: Prompt (e.g. "Add 800 groceries expense")
    App->>LLM: ainvoke([prompt]) with bound tools
    LLM-->>App: AIMessage with tool_calls (name, args, id)
    App->>Server: await named_tools[name].ainvoke(args)
    Server-->>App: Tool result
    App->>LLM: ainvoke([prompt, ai_msg, ToolMessage(..., tool_call_id=id)])
    LLM-->>App: Final natural-language response
    App-->>User: Display response
```

---

## 2. Step 1: Project Setup & Dependencies

1. Install `uv` and create a new project folder:

```bash
pip install uv
mkdir mcp-client
cd mcp-client
```

2. Initialize the project and install dependencies:

```bash
uv init .
uv add langchain langchain-openai langchain-mcp-adapters python-dotenv streamlit
```

3. Create a `.env` file in the project root with your OpenAI API key:

```env
OPENAI_API_KEY=sk-...
```

---

## 3. Step 2: Verify the Local Math MCP Server

Before wiring the client, confirm your local Math MCP server runs cleanly in MCP Inspector:

```bash
uv run fastmcp dev /ABSOLUTE/PATH/TO/mcp-math-server/main.py
```

- Connect over `STDIO` and verify arithmetic tools (`add`, `subtract`, `multiply`, `divide`, `power`, `modulus`) respond as expected.

---

## 4. Step 3: Build the CLI Multi-Server Client (`client1.py`)

Create `client1.py` to connect to multiple MCP servers, bind their tools to an OpenAI chat model, execute tool calls in a loop, and return `ToolMessage` results back to the LLM:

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
        "args": [
            "run",
            "fastmcp",
            "run",
            "/ABSOLUTE/PATH/TO/mcp-math-server/main.py",
        ],
    },
    "expense": {
        "transport": "streamable_http",
        "url": "https://<YOUR_PROJECT>.fastmcp.app/mcp",
    },
    "manim-server": {
        "transport": "stdio",
        "command": "/ABSOLUTE/PATH/TO/python3",
        "args": [
            "/ABSOLUTE/PATH/TO/manim-mcp-server/src/manim_server.py",
        ],
        "env": {
            "MANIM_EXECUTABLE": "/ABSOLUTE/PATH/TO/manim",
        },
    },
}


async def main() -> None:
    client = MultiServerMCPClient(SERVERS)
    tools = await client.get_tools()

    named_tools = {tool.name: tool for tool in tools}
    print("Loaded tools:", list(named_tools.keys()))

    llm = ChatOpenAI(model="gpt-5")
    llm_with_tools = llm.bind_tools(tools)

    prompt = "Add an expense of Rs 800 for groceries on 4th November"
    messages = [HumanMessage(content=prompt)]

    response = await llm_with_tools.ainvoke(messages)

    if not getattr(response, "tool_calls", None):
        print("LLM Reply:", response.content)
        return

    messages.append(response)

    for tc in response.tool_calls:
        selected_tool = tc["name"]
        selected_tool_args = tc.get("args") or {}
        selected_tool_id = tc["id"]

        result = await named_tools[selected_tool].ainvoke(selected_tool_args)
        messages.append(
            ToolMessage(tool_call_id=selected_tool_id, content=str(result))
        )

    final_response = await llm_with_tools.ainvoke(messages)
    print("Final Response:", final_response.content)


if __name__ == "__main__":
    asyncio.run(main())
```

Run the CLI client:

```bash
uv run client1.py
```

---

## 5. Step 4: Build the Streamlit Chatbot UI (`client2.py`)

Create `client2.py` to wrap the same `MultiServerMCPClient` and `ToolMessage` loop inside an interactive Streamlit chat interface:

```python
import asyncio
import streamlit as st
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_openai import ChatOpenAI

load_dotenv()

SERVERS = {
    "math": {
        "transport": "stdio",
        "command": "/ABSOLUTE/PATH/TO/uv",
        "args": [
            "run",
            "fastmcp",
            "run",
            "/ABSOLUTE/PATH/TO/mcp-math-server/main.py",
        ],
    },
    "expense": {
        "transport": "streamable_http",
        "url": "https://<YOUR_PROJECT>.fastmcp.app/mcp",
    },
    "manim-server": {
        "transport": "stdio",
        "command": "/ABSOLUTE/PATH/TO/python3",
        "args": [
            "/ABSOLUTE/PATH/TO/manim-mcp-server/src/manim_server.py",
        ],
        "env": {
            "MANIM_EXECUTABLE": "/ABSOLUTE/PATH/TO/manim",
        },
    },
}

SYSTEM_PROMPT = (
    "You have access to tools. When you choose to call a tool, do not narrate "
    "status updates. After tools return, provide only a clear final answer."
)


@st.cache_resource
def init_mcp():
    async def _setup():
        client = MultiServerMCPClient(SERVERS)
        tools = await client.get_tools()
        named_tools = {t.name: t for t in tools}
        llm = ChatOpenAI(model="gpt-5")
        llm_with_tools = llm.bind_tools(tools)
        return client, named_tools, llm_with_tools

    return asyncio.run(_setup())


st.set_page_config(page_title="MCP Chat", page_icon="🧰")
st.title("🧰 MCP Chat")

_, named_tools, llm_with_tools = init_mcp()

if "messages" not in st.session_state:
    st.session_state.messages = [SystemMessage(content=SYSTEM_PROMPT)]

for msg in st.session_state.messages:
    if isinstance(msg, HumanMessage):
        with st.chat_message("user"):
            st.markdown(msg.content)
    elif isinstance(msg, AIMessage) and msg.content:
        with st.chat_message("assistant"):
            st.markdown(msg.content)

user_input = st.chat_input("Ask anything — math, expenses, or Manim animations...")

if user_input:
    st.session_state.messages.append(HumanMessage(content=user_input))
    with st.chat_message("user"):
        st.markdown(user_input)

    async def run_turn():
        first = await llm_with_tools.ainvoke(st.session_state.messages)
        tool_calls = getattr(first, "tool_calls", None)

        if not tool_calls:
            st.session_state.messages.append(first)
            return first.content

        st.session_state.messages.append(first)

        for tc in tool_calls:
            name = tc["name"]
            args = tc.get("args") or {}
            tc_id = tc["id"]
            res = await named_tools[name].ainvoke(args)
            st.session_state.messages.append(
                ToolMessage(tool_call_id=tc_id, content=str(res))
            )

        final = await llm_with_tools.ainvoke(st.session_state.messages)
        st.session_state.messages.append(final)
        return final.content

    with st.chat_message("assistant"):
        reply = asyncio.run(run_turn())
        st.markdown(reply)
```

Launch the Streamlit app:

```bash
uv run streamlit run client2.py
```

---

## 6. Key Implementation Gotchas

| Issue | Why It Happens | Fix |
| --- | --- | --- |
| Crashes on general questions (`"Capital of India?"`) | `response.tool_calls` is empty, so indexing `tool_calls[0]` fails | Guard with `if not getattr(response, "tool_calls", None):` and return `response.content` directly |
| Fails when LLM requests multiple tools | Only executing `tool_calls[0]` leaves remaining `tool_call_id`s unanswered | Iterate `for tc in response.tool_calls:` and append a `ToolMessage` for every call |
| `ToolMessage` validation error | OpenAI requires matching `tool_call_id` between `AIMessage.tool_calls` and `ToolMessage` | Pass `tool_call_id=tc["id"]` and append the first `AIMessage` before `ToolMessage`s |
| Local `stdio` server fails to start | Subprocess cannot resolve bare `uv` or `python3` | Use full paths from `which uv` / `which python3` (or `where` on Windows) |

---

## 7. Next Steps in the Series

- **LangGraph integration:** Replace the manual `ToolMessage` loop with a LangGraph `ToolNode` agent graph for multi-step reasoning.
- **Advanced MCP features:** Add authentication, session handling, sampling, and elicitation for multi-user remote deployments.
