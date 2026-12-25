# Lab 19: Serverless deep dive

## What you will build

Four serverless tools, side by side, so you can pick the right one:

1. An **Azure Function with a queue trigger**: drop a message in a storage queue, and the function processes it and writes the result to a file.
2. **Durable Functions** (Python): an **orchestration** that runs three steps one after the other and remembers its progress.
3. A **Logic App** (Consumption): a workflow built from ready-made actions instead of code, started by a web request.
4. A **Container Apps job** with a **KEDA scale rule**: a container that starts by itself when messages wait in a queue.

## Before you start

- [ ] Labs 01 to 04, lab 08 (Azure Functions), lab 09 (Container Apps) and lab 18 (queues) are done.
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 90 minutes | Free tier. Functions **Flex Consumption** gives 250,000 calls and 100,000 GB-seconds a month free, always. Logic Apps **Consumption** gives 4,000 built-in actions a month free, always. Container Apps gives 180,000 vCPU-seconds, 360,000 GiB-seconds and 2 million requests a month free, always. The storage account holds a few small files and queue messages: less than one US cent. Log Analytics gives the first 5 GB of logs a month free. |

This lab has no optional paid part.

## Why this matters

"Serverless" means you hand Azure code or a workflow and it runs only when something happens. You do not pick servers or pay while idle. Architects choose by the shape of the work:

| Tool | Best for | You write |
| --- | --- | --- |
| **Functions** | Small pieces of code that react to an event (HTTP, queue, timer, blob) | Code |
| **Durable Functions** | Long, multi-step processes with state: chains, fan-out and fan-in, waiting for a person | Code, as an orchestration |
| **Logic Apps** | Joining services together (email, Teams, SAP, Salesforce, Azure) with hundreds of ready-made connectors | A workflow, in a designer or JSON |
| **Container Apps jobs** | Any program in a container that runs to the end: batch work, scheduled work, queue workers | A container image |

## Steps

### Step 1: Set up the shell

```bash
export LOCATION=southeastasia
export RG=practicals-lab19-rg
export SUB_ID=$(az account show --query id -o tsv)
export SHORT=$(echo "$SUB_ID" | tr -d '-' | cut -c1-8)
export STORAGE="practicals${SHORT}19"
export APP="practicals-${SHORT}-lab19"
export ME=$(az ad signed-in-user show --query id -o tsv)
mkdir -p lab-files
az group create --name "$RG" --location "$LOCATION" \
  --tags Project=azure-practicals Lab=19 -o none
echo "Function app: $APP  Storage: $STORAGE"
```

**You should see:** `Function app: practicals-1a2b3c4d-lab19  Storage: practicals1a2b3c4d19`

### Step 2: Read the function code

```bash
cat labs/19-serverless-deep-dive/app/function_app.py
cat labs/19-serverless-deep-dive/app/host.json
```

**You should see** four functions and the settings:

- `process_job` has two **bindings**: a **trigger** (`@app.queue_trigger`: run for every message in the queue `jobs`) and an **output binding** (`@app.blob_output`: whatever the function sets is saved as a file in `results`). The function itself has no storage code at all.
- `hello_sequence` is the **orchestrator**. Each `yield context.call_activity(...)` runs one **activity** (`say_hello`) and waits for its answer. Durable Functions saves the progress after each step in storage, so if the app restarts, it carries on where it stopped.
- `start_orchestration` is an HTTP function that starts an orchestration and returns addresses to check on it.
- In `host.json`, `"messageEncoding": "none"` lets the function read plain-text queue messages, the kind `az storage message put` sends.

### Step 3: Make the storage account, queues and containers

```bash
az storage account create --name "$STORAGE" --resource-group "$RG" --location "$LOCATION" \
  --sku Standard_LRS --kind StorageV2 --min-tls-version TLS1_2 --allow-blob-public-access false \
  --tags Project=azure-practicals Lab=19 -o none
export SA_ID=$(az storage account show --name "$STORAGE" --resource-group "$RG" --query id -o tsv)
az role assignment create --assignee "$ME" --role "Storage Blob Data Contributor" --scope "$SA_ID" -o none
az role assignment create --assignee "$ME" --role "Storage Queue Data Contributor" --scope "$SA_ID" -o none
echo "Waiting two minutes for the roles to take effect ..."
sleep 120
for q in jobs work; do
  az storage queue create --name "$q" --account-name "$STORAGE" --auth-mode login -o none
done
az storage container create --name results --account-name "$STORAGE" --auth-mode login -o none
az storage queue list --account-name "$STORAGE" --auth-mode login --query "[].name" -o tsv
```

