# Lab G04: Many agents, one team

## What you will build

Two ways to make agents work together in ADK:

- A **supervisor** (an `LlmAgent` with sub-agents) that reads each question and hands it to a **runbook agent** or a **cost agent**. A model decides the route.
- Three **workflow agents** that run steps in a fixed order, with no model deciding: `SequentialAgent` (one after the other), `ParallelAgent` (at the same time) and `LoopAgent` (again, until done or a limit).

```text
$ python lab-files/g04/workflows.py triage "report-01 is slow"
status_step: calls get_inventory {"resource_id": "report-01"}
runbook_step: calls search_runbooks {"query": "What should I do about this problem: 1 resource(s) match ..."}
report: Report
- status: 1 resource(s) match (id=report-01): report-01 (vm, staging, running, CPU above 90 percent since 21 December).
- runbook: Runbook 'High CPU on a VM' (high-cpu). ...
```

Then, optionally, the same supervisor in LangGraph, to compare the two styles.

## Before you start

- [ ] Labs G01 and G02 are done.
- [ ] You are in the `ai-agent-labs` folder.

## Time and cost

| Time | Cost |
| --- | --- |
| 50 minutes | USD 0. **Optional paid part:** the supervisor on Gemini, under USD 0.01. |

## Steps

### Step 1: Set up the shell

```bash
. gcp/.venv/bin/activate
export CLOUDOPS_MODEL=fake
mkdir -p lab-files/g04
cp -r gcp/G04-multi-agent/${FROM:-start}/. lab-files/g04/
find lab-files/g04 -name "*.py" | sort
```

**You should see:**

```text
lab-files/g04/langgraph_supervisor.py
lab-files/g04/team/__init__.py
lab-files/g04/team/agent.py
lab-files/g04/workflows.py
```

### Step 2: Build the supervisor

Open `lab-files/g04/team/agent.py`. It defines three agents: `runbook_agent` (one tool, `search_runbooks`), `cost_agent` (two tools, `get_cost` and `get_inventory`), and `root_agent`, the supervisor, with no tools at all.

**TODO 1:** a real model picks a sub-agent by reading its **description**. Give `cost_agent` one. Replace the TODO line and `description="",` with:

```python
    description="Answers questions about cloud cost and spend, and finds which resources cost the most.",
```

**TODO 2:** give the supervisor its team. Replace the TODO line and `sub_agents=[],` with:

```python
    sub_agents=[runbook_agent, cost_agent],
```

Each specialist has only the tools it needs. A short tool list makes a model's choice easier and its prompt cheaper, which matters most with small models.

### Step 3: Ask the team

```bash
adk run --session_service_uri memory:// lab-files/g04/team "How do I fix a full disk?" 2>&1 | tail -1
adk run --session_service_uri memory:// lab-files/g04/team "What did compute cost in the last 7 days?" 2>&1 | tail -1
```

**You should see:**

```text
[runbook_agent]: Runbook 'Disk full on a VM' (disk-full). First steps: 1. Find the full disk: `df -h`. Note the mount point that is over 90 percent. 2. Find the biggest folders: `sudo du -xh /var --max-depth=2 | sort -h | tail -20`. Approval needed: no, for steps 1 to 4. Yes, for step 5 (resizing a disk in prod).
[cost_agent]: compute cost USD 246.89 from 2026-12-18 to 2026-12-24, up 80 percent on the 7 days before.
```

The supervisor answered neither question itself. It called `transfer_to_agent` with the name of a sub-agent, and that agent took over the conversation. With a real model, the choice comes from the descriptions. The fake model cannot read, so `model_for_adk(routes=...)` gives it a table instead: the tool it would pick, and the agent that owns that tool.

### Step 4: A pipeline with SequentialAgent

Open `lab-files/g04/workflows.py`. Each step is a small `LlmAgent` with one tool and a line `Task: ...` in its instruction. A step writes its answer to the session **state** with `output_key`, and the next step reads it with `{status}` in its instruction.

