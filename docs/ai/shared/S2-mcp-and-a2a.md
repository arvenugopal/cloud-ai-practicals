# Lab S2: Tools over MCP, and a second agent over A2A

## What you will build

Two small servers on your machine, and the S1 agent using both:

- an **MCP server** that offers the inventory and cost tools to any MCP client,
- a second agent, the **cost analyst**, that other agents reach over **A2A**.

```text
$ cloudops ask "Ask the cost analyst why our cloud cost went up this week" --a2a-url http://127.0.0.1:9999 --mcp-url http://127.0.0.1:8765/mcp
Model: fake (fake-cloudops-1). Tools: get_inventory (MCP), get_cost (MCP), search_runbooks, create_change_request, ask_cost_analyst (A2A)
step 1  model asked for ask_cost_analyst {"question": "Ask the cost analyst why our cloud cost went up this week"}
...
Answer: The cost analyst agent says: compute went up 80 percent this week (USD 246.89 against USD 136.81). The biggest vm is gpu-test-01 ...
```

The two protocols answer two different questions. **MCP** is how an agent reaches tools and data. **A2A** is how one agent hands a task to another agent, which has its own logic and may run somewhere else.

## Before you start

- [ ] Labs S0 and S1 are done.
- [ ] You are in the `ai-agent-labs` folder.
- [ ] Ports 8765 and 9999 are free on your machine (step 5 and step 8 tell you if not).

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. Both servers run on your machine and only listen on 127.0.0.1. |

## Steps

### Step 1: Set up the shell

```bash
. .venv/bin/activate
export CLOUDOPS_STATE_DIR=lab-files/s2/state
mkdir -p lab-files/s2
MCP_URL=http://127.0.0.1:8765/mcp
A2A_URL=http://127.0.0.1:9999
echo "MCP: $MCP_URL  A2A: $A2A_URL"
```

**You should see:** `MCP: http://127.0.0.1:8765/mcp  A2A: http://127.0.0.1:9999`

### Step 2: Read the MCP server

```bash
grep -A3 "@mcp.tool" shared/mcp_inventory/server.py
```

**You should see:**

```text
@mcp.tool()
def get_inventory(resource_type: str | None = None, environment: str | None = None,
                  status: str | None = None, resource_id: str | None = None) -> dict:
    """List cloud resources (simulated). Filters are optional.
--
@mcp.tool()
def get_cost(service: str | None = None, days: int = 7) -> dict:
    """Cost per service for the last N days (1 to 7), compared with the N days before.
```

Each tool is a normal Python function with a decorator. The MCP SDK turns the type hints into the JSON schema and the docstring into the description, the same two things you saw a model read in lab S1. The function body calls the same `get_inventory` and `get_cost` the agent already uses.

The server uses the official MCP Python SDK, version 2. In version 1 the class was called `FastMCP`. Most examples on the web still use that name.

### Step 3: List the tools over stdio

**stdio** means the client starts the server as a child process and they talk through its input and output. It is how desktop apps and IDEs run most MCP servers.

```bash
cloudops mcp list
```

**You should see:**

```text
get_inventory(resource_type, environment, status, resource_id): List cloud resources (simulated). Filters are optional.
get_cost(service, days): Cost per service for the last N days (1 to 7), compared with the N days before.
```

The client knew nothing about these tools before it asked. That is the point of MCP: tools are found at run time, not written into the agent.

### Step 4: Call a tool over MCP

```bash
cloudops mcp call get_inventory '{"status": "degraded"}'
```

**You should see:**

```text
1 resource(s) match (status=degraded): db-orders-replica (database, prod, degraded, replica lag 340 seconds).
```

### Step 5: Run the server over HTTP

A server that several agents share runs over **Streamable HTTP**, MCP's web transport. Start it in the background and keep its process ID, so the clean-up can stop it:

```bash
cloudops-mcp --http --port 8765 > lab-files/s2/mcp.log 2>&1 &
echo $! > lab-files/s2/mcp.pid
cloudops wait-for "$MCP_URL"
cloudops mcp list --url "$MCP_URL"
```

**You should see:**

```text
Up: http://127.0.0.1:8765/mcp
get_inventory(resource_type, environment, status, resource_id): List cloud resources (simulated). Filters are optional.
get_cost(service, days): Cost per service for the last N days (1 to 7), compared with the N days before.
```

The server's own log is in `lab-files/s2/mcp.log`. Each call shows there as `POST /mcp HTTP/1.1" 200 OK`.

### Step 6 (optional): Look at it in MCP Inspector

MCP Inspector is the official web page for poking at an MCP server. It needs Node.js.

```bash
# needs node
npx @modelcontextprotocol/inspector
```

