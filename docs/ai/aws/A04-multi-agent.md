# Lab A04: Multi-agent patterns in Strands

## What you will build

Three small teams of agents, each answering CloudOps questions in a different way:

| Pattern | Who decides what runs next | Good for |
| --- | --- | --- |
| **Supervisor** (agents as tools) | one lead agent, by choosing a tool | a help desk that routes questions to experts |
| **Graph** | you, in code, with edges and conditions | fixed processes with checks, such as incident triage |
| **Swarm** | each agent, by handing off to another | open questions where the path is not known up front |

```text
$ python3 lab-files/a04/multi_agent.py supervisor "What did compute cost in the last 7 days?"
supervisor -> cost_agent {"input": "What did compute cost in the last 7 days?"}
cost_agent -> get_cost {"service": "compute", "days": 7}
Answer: compute cost USD 246.89 from 2026-12-18 to 2026-12-24, up 80 percent on the 7 days before.
```

## Before you start

- [ ] Labs [A02](A02-first-strands-agent.md) and [A03](A03-mcp-and-a2a.md) are done.
- [ ] For the optional paid part only: the paid part of A02 worked for you.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0 for the steps. The optional paid part costs less than USD 0.02. |

## Steps

### Step 1: Set up the shell and copy the start file

```bash
. .venv/bin/activate
export CLOUDOPS_STATE_DIR=lab-files/a04/state
mkdir -p lab-files/a04
cp aws/A04-multi-agent/start/multi_agent.py lab-files/a04/
echo "Model: ${CLOUDOPS_MODEL:-fake}"
```

**You should see:** `Model: fake`

Open `lab-files/a04/multi_agent.py`. The function `specialist` makes a small agent with one job and one tool. All three patterns use it.

### Step 2: A supervisor that uses agents as tools

`Agent.as_tool()` wraps a whole agent as a tool. Its name and description become the tool's name and description, and the tool takes one argument, `input`: the question to pass on. Fill `TODO 1` in `supervisor`:

```python
    team = [inventory.as_tool(), cost.as_tool(), runbooks.as_tool()]
```

Run it with three kinds of question:

```bash
python3 lab-files/a04/multi_agent.py supervisor "What did compute cost in the last 7 days?"
python3 lab-files/a04/multi_agent.py supervisor "Which databases are degraded?"
```

**You should see:**

```text
supervisor -> cost_agent {"input": "What did compute cost in the last 7 days?"}
cost_agent -> get_cost {"service": "compute", "days": 7}
Answer: compute cost USD 246.89 from 2026-12-18 to 2026-12-24, up 80 percent on the 7 days before.
supervisor -> inventory_agent {"input": "Which databases are degraded?"}
inventory_agent -> get_inventory {"resource_type": "database", "status": "degraded"}
Answer: 1 resource(s) match (type=database, status=degraded): db-orders-replica (database, prod, degraded, replica lag 340 seconds).
```

The supervisor never touches `get_cost` itself. It only knows three tools, `inventory_agent`, `cost_agent` and `runbook_agent`, and picks one. Each specialist has its own system prompt, its own tools and its own conversation. That is the point: a small prompt and a short tool list per agent is easier for a model to get right than one agent with twenty tools.

The fake model only knows the shared tool names, so the file gives it `routes` that rename its choice (`get_cost` becomes `cost_agent`). A real model reads the tool descriptions and needs no routes.

### Step 3: A graph with a condition

A **graph** runs agents as nodes, joined by **edges**. An edge can have a condition: a Python function that looks at what has run so far and says yes or no. Here the flow is: check the resource, and only if it is not healthy, look up the runbook. Fill `TODO 2` in `graph`:

```python
    builder.add_edge("check", "runbook", condition=needs_runbook)
```

Read `needs_runbook` above it: it reads the `check` node's result and looks for a bad status. Run the graph on a sick resource and on a healthy one:

```bash
python3 lab-files/a04/multi_agent.py graph "What is the status of db-orders-replica?"
python3 lab-files/a04/multi_agent.py graph "What is the status of web-01?"
```

**You should see:**

```text
Status: completed
Ran: check -> runbook
check: 1 resource(s) match (id=db-orders-replica): db-orders-replica (database, prod, degraded, replica lag 340 seconds).
runbook: Runbook 'Database replica lag or degraded replica' (database-replica-lag). First steps: 1. Check the replica status and its lag metric in the monitoring console
Status: completed
Ran: check
check: 1 resource(s) match (id=web-01): web-01 (vm, prod, running).
```

The second run stopped after `check`, because `web-01` is running. Your code made that decision, not a model, so it is the same every time. `set_max_node_executions(5)` is the graph's stop rule, like `MAX_STEPS` in lab S1.

### Step 4: A swarm that hands off

In a **swarm**, Strands gives every agent a tool called `handoff_to_agent` and a list of the other agents. An agent can answer, or hand the work to another agent with a message. Fill `TODO 3` in `swarm`:

```python
    result = Swarm(team, entry_point=triage, max_handoffs=5)(question)
```

```bash
python3 lab-files/a04/multi_agent.py swarm "What did compute cost in the last 7 days?"
python3 lab-files/a04/multi_agent.py swarm "What should I do when a disk is full?"
```

**You should see:**

```text
Status: completed
Ran: triage_agent -> cost_agent
Answer: compute cost USD 246.89 from 2026-12-18 to 2026-12-24, up 80 percent on the 7 days before.
Status: completed
Ran: triage_agent -> runbook_agent
Answer: Runbook 'Disk full on a VM' (disk-full). First steps: 1. Find the full disk: `df -h`. Note the mount point that is over 90 percent. 2. Find the biggest folders: `sudo du -xh /var --max-depth=2 | sort -h | tail -20`. Approval needed: no, for steps 1 to 4. Yes, for step 5 (resizing a disk in prod).
```

`triage_agent` has no tools of its own. It read the question and handed off. `max_handoffs=5` stops two agents from passing the work back and forth for ever.

### Step 5: Which one to pick

| Question | Supervisor | Graph | Swarm |
| --- | --- | --- | --- |
| Is the order of steps fixed? | no | yes | no |
| Can you test every path? | mostly | yes, every edge | hard |
| Model calls per question | lead + one expert | one per node that runs | one or more per agent visited |
| Who can see the whole conversation | only the lead | each node sees the inputs you pass | each agent sees the handoff message |

For changes to production, a graph with conditions in code is the safest of the three: the model can not skip a check. Lab A08 uses this idea for approvals.

### Step 6 (optional): The same graph in LangGraph

LangGraph is another popular graph framework. This file builds the same check-then-runbook flow with plain functions as nodes:

```bash
# needs langgraph
pip install --quiet "langgraph==1.3.6"
python3 aws/A04-multi-agent/solution/langgraph_flow.py db-orders-replica
python3 aws/A04-multi-agent/solution/langgraph_flow.py web-01
```

**You should see:**

```text
status: degraded
advice: Runbook 'Database replica lag or degraded replica' (database-replica-lag). First steps: 1. Check the replica status and
status: running
advice: (none: nothing is wrong)
```

| | Strands graph | LangGraph |
| --- | --- | --- |
| A node is | an agent (or another graph or swarm) | any function that takes the state and returns changes |
| What flows between nodes | each node's result, added to the next node's input | one shared state dict you define (`Incident`) |
| A condition | `add_edge(..., condition=fn)` | `add_conditional_edges(node, fn)`, where `fn` returns the next node's name |
| Runs on AgentCore Runtime | yes | yes, any Python agent can |

Both are fine. Pick the one your team will read most easily, and keep conditions that protect production in code.

## Optional paid part: the three patterns on Bedrock

With a real model, the `routes` in the file are not used: Nova Lite picks the agents from their descriptions. Nothing is created in your account.

