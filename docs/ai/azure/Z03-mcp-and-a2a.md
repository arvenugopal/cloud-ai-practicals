# Lab Z03: MCP tools and A2A in Agent Framework

## What you will build

The CloudOps agent from Z02, but its inventory and cost tools now come from the shared **MCP server** (lab S2), and cost questions go to a second agent, the cost analyst, over **A2A**:

```text
$ python3 lab-files/z03/mcp_a2a_agent.py --mcp http --a2a "Ask the cost analyst why our cost went up this week."
MCP tools (http): get_inventory, get_cost
Q: Ask the cost analyst why our cost went up this week.
  tool ask_cost_analyst {"question": "Ask the cost analyst why our cost went up this week."}
A: compute went up 80 percent this week (USD 246.89 against USD 136.81). The biggest vm is gpu-test-01 ...
```

Agent Framework has MCP built in (`MCPStdioTool`, `MCPStreamableHTTPTool`) and an `A2AAgent` that talks to any A2A agent. The optional paid part puts the MCP server in Azure Container Apps behind **API Management as an MCP gateway**, so one place controls who may call the tools.

## Before you start

- [ ] Labs [Z01](Z01-model-calls.md) and [Z02](Z02-first-agent.md) are done.
- [ ] You did shared lab [S2](../shared/S2-mcp-and-a2a.md), so you know what the MCP server and the A2A agent card are.
- [ ] For the optional paid part: [azure-practicals](../../azure/index.md) labs 01 to 03, and the containers lab (Azure Container Registry and Container Apps).

## Time and cost

| Time | Cost |
| --- | --- |
| 40 minutes free part, 60 minutes paid part (API Management takes 30 to 45 minutes to create) | USD 0 for the free part. The paid part costs about USD 0.30 if you delete it within 2 hours: API Management Developer about USD 0.066 an hour, Container Registry Basic about USD 0.17 a day, Container Apps per second while a replica runs. |

## Steps

### Step 1: Set up the shell

```bash
. .venv/bin/activate
export CLOUDOPS_MODEL=fake
export CLOUDOPS_STATE_DIR=lab-files/z03/state
mkdir -p lab-files/z03
cp azure/Z03-mcp-and-a2a/start/mcp_a2a_agent.py lab-files/z03/mcp_a2a_agent.py
grep -n "TODO" lab-files/z03/mcp_a2a_agent.py || echo "No TODO left: the gaps are filled."
```

**You should see** two gaps: `TODO 1` in `mcp_tool` and `TODO 2` in `cost_analyst_tool`.

This lab uses ports 8775 (MCP) and 9989 (A2A), so it does not clash with lab S2's servers if they still run.

### Step 2: Fill gap 1, MCP over stdio

`MCPStdioTool` starts the MCP server as a child process and talks to it over stdin and stdout. Replace the `tool = None` line under `# TODO 1` with:

```python
    tool = MCPStdioTool(name="cloudops-inventory", command=sys.executable, args=["-m", "mcp_inventory.server"])
```

`sys.executable` is the Python of your venv, so the server finds `cloudops_core`.

### Step 3: Fill gap 2, the A2A agent as a tool

`A2AAgent` reads the other agent's **agent card** and sends it messages. `as_tool()` turns any agent into a function tool, so the model can decide when to ask it. Replace the `tool = None` line under `# TODO 2` with:

```python
    tool = analyst.as_tool(name="ask_cost_analyst", arg_name="question",
                           description="[A2A] Ask the cost analyst agent to explain a cost change.")
```

Stuck? Copy the finished file:

```bash
cp azure/Z03-mcp-and-a2a/solution/mcp_a2a_agent.py lab-files/z03/mcp_a2a_agent.py
```

### Step 4: List the tools over MCP

```bash
python3 lab-files/z03/mcp_a2a_agent.py --list
```

**You should see:** `MCP tools (stdio): get_inventory, get_cost`

Your code did not import those two functions. It asked the MCP server for its tool list, and Agent Framework turned each one into a function tool.

### Step 5: Ask through MCP

```bash
python3 lab-files/z03/mcp_a2a_agent.py "Which VMs are running in prod?" "What did storage cost in the last 3 days?"
```

**You should see:**

```text
MCP tools (stdio): get_inventory, get_cost
Q: Which VMs are running in prod?
  tool get_inventory {"resource_type": "vm", "environment": "prod", "status": "running"}
A: 2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).
Q: What did storage cost in the last 3 days?
  tool get_cost {"service": "storage", "days": 3}
A: storage cost USD 4.81 from 2026-12-22 to 2026-12-24, up 1 percent on the 3 days before.
```

### Step 6: MCP over HTTP

Over stdio, each agent starts its own server. Over **Streamable HTTP**, one server serves many agents, and it can run somewhere else. Start the shared server in the background, wait for it, and point the agent at it:

