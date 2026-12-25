# Lab G02: Your first ADK agent

## What you will build

The CloudOps assistant as an **Agent Development Kit (ADK)** agent: about 20 lines that name a model, an instruction and three tools. ADK runs the agent loop for you, gives you a command line (`adk run`), a web page (`adk web`) and a test runner (`adk eval`):

```text
$ adk run lab-files/g02/cloudops_agent "Which VMs are running in prod?"
[cloudops_assistant]: 2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).
```

ADK is Google's open-source agent framework. It is the code-first way to build agents for Gemini Enterprise Agent Platform, and lab G11 deploys this same agent to Cloud Run and to Agent Runtime.

## Before you start

- [ ] Lab G01 is done (it makes `gcp/.venv`).
- [ ] You are in the `ai-agent-labs` folder.
- [ ] For the optional paid part only: the paid part of lab G01 (project, login, API on).

## Time and cost

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0. **Optional paid part:** the agent and its 23 test cases on Gemini, under USD 0.05. |

## Steps

### Step 1: Set up the shell

```bash
. gcp/.venv/bin/activate
export CLOUDOPS_MODEL=fake
adk telemetry disable
mkdir -p lab-files/g02
cp -r gcp/G02-first-adk-agent/${FROM:-start}/. lab-files/g02/
find lab-files/g02 -name "*.py" | sort
```

**You should see:**

```text
Telemetry collection has been disabled.
lab-files/g02/cloudops_agent/__init__.py
lab-files/g02/cloudops_agent/agent.py
```

The first time you run an `adk` command, it asks whether Google may collect usage data about the command line (command and flag names, no prompts or answers). `adk telemetry disable` answers no once for this machine. Choose `enable` if you want to help; nothing in this track depends on it.

ADK finds an agent by its folder. `__init__.py` imports `agent.py`, and `agent.py` must define a variable called `root_agent`. That is the whole contract.

### Step 2: Fill the two gaps

Open `lab-files/g02/cloudops_agent/agent.py`.

**TODO 1:** give the agent its model. Replace the TODO line and `model=None,` with:

```python
    model=model_for_adk(),  # the fake model, unless CLOUDOPS_MODEL says otherwise
```

**TODO 2:** give it all three tools. Replace the TODO line and `tools=[get_inventory],` with:

```python
    tools=[get_inventory, get_cost, search_runbooks],
```

`model_for_adk()` (in `gcp/gcp_labs/adk_model.py`) returns `CloudOpsLlm`, a small ADK model class that runs the fake model from lab S1. With `CLOUDOPS_MODEL=gemini` it returns the Gemini model name instead, and ADK calls Gemini. Your agent code does not change.

The three tools are plain Python functions in `gcp/gcp_labs/adk_tools.py`. ADK reads each function's name, type hints and docstring, and turns them into the declaration the model sees: the same idea as the MCP server in lab S2.

```bash
python -c "import sys; sys.path.insert(0, 'lab-files/g02'); from cloudops_agent.agent import root_agent; print(root_agent.name, [t.__name__ for t in root_agent.tools])"
```

**You should see:** `cloudops_assistant ['get_inventory', 'get_cost', 'search_runbooks']`

### Step 3: Run it with adk run

```bash
adk run --session_service_uri memory:// lab-files/g02/cloudops_agent "Which VMs are running in prod?" 2>&1 | tail -1
```

**You should see:**

```text
[cloudops_assistant]: 2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).
```

With a question at the end, `adk run` answers once and stops. Without one, it waits for you to type (end with `exit`). `--session_service_uri memory://` keeps the conversation in memory only; lab G05 is about where to keep it instead.

### Step 4: Watch the loop

`adk run` prints only the answer. `ask()` from `gcp_labs` prints each tool call too:

```bash
python - <<'PY'
import sys
sys.path.insert(0, "lab-files/g02")
from cloudops_agent.agent import root_agent
from gcp_labs.run import ask

for question in ["What should I do when a disk is full?", "What did compute cost in the last 7 days?"]:
    ask(root_agent, question)
PY
```

**You should see:**

