# Lab A11: Deploy to AgentCore Runtime, and keep the bill at zero

## What you will build

The CloudOps assistant as a service: a small web app with the two routes **AgentCore Runtime** calls, a zip of it built for Runtime's ARM64 machines, and Terraform that deploys it with its own IAM role and a budget alarm. Then you compare its cost with ECS Fargate, and tear everything down to zero billable resources.

```text
$ curl -s -X POST http://127.0.0.1:8090/invocations -H "Content-Type: application/json" -d '{"prompt": "Which VMs are running in prod?"}'
{"answer": "2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).", ...}
```

```text
your app (agent_app.py) --build_package.py--> agent.zip --terraform apply--> S3 bucket --> AgentCore Runtime
                                                                             IAM role  --/      |
                                                                             AWS Budget         `--invoke-agent-runtime-- you
```

## Before you start

- [ ] Labs [A02](A02-first-strands-agent.md) and [A10](A10-observability-and-evals.md) are done.
- [ ] For the optional paid part: [aws-practicals](../../aws/index.md) labs 01 to 03, lab 10 (Terraform) and lab 12 (clean-up and the bill). Terraform 1.9 or newer.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes, plus 40 minutes for the paid part | USD 0 for the steps. The optional paid part costs less than USD 0.05 if you destroy it the same day. |

## Steps

### Step 1: Set up the shell and copy the start file

```bash
. .venv/bin/activate
export CLOUDOPS_STATE_DIR=lab-files/a11/state
mkdir -p lab-files/a11
cp aws/A11-deploy-and-cost/start/agent_app.py lab-files/a11/
echo "Model: ${CLOUDOPS_MODEL:-fake}"
```

**You should see:** `Model: fake`

### Step 2: Fill the app

AgentCore Runtime does not run your Python function directly. It sends HTTP requests to your code on port 8080: `POST /invocations` with the user's JSON, and `GET /ping` to check it is alive. `BedrockAgentCoreApp` from the AgentCore SDK is a small web app that has both routes. Open `lab-files/a11/agent_app.py` and fill `TODO 1`, on the line above `def invoke`:

```python
@app.entrypoint
```

and `TODO 2`, at the end of `invoke`:

```python
    return {"answer": str(result).strip(), "session": getattr(context, "session_id", None),
            "model": os.environ.get("CLOUDOPS_MODEL", "fake"),
            "tokens": {"in": usage["inputTokens"], "out": usage["outputTokens"]}}
```

`invoke` makes a fresh agent for every request, so two users never share a conversation. For memory across requests, use lab A05's memory.

### Step 3: Run it on your machine

```bash
PORT=8090 python3 lab-files/a11/agent_app.py > lab-files/a11/app.log 2>&1 &
echo $! > lab-files/a11/app.pid
cloudops wait-for http://127.0.0.1:8090/ping
curl -s http://127.0.0.1:8090/ping; echo
```

**You should see:**

```text
Up: http://127.0.0.1:8090/ping
{"status":"Healthy","time_of_last_update":1798204940}
```

The number is the time in seconds; yours differs. `Healthy` tells Runtime the app may take requests. If your agent starts long background work, `HealthyBusy` tells Runtime not to stop it.

### Step 4: Invoke it the way Runtime does

```bash
curl -s -X POST http://127.0.0.1:8090/invocations -H "Content-Type: application/json" \
  -H "X-Amzn-Bedrock-AgentCore-Runtime-Session-Id: local-session-0000000000000000000000001" \
  -d '{"prompt": "Which VMs are running in prod?"}'; echo
```

**You should see:**

```text
{"answer": "2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).", "session": "local-session-0000000000000000000000001", "model": "fake", "tokens": {"in": 1034, "out": 49}}
```

The session header is what Runtime adds for every call. Runtime keeps one **microVM** per session: calls with the same session id go to the same isolated machine, for up to 8 hours, and each session's memory and files are wiped when it ends. The app's own log (`lab-files/a11/app.log`) shows one JSON line per request, with the session id.

### Step 5: Build the package for Runtime

**Direct code deployment** means you give Runtime a zip of your code and its packages, and it runs it: no Docker needed. Runtime runs Python 3.12 on ARM64 (Graviton), so the script asks pip for packages built for that machine, whatever machine you are on. This step downloads about 150 MB.

```bash
python3 aws/A11-deploy-and-cost/app/build_package.py lab-files/a11/agent.zip lab-files/a11/agent_app.py
```

**You should see:**

```text
Built lab-files/a11/agent.zip: 42 MB, 6228 files
  ok      agent_app.py
  ok      awslab/models.py
  ok      cloudops_core/tools.py
  ok      scenario/inventory.json
  ok      strands/__init__.py
  ok      bedrock_agentcore/__init__.py
