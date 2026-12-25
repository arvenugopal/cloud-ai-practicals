# Lab G01: Model calls with the Google Gen AI SDK

## What you will build

A Python program that asks a model the inventory question two ways: first with **function calling** (the model asks for the `get_inventory` tool), then with **structured output** (the model must answer in a JSON shape you define, and Pydantic checks it):

```text
$ python lab-files/g01/model_calls.py "Which VMs are running in prod?"
Tool call: get_inventory {'resource_type': 'vm', 'environment': 'prod', 'status': 'running'}
JSON from the model: {"question":"Which VMs are running in prod?","count":2,"resource_ids":["web-01","web-02"],"summary":"..."}
Checked by Pydantic: count=2 resource_ids=['web-01', 'web-02']
```

It runs free on your machine first. In the optional paid part, one environment variable sends the same code to Gemini on **Gemini Enterprise Agent Platform** in Singapore.

A word on names: in April 2026 Google renamed **Vertex AI** to **Gemini Enterprise Agent Platform** (this track says "Agent Platform"), and **Agent Engine** to **Agent Runtime**. Older blog posts and some SDK names still use the old names. The SDK flag is still called `vertexai=True`.

## Before you start

- [ ] Shared labs S0 to S3 are done.
- [ ] You are in the `ai-agent-labs` folder.
- [ ] For the optional paid part only: [gcp-practicals](../../gcp/index.md) labs 01 to 03 (a project with billing and a budget alert, `gcloud` set up, and IAM basics).

## Time and cost

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0. Everything runs on your machine. **Optional paid part:** Gemini in Singapore, under USD 0.01 for this lab. |

## Steps

### Step 1: Make the track's Python environment

This track has its own environment, `gcp/.venv`. Agent Development Kit (ADK) needs an older OpenTelemetry than the shared labs pin, so the two cannot share one environment. You do this once.

```bash
# once per machine
python3 -m venv gcp/.venv
. gcp/.venv/bin/activate
pip install --upgrade pip
pip install -r gcp/requirements.txt
pip install -e . -e gcp
```

**You should see** pip install about 150 packages, ending with a line like:

```text
Successfully installed ai-agent-labs-0.1.0 ai-agent-labs-gcp-0.1.0
```

It takes 3 to 6 minutes. `pip install -e . -e gcp` installs the shared library (`cloudops_core`) and this track's helpers (`gcp_labs`) from the repo folder, so the labs import them by name.

### Step 2: Set up the shell

Do this at the start of every lab in this track. Each lab copies its files into its own folder under `lab-files/`.

```bash
. gcp/.venv/bin/activate
export CLOUDOPS_MODEL=fake
mkdir -p lab-files/g01
cp -r gcp/G01-model-calls/${FROM:-start}/. lab-files/g01/
ls lab-files/g01
```

**You should see:** `model_calls.py`

`start` holds the file with three gaps marked `TODO`. If you only want to see the lab run, type `export FROM=solution` and run this step again: it copies the finished file instead. Stuck on a gap? `diff gcp/G01-model-calls/start/model_calls.py gcp/G01-model-calls/solution/model_calls.py` shows the answer.

### Step 3: Read how the program makes its client

```bash
grep -n "def make_client" -A 12 lab-files/g01/model_calls.py
```

**You should see** three ways to make a client: `local` (free, the default), `agent-platform` (Gemini in Singapore) and `ai-studio` (Gemini with an API key). All three have the same method, `client.models.generate_content(...)`, and return the same `GenerateContentResponse` type. The rest of the program never knows which one it has.

`LocalGenaiClient` lives in `gcp/gcp_labs/genai_local.py`. It answers with the fake model from lab S1, so the lab needs no account and no network.

### Step 4: Fill the three gaps

Open `lab-files/g01/model_calls.py` in an editor (`nano lab-files/g01/model_calls.py`, or the Cloud Shell editor).

**TODO 1** (in `inventory_tool`): declare the tool the way Gemini reads it. Replace the TODO lines and the `raise` with:

```python
    spec = next(s for s in local_toolbox().specs() if s["name"] == "get_inventory")
    return types.Tool(function_declarations=[types.FunctionDeclaration(
        name=spec["name"], description=spec["description"], parameters_json_schema=spec["parameters"])])
```

**TODO 2** (in `ask`): run the tool, and send the result back. Replace the TODO lines and the `raise` with:

```python
    result = tools.run(call.name, dict(call.args or {}))
    contents.append(first.candidates[0].content)
    contents.append(types.Content(role="user", parts=[types.Part(function_response=types.FunctionResponse(
        id=call.id, name=call.name, response=result))]))
```

