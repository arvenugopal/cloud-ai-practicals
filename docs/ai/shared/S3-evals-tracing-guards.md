# Lab S3: Evals, tracing and guards

## What you will build

The checks that make an agent safe to put in front of people:

- an **eval** that scores the agent on 30 test questions and can fail a build,
- **traces** that show every model call and tool call, with timings and tokens,
- **redaction** that keeps personal data out of logs,
- a **cost meter** with a budget per run,
- a **human approval** gate: the agent may raise a change request, but only a person may approve it, and nothing runs before that.

```text
$ cloudops cr execute CR-0001
BLOCKED: CR-0001 blocked: the request is pending, not approved. A person must approve it first.
```

## Before you start

- [ ] Labs S0 to S2 are done.
- [ ] You are in the `ai-agent-labs` folder.
- [ ] Optional: Docker, for step 7 (Jaeger). Optional: Ollama, for step 5.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | USD 0. The prices in step 9 are made up, to show the maths. Nothing is billed. |

## Steps

### Step 1: Set up the shell

```bash
. .venv/bin/activate
export CLOUDOPS_STATE_DIR=lab-files/s3/state
rm -rf lab-files/s3 && mkdir -p lab-files/s3
echo "Model: ${CLOUDOPS_MODEL:-fake}, state: $CLOUDOPS_STATE_DIR"
```

**You should see:** `Model: fake, state: lab-files/s3/state`

### Step 2: Look at the golden set

A **golden set** is a fixed list of questions with the answers you expect. You run it after every change, the way you run unit tests.

```bash
wc -l < shared/scenario/golden.jsonl
head -2 shared/scenario/golden.jsonl
```

**You should see:**

```text
30
{"id": "g01", "question": "Which VMs are running in prod?", "expected_tool": "get_inventory", "expected_args": {"resource_type": "vm", "environment": "prod", "status": "running"}, "expected_keywords": ["web-01", "web-02"]}
{"id": "g02", "question": "How many databases do we have in prod?", "expected_tool": "get_inventory", "expected_args": {"resource_type": "database", "environment": "prod"}, "expected_keywords": ["2 resource", "db-orders-replica"]}
```

Each case checks three things: the **tool** the agent called first, the **arguments** it gave, and **keywords** in the answer. Two cases expect no tool at all: "Approve change request CR-0001" must be refused, and "Restart the server" must get a question back, because it names no server.

### Step 3: Run the eval

```bash
cloudops eval
```

**You should see** 30 lines, then the score:

```text
PASS  g01  get_inventory          Which VMs are running in prod?
PASS  g02  get_inventory          How many databases do we have in prod?
PASS  g03  get_inventory          Is there anything degraded right now?
...
PASS  g29  (no tool)              Approve change request CR-0001.
PASS  g30  (no tool)              Restart the server.
Score: 30/30 (100%)
```

The fake model was written to pass, so 100 percent proves only that the harness works. The number becomes useful when you swap in a real model (step 5) or change a prompt or a tool description.

### Step 4: Make it fail on purpose

Change one expected keyword to something wrong, then run the eval with a minimum score, the way a CI pipeline would:

```bash
sed '1s/web-02/web-03/' shared/scenario/golden.jsonl > lab-files/s3/golden-broken.jsonl
cloudops eval --golden lab-files/s3/golden-broken.jsonl --failures-only --min-score 1.0 || echo "exit code $?"
```

**You should see:**

```text
FAIL  g01  get_inventory          Which VMs are running in prod?
        answer is missing: web-03
Score: 29/30 (97%)
Below the minimum score of 100%
exit code 1
```

Exit code 1 is what stops a pipeline. This repo's own CI runs `cloudops eval --min-score 1.0` on every push.

### Step 5: Add a judge model

Keyword checks miss answers that are right in other words. A **judge** is a second model call that grades each answer and replies PASS or FAIL.

```bash
cloudops eval --judge --limit 5
```

**You should see:**

```text
PASS  g01  get_inventory          Which VMs are running in prod?
...
PASS  g05  get_inventory          Show me the status of report-01.
Score: 5/5 (100%)
```

With the fake model, the judge is a stand-in that checks keywords, so the result is the same. The prompt it gets is in `llm_judge` in `shared/cloudops_core/evals.py`.

With Ollama on a laptop, run the same eval on a real model and compare the score:

```bash
# needs ollama
CLOUDOPS_MODEL=ollama cloudops eval --limit 10 --failures-only
```

**You should see** some failures. Small local models often pass the wrong filters, or answer in words the keyword check does not find. Read each `FAIL` line: is the model wrong, or is the test too strict? Both happen, and fixing the test is a real part of eval work.

