# Lab Z10: Tracing and a regression gate

## What you will build

A **regression gate** for the Agent Framework agent: it runs the shared golden set (30 questions from lab S3), compares the result with a saved **baseline**, and blocks the change if anything got worse. Then you read the **traces** Agent Framework writes for every run.

```text
$ python3 lab-files/z10/regression_gate.py --break-runbooks
FAIL  g16  tool: wanted search_runbooks, got None; answer is missing: disk-full, df -h
...
Score: 22/30 (73%)
GATE: BLOCK. score dropped from 100% to 73%. cases that passed before and fail now: g16, g17, g18, g19, g20, g21, g22, g23.
```

The optional paid part sends the same traces to **Application Insights**, where the Foundry portal shows them, and scores the agent's answers with a **Foundry cloud evaluation**.

## Before you start

- [ ] Labs [Z01](Z01-model-calls.md) and [Z02](Z02-first-agent.md) are done.
- [ ] Shared lab [S3](../shared/S3-evals-tracing-guards.md) (the golden set, the keyword judge and OpenTelemetry spans).
- [ ] For the optional paid part: the Foundry project and model from Z01's paid part, and [azure-practicals](../../azure/index.md)' monitoring lab (Log Analytics and Application Insights).

## Time and cost

| Time | Cost |
| --- | --- |
| 30 minutes free part, 30 minutes paid part | USD 0 for the free part. Paid part: Log Analytics ingestion is free for the first 5 GB a month, then USD 2.99 per GB in Southeast Asia (this lab sends well under 1 MB); about 10 gpt-4.1-mini calls for the agent and the judge, less than USD 0.01. |

## Steps

### Step 1: Set up the shell

```bash
. .venv/bin/activate
export CLOUDOPS_MODEL=fake
mkdir -p lab-files/z10
cp azure/Z10-tracing-and-evals/start/regression_gate.py lab-files/z10/regression_gate.py
grep -n "TODO" lab-files/z10/regression_gate.py || echo "No TODO left: the gaps are filled."
```

**You should see** `TODO 1` in `run_case` and `TODO 2` in `gate`.

### Step 2: Fill gap 1, check the first tool call

A case passes when the agent's first tool is the expected one, the arguments match, and the answer has every expected keyword. Function middleware (`record` in `build_agent`) writes down every tool call. Replace the `got = None` line under `# TODO 1` with:

```python
    got = first["name"] if first else None
    if got != case.get("expected_tool"):
        problems.append(f"tool: wanted {case.get('expected_tool')}, got {got}")
```

### Step 3: Fill gap 2, the gate rule

A gate that looks only at the total score misses a swap: one case fixed, another broken, same score. So it also lists every case that passed before and fails now. Replace the `newly_failing = None` line under `# TODO 2` with:

```python
    if current["score"] < baseline["score"]:
        reasons.append(f"score dropped from {baseline['score']:.0%} to {current['score']:.0%}")
    newly_failing = sorted(set(baseline["passing_ids"]) - set(current["passing_ids"]))
    if newly_failing:
        reasons.append(f"cases that passed before and fail now: {', '.join(newly_failing)}")
```

Stuck? Copy the finished file:

```bash
cp azure/Z10-tracing-and-evals/solution/regression_gate.py lab-files/z10/regression_gate.py
```

### Step 4: Save a baseline

```bash
python3 lab-files/z10/regression_gate.py --save-baseline
cat lab-files/z10/baseline.json | head -6
```

**You should see** `Score: 30/30 (100%)`, `Saved the baseline to lab-files/z10/baseline.json`, and the start of the file with `"score": 1.0` and `"passed": 30`. In a real repo you commit the baseline, so every pull request is compared with the last good run.

### Step 5: Run the gate on an unchanged agent

```bash
python3 lab-files/z10/regression_gate.py
```

**You should see:**

```text
Score: 30/30 (100%)
GATE: PASS. No regression against the baseline.
```

### Step 6: Break the agent and watch the gate block it

`--break-runbooks` builds the agent without its runbook tool, like a refactor that dropped a line. The gate exits with code 1, which fails a CI job:

```bash
python3 lab-files/z10/regression_gate.py --break-runbooks || echo "The gate blocked the change (exit code $?)"
```

**You should see** eight `FAIL` lines (g16 to g23, the runbook questions), `Score: 22/30 (73%)`, the `GATE: BLOCK.` line that names them, and `The gate blocked the change (exit code 1)`.

