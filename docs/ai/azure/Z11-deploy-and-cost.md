# Lab Z11: Deploy the agent and know what it costs

## What you will build

The CloudOps agent behind a web server that speaks the **Responses protocol**, the same one a Foundry hosted agent speaks. Any OpenAI client can call it. Then a cost estimate that compares two ways to run it in Azure: **Azure Container Apps** and a **Foundry hosted agent**.

```text
$ python3 lab-files/z11/smoke_test.py http://127.0.0.1:8088
ok   Which VMs are running in prod?
     2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).
...
3 requests, 0 failed. Latency p50 0.01s, max 0.10s. Tokens in 3049, out 169.

$ python3 lab-files/z11/cost_estimate.py
9000 requests a month, Southeast Asia prices in USD
                                Container Apps  Hosted agent
  model tokens + registry                12.56         12.56
  compute                                 0.00         11.62
  total per month                        12.56         24.18
Cheaper for this load: Container Apps
```

The free part runs on your machine, on the fake model. The container and the Terraform files are checked locally if you have Docker and Terraform. The optional paid part deploys the same container to Container Apps with Terraform (a managed identity, logs and a budget alert), then runs it once as a Foundry hosted agent, and deletes everything.

## Before you start

- [ ] Labs [Z01](Z01-model-calls.md) and [Z02](Z02-first-agent.md) are done. Lab [Z09](Z09-identity.md) explains the managed identity this lab gives the agent.
- [ ] For steps 6 and 7 (optional, free): Docker, and Terraform 1.6 or newer. [azure-practicals](../../azure/index.md) has labs on containers and on Terraform.
- [ ] For the optional paid part: the Foundry project and model from Z01's paid part, and [azure-practicals](../../azure/index.md) labs 01 to 03 (subscription and budget alert, Azure CLI, identity and roles).

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes free part, 60 minutes paid part | USD 0 for the free part. Paid part: under USD 0.30 if you delete it the same day. Container Registry Basic is USD 0.1666 a day; Container Apps stays inside its free monthly grant; the hosted agent costs about USD 0.074 an hour per session while it runs (0.5 vCPU and 1 GiB); model tokens are less than USD 0.01. |

## Steps

### Step 1: Set up the shell and copy the files

```bash
. .venv/bin/activate
export CLOUDOPS_MODEL=fake
mkdir -p lab-files/z11
cp azure/Z11-deploy-and-cost/start/serve.py lab-files/z11/serve.py
cp azure/Z11-deploy-and-cost/start/cost_estimate.py lab-files/z11/cost_estimate.py
cp azure/Z11-deploy-and-cost/solution/smoke_test.py lab-files/z11/smoke_test.py
grep -n "TODO" lab-files/z11/serve.py lab-files/z11/cost_estimate.py || echo "No TODO left: the gaps are filled."
```

**You should see** `TODO 1` and `TODO 2` in `serve.py`, and `TODO 1` and `TODO 2` in `cost_estimate.py`.

`smoke_test.py` has no gaps. It is the client: it calls the server with the openai package, the way a user's app would.

### Step 2: Fill gap 1 in serve.py, the readiness check

A platform that runs containers asks "are you ready?" before it sends traffic. Container Apps and Foundry hosted agents both call `GET /readiness`. Replace the `pass` under `# TODO 1` in `do_GET` with:

```python
            if self.path == "/readiness":
                self.send_json(200, {"status": "ready"})
                return
```

### Step 3: Fill gap 2 in serve.py, the Responses object

The server wraps the agent's answer in the same JSON shape the Responses API returns, so any OpenAI client can read `output_text` and `usage`. Replace the `pass` under `# TODO 2` in `to_response` with:

```python
    return {
        "id": f"resp_{uuid.uuid4().hex[:24]}",
        "object": "response",
        "created_at": int(time.time()),
        "status": "completed",
        "model": model,
        "output": [{
            "type": "message", "id": f"msg_{uuid.uuid4().hex[:24]}", "role": "assistant", "status": "completed",
            "content": [{"type": "output_text", "text": text, "annotations": []}],
        }],
        "usage": {"input_tokens": tokens_in, "output_tokens": tokens_out, "total_tokens": tokens_in + tokens_out},
    }
```