```

The size and file count can differ a little.

### Step 6: Read and check the Terraform

Open the four files in `aws/A11-deploy-and-cost/terraform/`. `main.tf` makes an S3 bucket for the zip, an IAM role the agent runs as (it may call Nova Lite, read its own zip, write logs and traces, and get its own identity tokens: nothing else), the `aws_bedrockagentcore_agent_runtime`, and an `aws_budgets_budget` that emails you when the month's bill is forecast to pass USD 5. `versions.tf` tags every resource `course=ai-agent-labs`.

```bash
# needs terraform
rm -rf lab-files/a11/terraform && cp -R aws/A11-deploy-and-cost/terraform lab-files/a11/terraform
terraform -chdir=lab-files/a11/terraform init -backend=false -input=false > /dev/null
terraform -chdir=lab-files/a11/terraform validate
```

**You should see:** `Success! The configuration is valid.`

`validate` checks the files against the AWS provider's schema without an account. The `init` needs the internet the first time, to download the provider.

### Step 7: Runtime or Fargate: what would it cost?

Runtime bills CPU only while your agent really works, and memory for the session. A container on ECS Fargate bills every second it runs, busy or idle.

```bash
python3 aws/A11-deploy-and-cost/app/cost_compare.py
```

**You should see:**

```text
ECS Fargate, 2 tasks of 0.25 vCPU and 0.5 GB, always on: USD 17.99 a month, at any traffic
 Sessions a month | AgentCore Runtime |  Fargate | Cheaper
            1,000 | USD          0.18 | USD 17.99 | Runtime
           10,000 | USD          1.77 | USD 17.99 | Runtime
          100,000 | USD         17.67 | USD 17.99 | Runtime
        1,000,000 | USD        176.75 | USD 17.99 | Fargate
Break-even: about 101,787 sessions a month
```

An agent spends most of a session waiting for the model, so Runtime wins until traffic is high and steady. Two small Fargate tasks would not keep up with a million sessions anyway; you would need more of them. Runtime also gives each session its own microVM, which a shared container does not. Compute is only part of the bill: the model's tokens usually cost more than either, and they cost the same on both.

### Step 8 (optional): The same agent as a container

AgentCore Runtime can also run a container image from Amazon ECR, and the same image runs on ECS Fargate. The `Dockerfile` in `aws/A11-deploy-and-cost/app/` builds it.

```bash
# needs docker
docker build -f aws/A11-deploy-and-cost/app/Dockerfile -t ai-labs-cloudops-agent .
docker run -d --rm --name ai-labs-cloudops-agent -p 8091:8080 -e CLOUDOPS_MODEL=fake -e OTEL_SDK_DISABLED=true ai-labs-cloudops-agent
cloudops wait-for http://127.0.0.1:8091/ping
curl -s -X POST http://127.0.0.1:8091/invocations -H "Content-Type: application/json" -d '{"prompt": "Which databases are degraded?"}'; echo
docker rm -f ai-labs-cloudops-agent
```

**You should see** an answer that names `db-orders-replica`. This builds for your machine's processor. For Runtime, build for ARM64 with `docker buildx build --platform linux/arm64 ...` and push it to ECR (aws-practicals lab 09).

## Optional paid part: deploy to AgentCore Runtime with Terraform

| What | Price in ap-southeast-1 | This part |
| --- | --- | --- |
| AgentCore Runtime, CPU (ARM64, pay per use) | USD 0.1276 per vCPU-hour of real work | a few seconds |
| AgentCore Runtime, memory | USD 0.0169 per GB-hour, for the whole session | a few minutes |
| Amazon Nova Lite tokens | USD 0.081 in, USD 0.324 out, per 1 million | about 5,000 tokens |
| S3 for the 42 MB zip | USD 0.025 per GB-month | under USD 0.01 |
| CloudWatch Logs | USD 0.70 per GB ingested | a few KB |
| AWS Budgets (no actions) | free | |
| AgentCore Identity for the agent | free through Runtime | |
| **Total** | | **less than USD 0.05** |

Prices from the [AgentCore pricing page](https://aws.amazon.com/bedrock/agentcore/pricing/), the [Bedrock](https://aws.amazon.com/bedrock/pricing/), [S3](https://aws.amazon.com/s3/pricing/) and [CloudWatch](https://aws.amazon.com/cloudwatch/pricing/) pricing pages, and the AWS Price List API for `ap-southeast-1`, read on 25 December 2026. A Runtime agent that nobody calls costs nothing but its zip in S3.

**P1. Sign in and record what you make.**

```bash
# real account only
export AWS_REGION=ap-southeast-1
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
echo "ACCOUNT=$ACCOUNT" > lab-files/a11/paid.env
ls -la lab-files/a11/agent.zip
```

**You should see** your zip from step 5. If it is missing, do step 5 first.

**P2. Deploy.** Use your own email address for the budget alerts. `apply` shows the plan and waits for you to type `yes`.

```bash
# real account only
if [ ! -f lab-files/a11/terraform/terraform.tfstate ]; then
  rm -rf lab-files/a11/terraform && cp -R aws/A11-deploy-and-cost/terraform lab-files/a11/terraform