```bash
(cloudops-mcp --http --port 8775 > lab-files/z03/mcp.log 2>&1 &)
cloudops wait-for http://127.0.0.1:8775/mcp
python3 lab-files/z03/mcp_a2a_agent.py --mcp http "Is there anything degraded right now?"
```

**You should see** `Up: http://127.0.0.1:8775/mcp`, then `MCP tools (http): get_inventory, get_cost` and an answer that names `db-orders-replica`.

### Step 7: Start the second agent and talk to it over A2A

```bash
(cloudops-a2a --port 9989 > lab-files/z03/a2a.log 2>&1 &)
cloudops wait-for http://127.0.0.1:9989/.well-known/agent-card.json
python3 lab-files/z03/mcp_a2a_agent.py --mcp http --a2a "Ask the cost analyst why our cost went up this week."
```

**You should see** an `ask_cost_analyst` tool call and the analyst's answer about compute and `gpu-test-01`. The first agent did not know the answer. It found the second agent's card, sent it a message over A2A, and passed the answer on.

### Step 8 (optional): The same with Ollama

```bash
# needs ollama
CLOUDOPS_MODEL=ollama python3 lab-files/z03/mcp_a2a_agent.py --mcp http --a2a "Why did our cloud cost go up this week? Ask the cost analyst."
```

**You should see** the model choose `ask_cost_analyst` by itself, from the tool's description.

## Optional paid part: API Management as an MCP gateway

API Management (APIM) can put an existing MCP server behind one managed endpoint: keys, rate limits and logs in one place. You will run the shared MCP server in **Azure Container Apps**, expose it through APIM, and point your agent at APIM. Later labs do not need this.

| What | Price in Southeast Asia (Azure retail price list, December 2026) |
| --- | --- |
| API Management, Developer tier (no SLA, for labs) | USD 0.0658 an hour. Basic v2 is USD 0.20548 an hour but is created faster. The Consumption tier cannot host MCP servers. |
| Container Registry, Basic | USD 0.1666 a day |
| Container Apps, consumption | USD 0.000034 per vCPU second and USD 0.000004 per GiB second while active, USD 0 at zero replicas |

### Step P1: Settings

```bash
# real account only
. azure/lib/paid-env.sh
export ACR_NAME="agentlabs${AZ_SUFFIX}"
export APIM_NAME="agentlabs-apim-${AZ_SUFFIX}"
az group create --name "$AZ_RG" --location "$AZ_LOCATION" --tags course=ai-agent-labs track=azure lab=z03
```

### Step P2: Start creating API Management now

It takes 30 to 45 minutes, so start it first. `--no-wait` returns at once.

```bash
# real account only
az apim create --name "$APIM_NAME" --resource-group "$AZ_RG" --location "$AZ_LOCATION" \
  --publisher-name "AI agent labs" --publisher-email "$(az ad signed-in-user show --query mail -o tsv)" \
  --sku-name Developer --tags course=ai-agent-labs track=azure lab=z03 --no-wait
```

If your account has no `mail` value, replace the `$(...)` with your email address.

### Step P3: Build the MCP server image in Azure

The build runs in Azure Container Registry, so you do not need Docker. The build folder holds only what the image needs.

```bash
# real account only
mkdir -p lab-files/z03/build
cp -r shared pyproject.toml lab-files/z03/build/
cp azure/Z03-mcp-and-a2a/mcp-server.Dockerfile lab-files/z03/build/Dockerfile
az acr create --name "$ACR_NAME" --resource-group "$AZ_RG" --location "$AZ_LOCATION" --sku Basic \
  --tags course=ai-agent-labs track=azure lab=z03
az acr build --registry "$ACR_NAME" --image cloudops-mcp:z03 lab-files/z03/build
```

**You should see** the build log end with `Run ID: ... was successful`.

### Step P4: Run it in Container Apps

```bash
# real account only
az containerapp env create --name agentlabs-z03-env --resource-group "$AZ_RG" --location "$AZ_LOCATION" \
  --tags course=ai-agent-labs track=azure lab=z03
az containerapp create --name cloudops-mcp --resource-group "$AZ_RG" --environment agentlabs-z03-env \
  --image "${ACR_NAME}.azurecr.io/cloudops-mcp:z03" --registry-server "${ACR_NAME}.azurecr.io" \
  --registry-identity system --target-port 8765 --ingress external --min-replicas 0 --max-replicas 1 \
  --cpu 0.25 --memory 0.5Gi --tags course=ai-agent-labs track=azure lab=z03
MCP_BACKEND="https://$(az containerapp show --name cloudops-mcp --resource-group "$AZ_RG" \
  --query properties.configuration.ingress.fqdn -o tsv)"
echo "$MCP_BACKEND/mcp"
```

**You should see** an address like `https://cloudops-mcp.<words>.southeastasia.azurecontainerapps.io/mcp`. Test it straight away, without APIM:

```bash
# real account only
MCP_URL="$MCP_BACKEND/mcp" python3 lab-files/z03/mcp_a2a_agent.py --mcp http "Which VMs are running in prod?"
```