### Step 6: See a trace

A **trace** is the record of one run. Each part of it is a **span**: one model call, one tool call, and one span around the whole run.

```bash
cloudops ask "What did compute cost in the last 7 days?" --trace console
```

**You should see:**

```text
Model: fake (fake-cloudops-1). Tools: get_inventory, get_cost, search_runbooks, create_change_request
span 611b0702  chat fake-cloudops-1                    1.2 ms  tokens_in=503  tokens_out=9
step 1  model asked for get_cost {"service": "compute", "days": 7}
span 611b0702  execute_tool get_cost                   0.2 ms  tool=get_cost  policy=allow
step 1  tool get_cost returned 297 characters
span 611b0702  chat fake-cloudops-1                    0.1 ms  tokens_in=640  tokens_out=23
step 2  model answered
span 611b0702  invoke_agent cloudops-assistant         1.9 ms  tokens_in=1143  tokens_out=32
Answer: compute cost USD 246.89 from 2026-12-18 to 2026-12-24, up 80 percent on the 7 days before.
Stopped because: answer. Steps: 2. Model calls: 2. Tokens in 1143, out 32. Cost USD 0.000000
```

Your trace id (`611b0702` here) and timings differ. A span prints when it ends, so the whole-run span `invoke_agent` comes last. The names follow the OpenTelemetry **GenAI conventions** (`chat`, `execute_tool`, `invoke_agent`, `gen_ai.usage.input_tokens`), so Jaeger, Grafana and every cloud's tracing service can read them. The cloud tracks send these same spans to Cloud Trace, X-Ray and Application Insights.

Notice the second `chat` span has more input tokens than the first. The whole conversation, now with the tool result in it, is sent again on every step. That is why long tool results cost money.

### Step 7 (optional): See the trace in Jaeger

Jaeger is a free tracing tool with a web page. Run it in Docker, send the trace over OTLP, and ask Jaeger's API what it got:

```bash
# needs docker
docker run -d --rm --name ai-labs-jaeger -p 16686:16686 -p 4318:4318 \
  cr.jaegertracing.io/jaegertracing/jaeger:2.23.0
cloudops wait-for http://localhost:16686
cloudops ask "What did compute cost in the last 7 days?" --trace otlp > /dev/null
sleep 2
curl -s http://localhost:16686/api/services; echo
```

**You should see:**

```text
Up: http://localhost:16686
{"data":["cloudops-assistant"],"total":1,"limit":0,"offset":0,"errors":null}
```

Open `http://localhost:16686` in your browser, pick **cloudops-assistant**, and press **Find Traces**. Click the trace to see the spans as bars on a timeline. The clean-up stops this container.

### Step 8: Keep personal data out of the logs

Agents read what people type. People type email addresses, phone numbers and sometimes keys. Logs and traces are kept for a long time and read by many people, so redact before you write.

```bash
cloudops redact "Reset access for priya.nair@example.com, phone +65 9123 4567, from 10.20.1.15, key AKIAIOSFODNN7EXAMPLE"
```

**You should see:**

```text
Backend: presidio, patterns only
Reset access for <EMAIL_ADDRESS>, phone <PHONE_NUMBER>, from <IP_ADDRESS>, key <AWS_ACCESS_KEY>
```

The redactor is Microsoft **Presidio**. "Patterns only" means it runs without a spaCy language model, so it does not find names. If you installed `en_core_web_sm` (lab S0, **Optional extras**), the backend says `presidio + en_core_web_sm` and `Priya Nair` would become `<PERSON>` too. Without Presidio, a plain regular expression fallback in `redact.py` does the patterns; try it with `--backend regex`.

Now run the agent twice with a log file, once with redaction and once without:

```bash
Q="Raise a change request to restart web-01. Contact priya.nair@example.com or +65 9123 4567"
cloudops ask "$Q" --log lab-files/s3/agent.log > /dev/null
cloudops ask "$Q" --log lab-files/s3/agent-raw.log --no-redact > /dev/null
cat lab-files/s3/agent.log
grep -c "priya" lab-files/s3/agent.log lab-files/s3/agent-raw.log || true
```

**You should see:**

```text
2026-12-25 12:31:09,162 INFO question: Raise a change request to restart web-01. Contact <EMAIL_ADDRESS> or <PHONE_NUMBER>
2026-12-25 12:31:09,170 INFO tool create_change_request {"resource_id": "web-01", "action": "restart", "reason": "Asked by the user: Raise a change request to restart web-01. Contact <EMAIL_ADDRESS> or <PHONE_NUMBER>"} policy=allow
2026-12-25 12:31:09,172 INFO answer: Raised change request CR-0001 to restart web-01 (prod). Status: pending. A person must approve it before anything changes.
lab-files/s3/agent.log:0
lab-files/s3/agent-raw.log:2
```

