# Lab A10: Observability and a regression gate

## What you will build

A **regression gate**: one command that runs the 30 golden questions from lab S3 through the Strands agent, scores quality, tool success and cost, and fails if any of them got worse. You run it before every change, by hand or in CI:

```text
$ python3 lab-files/a10/gate.py --without search_runbooks
FAIL  g16  tool: wanted search_runbooks, got None; answer is missing: disk-full, df -h
...
Quality 73% (22/30). Tool success 100%. Cost per question USD 0.0000803 on Nova Lite.
GATE: FAIL. quality 73% is below 90%; quality fell from 100% to 73%.
```

You also read the agent's **traces**: the OpenTelemetry spans Strands writes for every model call and tool call. In the optional paid part, those spans go to **AgentCore Observability** in CloudWatch, and **AgentCore Evaluations** scores a real session with built-in evaluators.

## Before you start

- [ ] Lab [A02](A02-first-strands-agent.md) is done, and you did shared lab [S3](../shared/S3-evals-tracing-guards.md) (golden set, traces, cost meter).
- [ ] For the optional paid part only: [aws-practicals](../../aws/index.md) labs 01 to 03 and 11 (logs and alarms). Paid part B also needs lab [A11](A11-deploy-and-cost.md)'s agent on AgentCore Runtime.

## Time and cost

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0 for the steps. The optional paid parts cost less than USD 0.05. |

## Steps

### Step 1: Set up the shell and copy the start file

```bash
. .venv/bin/activate
export CLOUDOPS_STATE_DIR=lab-files/a10/state
mkdir -p lab-files/a10
cp aws/A10-observability-and-evals/start/gate.py lab-files/a10/
cat aws/A10-observability-and-evals/gate.json
```

**You should see** the gate's four limits:

```text
{
  "min_quality": 0.9,
  "min_tool_success": 0.95,
  "max_cost_per_question_usd": 0.0005,
  "max_quality_drop": 0.02
}
```

### Step 2: What the gate measures

Open `lab-files/a10/gate.py` and read `run_case` and `score`.

| Number | How it is measured | Why it matters |
| --- | --- | --- |
| **Quality** | each golden question: right first tool, right arguments, right words in the answer (the shared `keyword_judge`) | the agent still does its job |
| **Tool success** | tool calls that returned a result, not an error | a broken tool, a wrong argument name, an expired login |
| **Cost per question** | tokens counted by Strands, priced with the shared `CostMeter` at Nova Lite's Singapore prices | a longer prompt or an extra loop can double the bill quietly |
| **p95 seconds** | 95 percent of questions finish within this time | slow answers lose users |

The fake model's token counts are estimates, so the cost here is what the same conversation would cost on Nova Lite. In the paid part they are Bedrock's own counts.

### Step 3: Fill the two checks

`TODO 1` in `gate` (an absolute floor):

```python
    if now["quality"] < limits["min_quality"]:
        reasons.append(f"quality {now['quality']:.0%} is below {limits['min_quality']:.0%}")
```

`TODO 2` (compared with the last good run, the **baseline**):

```python
    if baseline and baseline["quality"] - now["quality"] > limits["max_quality_drop"]:
        reasons.append(f"quality fell from {baseline['quality']:.0%} to {now['quality']:.0%}")
```

A floor catches a disaster. A baseline catches a slow slide: 100 percent today and 92 percent tomorrow passes a 90 percent floor, but it is still worse.

### Step 4: Save a baseline, then pass the gate

```bash
python3 lab-files/a10/gate.py --save-baseline
python3 lab-files/a10/gate.py
```

**You should see:**

```text
Quality 100% (30/30). Tool success 100%. Cost per question USD 0.0001200 on Nova Lite.
Saved the baseline to lab-files/a10/baseline.json
Quality 100% (30/30). Tool success 100%. Cost per question USD 0.0001200 on Nova Lite.
GATE: PASS. This change may go out.
```

### Step 5: Break the agent and watch the gate stop it

A teammate "cleans up" the agent and removes the runbook tool. Nothing crashes, and most questions still work:

```bash
python3 lab-files/a10/gate.py --without search_runbooks || echo "The gate stopped the change (exit code $?)"
```

**You should see** eight `FAIL` lines for the runbook questions (g16 to g23), then:

```text
Quality 73% (22/30). Tool success 100%. Cost per question USD 0.0000803 on Nova Lite.
GATE: FAIL. quality 73% is below 90%; quality fell from 100% to 73%.
The gate stopped the change (exit code 1)
```

The cost went down. Without the gate, this would look like an improvement on the bill. The exit code is what CI reads: anything but 0 stops the pipeline. `.github/workflows/aws.yml` in this repo runs the same kind of check on every push.

### Step 6: Read the trace of one question

Strands writes **OpenTelemetry** spans by itself: one for the agent run, one per model call (`chat`), one per tool call (`execute_tool`), and one per loop pass (`execute_event_loop_cycle`). `--trace` collects them in memory and prints them:

```bash
python3 lab-files/a10/gate.py --trace
```

**You should see:**

```text
span  chat                       tokens in 367, out 18
span  execute_tool get_inventory get_inventory
span  execute_event_loop_cycle   
span  chat                       tokens in 565, out 31
span  execute_event_loop_cycle   
span  invoke_agent Strands Agents tokens in 932, out 49
```

Spans end inside out, so the whole run (`invoke_agent`) comes last, with the total tokens. The attribute names (`gen_ai.usage.input_tokens`, `gen_ai.tool.name`) follow the OpenTelemetry GenAI conventions, the same names as the shared agent in lab S3. That is why AgentCore Observability, Jaeger and other tools can all read them.

## Optional paid part A: AgentCore Observability for this agent

You switch on CloudWatch **Transaction Search** (where AgentCore Observability keeps spans), install the **AWS Distro for OpenTelemetry (ADOT)**, and run the gate on Bedrock with tracing to CloudWatch. Then you open the GenAI observability dashboard.

| What | Price in ap-southeast-1 | This part |
| --- | --- | --- |
| CloudWatch Logs ingestion (spans are stored as logs) | USD 0.70 per GB | about 2 MB |
| CloudWatch Logs storage | USD 0.03 per GB-month | about 2 MB |
| Logs Insights queries | USD 0.007 per GB scanned | a few MB |
| X-Ray trace indexing at 1 percent | the first 1 percent is free | |
| Amazon Nova Lite tokens for 30 questions | USD 0.081 in, USD 0.324 out, per 1 million | about 40,000 tokens |
| **Total** | | **less than USD 0.02** |