**TODO 3** (the second `generate_content`): ask for JSON in the `InventoryAnswer` shape. Replace the two comment lines with:

```python
                                                response_mime_type="application/json",
                                                response_schema=InventoryAnswer,
```

Check that the file is valid Python:

```bash
python -m py_compile lab-files/g01/model_calls.py && echo "Python is happy"
```

**You should see:** `Python is happy`

### Step 5: Function calling and structured output

```bash
python lab-files/g01/model_calls.py "Which VMs are running in prod?"
```

**You should see:**

```text
Tool call: get_inventory {'resource_type': 'vm', 'environment': 'prod', 'status': 'running'}
JSON from the model: {"question":"Which VMs are running in prod?","count":2,"resource_ids":["web-01","web-02"],"summary":"2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running)."}
Checked by Pydantic: count=2 resource_ids=['web-01', 'web-02']
Model: local fake. Model calls: 2. Tokens in 358, out 74. Cost USD 0.000000
```

Two model calls happened:

1. **Function calling.** The request carried one tool declaration. The model did not answer; it returned a `function_call` part. Your code ran the tool.
2. **Structured output.** The second request carried the tool's result and `response_schema=InventoryAnswer`. The answer is JSON in exactly that shape, so `InventoryAnswer.model_validate_json` turns it into a Python object, or raises an error if a field is missing.

That second part is what makes a model's answer safe to use in code: a dashboard, a ticket, another agent. Free text is for people; JSON with a schema is for programs.

### Step 6: Ask another question

```bash
python lab-files/g01/model_calls.py "Is there anything degraded right now?"
```

**You should see:**

```text
Tool call: get_inventory {'status': 'degraded'}
JSON from the model: {"question":"Is there anything degraded right now?","count":1,"resource_ids":["db-orders-replica"],"summary":"1 resource(s) match (status=degraded): db-orders-replica (database, prod, degraded, replica lag 340 seconds)."}
Checked by Pydantic: count=1 resource_ids=['db-orders-replica']
Model: local fake. Model calls: 2. Tokens in 316, out 62. Cost USD 0.000000
```

The local client fills the JSON from the tool result, because the fake model cannot write JSON. A real model writes it itself. The schema check is the same either way.

### Step 7 (optional): A free local model with Ollama

On a laptop with Ollama (see lab S0, **Optional extras**), the local client asks Ollama which tool to call:

```bash
# needs ollama
CLOUDOPS_MODEL=ollama python lab-files/g01/model_calls.py "Which VMs are running in prod?"
```

**You should see** a `Tool call:` line. A small model may pick other filters, for example only `environment: prod`. Run it three times and compare: that is why lab G10 measures models on a test set.

## Optional paid part: Gemini on Agent Platform in Singapore

The same program, with the client pointed at Gemini in `asia-southeast1`. Nothing is created in your project, so there is nothing to delete afterwards.

