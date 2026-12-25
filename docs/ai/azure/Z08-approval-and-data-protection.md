# Lab Z08: Approval that waits for a person, and data protection

## What you will build

A change request that **waits** for a person's approval, for hours if needed, without a program running all that time. It is a **Durable Functions** orchestration: a Python generator that records a request, then waits for whichever comes first, an `Approval` event or a 24 hour timer.

```text
$ python3 lab-files/z08/approval.py start "Restart report-01, CPU high. Call me on +65 9123 4567."
  activity record_request: CR-0001 pending, reason stored as: Restart report-01, CPU high. Call me on <PHONE_NUMBER>.
Started instance c7a7722561d0
{ "runtime_status": "Running", "waiting_for": ["Approval", "timer"], ... }
$ python3 lab-files/z08/approval.py approve c7a7722561d0 --by bob
{ "runtime_status": "Completed", "output": {"id": "CR-0001", "status": "done (simulated)", "by": "bob"}, ... }
```

Two rules from lab S3 stay in force: only a person with the approver role may approve, and personal data is **redacted** with Presidio before anything is stored or logged. The free path runs the orchestrator in a small stand-in for the Durable Functions runtime. The optional paid part runs the same orchestrator in Azure Functions (Flex Consumption), and compares Presidio with **Azure Language PII detection**.

## Before you start

- [ ] Labs [Z01](Z01-model-calls.md) and [Z02](Z02-first-agent.md) are done.
- [ ] Shared lab [S3](../shared/S3-evals-tracing-guards.md) steps 8 and 10 (redaction, and the agent raises while a person approves).
- [ ] For the optional paid part: [azure-practicals](../../azure/index.md) labs 01 to 03 and the serverless (Azure Functions) lab.

## Time and cost

| Time | Cost |
| --- | --- |
| 40 minutes free part, 40 minutes paid part | USD 0 for the free part. Paid part: Functions Flex Consumption is USD 0 when idle and this lab stays inside its free monthly execution grant; the storage account costs a few cents; Azure Language F0 is USD 0 (Standard is USD 1 per 1,000 text records). Under USD 0.10 in total. |

## Steps

### Step 1: Set up the shell

```bash
. .venv/bin/activate
export CLOUDOPS_STATE_DIR=lab-files/z08/state
mkdir -p lab-files/z08
```

### Step 2: Copy the starter file

```bash
cp azure/Z08-approval-and-data-protection/start/approval.py lab-files/z08/approval.py
grep -n "TODO" lab-files/z08/approval.py || echo "No TODO left: the gaps are filled."
```

**You should see** `TODO 1` in `record_request` and `TODO 2` in `change_orchestrator`.

### Step 3: Read the orchestrator

Open `lab-files/z08/approval.py` and find `change_orchestrator`. Every `yield` hands a task to the runtime:

1. `call_activity("record_request", ...)`: an **activity** does real work (here, store the request).
2. `wait_for_external_event("Approval")`: a task that completes when someone sends that event.
3. `create_timer(...)`: a task that completes in 24 hours.
4. `task_any([...])`: completes when the first of them does.

Between two yields the orchestrator does not run at all. When something happens, the runtime runs the generator again **from the start**, replaying recorded results, until it reaches the next unfinished task. That is why an orchestrator must not read the clock or call the network itself: it uses `context.current_utc_datetime` and activities instead.

### Step 4: Fill gap 1, redact before you store

Replace the two `= None` lines under `# TODO 1` with:

```python
    clean_reason = redact(request["reason"])
    created = ChangeRequestStore().create(resource_id=request["resource_id"], action=request["action"],
                                          reason=clean_reason, environment=request.get("environment", "unknown"),
                                          requested_by=request.get("requested_by", "cloudops-assistant"))
```

### Step 5: Fill gap 2, wait for the first of two tasks

Replace the `winner = None` line under `# TODO 2` with:

```python
    winner = yield context.task_any([approval, deadline])
```

Stuck? Copy the finished file:

```bash
cp azure/Z08-approval-and-data-protection/solution/approval.py lab-files/z08/approval.py
```

### Step 6: Start a change request

```bash
python3 lab-files/z08/approval.py start "Restart report-01, CPU high. Call me on +65 9123 4567 or alice@example.com." | tee lab-files/z08/start.txt
ID=$(sed -n 's/^Started instance //p' lab-files/z08/start.txt)
echo "Instance: $ID"
```