**You should see** `MCP tools (http): get_inventory, get_cost` and the web-01 answer. The first call can take 20 seconds while a replica starts from zero.

### Step P5: Expose it through API Management

When `az apim show --name "$APIM_NAME" --resource-group "$AZ_RG" --query provisioningState -o tsv` says `Succeeded`, do this in the Azure portal (the CLI has no command for MCP servers yet):

1. Open your API Management instance. Under **APIs**, select **MCP servers**, then **+ Create MCP server**.
2. Select **Expose an existing MCP server**.
3. **MCP server base URL:** the `$MCP_BACKEND/mcp` address from step P4. **Transport type:** Streamable HTTP.
4. **Name:** `cloudops-inventory`. **Base path:** `cloudops`. Select **Create**.
5. Copy the **Server URL** that the MCP servers list shows.

Then get a key and call the tools through APIM:

```bash
# real account only
export MCP_URL="<paste the Server URL here>"
APIM_KEY=$(az rest --method post \
  --url "https://management.azure.com$(az apim show --name "$APIM_NAME" --resource-group "$AZ_RG" --query id -o tsv)/subscriptions/master/listSecrets?api-version=2024-05-01" \
  --query primaryKey -o tsv)
export MCP_HEADERS_JSON="{\"Ocp-Apim-Subscription-Key\": \"$APIM_KEY\"}"
python3 lab-files/z03/mcp_a2a_agent.py --mcp http "Which VMs are running in prod?"
```

**You should see** the same answer, now through API Management. Try it without the key (`unset MCP_HEADERS_JSON`): you get `401`. That is the gateway doing its job. In the portal you can add a rate limit under the MCP server's **Policies**.

### Step P6: Clean up

API Management bills by the hour, so delete this lab's resources when you are done. The kit asks you to type your subscription ID, deletes everything tagged `lab=z03`, and purges the soft-deleted API Management name:

```bash
# real account only
bash azure/cleanup-track.sh --lab z03 --yes
```

**You should see** `PASS: nothing from the Azure track (lab z03) is left`. Deleting API Management takes about 15 minutes. If the check still lists it, run the command again later.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `AttributeError: 'NoneType' object has no attribute ...` near `async with mcp` | Gap 1 is empty | Do step 2 |
| `ModuleNotFoundError: No module named 'mcp_inventory'` in the stdio run | The server started with another Python | Use `command=sys.executable`, and activate the venv |
| `httpx.ConnectError: All connection attempts failed` | The HTTP server or the A2A agent is not running | Do step 6 or 7 again; read `lab-files/z03/mcp.log` |
| `[Errno 98] address already in use` in `mcp.log` | A server from an earlier run still holds the port | `bash azure/Z03-mcp-and-a2a/cleanup.sh`, then start again |
| `ask_cost_analyst` is never called | You left out `--a2a`, or gap 2 is empty | Add `--a2a`; do step 3 |
| `(ApiManagementServiceNameNotAvailable)` | The name is taken, or a deleted one is still kept for 48 hours | `export APIM_NAME=agentlabs-apim-<something-else>` |
| `401 Unauthorized` through APIM | No subscription key, or the wrong one | Run the `APIM_KEY` lines of step P5 again |
| `UNAUTHORIZED: authentication required` when the container app starts | The app cannot pull from the registry yet | Wait 2 minutes, then `az containerapp update --name cloudops-mcp --resource-group "$AZ_RG" --image "${ACR_NAME}.azurecr.io/cloudops-mcp:z03"` |

## Check

```bash
bash azure/Z03-mcp-and-a2a/check.sh
```

**You should see:** `PASS: the agent uses the MCP server's tools, and the A2A cost analyst is a tool`

## Clean up

```bash
bash azure/Z03-mcp-and-a2a/cleanup.sh
```

**You should see** `Stopped the lab's MCP server (port 8775) and A2A agent (port 9989), if they were running` and `Deleted lab-files/z03`.

## New words

- **MCPStdioTool:** an Agent Framework tool that starts an MCP server as a child process and uses all its tools.
- **MCPStreamableHTTPTool:** the same for an MCP server that runs elsewhere, reached over HTTP.
- **A2AAgent:** an agent in your code that is really a remote agent, reached over the A2A protocol.
- **as_tool():** turns an agent into a function tool, so another agent's model can call it.
- **MCP gateway:** a proxy in front of MCP servers that checks keys, limits calls and logs them. API Management can be one.
- **Scale to zero:** Container Apps runs no replica when nobody calls, so you pay nothing then.

## What you learned

- How an agent gets tools it does not have in its own code, from an MCP server.
- The difference between MCP over stdio and over HTTP.
- How one agent hands a question to another over A2A, as if it were a tool.
- How to put an MCP server in Azure behind API Management.

**Try it yourself:** in `mcp_tool`, pass `allowed_tools=["get_inventory"]` to `MCPStdioTool`, then ask a cost question. The model no longer sees `get_cost`. That is the simplest form of tool permissions.
