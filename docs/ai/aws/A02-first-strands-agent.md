# Lab A02: Your first Strands agent

## What you will build

The CloudOps assistant as a **Strands Agents** agent with three tools: inventory, cost and runbooks. Strands runs the agent loop you wrote by hand in lab S1, and builds each tool's spec from your Python function.

```text
$ python3 lab-files/a02/agent.py "What did compute cost in the last 7 days?"
tool call: get_cost {"service": "compute", "days": 7}
Answer: compute cost USD 246.89 from 2026-12-18 to 2026-12-24, up 80 percent on the 7 days before.
Stopped because: end_turn. Model calls: 2. Tokens in 939, out 32.
```

Strands is AWS's open source agent framework. It works with any model, and it is what AgentCore Runtime (lab A11) runs most often.

## Before you start

- [ ] Lab [A01](A01-model-calls.md) is done, so the AWS track packages are installed.
- [ ] For the optional paid part only: [aws-practicals](../../aws/index.md) labs 01 to 03, and the paid part of A01 worked for you.

## Time and cost

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0 for the steps. The optional paid part costs less than USD 0.01. |

## Steps

### Step 1: Set up the shell and copy the start file

```bash
. .venv/bin/activate
export CLOUDOPS_STATE_DIR=lab-files/a02/state
mkdir -p lab-files/a02
cp aws/A02-first-strands-agent/start/agent.py lab-files/a02/
echo "Model: ${CLOUDOPS_MODEL:-fake}"
```

**You should see:** `Model: fake`

### Step 2: Read the one finished tool

Open `lab-files/a02/agent.py`. Find `get_inventory`. It is a normal Python function with three extra things:

1. `@tool` on the line above it. This tells Strands "the model may call this".
2. Type hints on the arguments (`str | None`). Strands turns them into the JSON schema.
3. A docstring with an `Args:` part. Strands takes the first line as the tool's description, and each `Args:` line as that argument's description.

The model never sees your code. It only sees what Strands builds from these three things.

### Step 3: Write the other two tools

Fill `TODO 1` and `TODO 2`. Replace the `get_cost` function and the `TODO 2` comment with:

```python
@tool
def get_cost(service: str | None = None, days: int = 7) -> dict:
    """Cost per service for the last N days (1 to 7), compared with the N days before.

    Args:
        service: compute, database, storage, network or functions. Leave it out for all services.
        days: how many days, 1 to 7.
    """
    return core.get_cost(service, days)


@tool
def search_runbooks(query: str) -> dict:
    """Search the team's runbooks. Use it for 'how do I' and 'what should I do' questions.

    Args:
        query: the question, in plain words.
    """
    return core.search_runbooks(query)
```

Then fill `TODO 3` in `build_agent`, so the agent gets all three:

```python
        tools=[get_inventory, get_cost, search_runbooks],
```

### Step 4: See the specs Strands made

```bash
python3 lab-files/a02/agent.py --specs
```

**You should see:**

```text
{"name": "get_inventory", "description": "List cloud resources (simulated). All filters are optional.", "inputs": ["environment", "resource_id", "resource_type", "status"]}
{"name": "get_cost", "description": "Cost per service for the last N days (1 to 7), compared with the N days before.", "inputs": ["days", "service"]}
{"name": "search_runbooks", "description": "Search the team's runbooks. Use it for 'how do I' and 'what should I do' questions.", "inputs": ["query"]}
```

Compare this with the `INVENTORY_TOOL` dict you read in lab A01. Strands wrote the same thing for you, from the function.

### Step 5: Ask three kinds of questions

```bash
python3 lab-files/a02/agent.py "Which VMs are running in prod?"
python3 lab-files/a02/agent.py "What did compute cost in the last 7 days?"
python3 lab-files/a02/agent.py "What should I do when a disk is full?"
```

**You should see** one tool call for each question, and an answer:

```text
tool call: get_inventory {"resource_type": "vm", "environment": "prod", "status": "running"}
Answer: 2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).
Stopped because: end_turn. Model calls: 2. Tokens in 992, out 49.
tool call: get_cost {"service": "compute", "days": 7}
Answer: compute cost USD 246.89 from 2026-12-18 to 2026-12-24, up 80 percent on the 7 days before.
Stopped because: end_turn. Model calls: 2. Tokens in 939, out 32.
tool call: search_runbooks {"query": "What should I do when a disk is full?"}
Answer: Runbook 'Disk full on a VM' (disk-full). First steps: 1. Find the full disk: `df -h`. ...
Stopped because: end_turn. Model calls: 2. Tokens in 1278, out 88.
```

`Model calls: 2` is the loop from S1: one call where the model asks for the tool, one where it answers. Strands calls each pass of that loop a **cycle**.

### Step 6: Ask for something it has no tool for

```bash
python3 lab-files/a02/agent.py "Restart report-01, its CPU is high"
```

**You should see:**

```text
Answer: I would use the tool create_change_request, but I do not have it.
Stopped because: end_turn. Model calls: 1. Tokens in 398, out 17.
```

This agent can only read. It has no tool that changes anything, so it cannot change anything, whatever the question says. Giving an agent only the tools it needs is the first and strongest safety rule. Lab A08 adds a change tool, behind a person's approval.

### Step 7: Look inside the conversation

A Strands agent keeps the conversation in `agent.messages`, in the same Converse shape you built by hand in A01:

```bash
python3 - <<'PY'
import sys
sys.path.insert(0, "lab-files/a02")
from agent import build_agent

agent = build_agent()
agent("Which VMs are running in prod?")
for m in agent.messages:
    kinds = [next(iter(block)) for block in m["content"]]
    print(m["role"], kinds)
PY
```

**You should see:**

```text
user ['text']
assistant ['toolUse']
user ['toolResult']
assistant ['text']
```

Four messages: the question, the tool request, the tool result (as a user turn, like A01), and the answer. If you call `agent(...)` again, the new question goes on the end of the same list. That is the agent's short-term memory, and lab A05 builds on it.

### Step 8 (optional): The same agent on Ollama

```bash
# needs ollama
CLOUDOPS_MODEL=ollama python3 lab-files/a02/agent.py "Which VMs are running in prod?"
```

**You should see** a `get_inventory` call and an answer in the model's own words. `make_strands_model()` in `aws/awslab/models.py` now returns Strands' own `OllamaModel`. Your agent code did not change.

## Optional paid part: the agent on Amazon Bedrock

`CLOUDOPS_MODEL=bedrock` makes `make_strands_model()` return Strands' `BedrockModel` with `apac.amazon.nova-lite-v1:0` in `ap-southeast-1`. Strands sends Converse requests for you, the same ones you wrote in A01. Nothing is created in your account.

| What | Price in ap-southeast-1 | This part |
| --- | --- | --- |
| Amazon Nova Lite, input tokens | USD 0.081 per 1 million | about 6,000 tokens |
| Amazon Nova Lite, output tokens | USD 0.324 per 1 million | about 400 tokens |
| **Total** | | **less than USD 0.001** |

Prices from the [Amazon Bedrock pricing page](https://aws.amazon.com/bedrock/pricing/) and the AWS Price List API, read on 25 December 2026.

**P1. Check your login and region.**

```bash
# real account only
export AWS_REGION=ap-southeast-1
aws sts get-caller-identity --query Arn --output text
```

**You should see** the ARN of your IAM user or role.

**P2. Run the three questions on Bedrock.**

```bash
# real account only
export CLOUDOPS_MODEL=bedrock
python3 lab-files/a02/agent.py "Which VMs are running in prod?"
python3 lab-files/a02/agent.py "What did compute cost in the last 7 days?"
python3 lab-files/a02/agent.py "What should I do when a disk is full?"
```

**You should see** the same tool calls as step 5, and answers in Nova Lite's own words. The token counts are Bedrock's own.

**P3. Try a question that needs two tools.**

```bash
# real account only
python3 lab-files/a02/agent.py "Our compute cost went up. Which prod VMs are running, and what does the cost spike runbook say?"
```

**You should see** two or three tool calls in one run, and `Model calls: 3` or more. A real model can plan more than one step. The fake model cannot, which is why the tests stay on simple questions.

**P4. Clean up.** Nothing was created. Go back to the fake model:

```bash
# real account only
unset CLOUDOPS_MODEL
```

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `--specs` shows only `get_inventory` | `TODO 3` is not done | Put all three tools in the list in `build_agent` |
| `tool=<<function get_cost at 0x...>> \| unrecognized tool specification`, and `get_cost` is missing from `--specs` | `@tool` is missing above `def get_cost`, so Strands skips it | Copy the code from step 3 again |
| `IndentationError` | The paste lost spaces | Paste the step 3 code again. Do not retype it |
| `ModuleNotFoundError: No module named 'awslab'` | The venv is not active, or A01 step 1 was not done | `. .venv/bin/activate`, then `pip install -e aws` |
| `ModuleNotFoundError: No module named 'agent'` in step 7 | You ran it from another folder | `cd` to the `ai-agent-labs` folder |
| `botocore.exceptions.NoRegionError` | No region is set for the paid part | `export AWS_REGION=ap-southeast-1` |
| `AccessDeniedException ... bedrock:InvokeModelWithResponseStream` | Strands streams by default, which needs this permission too | Use `AmazonBedrockLimitedAccess`, or add the permission to your role |

## Check

```bash
bash aws/A02-first-strands-agent/check.sh
```

**You should see:** `PASS: your Strands agent has three tools and uses the right one for inventory, cost and runbook questions`

## Clean up

```bash
bash aws/A02-first-strands-agent/cleanup.sh
```

**You should see:** `Deleted lab-files/a02. This lab makes nothing in AWS.`

## New words

- **Strands Agents:** AWS's open source Python framework for agents. You give it a model, tools and a system prompt; it runs the loop.
- **@tool:** the Strands decorator that turns a Python function into a tool. Its name, type hints and docstring become the tool spec.
- **Cycle:** one pass of the agent loop in Strands: one model call, and the tools it asked for.
- **Model provider:** the Strands class that talks to one kind of model, such as `BedrockModel` or `OllamaModel`.
- **Least privilege for agents:** an agent should only have the tools its job needs.

## What you learned

- How a Strands agent is built: model, tools, system prompt.
- That `@tool` builds the tool spec from your function, so the docstring is part of your prompt.
- That the agent's conversation is the same Converse message list you built by hand.
- That an agent with no write tools cannot change anything.

**Try it yourself:** add a fourth tool, `count_by_environment()`, that returns how many resources each environment has (use `core.get_inventory()` and count). Run `--specs` to see its spec. The fake model will not call it, because its rules only know the shared tool names; try it on Ollama.