**You should see** a line with a `http://localhost:6274/...` address. Open it, choose the transport **Streamable HTTP**, enter `http://127.0.0.1:8765/mcp`, press **Connect**, then **Tools**, **List Tools**, and run `get_cost`. Press Ctrl+C in the terminal when you are done.

### Step 7: Let the agent use the MCP tools

`--mcp-url` swaps the agent's own `get_inventory` and `get_cost` for the ones on the MCP server. The agent loop does not change at all.

```bash
cloudops ask "Which databases are degraded?" --mcp-url "$MCP_URL"
```

**You should see:**

```text
Model: fake (fake-cloudops-1). Tools: get_inventory (MCP), get_cost (MCP), search_runbooks, create_change_request
step 1  model asked for get_inventory {"resource_type": "database", "status": "degraded"}
step 1  tool get_inventory returned 369 characters
step 2  model answered
Answer: 1 resource(s) match (type=database, status=degraded): db-orders-replica (database, prod, degraded, replica lag 340 seconds).
Stopped because: answer. Steps: 2. Model calls: 2. Tokens in 1241, out 46. Cost USD 0.000000
```

`(MCP)` after a tool's name shows where it came from. The code that does this is `mcp_toolbox` in `shared/mcp_inventory/client.py`: it lists the server's tools and adds each one to the agent's toolbox.

### Step 8: Start the second agent

The cost analyst is a separate program with its own job: explain why cost went up. It speaks **A2A**, the Agent2Agent protocol, with the official `a2a-sdk` (protocol version 1.0).

```bash
cloudops-a2a --port 9999 > lab-files/s2/a2a.log 2>&1 &
echo $! > lab-files/s2/a2a.pid
cloudops wait-for "$A2A_URL/.well-known/agent-card.json"
```

**You should see:** `Up: http://127.0.0.1:9999/.well-known/agent-card.json`

The analyst in this lab follows fixed rules instead of calling a model, so it is free and always gives the same answer. The A2A part is real. A cloud track can put a model behind it later without changing how other agents call it.

### Step 9: Read its agent card

An **agent card** is a small JSON file at a fixed address. The second command saves it and prints its first 12 lines, nicely spaced. It tells other agents who this agent is, what it can do (its **skills**) and where to send messages.

```bash
cloudops a2a card "$A2A_URL"
curl -s "$A2A_URL/.well-known/agent-card.json" > lab-files/s2/card.json
python3 -m json.tool lab-files/s2/card.json | sed -n 1,12p
```

**You should see:**

```text
Name: CloudOps cost analyst
About: Explains why cloud cost went up this week, and which resource to look at first.
Endpoint: http://127.0.0.1:9999 (JSONRPC)
Skill: explain_cost_change: Finds the service that grew most in the last 7 days and its biggest resource.
{
    "name": "CloudOps cost analyst",
    "description": "Explains why cloud cost went up this week, and which resource to look at first.",
    "supportedInterfaces": [
        {
            "url": "http://127.0.0.1:9999",
            "protocolBinding": "JSONRPC",
            "protocolVersion": "1.0"
        }
    ],
    "version": "0.1.0",
    "capabilities": {
```

### Step 10: Send it a message, by hand

Under the SDK, A2A is JSON-RPC over HTTP. Send one `SendMessage` request with curl, so you see the real protocol once:

```bash
curl -s -X POST "$A2A_URL/" \
  -H "Content-Type: application/json" -H "A2A-Version: 1.0" \
  -d '{"jsonrpc": "2.0", "id": 1, "method": "SendMessage",
       "params": {"message": {"role": "ROLE_USER", "messageId": "msg-1",
                              "parts": [{"text": "Why did our cloud cost go up?"}]}}}' \
  > lab-files/s2/reply.json
python3 -c "
import json
task = json.load(open('lab-files/s2/reply.json'))['result']['task']
print('State:', task['status']['state'])
print('Answer:', task['artifacts'][0]['parts'][0]['text'])"
```

**You should see:**

```text
State: TASK_STATE_COMPLETED
Answer: compute went up 80 percent this week (USD 246.89 against USD 136.81). The biggest vm is gpu-test-01 (dev, USD 1095.00 a month, started 22 December, no end date). Next: follow the cost-spike runbook, and raise a change request to stop or resize gpu-test-01 if nobody needs it.
```

A2A wraps work in a **task** with a state (`TASK_STATE_WORKING`, `TASK_STATE_COMPLETED` and others) and returns results as **artifacts**. Long jobs can stay `WORKING` while the caller checks back. Open `lab-files/s2/reply.json` to see the whole reply, including the message history.

The same thing with the SDK's client, in one line:

```bash
cloudops a2a ask "$A2A_URL" "Why did our cloud cost go up?"
```