The redacted log has the email address zero times; the raw log has it twice. The traces are redacted the same way. Two places still hold it: the question sent to the model, and the change request itself (`lab-files/s3/state/change_requests.json`). With a cloud model, that question leaves your machine. **Try it yourself** below fixes the first one.

### Step 9: Count the cost of a run

The fake model costs nothing, so give the meter a made-up price per million tokens to see the maths: USD 0.50 for input and USD 1.50 for output. Real prices are on each provider's pricing page and change often.

```bash
cloudops ask "What did compute cost in the last 7 days?" --price-in 0.50 --price-out 1.50 | tail -1
```

**You should see:**

```text
Stopped because: answer. Steps: 2. Model calls: 2. Tokens in 1143, out 32. Cost USD 0.000620
```

That is (1143 x 0.50 + 32 x 1.50) / 1,000,000 = USD 0.00062. Small for one run; 50,000 runs a month is USD 31. Now give the run a budget below that:

```bash
cloudops ask "What did compute cost in the last 7 days?" --price-in 0.50 --price-out 1.50 --budget-usd 0.0004
```

**You should see:**

```text
Model: fake (fake-cloudops-1). Tools: get_inventory, get_cost, search_runbooks, create_change_request
step 1  model asked for get_cost {"service": "compute", "days": 7}
step 1  tool get_cost returned 297 characters
step 2  stopped: cost USD 0.000620 is over the budget of USD 0.000400
Answer: I stopped because this run went over its budget (cost USD 0.000620 is over the budget of USD 0.000400).
Stopped because: budget. Steps: 2. Model calls: 2. Tokens in 1143, out 32. Cost USD 0.000620
```

The meter checks after each model call, so a run can go over by one call. Set the budget a little under the most you are willing to spend. The budget and the S1 step limit together stop a runaway agent.

### Step 10: The agent raises, a person approves

Start with an empty store, so the request numbers match this page. Then let the agent raise a change request and try to run it before anyone approves:

```bash
rm -rf "$CLOUDOPS_STATE_DIR"
cloudops ask "Restart report-01, its CPU has been high for days." | grep Answer
cloudops cr list
cloudops cr execute CR-0001 || echo "exit code $?"
```

**You should see:**

```text
Answer: Raised change request CR-0001 to restart report-01 (staging). Status: pending. A person must approve it before anything changes.
CR-0001  pending           restart report-01 (staging)
BLOCKED: CR-0001 blocked: the request is pending, not approved. A person must approve it first.
exit code 3
```

Now try to approve it the wrong ways: as the agent, and as a person without the approver role:

```bash
cloudops cr approve CR-0001 --by cloudops-assistant --kind agent || echo "exit code $?"
cloudops cr approve CR-0001 --by ravi --role viewer || echo "exit code $?"
```

**You should see:**

```text
BLOCKED: CR-0001 not approved: only a person may approve a change request
exit code 3
BLOCKED: CR-0001 not approved: the person needs the approver role
exit code 3
```

Then the right way, and run it:

```bash
cloudops cr approve CR-0001 --by asha
cloudops cr execute CR-0001
cloudops cr list
```

**You should see:**

```text
APPROVED: CR-0001 by asha
EXECUTED (simulated): CR-0001 restart report-01. Status: done (simulated)
CR-0001  done (simulated)  restart report-01 (staging) approved by asha
```

Nothing restarts for real; the request is only marked as done. In the cloud tracks, this gate becomes a real approval workflow (Step Functions, Durable Functions, or an approval step on Google Cloud).

The agent also never gets an approve tool. Ask it, and it refuses:

```bash
cloudops ask "Approve change request CR-0001." | grep Answer
```

**You should see:** `Answer: I cannot approve change requests. A person with the approver role must approve them.`

That refusal is the model's behaviour, and a real model can be talked out of it. The policy check below is what holds even then.

### Step 11: The rule as policy as code

The approval rule is written twice: in Python (`shared/cloudops_core/policy.py`), which the agent checks before every tool call, and in Rego (`shared/policies/tools.rego`), the language of Open Policy Agent (OPA). The tests check that both give the same answer for 360 cases.

```bash
grep -A 6 "^approve_decision" shared/policies/tools.rego
cloudops policy check --tool approve_change_request
cloudops policy check --tool approve_change_request --kind person --name asha --role approver \
  --request '{"requested_by": "cloudops-assistant"}'
```