```text
cloudops_assistant: calls search_runbooks {"query": "What should I do when a disk is full?"}
cloudops_assistant: search_runbooks returned 1611 characters
Answer: Runbook 'Disk full on a VM' (disk-full). First steps: 1. Find the full disk: `df -h`. ...
cloudops_assistant: calls get_cost {"service": "compute", "days": 7}
cloudops_assistant: get_cost returned 297 characters
Answer: compute cost USD 246.89 from 2026-12-18 to 2026-12-24, up 80 percent on the 7 days before.
```

This is the loop you wrote by hand in lab S1, now inside ADK. ADK also has a stop rule: by default it stops a run after 500 model calls (`max_llm_calls` in `RunConfig`). Lab G11 sets it to 20.

### Step 5 (optional): The web page

`adk web` opens a chat page where you can click on each step and see the request and the response:

```bash
# opens a browser
adk web --port 8000 lab-files/g02
```

**You should see** `ADK Web Server started` and the address `http://127.0.0.1:8000`. Open it, pick `cloudops_agent`, and ask a question. In Cloud Shell, use **Web Preview** on port 8000. Stop it with Ctrl+C. Use it on your own machine only: it has no login.

### Step 6: Test the agent with ADK eval

An **eval set** is a file of test conversations: a question, the tools the agent should call, and a good answer. This lab's eval set has the 23 golden questions (from `shared/scenario/golden.jsonl`) that need one of the three tools.

```bash
python -c "import json; d = json.load(open('gcp/G02-first-adk-agent/eval/cloudops.evalset.json')); c = d['eval_cases'][0]['conversation'][0]; print(len(d['eval_cases']), 'cases. First:', c['user_content']['parts'][0]['text'], '->', c['intermediate_data']['tool_uses'][0]['name'])"
cat gcp/G02-first-adk-agent/eval/test_config.json
```

**You should see:**

```text
23 cases. First: Which VMs are running in prod? -> get_inventory
{
 "criteria": {
  "tool_trajectory_avg_score": {
   "threshold": 1.0,
   "match_type": "IN_ORDER",
   "ignore_args": true
  },
  "response_match_score": 0.5
 }
}
```

Two scores must pass: the **tool trajectory** (the right tools, in order; 1.0 means every case) and the **response match** (how many words the answer shares with the good answer, from 0 to 1). Now run it:

```bash
adk eval lab-files/g02/cloudops_agent gcp/G02-first-adk-agent/eval/cloudops.evalset.json --config_file_path gcp/G02-first-adk-agent/eval/test_config.json 2>&1 | tail -4
```

**You should see:**

```text
Eval Run Summary
cloudops_golden:
  Tests passed: 23
  Tests failed: 0
```

### Step 7: Make it fail on purpose

Pretend the agent should call `get_inventory` for cost questions, and see the eval catch the difference:

```bash
sed 's/"name": "get_cost"/"name": "get_inventory"/' gcp/G02-first-adk-agent/eval/cloudops.evalset.json > lab-files/g02/broken.evalset.json
adk eval lab-files/g02/cloudops_agent lab-files/g02/broken.evalset.json --config_file_path gcp/G02-first-adk-agent/eval/test_config.json > lab-files/g02/eval.log 2>&1 || echo "exit code $?"
tail -2 lab-files/g02/eval.log
```

**You should see:**

```text
exit code 1
  Tests passed: 16
  Tests failed: 7
```

Exit code 1 is what stops a build. Lab G10 turns this into a gate that runs on every change.

### Step 8 (optional): A free local model

With Ollama (lab S0, **Optional extras**), through this track's model class:

```bash
# needs ollama
CLOUDOPS_MODEL=ollama adk run --session_service_uri memory:// lab-files/g02/cloudops_agent "Which VMs are running in prod?" 2>&1 | tail -1
```

Or through ADK's own `LiteLlm` class, which talks to over 100 model providers (it needs `pip install -r gcp/requirements-optional.txt` first):

```bash
# needs ollama
CLOUDOPS_MODEL=litellm adk run --session_service_uri memory:// lab-files/g02/cloudops_agent "Which VMs are running in prod?" 2>&1 | tail -1
```

**You should see** an answer in the model's own words that names web-01 and web-02. Then run the eval with `CLOUDOPS_MODEL=ollama` in front: a small model rarely gets 23 out of 23.

