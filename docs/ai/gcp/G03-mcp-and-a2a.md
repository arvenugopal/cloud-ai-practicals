# Lab G03: MCP and A2A in ADK

## What you will build

The ADK agent from lab G02, now wired to the two servers from lab S2:

- its inventory and cost tools come from the shared **MCP** server, through ADK's `McpToolset`,
- it hands cost questions to the shared **cost analyst** agent over **A2A**, through ADK's `RemoteA2aAgent`,
- and it offers itself to other agents over A2A, with one call to `to_a2a()`.

```text
$ adk run lab-files/g03/cloudops_mcp_agent "Ask the cost analyst why our cloud cost went up this week"
[cost_analyst]: compute went up 80 percent this week (USD 246.89 against USD 136.81). The biggest vm is gpu-test-01 ...
```

Everything runs on your machine, on 127.0.0.1 only.

## Before you start

- [ ] Labs G01 and G02 are done, and you did lab S2 (MCP and A2A).
- [ ] Ports 8765, 9999 and 8001 are free on your machine.
- [ ] You are in the `ai-agent-labs` folder.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. **Optional paid part:** the same agent on Gemini, under USD 0.01. |

## Steps

### Step 1: Set up the shell

```bash
. gcp/.venv/bin/activate
export CLOUDOPS_MODEL=fake
mkdir -p lab-files/g03
cp -r gcp/G03-mcp-and-a2a/${FROM:-start}/. lab-files/g03/
export CLOUDOPS_MCP_URL=http://127.0.0.1:8765/mcp CLOUDOPS_A2A_URL=http://127.0.0.1:9999
echo "MCP: $CLOUDOPS_MCP_URL  A2A: $CLOUDOPS_A2A_URL"
```

**You should see:** `MCP: http://127.0.0.1:8765/mcp  A2A: http://127.0.0.1:9999`

### Step 2: Start the two servers from lab S2

Both run in the background. Their output goes to log files, and their process ids to `.pid` files, so the clean-up can stop them.

```bash
(cloudops-mcp --http --port 8765 > lab-files/g03/mcp.log 2>&1 & echo $! > lab-files/g03/mcp.pid)
(cloudops-a2a --port 9999 > lab-files/g03/a2a.log 2>&1 & echo $! > lab-files/g03/a2a.pid)
cloudops wait-for "$CLOUDOPS_MCP_URL"
cloudops wait-for "$CLOUDOPS_A2A_URL"
```

**You should see:**

```text
Up: http://127.0.0.1:8765/mcp
Up: http://127.0.0.1:9999
```

### Step 3: Fill the gaps in the agent

Open `lab-files/g03/cloudops_mcp_agent/agent.py`.

**TODO 1** (in `mcp_tools`): connect to the MCP server over HTTP. Replace the TODO line and the `raise` with:

```python
        params = StreamableHTTPConnectionParams(url=MCP_URL, timeout=30)
```

**TODO 2:** the cost analyst is a remote agent. Replace the TODO lines and `cost_analyst = None` with:

```python
cost_analyst = RemoteA2aAgent(
    name="cost_analyst",
    agent_card=f"{A2A_URL}/.well-known/agent-card.json",
    description="A separate agent that explains why cloud cost went up and what to do next.",
)
```

Now look at what the agent gets:

```bash
python - <<'PY'
import asyncio
import sys

sys.path.insert(0, "lab-files/g03")
from cloudops_mcp_agent.agent import mcp_tools, root_agent


async def main():
    toolset = mcp_tools()
    tools = await toolset.get_tools()
    print("Tools from the MCP server:", sorted(t.name for t in tools))
    await toolset.close()

asyncio.run(main())
print("Sub-agents:", [a.name for a in root_agent.sub_agents])
PY
```

**You should see:**

```text
Tools from the MCP server: ['get_cost', 'get_inventory']
Sub-agents: ['cost_analyst']
```

`McpToolset` asked the server for its tool list over MCP, the same `list_tools` call you made with `cloudops mcp list` in lab S2. `tool_filter` keeps only the two tools this agent should have. ADK turns each MCP tool into an ADK tool, so the model sees no difference from the Python tools in lab G02.

### Step 4: Ask through MCP

```bash
adk run --session_service_uri memory:// lab-files/g03/cloudops_mcp_agent "Which VMs are running in prod?" 2>&1 | tail -1
grep -c "POST /mcp" lab-files/g03/mcp.log
```

**You should see** the same answer as in lab G02, and a number above 0, for example:

```text
[cloudops_assistant]: 2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).
7
```

The MCP server's log shows the requests. The tool ran in the server's process, not in the agent's.

### Step 5: Hand a question to another agent over A2A

```bash
adk run --session_service_uri memory:// lab-files/g03/cloudops_mcp_agent "Ask the cost analyst why our cloud cost went up this week" 2>&1 | tail -1
```

**You should see:**

```text
[cost_analyst]: compute went up 80 percent this week (USD 246.89 against USD 136.81). The biggest vm is gpu-test-01 (dev, USD 1095.00 a month, started 22 December, no end date). Next: follow the cost-spike runbook, and raise a change request to stop or resize gpu-test-01 if nobody needs it.
```

The name in brackets changed: the answer came from `cost_analyst`. The CloudOps assistant called ADK's built-in `transfer_to_agent` tool, and ADK sent the question to the remote agent as an A2A message. A sub-agent can be local (lab G04) or remote, like this one; the parent agent does not care.

### Step 6: Offer your agent over A2A

Open `lab-files/g03/a2a_server.py`. **TODO 3:** replace the TODO line and `app = None` with:

```python
app = to_a2a(agent, host="127.0.0.1", port=PORT)
```

Start it, then read its agent card and ask it a question with the A2A client from lab S2:

```bash
(uvicorn --app-dir lab-files/g03 a2a_server:app --host 127.0.0.1 --port 8001 > lab-files/g03/self.log 2>&1 & echo $! > lab-files/g03/self.pid)
cloudops wait-for http://127.0.0.1:8001/.well-known/agent-card.json
cloudops a2a card http://127.0.0.1:8001 | head -3
cloudops a2a ask http://127.0.0.1:8001 "What did compute cost in the last 7 days?"
```

**You should see:**

```text
Up: http://127.0.0.1:8001/.well-known/agent-card.json
Name: cloudops_assistant
About: Answers questions about the team's cloud inventory, cost and runbooks.
Endpoint: http://127.0.0.1:8001 (JSONRPC)
compute cost USD 246.89 from 2026-12-18 to 2026-12-24, up 80 percent on the 7 days before.
```

`to_a2a()` built the agent card from the agent's name, description and tools, and serves A2A JSON-RPC. Any A2A client, in any language, can now use your agent. Lab G11 deploys it with `adk deploy cloud_run --a2a`.

### Step 7: The same MCP tools over stdio

Without a server running, ADK can start the MCP server itself as a child process:

```bash
CLOUDOPS_MCP_URL=stdio adk run --session_service_uri memory:// lab-files/g03/cloudops_mcp_agent "Is there anything degraded right now?" 2>&1 | tail -1
```

**You should see:** `[cloudops_assistant]: 1 resource(s) match (status=degraded): db-orders-replica (database, prod, degraded, replica lag 340 seconds).`

Use stdio for a tool that lives next to the agent; use HTTP for a tool server that many agents share.

## Optional paid part: MCP tools and an A2A hand-off with Gemini

The servers stay on your machine; only the model changes. Nothing is created in your project.

**Cost.** `gemini-3.5-flash-lite` in Singapore: USD 0.33 a million input tokens, USD 2.75 a million output tokens (December 2026). Three questions: about USD 0.002.

1. Do paid steps 1 and 2 of lab G01 if this is a new shell. Keep the servers from steps 2 and 6 running.
2. Ask through MCP, then ask for the cost analyst:

   ```bash
   # real account only
   CLOUDOPS_MODEL=gemini adk run --session_service_uri memory:// lab-files/g03/cloudops_mcp_agent "Which databases are degraded?"
   CLOUDOPS_MODEL=gemini adk run --session_service_uri memory:// lab-files/g03/cloudops_mcp_agent "Our bill went up this week. Ask the cost analyst why."
   ```

   **You should see** Gemini call `get_inventory` through MCP for the first question, and hand the second to `[cost_analyst]`. Gemini chose the sub-agent from its description, not from the fake model's routing table.

**Clean up the paid part.** Nothing was created in the cloud. The clean-up script below stops the local servers.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Not up after 30 seconds: http://127.0.0.1:8765/mcp` | The MCP server did not start | `cat lab-files/g03/mcp.log`. If it says `address already in use`, run the clean-up script, then step 2 again |
| `NotImplementedError: TODO 1: connect to the MCP server over HTTP` | TODO 1 is open | Step 3 |
| `httpx.ConnectError: All connection attempts failed` in step 4 | The MCP server is not running | Step 2 |
| `[cloudops_assistant]: I would use the tool ask_cost_analyst ...` or no `[cost_analyst]` answer | TODO 2 is open, so the agent has no sub-agent | Step 3 |
| `AgentCardResolutionError` or `Failed to resolve AgentCard` | The cost analyst is not running at `CLOUDOPS_A2A_URL` | `cloudops wait-for http://127.0.0.1:9999`, and step 2 if it is not up |
| `Error loading ASGI app. Attribute "app" not found in module "a2a_server"` or `TypeError: 'NoneType' object is not callable` | TODO 3 is open | Step 6 |

## Check

```bash
bash gcp/G03-mcp-and-a2a/check.sh
```

**You should see:** `PASS: tools come over MCP, the cost analyst answers over A2A, and your agent serves A2A`

## Clean up

```bash
bash gcp/G03-mcp-and-a2a/cleanup.sh
```

**You should see:** `Stopped the three lab servers and deleted lab-files/g03`

## New words

- **McpToolset:** ADK's MCP client. It lists an MCP server's tools and turns each into an ADK tool.
- **Streamable HTTP:** the MCP transport over HTTP, at a path like `/mcp`.
- **stdio transport:** the client starts the MCP server as a child process and talks through its input and output.
- **RemoteA2aAgent:** an ADK sub-agent that lives somewhere else and is reached over A2A.
- **to_a2a():** wraps an ADK agent in an A2A server with an agent card.
- **transfer_to_agent:** the tool ADK gives an agent that has sub-agents. Calling it hands the conversation over.

## What you learned

- How an ADK agent gets tools from an MCP server, over HTTP or stdio.
- How it hands work to an agent on another server over A2A.
- How to offer your own agent to others over A2A in one line.
- That tools (MCP) and agents (A2A) answer different questions: "what can I call?" and "who can do this job?".

**Try it yourself:** point the CloudOps assistant from step 6 at itself: make a second `RemoteA2aAgent` in `cloudops_mcp_agent/agent.py` for `http://127.0.0.1:8001`, give it a description, and add a route for it in `model_for_adk(routes=...)`. What would stop two agents from calling each other for ever? (Hint: lab S1's stop rule, and ADK's `max_llm_calls`.)