Stuck? Copy the finished file:

```bash
cp azure/Z11-deploy-and-cost/solution/serve.py lab-files/z11/serve.py
```

### Step 4: Start the server and smoke test it

The server runs in the background and writes its log to `lab-files/z11/serve.log`. `cloudops wait-for` (from lab S2) waits until it answers.

```bash
nohup python3 lab-files/z11/serve.py --port 8088 > lab-files/z11/serve.log 2>&1 &
cloudops wait-for http://127.0.0.1:8088/readiness
python3 lab-files/z11/smoke_test.py http://127.0.0.1:8088
```

**You should see** `Up: http://127.0.0.1:8088/readiness`, then three `ok` lines with the web-01 answer, the compute cost USD 246.89 and the disk-full runbook, and `3 requests, 0 failed.` Your latency and token numbers differ a little.

### Step 5: Look at one raw response, the log and the stats

```bash
curl -s http://127.0.0.1:8088/responses -H "content-type: application/json" \
  -d '{"input": "Which VMs are running in prod?"}' | python3 -m json.tool > lab-files/z11/one-response.json
head -12 lab-files/z11/one-response.json
python3 lab-files/z11/smoke_test.py http://127.0.0.1:8088 --count 20 | tail -1
tail -2 lab-files/z11/serve.log
curl -s http://127.0.0.1:8088/stats; echo
```

**You should see:**

```text
{
    "id": "resp_2c172a2f887847e39f8e3bf7",
    "object": "response",
    "created_at": 1798211968,
    "status": "completed",
    "model": "fake-cloudops-1",
    "output": [
...
20 requests, 0 failed. Latency p50 0.01s, max 0.09s. Tokens in 20118, out 1095.
{"event": "response", "seconds": 0.008, "tokens_in": 885, "tokens_out": 32}
{"event": "response", "seconds": 0.011, "tokens_in": 939, "tokens_out": 49}
{"requests": 24, "tokens_in": 24106, "tokens_out": 1313, "model_usd": 0.011743, "avg_tokens_in": 1004, "avg_tokens_out": 55, "avg_seconds": 0.005}
```

Each request writes one JSON log line. In Azure, those lines land in Log Analytics, where you can search them. `/stats` also saves `lab-files/z11/stats.json`: the measured tokens per request, which step 9 uses.

### Step 6 (optional): Build and run the container

The image in `azure/Z11-deploy-and-cost/app/` runs the same agent with **ResponsesHostServer**, the Responses server from Agent Framework's Foundry hosting package (`agent-framework-foundry-hosting-responses`). It goes only into the container, because it needs a different OpenTelemetry version than the course venv. The build folder holds only what the image needs:

```bash
# needs docker
rm -rf lab-files/z11/build && mkdir -p lab-files/z11/build/azure
cp -r pyproject.toml shared azure/Z11-deploy-and-cost/app lab-files/z11/build/
cp -r azure/pyproject.toml azure/zlabs lab-files/z11/build/azure/
docker build -t cloudops-agent:z11 -f lab-files/z11/build/app/Dockerfile lab-files/z11/build
docker run -d --rm --name agentlabs-z11 -p 8089:8088 cloudops-agent:z11
cloudops wait-for http://127.0.0.1:8089/readiness
python3 lab-files/z11/smoke_test.py http://127.0.0.1:8089
docker stop agentlabs-z11
```

**You should see** the build end with `naming to docker.io/library/cloudops-agent:z11`, then the same three `ok` lines from the container on port 8089. The image runs as a normal user, not root, and the fake model is its default, so it costs nothing to try.

### Step 7 (optional): Check the Terraform files

`azure/Z11-deploy-and-cost/terraform/` describes the paid part: a resource group, a Log Analytics workspace, a container registry, a user-assigned managed identity with two roles (AcrPull on the registry, Reader on the resource group), a Container Apps environment and app that scales to zero, and a budget with three alerts. Every resource carries the tags `course=ai-agent-labs track=azure lab=z11`. Check it without an Azure account:

```bash
# needs terraform
rm -rf lab-files/z11/terraform && cp -r azure/Z11-deploy-and-cost/terraform lab-files/z11/terraform
terraform -chdir=lab-files/z11/terraform init -backend=false -input=false > /dev/null
terraform -chdir=lab-files/z11/terraform validate
terraform -chdir=lab-files/z11/terraform fmt -check && echo "Formatting is clean"
```

**You should see** `Success! The configuration is valid.` and `Formatting is clean`. Open `main.tf` and find `min_replicas = 0`: that one line is what makes an idle agent cost nothing.

### Step 8: Fill the two gaps in cost_estimate.py

Container Apps bills per second while a replica runs. After the last request of a burst, the replica waits for the **cooldown period** (300 seconds by default), then scales to zero. Replace the two `None` lines under `# TODO 1` with:

```python
    active_s = min(requests * seconds_per_request, month_s)
    idle_s = min(bursts * cooldown_s, month_s - active_s)
```

A hosted agent bills per hour for each session's sandbox while it works, and then for the **idle timeout** (15 minutes by default). Replace the `None` line under `# TODO 2` with:

```python
    hours = sessions * (seconds_per_session + idle_timeout_min * 60) / 3600
```

Stuck? Copy the finished file:

```bash
cp azure/Z11-deploy-and-cost/solution/cost_estimate.py lab-files/z11/cost_estimate.py
```

### Step 9: Compare the two ways to run it

```bash
python3 lab-files/z11/cost_estimate.py
python3 lab-files/z11/cost_estimate.py --stats lab-files/z11/stats.json --requests-per-day 2000 --bursts-per-day 200
```

**You should see** the table at the top of this page for the default load (300 requests a day in 20 bursts), and then, with your measured tokens:

```text
Using measured tokens per request: in 1004, out 55
60000 requests a month, Southeast Asia prices in USD
                                Container Apps  Hosted agent
  model tokens + registry                34.37         34.37
  compute                                11.93        114.39
  total per month                        46.30        148.76
Cheaper for this load: Container Apps
```

At this load Container Apps uses up its free grant and starts to bill, and the hosted agent pays for 200 sessions a day, each with 15 idle minutes. Try `--idle-timeout 2` and see how much of the hosted agent's bill was idle time. The hosted agent is not about price: it gives each session its own isolated sandbox, its own Entra agent identity and Foundry's tracing with no work from you.

### Step 10 (optional): A real model behind the same server

```bash
# needs ollama
pkill -f "lab-files/z11/serve.py" || true
CLOUDOPS_MODEL=ollama nohup python3 lab-files/z11/serve.py --port 8088 > lab-files/z11/serve.log 2>&1 &
cloudops wait-for http://127.0.0.1:8088/readiness
python3 lab-files/z11/smoke_test.py http://127.0.0.1:8088 || echo "exit code $?"
```

**You should see** answers in the local model's own words, and much higher latency than the fake model. A small local model may miss a fact, and the smoke test says which one.

## Optional paid part: Container Apps with Terraform, then a Foundry hosted agent

| What | Price in Southeast Asia (Azure retail price list, December 2026) |
| --- | --- |
| Container Apps, consumption | USD 0.000034 per vCPU second and USD 0.000004 per GiB second while active; USD 0.000004 each while idle; USD 0.40 per million requests. Free every month: 180,000 vCPU seconds, 360,000 GiB seconds, 2 million requests. USD 0 at zero replicas. |
| Container Registry, Basic | USD 0.1666 a day |
| Log Analytics | first 5 GB a month free, then USD 2.99 per GB |
| Foundry hosted agent | USD 0.11928 per vCPU hour and USD 0.01416 per GiB hour of session sandbox time. 0.5 vCPU and 1 GiB is about USD 0.074 an hour. |
| gpt-4.1-mini, Global Standard | USD 0.40 per 1 million input tokens, USD 1.60 per 1 million output tokens |
| Budget and alerts | USD 0 |

Do not turn on **planned maintenance** for the Container Apps environment: it bills USD 0.10 an hour, even when idle.

### Step P1: Settings

You need the Foundry project from lab Z01 and the role IDs this part uses. `ARM_SUBSCRIPTION_ID` tells Terraform's azurerm provider which subscription to use.