**You should see**, after two minutes: `jobs` and `work`. The function uses `jobs`, and the container job (step 10) uses `work`.

### Step 4: Make the function app and deploy the code

This is the same as lab 08, steps 4, 5 and 7, with this lab's code.

```bash
az monitor log-analytics workspace create --resource-group "$RG" --name practicals-lab19-logs \
  --location "$LOCATION" --tags Project=azure-practicals Lab=19 -o none
az functionapp create --resource-group "$RG" --name "$APP" \
  --storage-account "$STORAGE" --flexconsumption-location "$LOCATION" \
  --runtime python --runtime-version 3.11 --instance-memory 512 \
  --workspace practicals-lab19-logs --tags Project=azure-practicals Lab=19 -o none
rm -rf lab-files/lab19-func lab-files/lab19-func.zip
cp -r labs/19-serverless-deep-dive/app lab-files/lab19-func
(cd lab-files/lab19-func && zip -qr ../lab19-func.zip . -x ".venv/*" "local.settings.json")
az functionapp deployment source config-zip --resource-group "$RG" --name "$APP" \
  --src lab-files/lab19-func.zip --build-remote true -o none
az functionapp function list --resource-group "$RG" --name "$APP" --query "[].name" -o tsv
```

**You should see**, after three to six minutes, the four functions (the names start with the app name):

```text
practicals-1a2b3c4d-lab19/hello_sequence
practicals-1a2b3c4d-lab19/process_job
practicals-1a2b3c4d-lab19/say_hello
practicals-1a2b3c4d-lab19/start_orchestration
```

### Step 5: Drop messages in the queue and see the results

```bash
for job in "resize photo 7" "send invoice 1001" "update stock"; do
  az storage message put --queue-name jobs --content "$job" --account-name "$STORAGE" --auth-mode login -o none
done
echo "Waiting for the function ..."
sleep 60
az storage blob list --container-name results --account-name "$STORAGE" --auth-mode login \
  --query "[].name" -o tsv
```

**You should see** three file names, one per message, such as `5f1c2a7e-....txt`. The first run can take a minute longer while the app starts from zero.

```bash
# real account only
for f in $(az storage blob list --container-name results --account-name "$STORAGE" --auth-mode login --query "[].name" -o tsv); do
  az storage blob download --container-name results --name "$f" --account-name "$STORAGE" \
    --auth-mode login --file /dev/stdout -o none; echo
done
```

**You should see:** `Processed: RESIZE PHOTO 7`, `Processed: SEND INVOICE 1001` and `Processed: UPDATE STOCK`, in any order.

If a function fails on a message five times, the Functions runtime moves the message to a queue named `jobs-poison`: the same idea as Service Bus's dead-letter queue in lab 18.

### Step 6: Run a Durable Functions orchestration

```bash
# real account only
export HOST=$(az functionapp show --resource-group "$RG" --name "$APP" --query defaultHostName -o tsv)
curl -s -X POST "https://$HOST/api/orchestrators/hello_sequence" > lab-files/lab19-start.json
python3 -c "import json; print(json.load(open('lab-files/lab19-start.json'))['id'])"
sleep 15
STATUS_URL=$(python3 -c "import json; print(json.load(open('lab-files/lab19-start.json'))['statusQueryGetUri'])")
curl -s "$STATUS_URL" | python3 -c "import json, sys; s = json.load(sys.stdin); print(s['runtimeStatus'], s['output'])"
```

**You should see** an **instance ID** (a long string of letters and numbers), then:

```text
Completed ['Hello, Singapore!', 'Hello, Chennai!', 'Hello, Kuala Lumpur!']
```

If you see `Running None`, wait a few seconds and run the last line again. Every orchestration has its own instance ID, and the status address works for as long as the history is kept, even after the app restarts.

The status address contains a key (`code=...`). Treat it like a password: anyone with it can read the orchestration's status.

### Step 7: Deploy a Logic App from a template

The workflow is in `labs/19-serverless-deep-dive/templates/logic-app.json`. Read the `definition` part: a **trigger** (`manual`, an HTTP request), and two **actions**: `Make_greeting` (a **Compose** action that builds a text with an expression) and `Answer` (a **Response** that sends it back). `runAfter` sets the order.

```bash
export LOGIC_ID=$(az deployment group create --resource-group "$RG" --name lab19-logic \
  --template-file labs/19-serverless-deep-dive/templates/logic-app.json \
  --query "properties.outputs.workflowId.value" -o tsv)
az resource show --ids "$LOGIC_ID" --query "{Workflow:name, State:properties.state}" -o table
```