**TODO 3:** the triage pipeline has only its first step. Remove the `# ` from the start of the `step("runbook_step", ...)` line, so it reads:

```python
        step("runbook_step", "What should I do about this problem: {status}", search_runbooks, "runbook"),
```

```bash
python lab-files/g04/workflows.py triage "report-01 is slow"
```

**You should see:**

```text
status_step: calls get_inventory {"resource_id": "report-01"}
status_step: get_inventory returned 358 characters
status_step: 1 resource(s) match (id=report-01): report-01 (vm, staging, running, CPU above 90 percent since 21 December).
runbook_step: calls search_runbooks {"query": "What should I do about this problem: 1 resource(s) match (id=report-01): report-01 (vm, staging, running, CPU above 90 percent since 21 December)."}
runbook_step: search_runbooks returned 1639 characters
runbook_step: Runbook 'High CPU on a VM' (high-cpu). First steps: 1. Confirm it is real: look at the CPU graph for the last hour, not one data point. 2. Find the process: `top -o %CPU` or `ps aux --sort=-%cpu | head`. Approval needed: no, to look. Yes, to restart a prod VM or change its size.
report: Report
- status: 1 resource(s) match (id=report-01): report-01 (vm, staging, running, CPU above 90 percent since 21 December).
- runbook: Runbook 'High CPU on a VM' (high-cpu). First steps: 1. Confirm it is real: look at the CPU graph for the last hour, not one data point. 2. Find the process: `top -o %CPU` or `ps aux --sort=-%cpu | head`. Approval needed: no, to look. Yes, to restart a prod VM or change its size.
Agents that ran: status_step, runbook_step, report
```

The second step found the high CPU runbook from the first step's answer: "CPU above 90 percent". The last step, `Report`, is a `BaseAgent` with no model at all. Plain code is a fine agent when no judgment is needed, and it costs nothing.

### Step 5: Two checks at once with ParallelAgent

**TODO 4:** in `check()`, the two checks run one after the other. Change `SequentialAgent(name="both_checks", ...` to `ParallelAgent(name="both_checks", ...`.

```bash
python lab-files/g04/workflows.py check
```

**You should see** the two steps start before either finishes (their lines mix), then the report:

```text
health_step: calls get_inventory {"status": "degraded"}
cost_step: calls get_cost {"days": 7}
...
report: Report
- cost: Total cost USD 378.81 from 2026-12-18 to 2026-12-24. Biggest: compute USD 246.89 (+80 percent on the 7 days before).
- health: 1 resource(s) match (status=degraded): db-orders-replica (database, prod, degraded, replica lag 340 seconds).
Agents that ran: health_step, cost_step, report
```

Use `ParallelAgent` for steps that do not need each other's answers. The run takes as long as the slowest step, not the sum.

### Step 6: Check again until healthy, with LoopAgent

```bash
python lab-files/g04/workflows.py watch
```

**You should see** three rounds, then the loop stops:

```text
health_step: calls get_inventory {"status": "degraded"}
...
stop_when_healthy: Still degraded, checking again.
health_step: calls get_inventory {"status": "degraded"}
...
stop_when_healthy: Still degraded, checking again.
Agents that ran: health_step, stop_when_healthy
```

`StopWhenHealthy` ends the loop early by sending an event with `escalate=True`. The data never gets healthy, so `max_iterations=3` stops it: the same stop rule as lab S1, for loops of agents. Never write a `LoopAgent` without `max_iterations`.

ADK 2 also has a newer, graph-based `Workflow` class, and prints a notice that these three classes will be replaced by it. They still work, and they are the clearest way to learn the three patterns. `workflows.py` hides that notice.

### Step 7 (optional): The same supervisor in LangGraph

LangGraph is another popular agent framework. There you draw the graph yourself: nodes are functions, and a routing function picks the next edge.

```bash
# needs langgraph
python lab-files/g04/langgraph_supervisor.py "How do I fix a full disk?"
python lab-files/g04/langgraph_supervisor.py "What did we spend this week?"
```