fi
terraform -chdir=lab-files/a11/terraform init -input=false
terraform -chdir=lab-files/a11/terraform apply -var budget_email=you@example.com
```

**You should see** `Plan: 7 to add, 0 to change, 0 to destroy.`, and after `yes`, `Apply complete!` with `runtime_arn`, `runtime_id` and `code_bucket`. The state file stays in `lab-files/a11/terraform`; keep it until P8. The `if` line makes sure a second run never throws an existing state away.

**P3. Wait until the runtime is ready.**

```bash
# real account only
RUNTIME_ID=$(terraform -chdir=lab-files/a11/terraform output -raw runtime_id)
RUNTIME_ARN=$(terraform -chdir=lab-files/a11/terraform output -raw runtime_arn)
echo "RUNTIME_ID=$RUNTIME_ID" >> lab-files/a11/paid.env
until [ "$(aws bedrock-agentcore-control get-agent-runtime --agent-runtime-id "$RUNTIME_ID" --query status --output text)" = READY ]; do sleep 10; done
echo "Runtime $RUNTIME_ID is READY"
```

**You should see:** `Runtime cloudops_agent-<letters> is READY` within a few minutes.

**P4. Invoke it twice in one session.** A session id must be at least 33 characters.

```bash
# real account only
SESSION_ID="cloudops-session-$(date +%s)-000000000000000"
echo "SESSION_ID=$SESSION_ID" >> lab-files/a11/paid.env
printf '{"prompt": "Which VMs are running in prod?"}' > lab-files/a11/request.json
aws bedrock-agentcore invoke-agent-runtime --agent-runtime-arn "$RUNTIME_ARN" --runtime-session-id "$SESSION_ID" \
  --payload fileb://lab-files/a11/request.json lab-files/a11/response.json > /dev/null
cat lab-files/a11/response.json; echo
printf '{"prompt": "What should I do when a disk is full?"}' > lab-files/a11/request.json
aws bedrock-agentcore invoke-agent-runtime --agent-runtime-arn "$RUNTIME_ARN" --runtime-session-id "$SESSION_ID" \
  --payload fileb://lab-files/a11/request.json lab-files/a11/response.json > /dev/null
cat lab-files/a11/response.json; echo
```

**You should see** two JSON answers in Nova Lite's words, each with `"model": "bedrock"`, your session id, and Bedrock's token counts. The first call takes a few seconds longer: Runtime starts the session's microVM.

**P5. Read the logs and the agent's identity.**

```bash
# real account only
aws logs filter-log-events --log-group-name "/aws/bedrock-agentcore/runtimes/${RUNTIME_ID}-DEFAULT" --limit 5 \
  --query "events[].message" --output text | head -c 800; echo
aws bedrock-agentcore-control get-agent-runtime --agent-runtime-id "$RUNTIME_ID" \
  --query "workloadIdentityDetails.workloadIdentityArn" --output text