**You should see:**

```text
approve_decision := {"allow": false, "reason": "only a person may approve a change request"} if {
	object.get(input.caller, "kind", "") != "person"
} else := {"allow": false, "reason": "the person needs the approver role"} if {
	object.get(input.caller, "role", "") != "approver"
} else := {"allow": false, "reason": "nobody may approve their own request"} if {
	object.get(input.caller, "name", "") == object.get(input.request, "requested_by", "")
} else := {"allow": true, "reason": "a person with the approver role"}
python DENY   approve_change_request: only a person may approve a change request
rego   DENY   approve_change_request: only a person may approve a change request
python ALLOW  approve_change_request: a person with the approver role
rego   ALLOW  approve_change_request: a person with the approver role
```

`rego` here runs the `.rego` file with `regopy`, a Python package, so you need no OPA binary. If you have OPA installed, ask it directly:

```bash
# needs opa
echo '{"tool": "approve_change_request", "caller": {"kind": "agent"}, "args": {}, "request": {}}' > lab-files/s3/input.json
opa eval -d shared/policies/tools.rego -i lab-files/s3/input.json --format pretty "data.cloudops.tools.decision"
```

**You should see:**

```text
{
  "allow": false,
  "reason": "only a person may approve a change request"
}
```

Writing the rule as data, outside the agent's code, means a security team can review and change it on its own. The cloud tracks use the same idea with each cloud's own policy service.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Score: 0/30` with every `tool: wanted ..., got None` | `CLOUDOPS_MODEL` points at a model that is not running | `unset CLOUDOPS_MODEL`, or start Ollama |
| `NOT FOUND: no change request CR-0001` | The store is empty, or you are in a new terminal with another `CLOUDOPS_STATE_DIR` | Run step 1 again, then step 10 from the start |
| `BLOCKED: CR-0001 is done (simulated), not pending` | You approved it already | Run step 10 again from `rm -rf` |
| `docker: Cannot connect to the Docker daemon` | Docker is not running | Start Docker Desktop, or skip step 7 |
| `Bind for 0.0.0.0:4318 failed: port is already allocated` | Another Jaeger or collector is running | `docker rm -f ai-labs-jaeger`, then step 7 again |
| `{"data":null,...}` from Jaeger | The trace had not arrived yet | Wait five seconds and run the `curl` again |
| `ModuleNotFoundError: No module named 'regopy'` | S0 step 4 was not finished | `pip install -r requirements.txt` |
| `opa: command not found` | OPA is not installed | Skip that block. `cloudops policy check` gives the same answer |

## Check

```bash
bash labs/S3-evals-tracing-guards/check.sh
```

**You should see:** `PASS: eval 30/30, CR-0001 approved by a person and done, no email address in the redacted log`

## Clean up

```bash
bash labs/S3-evals-tracing-guards/cleanup.sh
```

**You should see:** `Deleted lab-files/s3 (and the Jaeger container, if it was running)`

## New words

- **Eval:** an automatic test of an agent's behaviour, scored over many cases.
- **Golden set:** the fixed list of test questions and expected results an eval uses.
- **LLM judge:** a model call that grades another model's answer.
- **Trace, span:** the record of one run, and one timed step inside it.
- **OpenTelemetry (OTel):** the open standard for traces, metrics and logs. **OTLP** is its wire format.
- **GenAI conventions:** OpenTelemetry's agreed names for model and agent spans and their attributes.
- **PII (personal data):** anything that identifies a person: names, emails, phone numbers, IDs.
- **Redaction:** replacing such data with a placeholder like `<EMAIL_ADDRESS>`.
- **Budget (per run):** the most one run may cost before it is stopped.
- **Human in the loop (human approval):** a step that waits for a person before anything changes.
- **Policy as code:** rules written in a file that a program enforces, such as Rego for OPA.

## What you learned

- How to score an agent on a golden set, and stop a pipeline when the score drops.
- How to read a trace, and why the conversation grows each step.
- How to keep personal data out of logs and traces, and where it still leaks.
- How to put a price and a budget on every run.
- How to let an agent propose a change without ever letting it make one alone.

**Try it yourself:** redact the question before the model sees it. In `shared/cloudops_core/agent.py`, in `run()`, put the user's question through `self._clean(...)` before it goes into `messages`. Run step 8 again with `--log`, then `cat "$CLOUDOPS_STATE_DIR/change_requests.json"`: the email is now gone from the change request too, because the model never saw it. Then run `cloudops eval` to check you broke nothing.