**You should see:**

```text
Workflow               State
---------------------  -------
practicals-lab19-logic  Enabled
```

### Step 8: Call the Logic App

A Request trigger has a secret **callback URL**. You ask Azure for it with `az rest`, which calls the Azure management API directly.

```bash
export CALLBACK=$(az rest --method post \
  --url "https://management.azure.com${LOGIC_ID}/triggers/manual/listCallbackUrl?api-version=2019-05-01" \
  --query value -o tsv)
echo "Got a callback URL of ${#CALLBACK} characters"
```

**You should see:** `Got a callback URL of 250 characters` (about that). The URL contains a signature (`sig=...`), so it is not printed.

```bash
# real account only
curl -s -X POST -H "Content-Type: application/json" -d '{"name": "Asha"}' "$CALLBACK"; echo
```

**You should see:** `{"message":"Hello, Asha! This answer came from a Logic App.","runId":"08584..."}`

Every run is recorded, with the inputs and outputs of each action:

```bash
az rest --method get --url "https://management.azure.com${LOGIC_ID}/runs?api-version=2019-05-01" \
  --query "value[].{Run:name, Status:properties.status, Started:properties.startTime}" -o table
```

**You should see** one run with `Succeeded`. In the portal, open the Logic App, then **Run history**, and click the run to see each step.

### Step 9: Make a Container Apps environment

```bash
az provider register --namespace Microsoft.App --wait
az containerapp env create --resource-group "$RG" --name practicals-lab19-env --location "$LOCATION" \
  --logs-destination none --tags Project=azure-practicals Lab=19 \
  --query properties.provisioningState -o tsv
```

**You should see**, after two to four minutes: `Succeeded`

### Step 10: Make a job that a queue starts

**KEDA** (Kubernetes Event-driven Autoscaling) is the open-source engine under Container Apps that watches event sources. This job's **scale rule** says: every 30 seconds, look at the storage queue `work`; for each waiting message, start one **execution** of the job (at most 3 at a time). With an empty queue, nothing runs and nothing is billed.

KEDA needs to read the queue's length. Here it uses the storage account's **connection string**, kept as a job **secret** (Container Apps stores it encrypted and never shows it again). In real projects, give the job a managed identity instead.

```bash
export QUEUE_CONNECTION=$(az storage account show-connection-string --name "$STORAGE" \
  --resource-group "$RG" --query connectionString -o tsv)
az containerapp job create --resource-group "$RG" --name practicals-lab19-job \
  --environment practicals-lab19-env --trigger-type Event \
  --replica-timeout 120 --replica-retry-limit 0 --replica-completion-count 1 --parallelism 1 \
  --image mcr.microsoft.com/k8se/quickstart-jobs:latest --cpu 0.25 --memory 0.5Gi \
  --min-executions 0 --max-executions 3 --polling-interval 30 \
  --secrets "queue-connection=$QUEUE_CONNECTION" \
  --scale-rule-name work-queue --scale-rule-type azure-queue \
  --scale-rule-metadata "accountName=$STORAGE" "queueName=work" "queueLength=1" \
  --scale-rule-auth "connection=queue-connection" \
  --tags Project=azure-practicals Lab=19 -o none
az containerapp job show --resource-group "$RG" --name practicals-lab19-job \
  --query "{Job:name, Trigger:properties.configuration.triggerType, Rule:properties.configuration.eventTriggerConfig.scale.rules[0].type}" -o table
```

**You should see:**

```text
Job                   Trigger    Rule
--------------------  ---------  -----------
practicals-lab19-job  Event      azure-queue
```

### Step 11: Put a message in the queue and watch the job start

```bash
az storage message put --queue-name work --content "batch 1" --account-name "$STORAGE" --auth-mode login -o none
echo "Waiting for KEDA to notice ..."
sleep 90
az containerapp job execution list --resource-group "$RG" --name practicals-lab19-job \
  --query "[].{Execution:name, Status:properties.status, Started:properties.startTime}" -o table
```

**You should see** one or more executions, `Succeeded` or `Running`:

```text
Execution                     Status     Started
----------------------------  ---------  -------------------------
practicals-lab19-job-k2x8q1   Succeeded  2026-12-25T09:41:12+00:00
```

The sample image only prints a message and exits. It does not take the message off the queue, so KEDA keeps seeing one waiting message and starts a new execution every 30 seconds. A real worker would read and delete the message. Empty the queue now to stop it:

```bash
az storage message clear --queue-name work --account-name "$STORAGE" --auth-mode login -o none
echo "Queue emptied"
```

**You should see:** `Queue emptied`. Within a minute, no new executions start.

## Pick the right tool

| You need to... | Pick |
| --- | --- |
| Resize every photo that is uploaded | Function with a blob or Event Grid trigger |
| Charge, then ship, then email, and undo the charge if shipping fails | Durable Functions (or a Logic App) |
| Post to Teams when a ticket is created in another SaaS product | Logic App |
| Run a 20-minute nightly report written in any language | Container Apps job (Schedule trigger) |
| Work through a backlog of queue messages with a container you already have | Container Apps job (Event trigger) |
| Serve an HTTP API that must answer in milliseconds, always warm | Function with always-ready instances, or a Container App |

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `AuthorizationPermissionMismatch` in step 3 or 5 | Your data roles have not reached Storage yet | Wait two minutes and run the step again |
| Step 4 lists no functions | The remote build is still running, or failed | Wait two minutes and run the last line of step 4. If still empty, run the whole step again |
| Step 5 lists no files after two minutes | The function has not started, or cannot read the messages | Check step 4 listed `process_job`. Run `az storage queue list --account-name "$STORAGE" --auth-mode login -o table`: if `jobs-poison` exists, the messages failed |
| Step 6 shows `Failed` | An activity raised an error | Open the function app in the portal, then **Monitor**, to see the error |
| Step 6 shows `Not Found` or HTML | The app is still starting, or the route is wrong | Wait a minute. Use the exact address in step 6 |
| `InvalidTemplate` in step 7 | The template file was changed | Get it again with `git checkout labs/19-serverless-deep-dive/templates/logic-app.json` |
| Step 8 shows an empty callback URL | `LOGIC_ID` is empty (for example after Cloud Shell restarted) | Run step 1 and step 7 again |
| `MissingSubscriptionRegistration ... Microsoft.App` | Container Apps is not turned on | Run the first line of step 9 and wait |
| Step 11 lists no executions | KEDA has not looked yet, or the secret is wrong | Wait another minute. Check `az storage message peek --queue-name work --account-name "$STORAGE" --auth-mode login` shows the message |

## Check

```bash
bash labs/19-serverless-deep-dive/check.sh
```

**You should see:** `PASS: the function app has process_job and hello_sequence, the Logic App is Enabled, and the queue-triggered job has an azure-queue scale rule`

## Clean up

Deleting the group deletes the function app, its storage and logs, the Logic App, the Container Apps environment and the job.

```bash
bash labs/19-serverless-deep-dive/cleanup.sh
```

**You should see:** `Deleted resource group practicals-lab19-rg`

## New words

- **Trigger:** what starts a function or workflow: an HTTP call, a queue message, a timer.
- **Binding:** a ready-made connection to a service, declared on a function, so the code does not need its own storage or queue code.
- **Output binding:** a binding the function writes to, like a blob or a queue.
- **Poison queue:** where a queue-triggered function's messages go after five failed tries.
- **Durable Functions:** an extension of Azure Functions for long, multi-step processes with saved state.
- **Orchestration / orchestrator:** the process / the function that decides which steps run, in which order.
- **Activity:** one step of real work in an orchestration.
- **Instance ID:** the name of one run of an orchestration.
- **Logic App:** a workflow made of a trigger and actions, built in a designer or JSON.
- **Connector:** a ready-made Logic Apps action for a service, like Outlook or SQL.
- **Consumption plan (Logic Apps):** pay per action run, with 4,000 built-in actions free each month.
- **Callback URL:** the secret address that starts a Logic App's Request trigger.
- **Container Apps job:** a container that runs to the end, started by hand, on a schedule, or by events.
- **Execution:** one run of a Container Apps job.
- **KEDA:** the open-source engine that starts and scales containers from event sources like queues.
- **Scale rule:** tells KEDA which event source to watch and how much work one copy can take.

## What you learned

- Functions react to events, and bindings remove most of the plumbing code.
- Durable Functions keeps the state of long processes for you, step by step.
- Logic Apps join services with little or no code. Container Apps jobs run any container to the end, by hand, by schedule or by events.
- All four cost nothing while idle, which is the heart of serverless.

**Try it yourself:** change `hello_sequence` to **fan out**: start all three `say_hello` activities at once with `tasks = [context.call_activity("say_hello", c) for c in CITIES]` and then `results = yield context.task_all(tasks)`. Deploy again (step 4, last five lines) and run step 6.
