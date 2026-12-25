# Lab Z01: Model calls through the Responses API

## What you will build

A small Python file that calls a model through the **Responses API**, the API that Microsoft Foundry, OpenAI and Ollama all speak. It does two things:

1. Asks for an answer as **structured JSON** that must match a schema, so your code can read it without guessing.
2. Offers a **tool**, runs the tool call the model asks for, and sends the result back.

```text
$ python3 lab-files/z01/model_calls.py
Model: fake-cloudops-1
Part 1, structured JSON:
{
 "service": "compute",
 ...
 "resource_id": "report-01",
 "needs_change": true
}
Part 2, a tool call:
step 1: get_cost {"service": "compute", "days": 7}
step 2: answer (472 tokens in, 60 out)
Answer: compute cost USD 246.89 from 2026-12-18 to 2026-12-24, up 80 percent on the 7 days before.
```

The same file runs on the fake model, on a free local model in Ollama, and on a model in your Foundry project. Only one environment variable changes.

## Before you start

- [ ] The shared labs [S0](../shared/S0-setup.md) to [S3](../shared/S3-evals-tracing-guards.md) are done. You know what a tool call and the agent loop are (S1).
- [ ] For the optional paid part only: [azure-practicals](../../azure/index.md) labs 01 to 03 (subscription and budget alert, Azure CLI and Cloud Shell, identity and roles). You need a subscription where you have the **Contributor** or **Owner** role on a resource group.
- [ ] You are in the `ai-agent-labs` folder.

## Time and cost

| Time | Cost |
| --- | --- |
| 30 minutes free part, 20 minutes paid part | USD 0 on the fake model or Ollama. The paid part costs less than USD 0.01 in model tokens (gpt-4.1-mini, Global Standard, Southeast Asia: USD 0.40 per 1 million input tokens, USD 1.60 per 1 million output tokens). The Foundry resource itself has no hourly charge. |

## Steps

### Step 1: Install the Azure track packages

You do this once for the whole track. It adds Microsoft Agent Framework, the openai and Azure SDKs to the `.venv` you made in lab S0.

```bash
. .venv/bin/activate
pip install --quiet -r requirements.txt -r azure/requirements.txt
pip install --quiet -e . -e azure
python3 -c "import agent_framework, openai, zlabs; print('agent-framework', agent_framework.__version__, '/ openai', openai.__version__)"
```

**You should see:** `agent-framework 1.29.0 / openai 3.76.1`

`zlabs` is a small helper package in `azure/zlabs/`. It holds the fake model clients for this track. Open `azure/zlabs/clients.py` to see how one variable, `CLOUDOPS_MODEL`, picks the backend.

### Step 2: Set up the shell

```bash
. .venv/bin/activate
export CLOUDOPS_MODEL=fake
export CLOUDOPS_STATE_DIR=lab-files/z01/state
mkdir -p lab-files/z01
echo "Model: $CLOUDOPS_MODEL, files in lab-files/z01"
```

**You should see:** `Model: fake, files in lab-files/z01`

### Step 3: Copy the starter file

```bash
cp azure/Z01-model-calls/start/model_calls.py lab-files/z01/model_calls.py
grep -n "TODO" lab-files/z01/model_calls.py || echo "No TODO left: the gaps are filled."
```

**You should see** two gaps:

```text
33:    # TODO 1: Call client.responses.create with model, input and text.format set to a json_schema.
59:            # TODO 2: Run the tool, then add the call and its output to items (types function_call and function_call_output).
```

Open `lab-files/z01/model_calls.py` in your editor. Read it from the top. The next two steps fill the gaps.

### Step 4: Fill gap 1, structured JSON

A model answers in text. If your code needs fields, ask for them with a **JSON schema**. In the Responses API you put the schema in `text.format`. With `"strict": True` the model must follow it.

Replace the lines under `# TODO 1` (the `response = None` line) with:

```python
    response = client.responses.create(
        model=model_name(),
        instructions="Classify the ticket. Answer only with JSON that matches the schema.",
        input=ticket,
        text={"format": {"type": "json_schema", "name": "ticket_triage", "schema": TRIAGE_SCHEMA, "strict": True}},
    )
```

Keep the four spaces at the start of each line. `instructions` is the system message. `input` is what the user says.

### Step 5: Fill gap 2, send the tool result back

The model does not run tools. It answers with a `function_call` item. Your code runs the tool and adds two items to the conversation: the call itself, and a `function_call_output` with the same `call_id`. Then it calls the model again.

Replace the line under `# TODO 2` (the `result = None` line) with:

```python
            result = box.run(call.name, json.loads(call.arguments or "{}"))
            items.append({"type": "function_call", "call_id": call.call_id, "name": call.name,
                          "arguments": call.arguments})
            items.append({"type": "function_call_output", "call_id": call.call_id, "output": json.dumps(result)})
```

Keep the twelve spaces at the start.

Stuck, or want to see the whole file? Copy the finished one and carry on:

```bash
cp azure/Z01-model-calls/solution/model_calls.py lab-files/z01/model_calls.py
```

### Step 6: Run it on the fake model

```bash
python3 lab-files/z01/model_calls.py
```

**You should see:**

```text
Model: fake-cloudops-1
Part 1, structured JSON:
{
 "service": "compute",
 "environment": "staging",
 "severity": "low",
 "resource_id": "report-01",
 "needs_change": true
}
Part 2, a tool call:
step 1: get_cost {"service": "compute", "days": 7}
step 2: answer (472 tokens in, 60 out)
Answer: compute cost USD 246.89 from 2026-12-18 to 2026-12-24, up 80 percent on the 7 days before.
```

The fake model fills the schema from words in the ticket, so `severity` is just the last choice. A real model reads the meaning. That is the point of the paid part.

How did the openai client reach a model with no network? Open `azure/zlabs/fake_responses.py`. The real `openai` client sends real HTTP requests, and an `httpx` mock transport answers them in this process. Your code is the code you would run against Foundry.

### Step 7: Try your own ticket

```bash
python3 lab-files/z01/model_calls.py "db-orders-replica in prod is degraded, the database replica lag is 340 seconds"
```

**You should see** JSON with `"service": "database"`, `"environment": "prod"` and `"resource_id": "db-orders-replica"`.

### Step 8 (optional): A free local model with Ollama

Ollama speaks the Responses API at `http://localhost:11434/v1/responses` (stateless only, which is all this lab uses). Do this on a laptop with Ollama installed.

```bash
# needs ollama
ollama pull llama3.2
CLOUDOPS_MODEL=ollama python3 lab-files/z01/model_calls.py
```

**You should see** the same two parts. The JSON may pick a different `severity`, and the answer is in the model's own words. A small local model sometimes ignores the schema. That is why the code checks the required keys and raises an error when one is missing.

## Optional paid part: a model in your Foundry project

Do this only if you want to see a real Foundry model answer. Later labs do not need it. Every paid part of this track uses the same resource group, region and tags, so the clean-up kit can find everything.

| What | Price in Southeast Asia (checked on the Azure retail price list, December 2026) |
| --- | --- |
| Foundry resource (kind AIServices, S0) and project | no hourly charge |
| gpt-4.1-mini, Global Standard deployment | USD 0.40 per 1 million input tokens, USD 1.60 per 1 million output tokens |
| This part, about 2,000 tokens | less than USD 0.01 |

Region note: the Foundry quickstart uses `gpt-5-mini` as its example, but the retail price list for Southeast Asia shows Global Standard prices for `gpt-4.1-mini`, so this track uses that. Step P3 shows how to check what your region offers.

### Step P1: Sign in and load the settings

```bash
# real account only
az login
az account show --query "{subscription:id, name:name}" -o table
. azure/lib/paid-env.sh
```

**You should see** your subscription, then a line like `Region southeastasia, resource group rg-agentlabs-azure, Foundry resource agentlabs-1a2b3c, model gpt-4.1-mini`.

You need Azure CLI 2.80.0 or later for the `az cognitiveservices account project` commands. Check with `az version`.

### Step P2: Make the resource group, the Foundry resource and a project

```bash
# real account only
az group create --name "$AZ_RG" --location "$AZ_LOCATION" --tags course=ai-agent-labs track=azure lab=z01
az cognitiveservices account create --name "$FOUNDRY_NAME" --resource-group "$AZ_RG" \
  --kind AIServices --sku S0 --location "$AZ_LOCATION" --custom-domain "$FOUNDRY_NAME" \
  --assign-identity --allow-project-management true --yes \
  --tags course=ai-agent-labs track=azure lab=z01
az cognitiveservices account project create --name "$FOUNDRY_NAME" --resource-group "$AZ_RG" \
  --project-name "$FOUNDRY_PROJECT_NAME" --location "$AZ_LOCATION"
```

**You should see** three JSON documents. The last one has `"provisioningState": "Succeeded"`.

### Step P3: Deploy the model

First check the model and version your region offers:

```bash
# real account only
az cognitiveservices model list --location "$AZ_LOCATION" \
  --query "[?model.name=='gpt-4.1-mini'].{version:model.version, skus:join(',', model.skus[].name)}" -o table
```

**You should see** a row like `2025-04-14   GlobalStandard,...`. Use that version below.

```bash
# real account only
az cognitiveservices account deployment create --name "$FOUNDRY_NAME" --resource-group "$AZ_RG" \
  --deployment-name "$FOUNDRY_MODEL" --model-name gpt-4.1-mini --model-version "2025-04-14" \
  --model-format OpenAI --sku-name GlobalStandard --sku-capacity 10
az cognitiveservices account deployment show --name "$FOUNDRY_NAME" --resource-group "$AZ_RG" \
  --deployment-name "$FOUNDRY_MODEL" --query properties.provisioningState -o tsv
```

**You should see:** `Succeeded`. `--sku-capacity 10` means 10,000 tokens per minute. You pay per token, not for capacity.