```

**You should see** the app's log lines with your session id, then the ARN of the **workload identity** Runtime made for your agent (lab A09). If you switched on Transaction Search in A10, the agent's traces are in the CloudWatch GenAI observability dashboard too, and you can now do A10's paid part B with this `RUNTIME_ID` and `SESSION_ID`.

**P6. End the session.** Runtime stops an idle session after 15 minutes. You can stop it now:

```bash
# real account only
aws bedrock-agentcore stop-runtime-session --agent-runtime-arn "$RUNTIME_ARN" --runtime-session-id "$SESSION_ID" \
  --query statusCode --output text
```

**P7. See the budget.**

```bash
# real account only
aws budgets describe-budget --account-id "$ACCOUNT" --budget-name cloudops-agent-labs-monthly \
  --query "Budget.[BudgetLimit.Amount,CalculatedSpend.ActualSpend.Amount]" --output text
```

**You should see** `5.0` and this month's spend so far. You also get an email confirming the budget's notifications.

**P8. Tear it all down, and prove nothing is left.** `cleanup.sh` runs `terraform destroy` with the saved state. Then the track's clean-up script searches the whole region for anything any AWS lab left.

```bash
# real account only
bash aws/A11-deploy-and-cost/cleanup.sh
bash aws/cleanup-track.sh
```

**You should see** `Destroy complete! Resources: 7 destroyed.`, `Deleted lab-files/a11`, and from `cleanup-track.sh`: `0 item(s) found` and `Nothing billable is left from the AWS track.`

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `curl: (7) Failed to connect to 127.0.0.1 port 8090` | The app is not running | `cat lab-files/a11/app.log`, then step 3 again |
| `{}` from `/invocations` | `TODO 2` is not done | Do step 2, stop the app (`kill $(cat lab-files/a11/app.pid)`), and step 3 again |
| `404 Not Found` from `/invocations` | `TODO 1` is not done, so the app has no entry point | Do step 2 and restart the app |
| `ERROR: Could not find a version that satisfies the requirement ...` in step 5 | pip found no ARM64 build of a package | Check your internet connection, then run step 5 again |
| `Error: Failed to query available provider packages` | Terraform could not reach its registry | Check your internet connection or proxy |
| `ValidationException: ... runtimeSessionId ... length` | The session id is shorter than 33 characters | Use P4's command, which makes a long one |
| `AccessDeniedException ... bedrock:InvokeModel` in the logs | The role's model ARN does not match `model_id` | Use the default `model_id`, or add your model's ARNs to `main.tf` |
| Runtime status `CREATE_FAILED` | The zip or the role is wrong | `aws bedrock-agentcore-control get-agent-runtime --agent-runtime-id "$RUNTIME_ID" --query failureReason` |
| `cleanup-track.sh` still lists something | Another lab's resource is left | Run that lab's `cleanup.sh`, or `bash aws/cleanup-track.sh --yes` |

## Check

```bash
bash aws/A11-deploy-and-cost/check.sh
```

**You should see:** `PASS: the app answers on /ping and /invocations with the session id, and the Terraform is valid`

## Clean up

```bash
bash aws/A11-deploy-and-cost/cleanup.sh
```

**You should see:** `Stopped the local app` and `Deleted lab-files/a11`. If you did the paid part, first Terraform's `Destroy complete!`.

## New words

- **AgentCore Runtime:** AWS's serverless host for agents. Each session runs in its own microVM; you pay for CPU while it works and memory while the session lives.
- **microVM:** a very small virtual machine with its own memory and disk, started per session, so sessions can not see each other.
- **Session:** a series of calls with the same session id, kept on the same microVM.
- **Direct code deployment:** giving Runtime a zip of your code instead of a container image.
- **ARM64 (Graviton):** the processor type Runtime uses; packages must be built for it.
- **Budget:** an AWS Budgets alarm that emails you when spend passes or is forecast to pass a limit.
- **Teardown:** deleting everything you made, then checking nothing billable is left.

## What you learned

- How an agent becomes a service: two HTTP routes, one session per microVM.
- How to package for Runtime without Docker, and deploy it with Terraform, a least-privilege role and a budget.
- When Runtime is cheaper than an always-on container, and why tokens usually cost more than either.
- How to tear down, and prove the bill is back to zero.

**Try it yourself:** add `CLOUDOPS_AGENT_VERSION = "2"` to `environment_variables` in `main.tf`, and add a `"version"` field to the reply in `agent_app.py` that reads it with `os.environ.get`. Build the zip again (step 5) and run `terraform plan` in `lab-files/a11/terraform`: only the S3 object and the runtime should change. That is how you ship a new version.