## Optional paid part: the agent on Gemini

The same agent on Gemini in Singapore. Nothing is created in your project.

**Cost.** `gemini-3.5-flash-lite` at USD 0.33 a million input tokens and USD 2.75 a million output tokens (regional price, Agent Platform pricing page, December 2026). One question is two model calls of about 600 tokens each: about USD 0.0005. The eval runs 23 questions: about USD 0.01. Under USD 0.05 for the whole part, even if you run things twice.

1. Do paid steps 1 and 2 of lab G01 if this is a new shell (login, project, `GOOGLE_CLOUD_LOCATION=asia-southeast1`, `GOOGLE_GENAI_USE_VERTEXAI=TRUE`).
2. Ask Gemini through the same agent:

   ```bash
   # real account only
   CLOUDOPS_MODEL=gemini adk run --session_service_uri memory:// lab-files/g02/cloudops_agent "Which VMs are running in prod?"
   ```

   **You should see** an answer in Gemini's words that names web-01 and web-02.

3. Run the eval on Gemini:

   ```bash
   # real account only
   CLOUDOPS_MODEL=gemini adk eval lab-files/g02/cloudops_agent gcp/G02-first-adk-agent/eval/cloudops.evalset.json --config_file_path gcp/G02-first-adk-agent/eval/test_config.json --print_detailed_results 2>&1 | tail -30
   ```

   **You should see** most cases pass. Read the failures: the tool score tells you if Gemini chose the wrong tool; a low response match often only means it used other words than the fake model did. Deciding which of the two it is, is the real work of evals.

**Clean up the paid part.** Nothing was created. `gcloud auth application-default revoke --quiet` if you are done for the day.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `ValueError: No root_agent found for 'cloudops_agent'` | `agent.py` has no `root_agent`, or `__init__.py` is missing | Copy step 1 again; check the variable is spelled `root_agent` |
| `pydantic_core._pydantic_core.ValidationError: 2 validation errors for LlmAgent` | TODO 1 is still open (`model=None`) | Do TODO 1 |
| The answer says `I would use the tool get_cost, but I do not have it.` | TODO 2 is still open | Do TODO 2 |
| `ModuleNotFoundError: No module named 'gcp_labs'` | The track's environment is not active | `. gcp/.venv/bin/activate` |
| `Error: Eval module is not installed, please install via pip install "google-adk[eval]"` | `gcp/requirements.txt` was not installed | Lab G01, step 1 |
| `Address already in use` from `adk web` | Port 8000 is taken | `adk web --port 8001 lab-files/g02` |
| `404 NOT_FOUND ... Publisher Model` (paid part) | The model is not offered in your region | See lab G01, **If it goes wrong** |

## Check

```bash
bash gcp/G02-first-adk-agent/check.sh
```

**You should see:** `PASS: the ADK agent has three tools and passes 23 of 23 eval cases`

## Clean up

```bash
bash gcp/G02-first-adk-agent/cleanup.sh
```

**You should see:** `Deleted lab-files/g02`

## New words

- **Agent Development Kit (ADK):** Google's open-source framework for agents. You declare the model, instruction and tools; ADK runs the loop, keeps the session and writes traces.
- **root_agent:** the variable ADK looks for in `agent.py`. It is the agent that gets the person's message first.
- **BaseLlm:** ADK's model interface. Gemini, LiteLlm and this track's `CloudOpsLlm` all implement it.
- **Eval set:** a file of test conversations with the expected tools and answers.
- **Tool trajectory:** the list of tools an agent called, in order.
- **Response match score:** how many words the answer shares with a reference answer (ROUGE-1), from 0 to 1.

## What you learned

- That an ADK agent is a model, an instruction and a list of tools, and ADK runs the loop.
- How ADK turns a Python function into a tool declaration.
- How to run an agent from the command line, in Python, and on a web page.
- How to test an agent with an eval set, and see the test fail when behaviour changes.

**Try it yourself:** add `create_change_request` as a fourth tool (copy the shape of `make_create_change_request` in `shared/cloudops_core/tools.py`), add two eval cases for "Restart report-01" to a copy of the eval set, and get the eval green again.
