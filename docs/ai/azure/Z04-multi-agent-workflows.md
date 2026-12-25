# Lab Z04: Multi-agent workflows

## What you will build

Three ways to make several agents work together, with Agent Framework's ready-made **orchestrations**:

| Workflow | How the agents work together | CloudOps example |
| --- | --- | --- |
| Sequential | one after another, each sees what the earlier ones said | inventory agent, then cost agent, then a writer makes the report |
| Handoff | a triage agent hands the question to one specialist | inventory, cost or runbook questions each go to their own agent |
| Group chat | agents take turns, a rule picks who speaks next and when to stop | an investigator answers, a reviewer approves or asks again |

```text
$ python3 lab-files/z04/workflows.py handoff "What did we spend this week?"
Workflow: handoff. Question: What did we spend this week?
[cost] Total cost USD 378.81 from 2026-12-18 to 2026-12-24. Biggest: compute USD 246.89 (+80 percent on the 7 days before).
```

## Before you start

- [ ] Labs [Z01](Z01-model-calls.md) and [Z02](Z02-first-agent.md) are done.
- [ ] For the optional paid part: the Foundry project and model from Z01's paid part.

## Time and cost

| Time | Cost |
| --- | --- |
| 40 minutes free part, 10 minutes paid part | USD 0 on the fake model or Ollama. The paid part makes about 12 model calls: less than USD 0.01 with gpt-4.1-mini. |

## Steps

### Step 1: Set up the shell

```bash
. .venv/bin/activate
export CLOUDOPS_MODEL=fake
export CLOUDOPS_STATE_DIR=lab-files/z04/state
mkdir -p lab-files/z04
```

### Step 2: Copy the starter file

```bash
cp azure/Z04-multi-agent-workflows/start/workflows.py lab-files/z04/workflows.py
grep -n "TODO" lab-files/z04/workflows.py || echo "No TODO left: the gaps are filled."
```

**You should see** two gaps: `TODO 1` in `build_sequential` and `TODO 2` in `build_handoff`.

Read `specialist()` near the top. Each specialist is a normal `Agent` with one or two tools and short instructions. On the fake model it also gets a **focus** question: the fake model cannot read instructions, so the focus plays their part. A real model ignores it and reads the instructions.

### Step 3: Fill gap 1, a sequential workflow

`SequentialBuilder` runs the participants in order. Each one gets the whole conversation so far and adds its answer. The workflow's output is the last agent's answer. Replace the `workflow = None` line under `# TODO 1` with:

```python
    workflow = SequentialBuilder(participants=[inventory, cost, writer]).build()
```

### Step 4: Fill gap 2, a handoff workflow

`HandoffBuilder` gives the triage agent one **hand-off tool** per target, named `handoff_to_<agent>`. When the model calls one, the conversation moves to that agent. Replace the `builder = None` line under `# TODO 2` with:

```python
    builder = (HandoffBuilder(participants=[triage, *specialists])
               .with_start_agent(triage)
               .add_handoff(triage, specialists))
```

Stuck? Copy the finished file:

```bash
cp azure/Z04-multi-agent-workflows/solution/workflows.py lab-files/z04/workflows.py
```

### Step 5: Run the sequential workflow

```bash
python3 lab-files/z04/workflows.py sequential "Give me a short status report for prod."
```

**You should see** one line from the writer, built from both specialists' answers:

```text
Workflow: sequential. Question: Give me a short status report for prod.
[writer] Status report. 5 resource(s) match (environment=prod, status=running): web-01 (vm, prod, running); ... compute cost USD 246.89 from 2026-12-18 to 2026-12-24, up 80 percent on the 7 days before.
```

The writer has no tools. It only read what the inventory and cost agents added to the conversation.

### Step 6: Run the handoff workflow with three kinds of question

```bash
python3 lab-files/z04/workflows.py handoff "Give me a short status report for prod."
python3 lab-files/z04/workflows.py handoff "What did we spend this week?"
python3 lab-files/z04/workflows.py handoff "What should I do when a disk is full?"
```

**You should see** a different specialist answer each time:

```text
[inventory] 7 resource(s) match (environment=prod): web-01 (vm, prod, running); ...
[cost] Total cost USD 378.81 from 2026-12-18 to 2026-12-24. Biggest: compute USD 246.89 (+80 percent on the 7 days before).
[runbooks] Runbook 'Disk full on a VM' (disk-full). First steps: 1. Find the full disk: `df -h`. ...
```

Each specialist only has the tool it needs. A cost agent cannot list resources, and a runbook agent cannot see costs. Small toolsets make each agent easier to test and safer to run.

### Step 7: Run the group chat

