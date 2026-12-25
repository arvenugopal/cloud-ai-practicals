# Lab G10: Evals, a regression gate, and traces

## What you will build

A **regression gate**: one command that runs the 30 golden questions and fails (exit code 1) when quality, tool success or cost gets worse. You run it before every change, by hand or in CI:

```text
$ python lab-files/g10/gate.py --break-runbooks
Quality: 73% of 30 cases. Tool success: 71%. Cost a question: USD 0.000466 (gemini-3.5-flash-lite prices).
FAIL: quality 73% is below 100%
FAIL: tool success 71% is below 95%
FAIL: quality dropped from 100% (baseline) to 73%
GATE: FAIL, do not ship this change
```

Then you see what ADK records for one question, as OpenTelemetry **spans**: in your terminal, in Jaeger, and in the optional paid part in **Cloud Trace**, with Agent Platform's **Gen AI evaluation service** grading answers with a judge model.

## Before you start

- [ ] Labs G01 and G02 are done, and you did lab S3 (golden set, judge, traces, cost meter).
- [ ] You are in the `ai-agent-labs` folder.
- [ ] For the optional paid part only: the paid part of lab G01, and gcp-practicals lab 11 (logs and alarms).

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. **Optional paid part:** Cloud Trace inside its free 2.5 million spans; the evaluation service and Gemini, under USD 0.05. |

## Steps

### Step 1: Set up the shell

```bash
. gcp/.venv/bin/activate
export CLOUDOPS_MODEL=fake
mkdir -p lab-files/g10
cp -r gcp/G10-evals-tracing/${FROM:-start}/. lab-files/g10/
cp -r gcp/G02-first-adk-agent/solution/cloudops_agent lab-files/g10/
ls lab-files/g10
```

**You should see:** `cloudops_agent  gate.py  paid_evals.py  trace_agent.py`

### Step 2: Read the gate

```bash
cat gcp/G10-evals-tracing/gate.yaml
```

**You should see:**

```text
# The regression gate for the CloudOps assistant. gate.py fails (exit code 1) if any line is broken.
# Change these numbers on purpose, in a reviewed commit, never to make a red build green.
min_score: 1.0                      # share of golden cases that pass (1.0 = all 30)
min_tool_success: 0.95              # share of tool calls that returned no error
max_cost_per_question_usd: 0.001    # at the Gemini price in gcp_labs/settings.py
max_drop_from_baseline: 0.0         # how much lower than the saved baseline the score may be
```

Three numbers, because an agent can get worse in three ways:

- **Quality:** the right tool, the right arguments, the keywords in the answer (the same checks as lab S3).
- **Tool success:** a tool that errors may still get a good-looking answer, from a model that makes things up.
- **Cost:** a longer prompt or one more loop round costs money on every question, for ever.

The cost uses the tokens of each run at the price of `gemini-3.5-flash-lite` in Singapore (USD 0.33 and 2.75 a million tokens in and out). On the fake model the tokens are estimated, so the number shows how cost would move, not a bill.

### Step 3: Fill the gaps

Open `lab-files/g10/gate.py`. **TODO 1 and TODO 2** (in `check`): replace the three TODO comment lines with:

```python
    if result["cost_per_question_usd"] > gate["max_cost_per_question_usd"]:
        problems.append(f"cost USD {result['cost_per_question_usd']:.6f} a question is over "
                        f"USD {gate['max_cost_per_question_usd']:.6f}")
    if baseline and baseline["score"] - result["score"] > gate["max_drop_from_baseline"]:
        problems.append(f"quality dropped from {baseline['score']:.0%} (baseline) to {result['score']:.0%}")
```

Open `lab-files/g10/trace_agent.py`. **TODO 3** (in `setup`): replace the two TODO comment lines with:

```python
    trace.set_tracer_provider(provider)
```

### Step 4: Save a baseline, and pass the gate

```bash
python lab-files/g10/gate.py --save-baseline
python lab-files/g10/gate.py
```

**You should see:**

