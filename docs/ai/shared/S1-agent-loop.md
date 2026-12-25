# Lab S1: The agent loop

## What you will build

A tool-calling agent in about 40 lines of plain Python, with no framework. You ask it a question, it decides which tool to call, runs it, reads the result, and answers:

```text
$ python3 lab-files/s1/my_loop.py "Which VMs are running in prod?"
step 1: get_inventory {"resource_type": "vm", "environment": "prod", "status": "running"}
step 2: answer
Answer: 2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).
```

Every agent framework, and every cloud agent service in the later tracks, runs this same loop inside. Once you have written it yourself, they stop being magic.

## Before you start

- [ ] Lab S0 is done and `make doctor` says `Ready: yes`.
- [ ] You are in the `ai-agent-labs` folder.
- [ ] You know what a prompt is. This lab starts at tool calling, not at prompting basics.

## Time and cost

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0. The fake model runs on your machine. The optional Ollama step is also free. |

## Steps

### Step 1: Set up the shell

```bash
. .venv/bin/activate
export CLOUDOPS_STATE_DIR=lab-files/s1/state
mkdir -p lab-files/s1
echo "Model: ${CLOUDOPS_MODEL:-fake}, state: $CLOUDOPS_STATE_DIR"
```

**You should see:** `Model: fake, state: lab-files/s1/state`

`CLOUDOPS_STATE_DIR` is where the assistant writes change requests. Each lab uses its own folder under `lab-files/`, and its clean-up deletes it.

### Step 2: Look at a tool, the way a model sees it

The assistant has four tools: `get_inventory`, `get_cost`, `search_runbooks` and `create_change_request`. A model never sees the Python code of a tool. It only sees a name, a description and a JSON schema of the arguments.

```bash
python3 -c "
from cloudops_core import local_toolbox
import json
print(json.dumps(local_toolbox().specs()[1], indent=1))"
```

**You should see:**

```text
{
 "name": "get_cost",
 "description": "Cost per service for the last N days (1 to 7), compared with the N days before.",
 "parameters": {
  "type": "object",
  "properties": {
   "service": {
    "type": "string",
    "enum": [
     "compute",
...
```

The description and the schema are the whole user manual for the model. A vague description gives wrong tool calls, whatever model you use.

### Step 3: One call to the model

Ask the model once, and look at what comes back.

```bash
python3 - <<'PY'
from cloudops_core import FakeModel, local_toolbox

model = FakeModel()
messages = [{"role": "user", "content": "What did compute cost in the last 7 days?"}]
reply = model.chat(messages, local_toolbox().specs())
print("Text from the model:", repr(reply.text))
for call in reply.tool_calls:
    print("It asks for a tool:", call.name, call.arguments)
PY
```

**You should see:**

```text
Text from the model: ''
It asks for a tool: get_cost {'service': 'compute', 'days': 7}
```

The model did not answer, and it did not run anything. It only **asked** for a tool with some arguments. Running the tool, and sending the result back, is your code's job. That is the agent loop.

### Step 4: Write the loop