```bash
# real account only
. .venv/bin/activate
. azure/lib/paid-env.sh
ARM_SUBSCRIPTION_ID=$(az account show --query id -o tsv)
export ARM_SUBSCRIPTION_ID
FOUNDRY_PROJECT_ENDPOINT=$(az cognitiveservices account project show --name "$FOUNDRY_NAME" \
  --resource-group "$AZ_RG" --project-name "$FOUNDRY_PROJECT_NAME" \
  --query 'properties.endpoints."AI Foundry API"' -o tsv)
FOUNDRY_ID=$(az cognitiveservices account show --name "$FOUNDRY_NAME" --resource-group "$AZ_RG" --query id -o tsv)
FOUNDRY_USER_ROLE=$(az role definition list --query "[?roleName=='Foundry User' || roleName=='Azure AI User'].name | [0]" -o tsv)
export FOUNDRY_PROJECT_ENDPOINT FOUNDRY_ID FOUNDRY_USER_ROLE
echo "$FOUNDRY_PROJECT_ENDPOINT"
```

**You should see** the region line from `paid-env.sh`, then your project endpoint, like `https://agentlabs-1a2b3c.services.ai.azure.com/api/projects/cloudops`.

### Step P2: Create the platform with Terraform

The first apply runs a small public placeholder image, so you can check the platform before your own image exists. The budget's alerts go to your email address; if your account has no `mail` value, write your address in place of the `$(...)`.

```bash
# real account only
mkdir -p lab-files/z11 && rm -rf lab-files/z11/terraform
cp -r azure/Z11-deploy-and-cost/terraform lab-files/z11/terraform
cat > lab-files/z11/terraform/terraform.tfvars <<EOF
suffix            = "$AZ_SUFFIX"
budget_email      = "$(az ad signed-in-user show --query mail -o tsv)"
budget_start_date = "$(date -u +%Y-%m-01T00:00:00Z)"
EOF
terraform -chdir=lab-files/z11/terraform init -input=false
terraform -chdir=lab-files/z11/terraform plan -out=tfplan
terraform -chdir=lab-files/z11/terraform apply tfplan
```

**You should see** `Plan: 9 to add, 0 to change, 0 to destroy.`, then after 3 to 5 minutes `Apply complete! Resources: 9 added` and the outputs `agent_url`, `registry`, `agent_principal_id` and `resource_group`. Open the `agent_url` in a browser: the placeholder page shows. The state file `lab-files/z11/terraform/terraform.tfstate` is how Terraform deletes it all later, so keep it until step P7.

### Step P3: Build the agent image in Azure and switch the app to it

`az acr build` builds in the registry, so you do not need Docker. Then the agent's managed identity gets the **Foundry User** role on your Foundry resource, so it can call the model with no keys. Terraform reads `agent.auto.tfvars` by itself, and the second apply changes only the container app.

```bash
# real account only
rm -rf lab-files/z11/build && mkdir -p lab-files/z11/build/azure
cp -r pyproject.toml shared azure/Z11-deploy-and-cost/app lab-files/z11/build/
cp -r azure/pyproject.toml azure/zlabs lab-files/z11/build/azure/
ACR_NAME=$(terraform -chdir=lab-files/z11/terraform output -raw registry)
AGENT_PRINCIPAL=$(terraform -chdir=lab-files/z11/terraform output -raw agent_principal_id)
export ACR_NAME AGENT_PRINCIPAL
az acr build --registry "$ACR_NAME" --image cloudops-agent:z11 --file lab-files/z11/build/app/Dockerfile \
  lab-files/z11/build
az role assignment create --assignee-object-id "$AGENT_PRINCIPAL" --assignee-principal-type ServicePrincipal \
  --role "$FOUNDRY_USER_ROLE" --scope "$FOUNDRY_ID"
cat > lab-files/z11/terraform/agent.auto.tfvars <<EOF
image                    = "$ACR_NAME.azurecr.io/cloudops-agent:z11"
target_port              = 8088
foundry_project_endpoint = "$FOUNDRY_PROJECT_ENDPOINT"
foundry_model            = "$FOUNDRY_MODEL"
EOF
terraform -chdir=lab-files/z11/terraform apply
```

