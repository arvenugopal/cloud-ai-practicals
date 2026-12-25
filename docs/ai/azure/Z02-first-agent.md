# Lab Z02: Your first agent in Microsoft Agent Framework

## What you will build

The CloudOps assistant as a real **Agent** in [Microsoft Agent Framework](https://github.com/microsoft/agent-framework), the open-source SDK for agents and multi-agent workflows. It has three tools (inventory, cost and runbooks) and a piece of **middleware** that prints every tool call:

```text
$ python3 lab-files/z02/cloudops_agent.py "Which VMs are running in prod?"
Model: fake-cloudops-1. Tools: get_inventory, get_cost, search_runbooks
Q: Which VMs are running in prod?
  tool get_inventory {"resource_type": "vm", "environment": "prod", "status": "running"}
  tokens in 939, out 49
A: 2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).
```

In lab S1 you wrote the agent loop yourself. Here Agent Framework runs it for you, and you only describe the agent. The optional paid part moves the same agent into Foundry Agent Service as a **prompt agent**.

## Before you start

- [ ] Lab [Z01](Z01-model-calls.md) is done (it installs the Azure track packages).
- [ ] For the optional paid part: the Foundry resource, project and model from Z01's paid part (steps P1 to P4). If you deleted them, do those steps again.

## Time and cost

| Time | Cost |
| --- | --- |
| 30 minutes free part, 10 minutes paid part | USD 0 on the fake model or Ollama. The paid part costs less than USD 0.01 in gpt-4.1-mini tokens. The retail price list shows no separate meter for prompt agents: you pay for the model tokens. |

## Steps

### Step 1: Set up the shell

```bash
. .venv/bin/activate
export CLOUDOPS_MODEL=fake
export CLOUDOPS_STATE_DIR=lab-files/z02/state
mkdir -p lab-files/z02
python3 -c "from zlabs import cloudops_tools; print([t.name for t in cloudops_tools()])"
```

**You should see:** `['get_inventory', 'get_cost', 'search_runbooks']`

`cloudops_tools()` turns the shared Python functions from `shared/cloudops_core/tools.py` into Agent Framework **function tools**, with the same names, descriptions and JSON schemas. Open `azure/zlabs/tools.py`: it is one call to `agent_framework.tool()` per function.

### Step 2: Look at a tool the way the model sees it

```bash
python3 -c "
from zlabs import cloudops_tools
import json
cost = cloudops_tools()[1]
print(cost.name, '-', cost.description)
print(json.dumps(cost.parameters()['properties'], indent=1)[:300])"
```

**You should see:**

```text
get_cost - Cost per service for the last N days (1 to 7), compared with the N days before.
{
 "service": {
  "type": "string",
  "enum": [
   "compute",
...
```

### Step 3: Copy the starter file

```bash
cp azure/Z02-first-agent/start/cloudops_agent.py lab-files/z02/cloudops_agent.py
grep -n "TODO" lab-files/z02/cloudops_agent.py || echo "No TODO left: the gaps are filled."
```

**You should see** two gaps, `TODO 2` in the middleware and `TODO 1` in `build_agent`.

### Step 4: Fill gap 1, make the Agent

An `Agent` needs a **chat client** (which model to call), a name, instructions, tools and, if you want, middleware. Replace the `agent = None` line under `# TODO 1` with:

```python
    agent = Agent(
        client=client or make_chat_client(),
        name="cloudops-assistant",
        instructions=INSTRUCTIONS,
        tools=tools,
        middleware=[log_tool_calls],
    )
```

`make_chat_client()` reads `CLOUDOPS_MODEL`: the fake model, Ollama, or Foundry.

### Step 5: Fill gap 2, let the tool run

Middleware wraps every tool call. Code before `call_next()` runs before the tool, code after it runs after. If you never call it, the tool never runs, which is how you block a call (lab Z07 does that). Replace the `pass` line under `# TODO 2` with:

```python
    await call_next()
```

Keep the four spaces at the start. Stuck? Copy the finished file:

```bash
cp azure/Z02-first-agent/solution/cloudops_agent.py lab-files/z02/cloudops_agent.py
```

### Step 6: Run the agent

```bash
python3 lab-files/z02/cloudops_agent.py
```

**You should see** three questions, each with one tool call and an answer:

```text
Model: fake-cloudops-1. Tools: get_inventory, get_cost, search_runbooks
Q: Which VMs are running in prod?
  tool get_inventory {"resource_type": "vm", "environment": "prod", "status": "running"}
  tokens in 939, out 49
A: 2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).
Q: What did compute cost in the last 7 days?
  tool get_cost {"service": "compute", "days": 7}
  tokens in 885, out 32
A: compute cost USD 246.89 from 2026-12-18 to 2026-12-24, up 80 percent on the 7 days before.
Q: What should I do when a disk is full?
  tool search_runbooks {"query": "What should I do when a disk is full?"}
  tokens in 1225, out 88
A: Runbook 'Disk full on a VM' (disk-full). First steps: 1. Find the full disk: `df -h`. ...
```

Compare this with your loop from lab S1. Agent Framework did steps 1 to 4 of the loop for you: ask the model, run the tool, send the result, stop when it answers.

### Step 7: A question that needs no tool

```bash
python3 lab-files/z02/cloudops_agent.py "Hello, what can you do?"
```

**You should see** no `tool` line, and the answer `I can answer from runbooks, check inventory and cost, and raise change requests.` The model decides when a tool is needed.

### Step 8 (optional): The same agent on Ollama

```bash
# needs ollama
CLOUDOPS_MODEL=ollama python3 lab-files/z02/cloudops_agent.py "Which VMs are running in prod?"
```

**You should see** a `get_inventory` call and an answer in the model's own words that names web-01 and web-02. For Ollama the helper uses Agent Framework's `OpenAIChatCompletionClient` pointed at `http://localhost:11434/v1`.

## Optional paid part: the agent in Foundry

Two ways to move the agent into Azure. Later labs do not need either.

| What | Price in Southeast Asia (December 2026) |
| --- | --- |
| P2: Agent Framework agent with `FoundryChatClient` | gpt-4.1-mini tokens only, less than USD 0.01 |
| P3: Foundry prompt agent in Foundry Agent Service | gpt-4.1-mini tokens only, less than USD 0.01. No separate prompt agent meter in the price list. |

### Step P1: Load the settings and the endpoint

```bash
# real account only
. azure/lib/paid-env.sh
FOUNDRY_PROJECT_ENDPOINT=$(az cognitiveservices account project show --name "$FOUNDRY_NAME" \
  --resource-group "$AZ_RG" --project-name "$FOUNDRY_PROJECT_NAME" \
  --query 'properties.endpoints."AI Foundry API"' -o tsv)
export FOUNDRY_PROJECT_ENDPOINT
echo "$FOUNDRY_PROJECT_ENDPOINT"
```

**You should see** your project endpoint, ending in `/api/projects/cloudops`.

### Step P2: Your agent, a Foundry model

Nothing in your agent changes. Only the chat client does: `make_chat_client()` now returns a `FoundryChatClient` that signs in with your `az login`.

```bash
# real account only
CLOUDOPS_MODEL=foundry python3 lab-files/z02/cloudops_agent.py
```

**You should see** the same three tool calls and answers in gpt-4.1-mini's own words.

### Step P3: A prompt agent in Foundry Agent Service

A **prompt agent** is stored in your Foundry project: model, instructions and tool specs. Foundry gives it its own **agent identity** in Microsoft Entra ID (lab Z09 uses it). Because the tools are function tools, your code still runs them. Read `azure/Z02-first-agent/solution/prompt_agent.py`, then run it:

```bash
# real account only
cp azure/Z02-first-agent/solution/prompt_agent.py lab-files/z02/prompt_agent.py
python3 lab-files/z02/prompt_agent.py
```

**You should see:**

```text
Created prompt agent cloudops-z02 version 1
  its Entra agent identity (principal ID): 8f0c...
Q: Which VMs are running in prod?
  tool get_inventory {"environment":"prod","resource_type":"vm","status":"running"}
A: Two VMs are running in prod: web-01 and web-02.
...
Deleted prompt agent cloudops-z02 version 1
```

The first call names the agent with `agent_reference`. Each later call sends only the tool outputs and `previous_response_id`, because Foundry keeps the conversation. While it runs, you can also open the agent in the [Foundry portal](https://ai.azure.com) under **Agents**.

### Step P4: Clean up

The script deletes the agent version at the end. Check that nothing is left:

```bash
# real account only
python3 -c "
import os
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
project = AIProjectClient(endpoint=os.environ['FOUNDRY_PROJECT_ENDPOINT'], credential=DefaultAzureCredential())
print('Agents in the project:', [a.name for a in project.agents.list()])"
```

**You should see** a list without `cloudops-z02`. The Foundry resource stays for later labs. The clean-up kit deletes it: `bash azure/cleanup-track.sh`.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `TypeError: object NoneType can't be used in 'await' expression` | Gap 1 is empty, so `agent` is `None` | Do step 4 |
| The `tool` line prints but there is no answer, or `result` is `None` | Gap 2 is empty: the middleware never called `call_next()` | Do step 5 |
| `ModuleNotFoundError: No module named 'agent_framework'` | The Azure packages are not installed in this venv | Do lab Z01 step 1 |
| `ValueError: CLOUDOPS_MODEL='openai_compatible' is not used in the Azure track` | That backend is for the shared labs | Use `fake`, `ollama` or `foundry` |
| `ClientAuthenticationError: DefaultAzureCredential failed to retrieve a token` | Not signed in on this machine | `az login`, then run the step again |
| `(PermissionDenied) ... agents/write` in step P3 | Your user lacks the Foundry User role on the resource | Do lab Z01 step P4, wait 5 minutes |
| `(DeploymentNotFound)` | `FOUNDRY_MODEL` is not the deployment name | `az cognitiveservices account deployment list --name "$FOUNDRY_NAME" --resource-group "$AZ_RG" -o table` |

## Check

```bash
bash azure/Z02-first-agent/check.sh
```

**You should see:** `PASS: your agent calls the right tool for inventory, cost and runbook questions`

## Clean up

```bash
bash azure/Z02-first-agent/cleanup.sh
```

**You should see:** `Deleted lab-files/z02`.

## New words

- **Microsoft Agent Framework:** Microsoft's open-source SDK (Python and .NET) for agents and multi-agent workflows.
- **Chat client:** the object that talks to one model service. The agent asks it for each model turn.
- **Function tool:** a Python function with a name, a description and a JSON schema, that the model can ask to run.
- **Middleware:** code that runs around every agent run, model call or tool call. It can log, change or block.
- **Prompt agent:** an agent stored in Foundry Agent Service: model, instructions and tools, with no code of yours hosted.
- **Agent reference:** the `agent_reference` field that tells the Responses API which prompt agent to use.

## What you learned

- How to describe an agent instead of writing its loop.
- How middleware sees every tool call, and why `call_next()` matters.
- How the same agent runs on a fake model, Ollama and a Foundry model.
- How a prompt agent stores the agent in Foundry while your code still runs its function tools.

**Try it yourself:** add the fourth shared tool, `create_change_request`, with `cloudops_tools(read_only=False)`, and ask `Restart report-01, its CPU has been high for days.` Then look at `lab-files/z02/state/change_requests.json`.
