# Lab A01: Model calls with the Bedrock Converse API

## What you will build

A short Python program that asks a model "Which VMs are running in prod?" through the **Bedrock Converse API**, lets the model call the inventory tool, and gets the answer back two ways: in words, and as JSON that is checked against a schema.

```text
$ python3 lab-files/a01/converse_inventory.py --json "Which VMs are running in prod?"
turn 1: stopReason=tool_use tokens in=162 out=18
turn 1: the model asks for get_inventory {"resource_type": "vm", "environment": "prod", "status": "running"}
turn 2: stopReason=end_turn tokens in=366 out=31
Valid JSON: {"count": 2, "resource_ids": ["web-01", "web-02"]}
```

Converse is the one API that talks to every chat model on Bedrock with the same request shape. Everything later in this track (Strands, AgentCore) sends Converse requests for you. Here you send them by hand, so you know what is inside.

## Before you start

- [ ] The shared labs [S0](../shared/S0-setup.md) to [S3](../shared/S3-evals-tracing-guards.md) are done. You know the agent loop from S1.
- [ ] For the optional paid part only: [aws-practicals](../../aws/index.md) labs 01 to 03 (a safe account with a budget, the AWS CLI, and an IAM user or role you sign in with). AWS CloudShell is fine.

## Time and cost

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0 for the steps. The optional paid part costs less than USD 0.01. |

## Steps

### Step 1: Install the AWS track packages

The AWS track needs a few more packages on top of the shared labs: Strands Agents, the AgentCore SDK, boto3, moto and cedarpy. They go into the same `.venv`.

```bash
. .venv/bin/activate
pip install --quiet --no-cache-dir -r aws/requirements.txt
pip install --quiet --no-cache-dir -e aws
pip list | grep -iE "^(strands-agents|bedrock-agentcore|boto3|moto|cedarpy) "
```

**You should see:**

```text
bedrock-agentcore                        1.30.0
boto3                                    1.45.8
cedarpy                                  4.12.3
moto                                     5.2.7
strands-agents                           1.71.0
```

`pip install -e aws` installs this track's own helpers, `awslab`, from the `aws/awslab` folder. Pip may print a warning that `mcp` moved from 2.4.1 to 2.3.0. That is expected: Strands needs an `mcp` below 2.4, and the shared labs work on 2.3.0 too.

### Step 2: Set up the shell and copy the start file

```bash
. .venv/bin/activate
export CLOUDOPS_STATE_DIR=lab-files/a01/state
mkdir -p lab-files/a01
cp aws/A01-model-calls/start/converse_inventory.py lab-files/a01/
echo "Model: ${CLOUDOPS_MODEL:-fake}"
```

**You should see:** `Model: fake`

The file has four gaps marked `TODO`. You fill them in steps 4, 5 and 6.

### Step 3: Look at a Converse request before you send it

A Converse request is a Python dict with a few keys: `modelId`, `system`, `messages`, `toolConfig` and `inferenceConfig`. boto3 checks the dict against a description of the API before it sends anything. The track's local stand-in runs the same check, so you can try it with no account:

```bash
python3 - <<'PY'
from awslab.local_bedrock import validate

good = {"modelId": "apac.amazon.nova-lite-v1:0",
        "messages": [{"role": "user", "content": [{"text": "Which VMs are running in prod?"}]}]}
print("good request:", validate("Converse", good) or "OK")

bad = dict(good, toolconfig={"tools": []})  # a small typo: toolconfig, not toolConfig
print("bad request:", validate("Converse", bad))
PY
```

**You should see:**

```text
good request: OK
bad request: ['Unknown parameter in input: "toolconfig", must be one of: modelId, messages, system, inferenceConfig, toolConfig, guardrailConfig, projectIdentifier, additionalModelRequestFields, promptVariables, additionalModelResponseFieldPaths, requestMetadata, performanceConfig, serviceTier, outputConfig']
```

That second message is the exact one boto3 gives you against the real service. Most "it does not work" moments with Bedrock are a key with the wrong case.

`apac.amazon.nova-lite-v1:0` is the model id the paid part uses: Amazon Nova Lite through the Asia Pacific **inference profile**. Nova Lite is not hosted in Singapore itself, so a call from `ap-southeast-1` is served by one of the APAC regions in that profile.

### Step 4: Fill the tool use gaps

Open `lab-files/a01/converse_inventory.py` in an editor. Read `INVENTORY_TOOL` first: it is the tool, in the shape Converse wants (`toolSpec`, `name`, `description`, `inputSchema.json`). Then find `TODO 2` and `TODO 3` in the `ask` function and replace them with:

```python
                results.append({"toolResult": {"toolUseId": use["toolUseId"], "content": [{"json": data}]}})
        request["messages"].append({"role": "user", "content": results})  # tool results go back as a user turn
```

Keep the indentation of the lines around them. The model asked for a tool with a `toolUse` block. Your code runs the tool and answers with a `toolResult` block that carries the same `toolUseId`. In Converse, tool results go back in a **user** turn.

Run it:

```bash
python3 lab-files/a01/converse_inventory.py "Which VMs are running in prod?"
```

**You should see:**

```text
turn 1: stopReason=tool_use tokens in=162 out=18
turn 1: the model asks for get_inventory {"resource_type": "vm", "environment": "prod", "status": "running"}
turn 2: stopReason=end_turn tokens in=366 out=31
Answer: 2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).
```

`stopReason` tells you why the model stopped: `tool_use` means "run a tool and come back", `end_turn` means "this is my answer". It is the same loop as lab S1, in Bedrock's words.

### Step 5: Ask for JSON

Words are fine for people. Programs want JSON. Converse can be told to answer in JSON that matches a schema, with `outputConfig.textFormat`. Replace `TODO 1` in `build_request` with:

```python
        request["outputConfig"] = {"textFormat": {"type": "json_schema", "structure": {"jsonSchema": {
            "name": "inventory_answer", "description": "How many resources match, and their ids",
            "schema": json.dumps(ANSWER_SCHEMA)}}}}
```

The schema goes in as a string, not a dict. Look at `ANSWER_SCHEMA` near the top of the file: a count and a list of ids, nothing else allowed.

### Step 6: Check the JSON before you use it

Replace `TODO 4` in `main` with:

```python
        jsonschema.validate(data, ANSWER_SCHEMA)  # never trust a model's JSON without checking it
```

Then run it with `--json`:

```bash
python3 lab-files/a01/converse_inventory.py --json "Which VMs are running in prod?"
```

**You should see:**

```text
turn 1: stopReason=tool_use tokens in=162 out=18
turn 1: the model asks for get_inventory {"resource_type": "vm", "environment": "prod", "status": "running"}
turn 2: stopReason=end_turn tokens in=366 out=31
Valid JSON: {"count": 2, "resource_ids": ["web-01", "web-02"]}
```

Bedrock's structured output makes the model follow the schema. Checking it again in your own code costs nothing, and it is what keeps a bad reply from reaching the next program. In the free path the local stand-in builds this JSON from the tool result; a real model writes it itself.

### Step 7: See a check fail

```bash
python3 - <<'PY'
import jsonschema
schema = {"type": "object", "properties": {"count": {"type": "integer"}}, "required": ["count"]}
try:
    jsonschema.validate({"count": "two"}, schema)
except jsonschema.ValidationError as err:
    print("Rejected:", err.message)
PY
```

**You should see:** `Rejected: 'two' is not of type 'integer'`

### Step 8 (optional): The same program on Ollama

```bash
# needs ollama
CLOUDOPS_MODEL=ollama python3 lab-files/a01/converse_inventory.py "Which VMs are running in prod?"
```

**You should see** the same turns, with the answer in the model's own words. The stand-in sends your Converse request to `llama3.2` through Ollama. Token counts now come from Ollama.

## Optional paid part: the real Bedrock Converse API

This sends the same requests to Amazon Nova Lite on Bedrock from Singapore (`ap-southeast-1`). Nothing is created, so there is nothing to delete afterwards.

| What | Price in ap-southeast-1 | This part |
| --- | --- | --- |
| Amazon Nova Lite, input tokens | USD 0.081 per 1 million | about 1,500 tokens |
| Amazon Nova Lite, output tokens | USD 0.324 per 1 million | about 150 tokens |
| **Total** | | **less than USD 0.001** |