**You should see:**

```text
Route: runbook_agent
Answer: Runbook 'Disk full on a VM' (disk-full). First steps: ...
Route: cost_agent
Answer: Total cost USD 378.81 from 2026-12-18 to 2026-12-24. ...
```

(Install it with `pip install -r gcp/requirements-optional.txt` first.) Compare the two files: in ADK the model routes and ADK moves the conversation; in LangGraph you write every edge, so the flow is easier to test and harder to extend.

| | ADK supervisor | LangGraph graph |
| --- | --- | --- |
| Who picks the next step | the model, from descriptions | your routing function |
| Adding a specialist | add it to `sub_agents` | add a node and its edges |
| Fixed pipelines | `SequentialAgent`, `ParallelAgent`, `LoopAgent` | edges you draw |
| Runs on Agent Runtime | yes | yes |

## Optional paid part: the supervisor on Gemini

**Cost.** `gemini-3.5-flash-lite` in Singapore at USD 0.33 and USD 2.75 a million tokens in and out (December 2026). Each question is about three model calls: about USD 0.001. Nothing is created in your project.

1. Do paid steps 1 and 2 of lab G01 if this is a new shell.
2. Ask questions the fake model's routing table cannot handle:

   ```bash
   # real account only
   CLOUDOPS_MODEL=gemini adk run --session_service_uri memory:// lab-files/g04/team "The bill doubled. Which resource is behind it?"
   CLOUDOPS_MODEL=gemini adk run --session_service_uri memory:// lab-files/g04/team "Users say the shop does not load. What do I do first?"
   ```

   **You should see** `[cost_agent]` answer the first, calling `get_cost` and then `get_inventory`, and `[runbook_agent]` answer the second from the service-down runbook. Gemini routed by the descriptions you wrote in TODO 1.

3. Remove the description of `cost_agent` again and ask the first question once more. A vague description gives wrong routes, whatever model you use.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `[supervisor]: I would use the tool search_runbooks, but I do not have it.` | TODO 2 is open: the supervisor has no sub-agents | Step 2 |
| ``Value error, Agent `cost_agent` already has a parent agent`` | One agent object is in two `sub_agents` lists | Make a new agent object for each place |
| ``KeyError: "Context variable not found: `status` in agent ..."`` | A step reads `{status}` before any step wrote it | Keep the steps in order, and check `output_key="status"` |
| `Agents that ran:` lists only `status_step, report` | TODO 3 is open | Step 4 |
| `ModuleNotFoundError: No module named 'langgraph'` | The optional package is not installed | `pip install -r gcp/requirements-optional.txt` |

## Check

```bash
bash gcp/G04-multi-agent/check.sh
```

**You should see:** `PASS: the supervisor routes to both specialists, and the pipeline, parallel and loop workflows run`

## Clean up

```bash
bash gcp/G04-multi-agent/cleanup.sh
```

**You should see:** `Deleted lab-files/g04`

## New words

- **Sub-agent:** an agent another agent can hand the conversation to.
- **Supervisor (coordinator):** an agent whose only job is to route work to sub-agents.
- **Workflow agent:** an agent that runs its sub-agents in a fixed pattern, with no model deciding: `SequentialAgent`, `ParallelAgent`, `LoopAgent`.
- **Session state:** a dictionary that lives with the conversation. `output_key` writes to it; `{key}` in an instruction reads it.
- **Escalate:** an event flag that ends a `LoopAgent` early.

## What you learned

- When to let a model route (open questions) and when to fix the order (known procedures).
- How agents pass results to each other through the session state.
- How to run independent steps at the same time, and how to stop a loop.
- How the same supervisor looks in LangGraph.

**Try it yourself:** add a third specialist, `inventory_agent`, with only `get_inventory`, and a route `"get_inventory": "inventory_agent"` for the fake model. Then add a `LoopAgent` step to `triage` that checks the status again after the runbook step, at most twice.