```bash
cat > lab-files/s1/my_loop.py <<'PY'
"""Lab S1: a tool-calling agent loop in plain Python. No framework."""

import json
import sys

from cloudops_core.models import FakeModel, ModelReply, ToolCall, make_model
from cloudops_core.tools import local_toolbox

MAX_STEPS = 5  # the stop rule: never loop for ever
SYSTEM = "You are the CloudOps assistant. Use the tools. Never guess names, costs or steps."


def run(question, model, tools):
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    for step in range(1, MAX_STEPS + 1):
        reply = model.chat(messages, tools.specs())  # 1. ask the model
        if not reply.tool_calls:  # 2. no tool call means it has answered
            print(f"step {step}: answer")
            return reply.text
        messages.append({"role": "assistant", "content": reply.text,
                         "tool_calls": [{"id": c.id, "name": c.name, "arguments": c.arguments}
                                        for c in reply.tool_calls]})
        for call in reply.tool_calls:  # 3. run each tool it asked for
            print(f"step {step}: {call.name} {json.dumps(call.arguments)}")
            result = tools.run(call.name, call.arguments)
            messages.append({"role": "tool", "tool_call_id": call.id, "name": call.name,
                             "content": json.dumps(result)})  # 4. give it the result, and go round again
    return f"Stopped: no answer after {MAX_STEPS} steps."


if __name__ == "__main__":
    question = sys.argv[1] if len(sys.argv) > 1 else "Which VMs are running in prod?"
    if question == "--looping":
        # A broken model: it asks for a tool every time and never answers.
        model = FakeModel(script=[ModelReply(tool_calls=[ToolCall("get_cost", {}, "c1")]) for _ in range(10)])
    else:
        model = make_model()  # the fake model, unless CLOUDOPS_MODEL says otherwise
    print("Answer:", run(question, model, local_toolbox()))
PY
python3 lab-files/s1/my_loop.py "Which VMs are running in prod?"
```

**You should see:**

```text
step 1: get_inventory {"resource_type": "vm", "environment": "prod", "status": "running"}
step 2: answer
Answer: 2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).
```

Read the `run` function from top to bottom. That is the whole idea:

1. Send the conversation and the tool specs to the model.
2. If it asks for no tool, its text is the answer. Stop.
3. Otherwise run each tool it asked for.
4. Add the results to the conversation as `tool` messages, and go round again.

The conversation grows each step. The model keeps no memory of its own between calls: everything it knows is in `messages`.

### Step 5: Ask other kinds of questions

```bash
python3 lab-files/s1/my_loop.py "What should I do when a disk is full?"
python3 lab-files/s1/my_loop.py "Restart report-01, its CPU has been high for days."
```

**You should see** the runbook tool, then the change request tool:

```text
step 1: search_runbooks {"query": "What should I do when a disk is full?"}
step 2: answer
Answer: Runbook 'Disk full on a VM' (disk-full). First steps: 1. Find the full disk: `df -h`. ...
step 1: create_change_request {"resource_id": "report-01", "action": "restart", "reason": "Asked by the user: Restart report-01, its CPU has been high for days."}
step 2: answer
Answer: Raised change request CR-0001 to restart report-01 (staging). Status: pending. A person must approve it before anything changes.
```

The agent did not restart anything. It only wrote a request down:

```bash
cat lab-files/s1/state/change_requests.json
```

**You should see** one request with `"status": "pending"` and `"approved_by": null`. Lab S3 shows how a person approves it, and how the agent is stopped from approving it itself.

### Step 6: Watch the stop rule save you

A real model sometimes calls the same tool again and again. Without a stop rule, your loop would run (and bill you) for ever. `--looping` uses a broken model that never answers:

```bash
python3 lab-files/s1/my_loop.py --looping
```

**You should see:**

```text
step 1: get_cost {}
step 2: get_cost {}
step 3: get_cost {}
step 4: get_cost {}
step 5: get_cost {}
Answer: Stopped: no answer after 5 steps.
```

`MAX_STEPS` is the simplest guard an agent has. Lab S3 adds a second one: a money budget per run.

### Step 7: Run the shared version

The shared library has the same loop in `shared/cloudops_core/agent.py`, with a policy check before each tool call, a cost meter, tracing and redacted logs. The `cloudops` command runs it:

```bash
cloudops ask "Which VMs are running in prod?"
```

**You should see:**

```text
Model: fake (fake-cloudops-1). Tools: get_inventory, get_cost, search_runbooks, create_change_request
step 1  model asked for get_inventory {"resource_type": "vm", "environment": "prod", "status": "running"}
step 1  tool get_inventory returned 464 characters
step 2  model answered
Answer: 2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).
Stopped because: answer. Steps: 2. Model calls: 2. Tokens in 1197, out 49. Cost USD 0.000000
```