Prices are from the [Amazon Bedrock pricing page](https://aws.amazon.com/bedrock/pricing/) and the AWS Price List API for `ap-southeast-1`, read on 25 December 2026. Check them again before you run anything.

**P1. Sign in and check who you are.** Use AWS CloudShell in the Singapore region, or your laptop with the CLI set up (aws-practicals labs 02 and 03).

```bash
# real account only
export AWS_REGION=ap-southeast-1
aws sts get-caller-identity --query Account --output text
```

**You should see** your 12 digit account id.

**P2. Check that Nova Lite can be called.** Amazon models on Bedrock are open to every account with the right IAM permission. Your user or role needs `bedrock:InvokeModel` (the AWS managed policy `AmazonBedrockLimitedAccess` has it).

```bash
# real account only
aws bedrock get-inference-profile --inference-profile-identifier apac.amazon.nova-lite-v1:0 \
  --region ap-southeast-1 --query "status" --output text
```

**You should see:** `ACTIVE`

**P3. One call from the CLI.** The CLI sends the same Converse request as your program.

```bash
# real account only
aws bedrock-runtime converse --region ap-southeast-1 --model-id apac.amazon.nova-lite-v1:0 \
  --messages '[{"role":"user","content":[{"text":"Say hello to the platform team in five words."}]}]' \
  --inference-config '{"maxTokens":50,"temperature":0}' \
  --query "output.message.content[0].text" --output text
```

**You should see** a five word greeting.

**P4. Your program on Bedrock.** One environment variable swaps the local stand-in for the real `bedrock-runtime` client.

```bash
# real account only
CLOUDOPS_MODEL=bedrock python3 lab-files/a01/converse_inventory.py "Which VMs are running in prod?"
CLOUDOPS_MODEL=bedrock python3 lab-files/a01/converse_inventory.py --json "Which VMs are running in prod?"
```

**You should see** a `tool_use` turn, then an `end_turn` with an answer that names web-01 and web-02, then `Valid JSON: {"count": 2, "resource_ids": ["web-01", "web-02"]}`. The token numbers are Bedrock's own counts.

If the `--json` run fails with `ValidationException` that mentions `outputConfig`, your model does not support structured output. Open the model's card in the [Bedrock model cards](https://docs.aws.amazon.com/bedrock/latest/userguide/model-cards.html), pick one that lists structured outputs and is offered in Singapore, and set its id in `CLOUDOPS_BEDROCK_MODEL`. Look up its price first.

**P5. Clean up.** Nothing was created. Unset the variable so later labs start on the fake model again:

```bash
# real account only
unset CLOUDOPS_MODEL
```

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `ModuleNotFoundError: No module named 'awslab'` | Step 1 was not finished, or the venv is not active | `. .venv/bin/activate`, then `pip install -e aws` |
| `ERROR: Cannot install ... mcp==2.4.1 and strands-agents` | You installed both requirement files in one command | Install them one after the other, as in step 1 |
| `KeyError: 'toolUseId'` | TODO 2 uses another key name | Copy the line from step 4 exactly |
| The run prints `turn 1` to `turn 4` and `Stopped: no answer after 4 turns.` | TODO 3 is missing, so the model never sees the tool result | Do step 4 again |
| `json.decoder.JSONDecodeError` with `--json` | TODO 1 is missing, so the answer is words, not JSON | Do step 5 |
| `AccessDeniedException: ... is not authorized to perform: bedrock:InvokeModel` | Your IAM user or role has no Bedrock permission | Attach `AmazonBedrockLimitedAccess`, or ask your admin |
| `ValidationException: Invocation of model ID amazon.nova-lite-v1:0 with on-demand throughput isn't supported` | You used the model id, not the inference profile id, in a region that only has the profile | Use `apac.amazon.nova-lite-v1:0` |
| `NoCredentialsError: Unable to locate credentials` | The CLI or boto3 has no login | aws-practicals lab 02, or open CloudShell |

## Check

```bash
bash aws/A01-model-calls/check.sh
```

**You should see:** `PASS: your Converse program calls the tool, answers in words, and returns JSON that matches the schema`

## Clean up

```bash
bash aws/A01-model-calls/cleanup.sh
```

**You should see:** `Deleted lab-files/a01. This lab makes nothing in AWS.`

## New words

- **Converse API:** Bedrock's one request shape for chat with every model: messages, a system prompt, tools and settings.
- **Inference profile:** a model id such as `apac.amazon.nova-lite-v1:0` that lets Bedrock serve your call from one of several regions.
- **toolUse and toolResult:** the content blocks for "please run this tool" (from the model) and "here is what it returned" (from your code). They share a `toolUseId`.
- **stopReason:** why the model stopped. `tool_use` means it wants a tool. `end_turn` means it has answered.
- **Structured output:** asking the model for JSON that follows a JSON schema, with `outputConfig.textFormat`.
- **Stand-in:** a local copy of an API that checks requests the same way, so you can learn it without paying.

## What you learned

- The exact shape of a Bedrock Converse request and reply, and that boto3 checks it before sending.
- How tool use works at the API level: `toolUse`, `toolResult`, `stopReason`.
- How to ask for JSON and why you still check it with a schema.
- How to run the same code free on your machine and paid on Bedrock with one variable.

**Try it yourself:** add the `get_cost` tool from `shared/cloudops_core/tools.py` to `toolConfig`, run the tool by its name in the loop, and ask "What did compute cost in the last 7 days?". The fake model will pick `get_cost` once it can see it.