### Step 7: Read the traces of one run

Agent Framework writes **OpenTelemetry** spans for every run, using the GenAI semantic conventions. `enable_instrumentation()` turns them on, and the shared `short_line` formatter from lab S3 prints one line per span:

```bash
python3 lab-files/z10/regression_gate.py --trace "Which VMs are running in prod?"
```

**You should see:**

```text
span f3fd46f1  chat fake-cloudops-1                    1.4 ms  tokens_in=458  tokens_out=18
span f3fd46f1  execute_tool get_inventory              1.4 ms  tool=get_inventory
span f3fd46f1  chat fake-cloudops-1                    0.5 ms  tokens_in=654  tokens_out=31
span f3fd46f1  invoke_agent cloudops-assistant         7.8 ms  tokens_in=1112  tokens_out=49
Answer: 2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).
```

All four spans share one trace ID. `invoke_agent` is the parent, and its token counts are the total of the two model calls. Spans end before their parent, so the parent prints last. The times and the trace ID differ on your machine.

### Step 8 (optional): The gate with a real model

```bash
# needs ollama
CLOUDOPS_MODEL=ollama python3 lab-files/z10/regression_gate.py || echo "exit code $?"
```

**You should see** a lower score than 30/30, and a `GATE: BLOCK.` against the fake model's baseline. A gate compares like with like: save a separate baseline per model with `--save-baseline` before you gate on it.

## Optional paid part: Application Insights traces and a Foundry evaluation

| What | Price in Southeast Asia (Azure retail price list, December 2026) |
| --- | --- |
| Log Analytics workspace and Application Insights (workspace-based) | first 5 GB a month free, then USD 2.99 per GB ingested; USD 0.13 per GB a month retention after the included period |
| Foundry evaluation with `builtin.coherence` (your gpt-4.1-mini as judge) | about 5 judge calls, less than USD 0.01 |

### Step P1: Make a workspace and Application Insights

```bash
# real account only
. azure/lib/paid-env.sh
az monitor log-analytics workspace create --resource-group "$AZ_RG" --workspace-name agentlabs-z10-logs \
  --location "$AZ_LOCATION" --tags course=ai-agent-labs track=azure lab=z10
LAW_ID=$(az monitor log-analytics workspace show --resource-group "$AZ_RG" --workspace-name agentlabs-z10-logs \
  --query id -o tsv)
az resource create --resource-group "$AZ_RG" --name agentlabs-z10-appi \
  --resource-type Microsoft.Insights/components --is-full-object --properties "{
    \"location\": \"$AZ_LOCATION\", \"kind\": \"web\",
    \"tags\": {\"course\": \"ai-agent-labs\", \"track\": \"azure\", \"lab\": \"z10\"},
    \"properties\": {\"Application_Type\": \"web\", \"WorkspaceResourceId\": \"$LAW_ID\"}}"
APPLICATIONINSIGHTS_CONNECTION_STRING=$(az resource show --resource-group "$AZ_RG" --name agentlabs-z10-appi \
  --resource-type Microsoft.Insights/components --query properties.ConnectionString -o tsv)
export APPLICATIONINSIGHTS_CONNECTION_STRING
```

**You should see** two JSON documents. `az resource create` has no `--tags` or `--kind`, so the whole resource, tags included, goes in one JSON object with `--is-full-object`. The connection string starts with `InstrumentationKey=`. It is not a password, but keep it out of the repo anyway.

### Step P2: A separate venv for the Azure Monitor exporter

`azure-monitor-opentelemetry` needs OpenTelemetry 1.45, and the shared labs pin 1.46. Two pins cannot live in one venv, so this part gets its own, inside `lab-files/z10/` (which the clean-up deletes):

```bash
# real account only
python3 -m venv lab-files/z10/venv-azmon
lab-files/z10/venv-azmon/bin/pip install --quiet -r azure/requirements-azmon.txt
lab-files/z10/venv-azmon/bin/pip install --quiet --no-deps -e . -e azure
cp azure/Z10-tracing-and-evals/solution/trace_to_appinsights.py lab-files/z10/trace_to_appinsights.py
```

### Step P3: Connect Application Insights to the Foundry project, and send traces