```bash
python3 lab-files/z04/workflows.py group "Is anything degraded right now?"
```

**You should see:**

```text
Workflow: group. Question: Is anything degraded right now?
[investigator] 1 resource(s) match (status=degraded): db-orders-replica (database, prod, degraded, replica lag 340 seconds).
[reviewer] APPROVED: the answer names the resources and the numbers.
[group_chat_orchestrator] The group chat has reached its termination condition.
```

`next_speaker` picks who talks (in turn), `approved` decides when to stop, and `max_rounds=6` stops a chat that never agrees. Without those two rules, two agents can talk for ever and bill you for every turn.

### Step 8 (optional): Workflows with a real local model

```bash
# needs ollama
CLOUDOPS_MODEL=ollama python3 lab-files/z04/workflows.py handoff "What should I do when a TLS certificate is about to expire?"
```

**You should see** the triage model call `handoff_to_runbooks` by itself, from the hand-off tool descriptions, and the runbooks agent answer from the expired TLS certificate runbook.

## Optional paid part: the workflows on a Foundry model

Nothing changes in the code. Each agent now gets a `FoundryChatClient`, so the triage agent and the reviewer really read their instructions.

| What | Price in Southeast Asia (December 2026) |
| --- | --- |
| About 12 gpt-4.1-mini calls | less than USD 0.01 |

### Step P1: Settings and endpoint

```bash
# real account only
. azure/lib/paid-env.sh
FOUNDRY_PROJECT_ENDPOINT=$(az cognitiveservices account project show --name "$FOUNDRY_NAME" \
  --resource-group "$AZ_RG" --project-name "$FOUNDRY_PROJECT_NAME" \
  --query 'properties.endpoints."AI Foundry API"' -o tsv)
export FOUNDRY_PROJECT_ENDPOINT
```

### Step P2: Run the three workflows

```bash
# real account only
export CLOUDOPS_MODEL=foundry
python3 lab-files/z04/workflows.py sequential "Give me a short status report for prod."
python3 lab-files/z04/workflows.py handoff "Our bill looks high, what changed this week?"
python3 lab-files/z04/workflows.py group "Is anything degraded right now?"
```

**You should see** a real three sentence report from the writer, the cost agent answering the bill question, and a reviewer that may say `NOT YET` once before it approves. Count the lines: every line is a paid model call.

### Step P3: Clean up

This part made nothing new in Azure. Go back to the fake model: `export CLOUDOPS_MODEL=fake`. The clean-up kit deletes the Foundry resource when you are done with the track: `bash azure/cleanup-track.sh`.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `AttributeError: 'NoneType' object has no attribute 'run'` | Gap 1 is empty | Do step 3 |
| `AttributeError: 'NoneType' object has no attribute 'add_handoff'` | Gap 2 is empty | Do step 4 |
| `ValueError: Handoff workflows require all participant agents to have 'require_per_service_call_history_persistence=True'` | An agent in the handoff was made without that setting | Make every handoff agent with `require_per_service_call_history_persistence=True`, as `specialist(..., for_handoff=True)` does |
| The handoff run prints nothing | No specialist answered, so the stop rule never fired | Check the triage agent calls a `handoff_to_...` tool: add a print in `triage_says` |
| `GroupChatOrchestrator reached max_rounds=6; forcing completion.` | The reviewer never approved | Expected sometimes with a real model. Read the reviewer's lines to see why |

## Check

```bash
bash azure/Z04-multi-agent-workflows/check.sh
```

**You should see:** `PASS: sequential, handoff and group chat workflows all work`

## Clean up

```bash
bash azure/Z04-multi-agent-workflows/cleanup.sh
```

**You should see:** `Deleted lab-files/z04`.

## New words

- **Workflow:** a graph of agents (and plain functions) that pass messages to each other. Agent Framework runs it.
- **Orchestration:** a ready-made workflow shape: sequential, concurrent, handoff, group chat or Magentic.
- **Handoff:** moving the conversation to another agent. The model does it by calling a `handoff_to_<agent>` tool.
- **Group chat:** agents take turns in one conversation. A selection function picks the next speaker.
- **Termination condition:** the rule that ends a workflow, for example "the reviewer said APPROVED".

## What you learned

- When to chain agents, when to route to one, and when to let them talk.
- That small specialists with one tool each are easier to trust.
- Why every multi-agent workflow needs a stop rule and a round limit.

**Try it yourself:** add a fourth specialist, `changes`, with the `create_change_request` tool (use `cloudops_tools(read_only=False)`), and a route for the words `restart` and `resize` in `ROUTES`. Then run `handoff "Restart report-01, its CPU is high."`.