**You should see:**

```text
  activity record_request: CR-0001 pending, reason stored as: Restart report-01, CPU high. Call me on <PHONE_NUMBER> or <EMAIL_ADDRESS>.
Started instance 3f9c2a1b7d4e
{
 "instance_id": "3f9c2a1b7d4e",
 "runtime_status": "Running",
 "output": null,
 "waiting_for": [
  "Approval",
  "timer"
 ]
}
Instance: 3f9c2a1b7d4e
```

Your instance ID is different. The script has ended, but the orchestration is still `Running`: its history is in `lab-files/z08/instances.json`, waiting for an event or the timer. Look at the stored request too: `cat lab-files/z08/state/change_requests.json`. The phone number and email are gone.

### Step 7: The agent tries to approve its own request

```bash
python3 lab-files/z08/approval.py approve "$ID" --by cloudops-assistant --kind agent
```

**You should see** `"runtime_status": "Completed"` with `"status": "blocked"` and `"reason": "CR-0001 not approved: only a person may approve a change request"`. The event arrived, but the shared policy (`check_tool_call` in `shared/cloudops_core/policy.py`) said no. A blocked request is closed, so a person has to raise a new one.

### Step 8: A person approves a new request

```bash
python3 lab-files/z08/approval.py start "Restart report-01, CPU high." | tee lab-files/z08/start2.txt
ID2=$(sed -n 's/^Started instance //p' lab-files/z08/start2.txt)
python3 lab-files/z08/approval.py approve "$ID2" --by bob
```

**You should see** the second instance end with `"status": "done (simulated)"` and `"by": "bob"`. In `change_requests.json`, `CR-0002` has `"approved_by": "bob"`.

### Step 9: Nobody answers in time

```bash
python3 lab-files/z08/approval.py start "Stop gpu-test-01." --resource gpu-test-01 --action stop | tee lab-files/z08/start3.txt
ID3=$(sed -n 's/^Started instance //p' lab-files/z08/start3.txt)
python3 lab-files/z08/approval.py wait "$ID3" --hours 25
```

**You should see** `"status": "expired"` and `"reason": "nobody approved it within 24 hours"`. `wait` only moves the stand-in's clock. In Azure the real timer fires.

### Step 10 (needs Functions Core Tools): The same orchestrator in a local Functions host