```text
Quality: 100% of 30 cases. Tool success: 100%. Cost a question: USD 0.000553 (gemini-3.5-flash-lite prices).
Saved the baseline to lab-files/g10/baseline.json
GATE: PASS
Quality: 100% of 30 cases. Tool success: 100%. Cost a question: USD 0.000553 (gemini-3.5-flash-lite prices).
GATE: PASS
```

The **baseline** is the last good result. Comparing with it catches a slow slide that never crosses a fixed line in one step.

### Step 5: Break something, and watch the gate stop it

`--break-runbooks` pretends a change broke the runbook tool: every call now returns an error.

```bash
python lab-files/g10/gate.py --break-runbooks || echo "exit code $?"
```

**You should see:**

```text
Quality: 73% of 30 cases. Tool success: 71%. Cost a question: USD 0.000466 (gemini-3.5-flash-lite prices).
FAIL: quality 73% is below 100%
FAIL: tool success 71% is below 95%
FAIL: quality dropped from 100% (baseline) to 73%
GATE: FAIL, do not ship this change
exit code 1
```

The cost went down, because failed runbook calls return less text. A cheaper agent is not a better one: that is why the gate looks at all three numbers.

### Step 6: The ADK eval as a second gate

Lab G02's eval checks the ADK agent itself, with ADK's own tool trajectory and response scores. Run it here too:

```bash
adk eval lab-files/g10/cloudops_agent gcp/G02-first-adk-agent/eval/cloudops.evalset.json --config_file_path gcp/G02-first-adk-agent/eval/test_config.json > lab-files/g10/adk-eval.log 2>&1 && echo "ADK eval: PASS"
tail -2 lab-files/g10/adk-eval.log
```

**You should see:**

```text
ADK eval: PASS
  Tests passed: 23
  Tests failed: 0
```

The two gates check different things: `gate.py` checks the shared golden set, tool errors and cost; `adk eval` checks the ADK agent as deployed. In CI you run both, and either one stops the build. This repo's own workflow for the track does exactly that, as a job step:

```text
- name: Regression gate
  run: |
    python gcp/G10-evals-tracing/solution/gate.py
    adk eval gcp/G02-first-adk-agent/solution/cloudops_agent gcp/G02-first-adk-agent/eval/cloudops.evalset.json --config_file_path gcp/G02-first-adk-agent/eval/test_config.json
```

### Step 7: See what ADK records

ADK writes OpenTelemetry spans by itself, for the whole run, each model call and each tool call. You only choose where they go:

```bash
python lab-files/g10/trace_agent.py "Which VMs are running in prod?"
```

**You should see** (your ids and times differ):

```text
cloudops_assistant: calls get_inventory {"resource_type": "vm", "environment": "prod", "status": "running"}
span 14c16927  execute_tool get_inventory              2.0 ms  tool=get_inventory
cloudops_assistant: get_inventory returned 464 characters
span 14c16927  generate_content cloudops-fake:fake-cloudops-1      8.9 ms  tokens_in=544  tokens_out=18
span 14c16927  generate_content cloudops-fake:fake-cloudops-1      1.7 ms  tokens_in=740  tokens_out=31
span 14c16927  invoke_agent cloudops_assistant        57.1 ms  
span 14c16927  invoke_workflow cloudops_assistant     59.2 ms  
Answer: 2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).
```

All spans share one trace id (the first column). The names follow the OpenTelemetry GenAI conventions (`invoke_agent`, `generate_content`, `execute_tool`), the same as lab S3, so any tracing tool reads them. A span ends after its children, so the outer ones print last.

### Step 8 (optional): The same spans in Jaeger

```bash
# needs docker
docker run -d --rm --name ai-labs-jaeger -p 16686:16686 -p 4318:4318 \
  cr.jaegertracing.io/jaegertracing/jaeger:2.23.0
cloudops wait-for http://localhost:16686
CLOUDOPS_TRACE=otlp python lab-files/g10/trace_agent.py "What did compute cost in the last 7 days?" > /dev/null
sleep 2
curl -s http://localhost:16686/api/services; echo
```