**You should see** the build log end with `Run ID: ... was successful`, a JSON role assignment, then `Plan: 0 to add, 1 to change, 0 to destroy.` Type `yes`. Role assignments can take up to 5 minutes to work, so wait a few minutes before the next step.

### Step P4: Smoke test the deployed agent, and read its logs

```bash
# real account only
AGENT_URL=$(terraform -chdir=lab-files/z11/terraform output -raw agent_url)
python3 lab-files/z11/smoke_test.py "$AGENT_URL" --count 20
az containerapp logs show --name cloudops-agent --resource-group rg-agentlabs-z11 --tail 5
az containerapp replica list --name cloudops-agent --resource-group rg-agentlabs-z11 -o table
```

**You should see** three `ok` lines with answers from gpt-4.1-mini, and `20 requests, 0 failed.` with real latency (the first request can take 20 seconds while a replica starts from zero). The logs show the server's lines, and the replica list shows one replica. Run the replica list again after 6 minutes: it is empty, because the app scaled to zero and costs nothing.

### Step P5: Use your real numbers in the estimate

The smoke test printed the real tokens in and out for 20 requests. Divide each by 20 and put them in the estimate:

```bash
# real account only
python3 lab-files/z11/cost_estimate.py --tokens-in 1200 --tokens-out 80
az consumption budget show --budget-name agentlabs-z11-budget --resource-group rg-agentlabs-z11 \
  --query "{amount: amount, spent: currentSpend.amount}" -o table
```

**You should see** the cost table with your token numbers, and the budget with `Amount 10` and what has been spent so far. Cost data lags by up to a day, so `Spent` is often 0 on the first day.

### Step P6: Run the same image as a Foundry hosted agent

The Foundry project pulls the image with its own managed identity, so that identity needs **AcrPull** on the registry. You need the **Foundry Project Manager** role on the project to deploy a hosted agent. Both roles had the old name Azure AI ... before the rename, so the commands look them up by either name.

```bash
# real account only
PROJECT_ID=$(az cognitiveservices account project show --name "$FOUNDRY_NAME" --resource-group "$AZ_RG" \
  --project-name "$FOUNDRY_PROJECT_NAME" --query id -o tsv)
PROJECT_PRINCIPAL=$(az cognitiveservices account project show --name "$FOUNDRY_NAME" --resource-group "$AZ_RG" \
  --project-name "$FOUNDRY_PROJECT_NAME" --query identity.principalId -o tsv)
ACR_ID=$(az acr show --name "$ACR_NAME" --query id -o tsv)
az role assignment create --assignee-object-id "$PROJECT_PRINCIPAL" --assignee-principal-type ServicePrincipal \
  --role AcrPull --scope "$ACR_ID"
PM_ROLE=$(az role definition list \
  --query "[?roleName=='Foundry Project Manager' || roleName=='Azure AI Project Manager'].name | [0]" -o tsv)
az role assignment create --assignee "$(az ad signed-in-user show --query id -o tsv)" --role "$PM_ROLE" \
  --scope "$PROJECT_ID"
cp azure/Z11-deploy-and-cost/solution/deploy_hosted.py lab-files/z11/deploy_hosted.py
python3 lab-files/z11/deploy_hosted.py --image "$ACR_NAME.azurecr.io/cloudops-agent:z11"
```

**You should see** `Created hosted agent cloudops-z11 version 1`, a few `status` lines until it is active (about 5 minutes), the principal ID of its own Entra agent identity, two questions with answers, seconds and tokens, and then `Deleted hosted agent cloudops-z11 version 1.` The script sets the idle timeout to 5 minutes and deletes the version at the end, even if a step fails, so the session compute stops. If it stopped before that line, run `python3 lab-files/z11/deploy_hosted.py --delete`.

### Step P7: Delete everything

First remove the agent's role on the Foundry resource (it is outside the lab's resource group), then destroy what Terraform made, then let the clean-up kit check that nothing tagged `lab=z11` is left.