**You should see** the same answer text.

### Step 11: Let the first agent call the second

`--a2a-url` gives the CloudOps assistant one more tool, `ask_cost_analyst`, which sends an A2A message. Use the MCP tools too, and print the trace, so you see every hop:

```bash
cloudops ask "Ask the cost analyst why our cloud cost went up this week" \
  --a2a-url "$A2A_URL" --mcp-url "$MCP_URL" --trace console
```

**You should see:**

```text
Model: fake (fake-cloudops-1). Tools: get_inventory (MCP), get_cost (MCP), search_runbooks, create_change_request, ask_cost_analyst (A2A)
span 7ad2fc26  chat fake-cloudops-1                    0.9 ms  tokens_in=600  tokens_out=19
step 1  model asked for ask_cost_analyst {"question": "Ask the cost analyst why our cloud cost went up this week"}
span 7ad2fc26  execute_tool ask_cost_analyst          45.6 ms  tool=ask_cost_analyst  policy=allow
step 1  tool ask_cost_analyst returned 608 characters
span 7ad2fc26  chat fake-cloudops-1                    0.1 ms  tokens_in=822  tokens_out=77
step 2  model answered
span 7ad2fc26  invoke_agent cloudops-assistant        47.1 ms  tokens_in=1422  tokens_out=96
Answer: The cost analyst agent says: compute went up 80 percent this week (USD 246.89 against USD 136.81). The biggest vm is gpu-test-01 ...
Stopped because: answer. Steps: 2. Model calls: 2. Tokens in 1422, out 96. Cost USD 0.000000
```

The A2A call is the slow span: it crosses a network hop and another agent's work. Your numbers differ. Lab S3 explains traces properly.

Leave both servers running if you go straight on to the check. The clean-up stops them.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Not up after 30 seconds` | The server did not start | Read `lab-files/s2/mcp.log` or `lab-files/s2/a2a.log`. The last lines say why |
| `[Errno 98] address already in use` in a log | Another program uses the port, often a server from an earlier try | Run `bash labs/S2-mcp-and-a2a/cleanup.sh`, then the step again. Or pick another port in step 1 and in the command |
| `httpx.ConnectError` or `Connection refused` | The server stopped, or you opened a new terminal | Run step 1 again, then step 5 or step 8 again |
| An empty `$MCP_URL` or `$A2A_URL` | You opened a new terminal | Run step 1 again |
| `No module named 'mcp.server.fastmcp'` in your own code | Code written for MCP SDK version 1 | Use `from mcp.server.mcpserver import MCPServer`, as `server.py` does |
| `npx: command not found` in step 6 | Node.js is not installed | Skip step 6. It is optional |
| `KeyError: 'result'` in step 10 | The server answered with an error | Run `cat lab-files/s2/reply.json`. Most often a quote was lost in the paste. Paste the whole block again |

## Check

```bash
bash labs/S2-mcp-and-a2a/check.sh
```

**You should see:** `PASS: the MCP server lists 2 tools and the A2A cost analyst answers`

## Clean up

```bash
bash labs/S2-mcp-and-a2a/cleanup.sh
```

**You should see:** `Stopped the MCP server and the A2A agent, and deleted lab-files/s2`

## New words

- **MCP (Model Context Protocol):** an open protocol for giving agents tools, data and prompts. The server offers them; any MCP client can find and call them.
- **MCP server, MCP client:** the program that offers tools, and the program (inside the agent) that uses them.
- **stdio transport:** the client starts the server as a child process and talks through its input and output.
- **Streamable HTTP:** MCP's transport over the web, for servers that run on their own.
- **A2A (Agent2Agent):** an open protocol for one agent to send work to another agent.
- **Agent card:** the JSON file at `/.well-known/agent-card.json` that describes an A2A agent and its skills.
- **Skill:** one thing an A2A agent says it can do.
- **Task, artifact:** A2A's unit of work and its state, and the result it produces.
- **JSON-RPC:** a simple way to call a function over HTTP with JSON: a method name, parameters and an id.

## What you learned

- How to offer tools over MCP, and how an agent finds them at run time.
- The difference between the stdio and Streamable HTTP transports.
- How an A2A agent describes itself with an agent card, and how another agent sends it work.
- That MCP is agent to tool, and A2A is agent to agent. The agent loop stays the same either way.

**Try it yourself:** add a third tool to the MCP server, `list_runbooks`, which returns the runbook ids and titles from `cloudops_core.data.load_runbooks()` with a `summary`. Restart the server (`bash labs/S2-mcp-and-a2a/cleanup.sh`, then steps 1 and 5), and check that `cloudops mcp list --url "$MCP_URL"` shows it without any change to the client.