**Cost.** The model is `gemini-3.5-flash-lite`. On a regional endpoint such as Singapore, Agent Platform charges USD 0.33 for each 1 million input tokens and USD 2.75 for each 1 million output tokens (the "non-global" prices on the [Agent Platform generative AI pricing page](https://cloud.google.com/gemini-enterprise-agent-platform/generative-ai/pricing), checked December 2026). One run of this program is about 500 tokens in and 100 out: about USD 0.0004. All the paid parts of G01 together stay under USD 0.01.

**Why Singapore, not global.** Google's global endpoint is cheaper for some models, but it may process your request in any region and gives no data residency promise. This track uses the regional endpoint every time.

1. Log in and pick your project (from gcp-practicals labs 01 and 02). Then let Python use your login, and switch the API on:

   ```bash
   # real account only
   gcloud auth login
   gcloud config set project YOUR_PROJECT_ID
   gcloud auth application-default login
   gcloud services enable aiplatform.googleapis.com
   ```

   **You should see:** `Operation "operations/..." finished successfully.` (or nothing, if the API was already on).

2. Tell the SDK where to go:

   ```bash
   # real account only
   export GOOGLE_CLOUD_PROJECT=$(gcloud config get-value project)
   export GOOGLE_CLOUD_LOCATION=asia-southeast1
   export GOOGLE_GENAI_USE_VERTEXAI=TRUE
   ```

3. Run the program on Gemini:

   ```bash
   # real account only
   GCP_GENAI_MODE=agent-platform python lab-files/g01/model_calls.py "Which VMs are running in prod?"
   ```

   **You should see** the same three lines, now with `Model: gemini-3.5-flash-lite` and a cost such as `Cost USD 0.000420`. Gemini writes the JSON itself. Compare its `summary` with the local one.

4. Try a question the schema cannot hold well, and watch Pydantic still get a valid object:

   ```bash
   # real account only
   GCP_GENAI_MODE=agent-platform python lab-files/g01/model_calls.py "List every resource we have"
   ```

5. (Free, but not used by the tests.) Gemini through AI Studio uses an API key instead of a project. Make a key at [aistudio.google.com](https://aistudio.google.com), then:

   ```bash
   # real account only
   read -r -s -p "Gemini API key: " GEMINI_API_KEY && export GEMINI_API_KEY && echo
   GCP_GENAI_MODE=ai-studio python lab-files/g01/model_calls.py "Which VMs are running in prod?"
   unset GEMINI_API_KEY
   ```

   On the free tier Google may use your prompts to improve its products, and the limits are low. Use it for practice only, never with real data. The key is read from the environment and is never written to a file.

**Clean up the paid part.** Nothing was created. If you will not do more paid parts today, remove the local login that Python uses:

```bash
# real account only
gcloud auth application-default revoke --quiet
```

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `NotImplementedError: TODO 1: declare the get_inventory tool` | A gap is still open | Do step 4, or copy the solution: `cp gcp/G01-model-calls/solution/model_calls.py lab-files/g01/` |
| `ModuleNotFoundError: No module named 'gcp_labs'` | Step 1 was not finished, or the wrong environment is active | `. gcp/.venv/bin/activate`, then `pip install -e . -e gcp` |
| `ERROR: Could not find a version that satisfies the requirement google-adk==2.17.1` | Python is older than 3.11 | Use Python 3.11 or newer (lab S0, **If it goes wrong**) |
| `pydantic_core._pydantic_core.ValidationError: 1 validation error for InventoryAnswer` | The JSON does not match the schema (TODO 3 missing, or a real model left a field out) | Check TODO 3. With a real model, run it again: the schema makes this rare |
| `google.auth.exceptions.DefaultCredentialsError: Your default credentials were not found` | Paid part: Python has no login | Paid step 1: `gcloud auth application-default login` |
| `403 PERMISSION_DENIED ... aiplatform.googleapis.com ... has not been used in project` | Paid part: the API is off | `gcloud services enable aiplatform.googleapis.com`, wait a minute, run again |
| `404 NOT_FOUND ... Publisher Model ... was not found or your project does not have access to it` | Paid part: that model is not offered in your region, or was retired | Check the model list in the Agent Platform docs, then `export CLOUDOPS_GEMINI_MODEL=<a current model>` |
| `429 RESOURCE_EXHAUSTED` | Paid part: too many requests for your quota | Wait a minute and run again |

## Check

```bash
bash gcp/G01-model-calls/check.sh
```

**You should see:** `PASS: function calling picks get_inventory and the JSON answer passes the schema check`

## Clean up

```bash
bash gcp/G01-model-calls/cleanup.sh
```

**You should see:** `Deleted lab-files/g01`

Keep `gcp/.venv`: every lab of the track uses it.

## New words

- **Gemini Enterprise Agent Platform:** Google Cloud's AI platform, called Vertex AI until April 2026. It serves Gemini and other models, and runs agents.
- **Google Gen AI SDK (`google-genai`):** the Python package for Gemini. The same client talks to Agent Platform (`vertexai=True`) or to AI Studio (an API key).
- **Function declaration:** a tool's name, description and JSON schema, sent with the request. The model reads only this, never your code.
- **Function call / function response:** the model's request to run a tool, and the result your code sends back.
- **Structured output:** asking the model to answer in a fixed JSON shape (`response_mime_type` and `response_schema`).
- **Pydantic:** a Python library that checks data against a class with typed fields.
- **Regional endpoint:** an address that keeps the request in one region, here `asia-southeast1` (Singapore).

## What you learned

- That function calling and structured output are two different jobs: one picks a tool, one shapes the answer.
- How to keep your code the same while you swap a local client for Gemini.
- Why you check a model's JSON with a schema before you use it.
- What a model call costs in Singapore, and how to count it.

**Try it yourself:** add a field `environments: list[str]` to `InventoryAnswer`, fill it from the tool result in your own code, and print it. Then add a second tool declaration for `get_cost` in `inventory_tool()` and ask "What did compute cost in the last 7 days?".