### Step P4: Give yourself access and get the endpoint

The labs sign in with your `az login` identity, not with keys. Your user needs the **Foundry User** role on the resource. It was called Azure AI User before, and both names may show while the rename rolls out, so the first command looks up the role's ID by either name.

```bash
# real account only
ROLE_ID=$(az role definition list --query "[?roleName=='Foundry User' || roleName=='Azure AI User'].name | [0]" -o tsv)
az role assignment create --assignee "$(az ad signed-in-user show --query id -o tsv)" --role "$ROLE_ID" \
  --scope "$(az cognitiveservices account show --name "$FOUNDRY_NAME" --resource-group "$AZ_RG" --query id -o tsv)"
FOUNDRY_PROJECT_ENDPOINT=$(az cognitiveservices account project show --name "$FOUNDRY_NAME" \
  --resource-group "$AZ_RG" --project-name "$FOUNDRY_PROJECT_NAME" \
  --query 'properties.endpoints."AI Foundry API"' -o tsv)
export FOUNDRY_PROJECT_ENDPOINT
echo "$FOUNDRY_PROJECT_ENDPOINT"
```

**You should see** an address like `https://agentlabs-1a2b3c.services.ai.azure.com/api/projects/cloudops`. Role assignments can take up to 5 minutes to work.

### Step P5: Run the same file on Foundry

```bash
# real account only
CLOUDOPS_MODEL=foundry python3 lab-files/z01/model_calls.py
```

**You should see** `Model: gpt-4.1-mini`, JSON with a sensible `severity` (probably `high`), a `get_cost` step and an answer in the model's own words that mentions USD 246.89.

`make_openai_client()` now builds an `AIProjectClient` and calls `get_openai_client()`. Open `azure/zlabs/clients.py` and find the three lines.

### Step P6: Clean up or keep

The Foundry resource and the deployment cost nothing while you do not call them. Later paid parts reuse them, so you can keep them. To delete everything the track made, run the clean-up kit (it asks before it deletes):

```bash
# real account only
bash azure/cleanup-track.sh
```

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `ModuleNotFoundError: No module named 'zlabs'` | Step 1 was not done, or the venv is not active | `. .venv/bin/activate`, then run step 1 again |
| `TypeError: 'NoneType' object has no attribute 'output_text'` | Gap 1 is still empty | Do step 4, or copy the solution file |
| `AttributeError: 'NoneType' object has no attribute ...` in part 2 | Gap 2 is not filled | Do step 5 |
| `ValueError: the model left out ['severity']` | The model ignored the schema (common with small local models) | Run it again, or use a bigger model with `CLOUDOPS_OLLAMA_MODEL` |
| `openai.NotFoundError: Error code: 404` with Ollama | Your Ollama is older than the Responses API support | Update Ollama, then `ollama pull llama3.2` again |
| `(CustomDomainInUse)` in step P2 | Someone already uses that Foundry name | `export FOUNDRY_NAME=agentlabs-<something-unique>` and run step P1 and P2 again |
| `(DeploymentModelNotSupported)` in step P3 | That model, version or SKU is not offered in your region | Use the version from the `az cognitiveservices model list` output, or `export AZ_LOCATION=japaneast` before step P1 |
| `PermissionDenied` or `401` in step P5 | The role assignment is not active yet | Wait 5 minutes and run step P5 again |
| `KeyError: 'FOUNDRY_PROJECT_ENDPOINT'` | The endpoint is not exported in this shell | Run step P4 again in the same terminal |

## Check

```bash
bash azure/Z01-model-calls/check.sh
```

**You should see:** `PASS: structured JSON matches the schema, and the tool result went back to the model`

## Clean up

```bash
bash azure/Z01-model-calls/cleanup.sh
```

**You should see:** `Deleted lab-files/z01`. If you are signed in to Azure, it also lists what this lab made in the cloud and how to delete it.

## New words

- **Responses API:** the HTTP API for model calls that Foundry, OpenAI and Ollama share. You send `input` items and get `output` items back.
- **Structured output:** an answer that must match a JSON schema you send in `text.format`.
- **Function call item:** an output item of type `function_call`. The model asks your code to run a tool.
- **Function call output item:** the item you send back with the tool's result. It has the same `call_id` as the call.
- **Foundry resource:** the Azure resource (kind AIServices) that holds projects, model deployments and agents.
- **Deployment:** a named copy of a model in your Foundry resource. Your code uses the deployment name as `model`.
- **Global Standard:** a deployment type that is billed per token and served from Microsoft's global capacity.

## What you learned

- How to get JSON you can trust from a model, and why you still check it.
- That a tool call is two items in the conversation: the call and its output.
- How one client works with a fake model, Ollama and Foundry.
- How to make a Foundry resource, a project and a model deployment with the Azure CLI.

**Try it yourself:** add a `"summary"` string to `TRIAGE_SCHEMA` and to its `required` list, run the file again, and print only the summary. Then ask part 2 about `"databases in prod"` and see which tool the fake model picks.