This step runs the real Durable Functions runtime on your machine. It needs [Azure Functions Core Tools](https://learn.microsoft.com/azure/azure-functions/functions-run-local) (`func`) and [Azurite](https://learn.microsoft.com/azure/storage/common/storage-use-azurite) (the local storage emulator, `npm install -g azurite`). The tests do not run it.

```bash
# needs func
mkdir -p lab-files/z08/app
cp azure/Z08-approval-and-data-protection/function-app/* lab-files/z08/app/
cp lab-files/z08/approval.py lab-files/z08/app/
cp -r shared/cloudops_core lab-files/z08/app/
cp lab-files/z08/app/local.settings.example.json lab-files/z08/app/local.settings.json
(azurite --silent --location lab-files/z08/azurite > lab-files/z08/azurite.log 2>&1 &)
cd lab-files/z08/app && func start
```

In a second terminal:

```bash
# needs func
curl -s -X POST http://localhost:7071/api/changes -H "Content-Type: application/json" \
  -d '{"resource_id": "report-01", "action": "restart", "reason": "CPU high, call +65 9123 4567"}'
```

**You should see** JSON with an `id` and a `statusQueryGetUri`. Send the approval with `curl -s -X POST http://localhost:7071/api/changes/<id>/approval -H "Content-Type: application/json" -d '{"approver": "bob", "role": "approver", "kind": "person", "approved": true}'`, then open the `statusQueryGetUri`: `runtimeStatus` is `Completed`. Stop `func` with Ctrl+C when you are done.

## Optional paid part: Durable Functions in Azure, and Azure Language PII

| What | Price in Southeast Asia (Azure retail price list, December 2026) |
| --- | --- |
| Functions Flex Consumption, on demand | USD 0 when idle; USD 0.000037 per GB second after the free 100,000 GB seconds, USD 0.000004 per 10 executions after the free 250,000 |
| Storage account (Standard LRS) for the Durable Functions history | a few cents a month |
| Azure Language, F0 | USD 0 (one free Language resource per subscription; Standard is USD 1 per 1,000 text records) |

### Step P1: Settings, storage and the function app

```bash
# real account only
. azure/lib/paid-env.sh
export STORAGE_NAME="agentlabsz08${AZ_SUFFIX}"
export FUNC_NAME="agentlabs-z08-${AZ_SUFFIX}"
az group create --name "$AZ_RG" --location "$AZ_LOCATION" --tags course=ai-agent-labs track=azure lab=z08
az storage account create --name "$STORAGE_NAME" --resource-group "$AZ_RG" --location "$AZ_LOCATION" \
  --sku Standard_LRS --allow-blob-public-access false --tags course=ai-agent-labs track=azure lab=z08
az functionapp create --name "$FUNC_NAME" --resource-group "$AZ_RG" --storage-account "$STORAGE_NAME" \
  --flexconsumption-location "$AZ_LOCATION" --runtime python --runtime-version 3.12 \
  --disable-app-insights true --tags course=ai-agent-labs track=azure lab=z08
az resource tag --tags course=ai-agent-labs track=azure lab=z08 \
  --ids "$(az functionapp show --name "$FUNC_NAME" --resource-group "$AZ_RG" --query serverFarmId -o tsv)"
az functionapp config appsettings set --name "$FUNC_NAME" --resource-group "$AZ_RG" \
  --settings CLOUDOPS_STATE_DIR=/tmp/agentlabs-z08-state CLOUDOPS_REDACT_BACKEND=regex
```

**You should see** JSON for each command. The `az resource tag` line tags the Flex Consumption plan that `functionapp create` made, so the clean-up kit finds it.

### Step P2: Build and deploy the app

```bash
# real account only
rm -rf lab-files/z08/app lab-files/z08/app.zip
mkdir -p lab-files/z08/app
cp azure/Z08-approval-and-data-protection/function-app/function_app.py \
  azure/Z08-approval-and-data-protection/function-app/host.json \
  azure/Z08-approval-and-data-protection/function-app/requirements.txt lab-files/z08/app/
cp lab-files/z08/approval.py lab-files/z08/app/
cp -r shared/cloudops_core lab-files/z08/app/
(cd lab-files/z08/app && zip -qr ../app.zip .)
az functionapp deployment source config-zip --name "$FUNC_NAME" --resource-group "$AZ_RG" \
  --src lab-files/z08/app.zip --build-remote true
```

**You should see** the deployment end with `"status": 4` or a `Deployment was successful` line. The remote build installs `requirements.txt` in Azure.

### Step P3: Start a change and approve it

```bash
# real account only
HOST=$(az functionapp show --name "$FUNC_NAME" --resource-group "$AZ_RG" --query defaultHostName -o tsv)
KEY=$(az functionapp keys list --name "$FUNC_NAME" --resource-group "$AZ_RG" --query functionKeys.default -o tsv)
curl -s -X POST "https://$HOST/api/changes?code=$KEY" -H "Content-Type: application/json" \
  -d '{"resource_id": "report-01", "action": "restart", "reason": "CPU high, call +65 9123 4567"}' | tee lab-files/z08/azure-start.json
```

**You should see** JSON with `id`, `statusQueryGetUri` and `sendEventPostUri`. Then approve it and read the status:

```bash
# real account only
ID=$(python3 -c "import json; print(json.load(open('lab-files/z08/azure-start.json'))['id'])")
curl -s -X POST "https://$HOST/api/changes/$ID/approval?code=$KEY" -H "Content-Type: application/json" \
  -d '{"approver": "bob", "role": "approver", "kind": "person", "approved": true}'
curl -s "$(python3 -c "import json; print(json.load(open('lab-files/z08/azure-start.json'))['statusQueryGetUri'])")"
```

**You should see** `Approval event sent.`, then a status with `"runtimeStatus": "Completed"` and `"output": {"id": "CR-0001", "status": "done (simulated)", "by": "bob"}`. The orchestration waited in Azure Storage, not in a running program.

### Step P4: Azure Language PII next to Presidio

```bash
# real account only
az cognitiveservices account create --name "agentlabs-lang-${AZ_SUFFIX}" --resource-group "$AZ_RG" \
  --kind TextAnalytics --sku F0 --location "$AZ_LOCATION" --yes --tags course=ai-agent-labs track=azure lab=z08
LANGUAGE_ENDPOINT=$(az cognitiveservices account show --name "agentlabs-lang-${AZ_SUFFIX}" --resource-group "$AZ_RG" \
  --query properties.endpoint -o tsv)
LANGUAGE_KEY=$(az cognitiveservices account keys list --name "agentlabs-lang-${AZ_SUFFIX}" --resource-group "$AZ_RG" \
  --query key1 -o tsv)
export LANGUAGE_ENDPOINT LANGUAGE_KEY
cp azure/Z08-approval-and-data-protection/solution/pii_language.py lab-files/z08/pii_language.py
python3 lab-files/z08/pii_language.py
```

**You should see** two redacted lines and the list of what Azure Language found, for example:

```text
Presidio:         Restart report-01. Ask Alice Tan, <EMAIL_ADDRESS>, <PHONE_NUMBER>, card <CREDIT_CARD>.
Azure Language:   Restart report-01. Ask *********, *********************, ****************, card *******************.
Found:            Person: Alice Tan; Email: alice.tan@example.com; PhoneNumber: +65 9123 4567; CreditCardNumber: 4111 1111 1111 1111
```

Azure Language also found the person's name. Presidio finds names only with a spaCy model (lab S3, step 8). If you already have a free Language resource, `F0` fails: use `--sku S`, which costs USD 1 per 1,000 text records.

### Step P5: Clean up

```bash
# real account only
bash azure/cleanup-track.sh --lab z08 --yes
```

**You should see** `PASS: nothing from the Azure track (lab z08) is left`. The Language resource is soft-deleted first, and the kit purges it so the name is free again.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `TypeError: 'NoneType' object is not subscriptable` in `record_request` | Gap 1 is empty | Do step 4 |
| The instance is `Completed` at once with `expired` | Gap 2 is empty, so `winner` is `None` and the code fell through | Do step 5 |
| `KeyError: '3f9c...'` | That instance ID is not in `lab-files/z08/instances.json` | Use the ID from your own `start` line; check `$ID` is set in this shell |
| `"status": "blocked"` when bob approves | `--role` was not `approver`, or bob raised the request himself | Use `--by bob --role approver` |
| `func: command not found` in step 10 | Functions Core Tools is not installed | Install it, or skip step 10: it is optional |
| `(SubscriptionIsOverQuotaForSku) ... flexconsumption` | Flex Consumption has no room in the region now | `export AZ_LOCATION=eastasia` and redo step P1 |
| `401 Unauthorized` from curl in step P3 | The function key is missing or wrong | Run the `KEY=...` line again |
| `(InvalidSubscriptionCapacity) ... F0` in step P4 | You already have a free Language resource | Use `--sku S` |

## Check

```bash
bash azure/Z08-approval-and-data-protection/check.sh
```

**You should see:** `PASS: changes wait for a person, agents cannot approve, timeouts expire, and PII is redacted`

## Clean up

```bash
bash azure/Z08-approval-and-data-protection/cleanup.sh
```

**You should see:** `Deleted lab-files/z08`. It also stops Azurite if step 10 started it.

## New words

- **Durable Functions:** an Azure Functions extension for long-running, stateful workflows written as code.
- **Orchestrator:** the generator that decides the steps. It is replayed from its history, so it must be deterministic.
- **Activity:** a normal function the orchestrator calls to do real work.
- **External event:** a message sent to a waiting orchestration, here the approval.
- **Durable timer:** a timer that survives restarts; with `task_any` it gives a deadline.
- **Human in the loop:** a step where a person, not the agent, makes the decision.
- **PII (personal data):** data about a person, like a name, email, phone or card number.
- **Flex Consumption:** a Functions hosting plan billed per execution and memory, with no cost when idle.

## What you learned

- How to make an agent's change wait for a person without keeping a program running.
- How to give a wait a deadline, and what happens when it passes.
- That the approval rule is checked when the event arrives, not trusted from the event.
- How Presidio and Azure Language redact personal data, and what each finds.

**Try it yourself:** add a second approval for changes in `prod`: wait for two `Approval` events from two different people before `apply_decision`. Hint: call `wait_for_external_event` twice and check the two `approver` names differ.