**You should see** `"cloudops-assistant-adk"` in the list of services. Open `http://localhost:16686`, pick that service, and click the trace: the spans as a timeline, with their attributes. The same Jaeger image as lab S3; the clean-up script removes it.

## Optional paid part: Cloud Trace and the Gen AI evaluation service

**Cost** (pricing pages checked December 2026). Cloud Trace: the first 2.5 million spans a month for each billing account are free, then USD 0.20 a million; this part writes about 20 spans. The Gen AI evaluation service charges the judge model's tokens for rubric metrics; with 5 questions and two metrics that is a few thousand tokens, about USD 0.01. The agent's own Gemini calls: under USD 0.01. Nothing stays behind to delete.

1. Do paid steps 1 and 2 of lab G01 if this is a new shell. Switch Cloud Trace on, and install the exporter:

   ```bash
   # real account only
   gcloud services enable cloudtrace.googleapis.com aiplatform.googleapis.com
   pip install -r gcp/requirements-optional.txt
   ```

2. Send one Gemini run's spans to Cloud Trace:

   ```bash
   # real account only
   CLOUDOPS_MODEL=gemini CLOUDOPS_TRACE=cloud-trace python lab-files/g10/trace_agent.py "Which certificates expire soon?"
   ```

   **You should see** the answer. Then open **Trace explorer** in the console (Observability > Trace), and filter on the service name `cloudops-assistant-adk`. The model spans now carry Gemini's real token counts. Cloud Trace keeps spans for 30 days and then deletes them.

3. Let the Gen AI evaluation service grade five answers with a judge model:

   ```bash
   # real account only
   cd lab-files/g10 && CLOUDOPS_MODEL=gemini python paid_evals.py 5; cd ../..
   ```

   **You should see** a mean score for `general_quality` and for `final_response_match`. Rubric metrics let a judge model check things keywords cannot, such as "is the answer correct for the question". Use them next to the gate, not instead of it: a judge costs tokens and can be wrong too.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `--break-runbooks` prints `GATE: PASS` | TODO 1 and TODO 2 are open, or `min_score` was changed | Step 3; check `gate.yaml` |
| No `span` lines in step 7 | TODO 3 is open | Step 3 |
| `FAIL: quality dropped from 100% (baseline)` on a normal run | The baseline came from another model or another golden set | Run with `--save-baseline` again, on purpose |
| `ModuleNotFoundError: No module named 'opentelemetry.exporter.cloud_trace'` (paid part) | The optional packages are not installed | `pip install -r gcp/requirements-optional.txt` |
| `403 ... cloudtrace.googleapis.com ... has not been used` (paid part) | Cloud Trace is off | Paid step 1 |
| `Failed to export batch code: 403` (paid part) | Your account cannot write traces | `roles/cloudtrace.agent` for the lab |

## Check

```bash
bash gcp/G10-evals-tracing/check.sh
```

**You should see:** `PASS: the gate passes on a good build, fails on a broken one, and ADK writes spans`

## Clean up

```bash
bash gcp/G10-evals-tracing/cleanup.sh
```

**You should see:** `Deleted lab-files/g10`

## New words

- **Regression gate:** a check that fails the build when a measured number gets worse.
- **Baseline:** the saved result of the last good version, to compare with.
- **Tool success rate:** the share of tool calls that returned no error.
- **Span / trace:** one timed step / all the spans of one run, sharing a trace id.
- **Cloud Trace:** Google Cloud's store and viewer for traces.
- **Gen AI evaluation service:** Agent Platform's service that grades model answers with metrics and judge models.
- **Rubric metric:** a judge model scores an answer against a list of criteria.

## What you learned

- How to turn evals into a gate that stops a bad change, on quality, tool errors and cost together.
- Why a baseline catches slow decline.
- How ADK records each run as spans, and how to send them to Jaeger or Cloud Trace.
- When a judge model helps, and what it costs.

**Try it yourself:** set `max_cost_per_question_usd` to 0.0004 in a copy of `gate.yaml`, and make the gate pass again without touching the number: shorten the system prompt in `shared/cloudops_core/agent.py` (in your own copy) and see the cost move.