| What | Price in ap-southeast-1 | This part |
| --- | --- | --- |
| Amazon Nova Lite, input tokens | USD 0.081 per 1 million | about 40,000 tokens |
| Amazon Nova Lite, output tokens | USD 0.324 per 1 million | about 3,000 tokens |
| **Total** | | **about USD 0.005** |

Prices from the [Amazon Bedrock pricing page](https://aws.amazon.com/bedrock/pricing/) and the AWS Price List API, read on 25 December 2026. Multi-agent runs use more tokens than one agent: every agent sends its own system prompt and tool list on every call.

**P1. Run the supervisor on a question that needs two experts.**

```bash
# real account only
export AWS_REGION=ap-southeast-1 CLOUDOPS_MODEL=bedrock
python3 lab-files/a04/multi_agent.py supervisor "Compute cost went up. Which prod VMs are running, and what does the cost spike runbook say?"
```

**You should see** the supervisor call two or three specialists (`inventory_agent`, `runbook_agent`, maybe `cost_agent`), then one answer that joins their results. The fake model can only pick one.

**P2. Run the graph and the swarm.**

```bash
# real account only
python3 lab-files/a04/multi_agent.py graph "What is the status of db-orders-replica?"
python3 lab-files/a04/multi_agent.py swarm "Why is our compute bill higher this week?"
```

**You should see** `Ran: check -> runbook` for the graph, as before: the condition is still your code. The swarm's `Ran:` line shows the path the model chose, which may differ from run to run.

**P3. Clean up.** Nothing was created.

```bash
# real account only
unset CLOUDOPS_MODEL
```

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Answer: I would use the tool get_cost, but I do not have it.` in step 2 | `team` is still empty | Do `TODO 1` in step 2 |
| `Ran: check` for db-orders-replica | `TODO 2` is not done, so there is no edge to `runbook` | Do step 3 |
| `AttributeError: 'NoneType' object has no attribute 'status'` | `TODO 3` is not done | Do step 4 |
| `ValueError: Node 'check' already exists` | You called `add_node` twice with the same ID | Each node needs its own ID |
| `UserWarning: graph has no max_node_executions or execution_timeout set` | The graph has no stop rule | Keep `builder.set_max_node_executions(5)` |
| `Status: failed` from the swarm, and `Max handoffs reached: 5` in the log | Agents kept handing the work back and forth | A real model can do this. Make the agents' descriptions clearer, or lower `max_handoffs` |
| `ModuleNotFoundError: No module named 'langgraph'` | Step 6's install was skipped | `pip install "langgraph==1.3.6"` |

## Check

```bash
bash aws/A04-multi-agent/check.sh
```

**You should see:** `PASS: supervisor, graph and swarm each send the question to the right agent`

## Clean up

```bash
bash aws/A04-multi-agent/cleanup.sh
```

**You should see:** `Deleted lab-files/a04. This lab makes nothing in AWS.`

## New words

- **Multi-agent system:** several agents, each with a small job, working on one question.
- **Agents as tools:** one agent calls other agents the same way it calls tools. The lead is the **supervisor**.
- **Graph:** agents as nodes, joined by edges your code defines. An edge can have a **condition**.
- **Swarm:** agents that pass the work to each other with a **handoff**, so the agents decide the order.
- **Handoff:** one agent giving the task, and a message about it, to another agent.

## What you learned

- How to wrap an agent as a tool, so a supervisor can route questions to specialists.
- How to build a graph whose path is decided by your code, and give it a stop rule.
- How a swarm lets agents hand work to each other, and why it needs a limit.
- When to pick each pattern, and that conditions that protect production belong in code.

**Try it yourself:** add a fourth node to the graph, `cost`, that runs `cost_agent` after `check` when the resource's type is `vm`. Make its condition a new function like `needs_runbook`. Run it for `web-01` and `db-orders-replica` and compare the `Ran:` lines.