```bash
# real account only
az role assignment delete --assignee "$AGENT_PRINCIPAL" --role "$FOUNDRY_USER_ROLE" --scope "$FOUNDRY_ID"
terraform -chdir=lab-files/z11/terraform destroy
bash azure/cleanup-track.sh --lab z11 --yes
```

**You should see** `Destroy complete! Resources: 9 destroyed.` after you type `yes`, then `PASS: nothing from the Azure track (lab z11) is left` after you type your subscription ID. Keep the Foundry project if you go on with the course; `bash azure/cleanup-track.sh --yes` deletes the whole track, Foundry included.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `FAIL: http://127.0.0.1:8088/readiness did not answer 200. Is the server running?` in step 4 | Gap 1 is empty, so `/readiness` answers 404 | Do step 2, then run `pkill -f lab-files/z11/serve.py` and step 4 again |
| `openai.APIStatusError` or `'NoneType' object has no attribute` in the smoke test | Gap 2 is empty, so the server sends no Responses object | Do step 3, then restart the server as above |
| `OSError: [Errno 98] Address already in use` in `serve.log`, and your change makes no difference | The server from an earlier run still holds port 8088, and it answers with the old code | `pkill -f lab-files/z11/serve.py`, then step 4 again |
| `TypeError: unsupported operand type(s) for *: 'NoneType' and 'float'` in step 9 | A gap in `cost_estimate.py` is still empty | Do step 8 |
| `Error: Failed to query available provider packages` in step 7 | Terraform could not reach its registry | Check your network, then run the `init` line again |
| `Error: subscription ID could not be determined` in step P2 | `ARM_SUBSCRIPTION_ID` is not set in this shell | Do step P1 again in the same shell |
| `MissingSubscriptionRegistration` for `Microsoft.App` | The Container Apps provider is not registered in your subscription | `az provider register --namespace Microsoft.App --wait`, then apply again |
| The smoke test in P4 fails with `401` or `PermissionDenied` in the logs | The identity's Foundry User role has not reached the service yet | Wait 5 minutes and run step P4 again |
| `status failed` in step P6 | The project cannot pull the image | Check the AcrPull assignment in step P6, and that `az acr repository list --name "$ACR_NAME"` shows `cloudops-agent` |

## Check

```bash
bash azure/Z11-deploy-and-cost/check.sh
```

**You should see:** `PASS: the server answers the Responses protocol, the smoke test passes, and the estimate prices both ways to run it`

## Clean up

```bash
bash azure/Z11-deploy-and-cost/cleanup.sh
```

**You should see** `Stopped the lab's server (port 8088) and container, if they were running` and `Deleted lab-files/z11`. If Terraform's state still lists resources, the script keeps `lab-files/z11/terraform` and tells you to run step P7 first, because without the state Terraform cannot delete what it made.

## New words

- **Responses protocol:** the request and answer shape of the Responses API (`POST /responses`, `output_text`, `usage`). Foundry hosted agents and this lab's server speak it.
- **Readiness check:** a request a platform sends to a container to ask if it can take traffic.
- **Smoke test:** a few quick requests after a deploy, to see that the basics work before anything else.
- **Azure Container Apps:** Azure's service that runs containers and scales them, down to zero.
- **Scale to zero / cooldown period:** with min replicas 0, the app stops all replicas after the cooldown with no requests, and costs nothing until the next request.
- **Foundry hosted agent:** your own container, run by Foundry Agent Service, with its own endpoint, Entra agent identity and a sandbox per session.
- **Idle timeout:** how long a hosted agent session's sandbox stays up after its last request. You pay for it.
- **Terraform state:** the file where Terraform records what it made, so it can change or delete it later.
- **Budget alert:** an email from Azure Cost Management when spending passes a percentage of a monthly amount.

## What you learned

- How to put an agent behind a small server that any OpenAI client can call.
- How to smoke test a deployment, and where its logs go.
- How Container Apps and Foundry hosted agents bill differently for the same container, and how to estimate both with your own measured tokens.
- How to deploy with least-privilege identity, tags and a budget, and how to delete it all.

**Try it yourself:** add a `--max-replicas` option to `cost_estimate.py` and a `max_replicas` variable to the Terraform files. Then think about what a second replica changes in the bill, and what it protects against.