Prices from the [CloudWatch pricing page](https://aws.amazon.com/cloudwatch/pricing/), the [AgentCore pricing page](https://aws.amazon.com/bedrock/agentcore/pricing/) and the AWS Price List API for `ap-southeast-1`, read on 25 December 2026.

**P1. Switch on Transaction Search (once per account and region).** X-Ray needs permission to write spans into CloudWatch Logs; then you point X-Ray's span destination at CloudWatch Logs and keep 1 percent of spans indexed.

```bash
# real account only
export AWS_REGION=ap-southeast-1
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
echo "ACCOUNT=$ACCOUNT" > lab-files/a10/paid.env
sed "s/ACCOUNT_ID/${ACCOUNT}/g" aws/A10-observability-and-evals/observability/transaction-search-policy.json > lab-files/a10/transaction-search-policy.json
aws logs put-resource-policy --policy-name cloudops-transaction-search \
  --policy-document file://lab-files/a10/transaction-search-policy.json --query resourcePolicy.policyName --output text
aws xray update-trace-segment-destination --destination CloudWatchLogs
aws xray update-indexing-rule --name Default --rule '{"Probabilistic": {"DesiredSamplingPercentage": 1}}'
aws xray get-trace-segment-destination --query "[Destination,Status]" --output text
```

**You should see** `cloudops-transaction-search`, then `CloudWatchLogs	ACTIVE` (it may say `PENDING` for a few minutes).

**P2. A log group for the agent, and ADOT.** ADOT pins the OpenTelemetry packages to the versions it was built with; the last command of P5 puts the course's versions back.

```bash
# real account only
aws logs create-log-group --log-group-name /aws/bedrock-agentcore/runtimes/cloudops-gate \
  --tags course=ai-agent-labs,lab=a10
aws logs put-retention-policy --log-group-name /aws/bedrock-agentcore/runtimes/cloudops-gate --retention-in-days 7
pip install --quiet "aws-opentelemetry-distro==0.24.0"
```

**P3. Run the gate on Bedrock, with tracing to CloudWatch.** These are the settings AgentCore documents for agents that run outside AgentCore Runtime. `opentelemetry-instrument` starts ADOT before your program.

```bash
# real account only
export AGENT_OBSERVABILITY_ENABLED=true OTEL_PYTHON_DISTRO=aws_distro OTEL_PYTHON_CONFIGURATOR=aws_configurator
export OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf OTEL_TRACES_EXPORTER=otlp
export OTEL_RESOURCE_ATTRIBUTES=service.name=cloudops-gate,aws.log.group.names=/aws/bedrock-agentcore/runtimes/cloudops-gate
export OTEL_EXPORTER_OTLP_LOGS_HEADERS=x-aws-log-group=/aws/bedrock-agentcore/runtimes/cloudops-gate,x-aws-log-stream=runtime-logs,x-aws-metric-namespace=bedrock-agentcore
CLOUDOPS_MODEL=bedrock opentelemetry-instrument python3 lab-files/a10/gate.py
```

**You should see** a few `FAIL` lines (a real model words its answers differently from the fake one, so some keyword checks miss), then real token-based costs, and `GATE: PASS` or `GATE: FAIL` with the reasons. Read each `FAIL`: is the agent wrong, or is the golden question too strict? Fixing tests is part of eval work.

**P4. Look at the traces.** Open the CloudWatch console in Singapore, then **GenAI Observability**, then **Bedrock AgentCore**. Under **Agents**, open `cloudops-gate`. You see each run's traces, its model calls and tool calls with their tokens and times, the same spans as step 6. From the command line:

```bash
# real account only
aws logs filter-log-events --log-group-name aws/spans --limit 3 \
  --filter-pattern '{ $.resource.attributes.service.name = "cloudops-gate" }' --query "events[].message" --output text | head -c 600
```

**You should see** the start of a span as JSON, with `"name"`, `"traceId"` and `"attributes"`.

**P5. Turn it off and clean up.** `cleanup.sh` deletes the log group and the resource policy, and points X-Ray back at its own store. Then put the course's OpenTelemetry versions back.

```bash
# real account only
unset AGENT_OBSERVABILITY_ENABLED OTEL_PYTHON_DISTRO OTEL_PYTHON_CONFIGURATOR OTEL_EXPORTER_OTLP_PROTOCOL OTEL_TRACES_EXPORTER OTEL_RESOURCE_ATTRIBUTES OTEL_EXPORTER_OTLP_LOGS_HEADERS
bash aws/A10-observability-and-evals/cleanup.sh
pip uninstall --quiet --yes aws-opentelemetry-distro
pip install --quiet -r requirements.txt -r aws/requirements.txt
```

The spans already in the shared `aws/spans` log group expire on their own; `cleanup-track.sh` lists that log group so you can see its size.

## Optional paid part B: AgentCore Evaluations (after lab A11)

AgentCore Evaluations scores a whole session with **evaluators**: a model that reads the session's spans and answers questions such as "was the answer helpful?" or "did the agent reach the user's goal?". Built-in evaluators have ids such as `Builtin.Helpfulness`. Do this part once your agent runs on AgentCore Runtime (lab A11, P6), because Runtime tags every span with the session's id.

| What | Price in ap-southeast-1 | This part |
| --- | --- | --- |
| Evaluations: orchestration | USD 0.50 per 1,000 evaluator runs | 3 runs |
| Evaluations: built-in evaluator model tokens | USD 0.20 per 1 million in, USD 1.00 per 1 million out | about 15,000 tokens |
| Logs Insights query to read the spans | USD 0.007 per GB scanned | a few MB |
| **Total** | | **less than USD 0.01** |

**E1. See the built-in evaluators.**

```bash
# real account only
aws bedrock-agentcore-control list-evaluators --query "evaluators[?starts_with(evaluatorId, 'Builtin.')].evaluatorId" --output text
```

**You should see** a list that includes `Builtin.Helpfulness`, `Builtin.Correctness` and `Builtin.GoalSuccessRate`.

**E2. Score one session.** Use the runtime id and the session id from A11's P6. The script reads that session's spans from the runtime's log group with a Logs Insights query, and sends them to the `Evaluate` API once per evaluator.

```bash
# real account only
. lab-files/a11/paid.env
python3 aws/A10-observability-and-evals/evaluations/evaluate_session.py --session "$SESSION_ID" \
  --log-group "/aws/bedrock-agentcore/runtimes/${RUNTIME_ID}-DEFAULT" --log-group aws/spans
```

**You should see** `Found N spans for session ...`, then one line per evaluator with a label, a score from 0 to 1 and the start of the evaluator's explanation. If it finds 0 spans, wait two minutes after the session and run it again: spans reach CloudWatch in batches.

Run it on a session where the agent was refused by your A09 policy, and compare the helpfulness score. An evaluator gives you numbers you can put on a dashboard; your gate gives you a yes or no before you ship. Use both.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `GATE: PASS` in step 5 | `TODO 1` and `TODO 2` are not done | Do step 3 |
| `KeyError: 'min_quality'` | `gate.json` was changed | `git checkout aws/A10-observability-and-evals/gate.json` |
| `FileNotFoundError: ... golden.jsonl` | The shared scenario folder moved, or `CLOUDOPS_SCENARIO_DIR` points elsewhere | `unset CLOUDOPS_SCENARIO_DIR` |
| `Quality 0% (0/30)` with `got None` everywhere | `CLOUDOPS_MODEL` points at a model that is not reachable | `unset CLOUDOPS_MODEL` |
| `AccessDeniedException` from `update-trace-segment-destination` | Your login may not change X-Ray settings | Use an administrator login |
| No `cloudops-gate` agent in the dashboard | Spans take a few minutes, or Transaction Search is still `PENDING` | Wait five minutes; check P1's last command |
| `ValidationException` from `Evaluate` | The spans are not in the expected format, or are from different sessions | Make sure `--session` is one Runtime session id |

## Check

```bash
bash aws/A10-observability-and-evals/check.sh
```

**You should see:** `PASS: the gate passes the agent and stops a broken one, and the trace shows model and tool spans`

## Clean up

```bash
bash aws/A10-observability-and-evals/cleanup.sh
```

**You should see:** `Deleted lab-files/a10`. If you did paid part A, first the lines for the log group, the resource policy and X-Ray.

## New words

- **Regression gate:** an automatic check that blocks a change when the agent got worse than before or than a limit.
- **Baseline:** the scores of the last version you trusted.
- **Tool success rate:** the share of tool calls that worked.
- **p95 latency:** the time within which 95 percent of requests finish.
- **Span and trace:** a span is one timed step (a model call, a tool call); a trace is all the spans of one run.
- **Transaction Search:** the CloudWatch setting that stores every span as a log, which AgentCore Observability reads.
- **ADOT:** AWS Distro for OpenTelemetry, which sends spans to AWS with your AWS login.
- **Evaluator:** a model or function that scores a session; AgentCore has built-in ones.

## What you learned

- How to gate a change on quality, tool success and cost, with a floor and a baseline.
- Why a cheaper agent can be a worse agent, and how a gate catches it.
- Where an agent's traces come from, and what is in them.
- How to send the same traces to AgentCore Observability, and score sessions with AgentCore Evaluations.

**Try it yourself:** add a fifth check to `gate`: fail when `p95_seconds` is over a new limit `max_p95_seconds` in a copy of `gate.json`. Then add `time.sleep(0.2)` inside the `get_cost` tool in `aws/awslab/tools.py` and see the gate stop it. Take the sleep out again.