In the [Foundry portal](https://ai.azure.com), open your project, then **Tracing** (under Observability). Select **Connect**, and choose `agentlabs-z10-appi`. Then send three runs from the Foundry model:

```bash
# real account only
FOUNDRY_PROJECT_ENDPOINT=$(az cognitiveservices account project show --name "$FOUNDRY_NAME" \
  --resource-group "$AZ_RG" --project-name "$FOUNDRY_PROJECT_NAME" \
  --query 'properties.endpoints."AI Foundry API"' -o tsv)
export FOUNDRY_PROJECT_ENDPOINT
CLOUDOPS_MODEL=foundry lab-files/z10/venv-azmon/bin/python lab-files/z10/trace_to_appinsights.py
```

**You should see** three questions and answers, then `Sent the traces.` After about 2 minutes, the Foundry **Tracing** page lists three `invoke_agent cloudops-assistant` traces. Open one: the same tree as step 7, with the real model name, real token counts and real latency.

### Step P4: Score the answers with a Foundry evaluation

```bash
# real account only
cp azure/Z10-tracing-and-evals/solution/cloud_eval.py lab-files/z10/cloud_eval.py
(cd lab-files/z10 && CLOUDOPS_MODEL=foundry python3 cloud_eval.py)
```

**You should see:**

```text
Evaluation eval_..., run evalrun_...: completed
Passed 5 of 5, failed 0, errors 0
Report: https://ai.azure.com/...
```

Open the report link. Each answer has a coherence score from 1 to 5 with the judge's reason. The keyword gate checks facts; the judge checks how the answer reads. Safety evaluators such as `builtin.violence` have their own region list: see Foundry's risk and safety evaluator page before you add one.

### Step P5: Clean up

```bash
# real account only
bash azure/cleanup-track.sh --lab z10 --yes
```

**You should see** `PASS: nothing from the Azure track (lab z10) is left`. In the Foundry portal you can also disconnect Application Insights under **Tracing**.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `TypeError: 'NoneType' object is not iterable` or every case `FAIL` | Gap 1 is empty | Do step 2 |
| The gate passes with `--break-runbooks` | Gap 2 is empty | Do step 3 |
| `No baseline yet. Run with --save-baseline first.` | Step 4 was skipped, or `lab-files/z10/baseline.json` was deleted | Do step 4 |
| No spans print in step 7 | `enable_instrumentation()` was not called, or a tracer provider was set earlier in the process | Run the command again in a fresh shell |
| `ERROR: Cannot install ... opentelemetry-sdk` in step P2 | You installed into `.venv`, not the separate venv | Use the exact paths of step P2 |
| No traces in the Foundry portal after 5 minutes | Application Insights is not connected to the project, or the connection string is for another resource | Do the portal part of step P3; check `echo $APPLICATIONINSIGHTS_CONNECTION_STRING` |
| `PermissionDenied` in step P4 | Your user needs the Foundry User role on the project | Do lab Z01 step P4 |

## Check

```bash
bash azure/Z10-tracing-and-evals/check.sh
```

**You should see:** `PASS: the gate passes the agent, blocks a regression, and the traces show every step`

## Clean up

```bash
bash azure/Z10-tracing-and-evals/cleanup.sh
```

**You should see:** `Deleted lab-files/z10`. That includes the baseline and the separate venv of the paid part.

## New words

- **Regression:** something that worked before and does not now.
- **Baseline:** the saved result of the last good run, that new runs are compared with.
- **Regression gate:** a check in CI that blocks a change when the eval result is worse than the baseline.
- **Trace / span:** a trace is one run; each step in it (agent, model call, tool call) is a span with a start, an end and attributes.
- **GenAI semantic conventions:** OpenTelemetry's standard names for AI spans and attributes, like `gen_ai.usage.input_tokens`.
- **Application Insights:** Azure Monitor's application telemetry service. Foundry reads agent traces from it.
- **Cloud evaluation:** an evaluation that Foundry runs for you, with built-in evaluators such as coherence.

## What you learned

- How to turn the golden set into a gate that blocks a bad change.
- Why the gate compares case by case, not only the score.
- How to read an agent's trace: one parent span, model calls and tool calls under it.
- How to send the same traces to Application Insights and score answers in Foundry.

**Try it yourself:** make the gate allow a small drop: add a `--tolerance 0.05` option and block only if the score falls more than 5 points. Then think about whether a newly failing case should still block. (In this course it should.)