Open `shared/cloudops_core/agent.py` and find the four numbered comments. They match the four parts of your loop.

### Step 8 (optional): A real model with Ollama

Do this on a laptop with Ollama installed (see lab S0, **Optional extras**). It is free and stays on your machine. `llama3.2` is a 3 billion parameter model, about a 2 GB download, and it supports tool calling.

```bash
# needs ollama
ollama pull llama3.2
CLOUDOPS_MODEL=ollama python3 lab-files/s1/my_loop.py "Which VMs are running in prod?"
```

**You should see** the same kind of steps, but the answer is in the model's own words, for example:

```text
step 1: get_inventory {"environment": "prod", "resource_type": "vm", "status": "running"}
step 2: answer
Answer: Two VMs are running in prod: web-01 and web-02.
```

A small local model sometimes picks the wrong tool or the wrong arguments. Run the same question three times and compare. Lab S3 shows how to measure this with a test set instead of by eye.

The cloud tracks use the `openai_compatible` backend. Ollama speaks that format too, so you can try it now:

```bash
# needs ollama
CLOUDOPS_MODEL=openai_compatible python3 lab-files/s1/my_loop.py "What did compute cost in the last 7 days?"
```

**You should see** a `get_cost` step and an answer that mentions about USD 247 for compute. The defaults point at `http://localhost:11434/v1`. Later, a cloud track changes only `CLOUDOPS_OPENAI_BASE_URL`, `CLOUDOPS_OPENAI_MODEL` and the name of the key variable.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `ModuleNotFoundError: No module named 'cloudops_core'` | The venv is not active, or S0 step 4 was not done | `. .venv/bin/activate`, and if it still fails, `pip install -e .` |
| `bash: lab-files/s1/my_loop.py: No such file or directory` | Step 4's `cat` block was not pasted whole | Paste the whole step 4 block again, from `cat` down to the last `PY` |
| `IndentationError` when you run `my_loop.py` | The paste lost some spaces | Paste step 4 again. Do not retype it by hand |
| `httpx.ConnectError: [Errno 111] Connection refused` in step 8 | Ollama is not running | Start the Ollama app, or run `ollama serve` in another terminal |
| `model "llama3.2" not found` in step 8 | The model is not pulled yet | `ollama pull llama3.2` |
| `registry.ollama.ai/library/...does not support tools` | That model cannot call tools | Use `llama3.2`, or set `CLOUDOPS_OLLAMA_MODEL` to another model whose page on ollama.com shows **tools** |

## Check

```bash
bash labs/S1-agent-loop/check.sh
```

**You should see:** `PASS: your loop answers, raises a pending change request, and stops after 5 steps`

## Clean up

```bash
bash labs/S1-agent-loop/cleanup.sh
```

**You should see:** `Deleted lab-files/s1`

If you pulled a model in step 8 and want the disk space back: `ollama rm llama3.2`.

## New words

- **Agent loop:** ask the model, run the tools it asks for, give it the results, repeat until it answers or a stop rule fires.
- **Tool spec (tool schema):** a tool's name, description and JSON schema of its arguments. It is all the model knows about the tool.
- **Tool call:** the model's request to run a tool with some arguments. The model never runs it.
- **Tool result:** what your code sends back to the model after running the tool, as a `tool` message.
- **Stop rule:** a limit that ends the loop, such as a maximum number of steps.
- **Backend:** where the model runs: `fake`, `ollama` or `openai_compatible` here.

## What you learned

- That an agent is a loop around a model, and the loop is your code.
- That the model only asks for tools. Your code decides what really runs.
- Why every agent needs a stop rule.
- How to swap the model behind the same loop with one environment variable.

**Try it yourself:** add a fifth tool to `my_loop.py` with `tools.add(...)` (look at `local_toolbox` in `shared/cloudops_core/tools.py` for the shape), for example `get_time`, which returns `{"summary": "It is <the time>"}`. Then change the fake model's rules in `shared/cloudops_core/models.py` so the word "time" calls it.
