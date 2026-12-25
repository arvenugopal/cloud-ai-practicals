# Lab G11: Deploy, count the cost, and tear down

## What you will build

The CloudOps assistant as a web service in a container, ready for **Cloud Run**:

```text
$ curl -s http://127.0.0.1:8080/list-apps
["cloudops_agent"]
```

You build the container folder, run the service on your machine, check the **Terraform** for the Cloud Run path, and work out what it costs. In the optional paid part you set a **budget alert**, deploy to Cloud Run in Singapore, deploy the same agent to **Agent Runtime** (once called Agent Engine) with its own Agent Identity, and then tear everything down until nothing billable is left.

## Before you start

- [ ] Labs G01, G02, G09 and G10 are done.
- [ ] You are in the `ai-agent-labs` folder.
- [ ] For the optional paid part only: the paid part of lab G01, and gcp-practicals labs 09 (containers and Cloud Run), 10 (Terraform) and 12 (clean-up and bill).

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | USD 0. **Optional paid part:** a budget (free), Cloud Run and Cloud Build inside their free tiers, Agent Runtime inside its free tier, Gemini under USD 0.05. Under USD 0.10 if you tear down the same day. |

## Steps

### Step 1: Set up the shell

```bash
. gcp/.venv/bin/activate
export CLOUDOPS_MODEL=fake
mkdir -p lab-files/g11
cp -r gcp/G11-deploy-cost/${FROM:-start}/. lab-files/g11/
ls lab-files/g11
```

**You should see:** `build.py  deploy_runtime.py`

### Step 2: Build the container folder

A container needs everything the agent imports, and nothing more. `build.py` puts it in one folder: the web app, the Dockerfile, the agent, and copies of the shared code and data.

**TODO 1** (in `build`): copy the scenario data too. Replace the two TODO comment lines with:

```python
    shutil.copytree(ROOT / "shared" / "scenario", dest / "scenario", ignore=ignore)
```

```bash
python lab-files/g11/build.py
find lab-files/g11/build -maxdepth 1 | sort
```

**You should see:**

```text
Built lab-files/g11/build with 37 files, for example: .dockerignore, Dockerfile, main.py, requirements.txt
lab-files/g11/build
lab-files/g11/build/.dockerignore
lab-files/g11/build/Dockerfile
lab-files/g11/build/agents
lab-files/g11/build/cloudops_core
lab-files/g11/build/gcp_labs
lab-files/g11/build/main.py
lab-files/g11/build/requirements.txt
lab-files/g11/build/scenario
```

### Step 3: Read the Dockerfile and the app

```bash
grep -v "^#" lab-files/g11/build/Dockerfile | grep -v "^$"
grep -A7 "app = get_fast_api_app" lab-files/g11/build/main.py
```

**You should see** a `python:3.12-slim` image that installs `requirements.txt`, copies the folder, runs as a user without root rights, and starts `uvicorn main:app` on the port in `$PORT`. The app is ADK's own FastAPI app with three production choices: `web=False` (no chat page), no extra browser origins, and `max_llm_calls=20` (the stop rule for every question).

### Step 4: Run the service on your machine

```bash
(cd lab-files/g11/build || exit 1; PYTHONPATH=. uvicorn main:app --host 127.0.0.1 --port 8080 > ../server.log 2>&1 & echo $! > ../server.pid)
cloudops wait-for http://127.0.0.1:8080/list-apps
curl -s http://127.0.0.1:8080/list-apps; echo
curl -s -X POST http://127.0.0.1:8080/apps/cloudops_agent/users/lab-user/sessions/s1 -H "Content-Type: application/json" -d '{}' > /dev/null
curl -s -X POST http://127.0.0.1:8080/run -H "Content-Type: application/json" \
  -d '{"app_name": "cloudops_agent", "user_id": "lab-user", "session_id": "s1", "new_message": {"role": "user", "parts": [{"text": "Which VMs are running in prod?"}]}}' \
  | python3 -c "import json, sys; print(json.load(sys.stdin)[-1]['content']['parts'][0]['text'])"
```

**You should see:**

```text
Up: http://127.0.0.1:8080/list-apps
["cloudops_agent"]
2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).
```

That is the API Cloud Run will serve: list the agents, make a session, `POST /run` with a message, and get the events back as JSON. `PYTHONPATH=.` makes Python use the copies in the build folder, the way the container will.

### Step 5 (optional): Build and run the container

```bash
# needs docker
docker build -t cloudops-agent:local lab-files/g11/build
docker run -d --rm --name ai-labs-agent -p 8081:8080 cloudops-agent:local
cloudops wait-for http://127.0.0.1:8081/list-apps
curl -s http://127.0.0.1:8081/list-apps; echo
docker rm -f ai-labs-agent
```

**You should see** `["cloudops_agent"]` from the container. If this works, Cloud Run will run the same image.

### Step 6: Check the Terraform for the Cloud Run path

`gcp/G11-deploy-cost/terraform/` builds the Cloud Run path as code: an Artifact Registry repository that keeps only the 3 newest images, a service account that may call Gemini and nothing else, the Cloud Run service (scale to zero, at most one instance, CPU billed only during requests), access for one person only, and a budget with alerts at 50, 90 and 100 percent. Every resource gets the course labels from `default_labels`.

```bash
# needs terraform
terraform -chdir=gcp/G11-deploy-cost/terraform init -backend=false -input=false > /dev/null
terraform -chdir=gcp/G11-deploy-cost/terraform validate
terraform -chdir=gcp/G11-deploy-cost/terraform fmt -check && echo "Formatted"
```

**You should see:**

```text
Success! The configuration is valid.

Formatted
```

`validate` checks the code against the Google provider without an account. `terraform apply` is in the paid part.

### Step 7: Work out what it costs

The prices, in Singapore, from the pricing pages (checked December 2026):

| Part | Price | Free each month |
| --- | --- | --- |
| Gemini `gemini-3.5-flash-lite` (regional) | USD 0.33 a million tokens in, USD 2.75 out | none |
| Cloud Run, CPU only while a request runs | USD 0.000024 a vCPU-second, USD 0.0000025 a GiB-second, USD 0.40 a million requests | 180,000 vCPU-seconds, 360,000 GiB-seconds, 2 million requests |
| Cloud Build (e2-standard-2) | USD 0.0061 a build-minute | 2,500 build-minutes |
| Artifact Registry storage | about USD 0.10 a GiB-month | 0.5 GiB |
| Agent Runtime | USD 0.085 a vCPU-hour, USD 0.009 a GiB-hour; idle time between turns is not billed | 50 vCPU-hours, 100 GiB-hours |

Now the cost of 1,000 questions, with the token counts the gate measured in lab G10:

```bash
python3 - <<'PY'
questions, seconds = 1000, 1.0                 # one second of one vCPU and 1 GiB for each question
tokens_in, tokens_out = 1300, 50               # per question: about two model calls (lab G10)
gemini = questions * (tokens_in * 0.33 + tokens_out * 2.75) / 1e6
run = questions * seconds * (1 * 0.000024 + 1 * 0.0000025) + questions * 0.40 / 1e6
print(f"Gemini:    USD {gemini:.2f}")
print(f"Cloud Run: USD {run:.4f} (inside the free tier, so USD 0)")
print(f"Total for {questions} questions: about USD {gemini:.2f}")
PY
```

**You should see:**

```text
Gemini:    USD 0.57
Cloud Run: USD 0.0269 (inside the free tier, so USD 0)
Total for 1000 questions: about USD 0.57
```

The model is almost the whole bill. Fewer tokens (a shorter prompt, fewer loop rounds, a smaller model) save more than any change to the runtime. Cloud Run with `min-instances 0` costs nothing while nobody asks; one instance kept warm all month would cost the idle price every second.

## Optional paid part: budget, Cloud Run, Agent Runtime, then zero

Do the steps in order, in one sitting. The last step leaves no billable resource.

**Cost.** Budget: free. Cloud Run: inside the free tier for this lab. Cloud Build: one or two builds of 2 to 4 minutes, inside 2,500 free build-minutes. Artifact Registry: one image of about 300 MB, inside 0.5 GiB free. Agent Runtime: a few minutes of compute, inside 50 free vCPU-hours. Cloud Storage for the staging bucket: a few MB, under USD 0.01. Gemini: a few questions, under USD 0.01. Total under USD 0.10.

1. Do paid steps 1 and 2 of lab G01 if this is a new shell. Switch the APIs on and keep your ids in variables:

   ```bash
   # real account only
   gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com aiplatform.googleapis.com billingbudgets.googleapis.com
   export PROJECT_ID=$(gcloud config get-value project)
   export BILLING_ACCOUNT=$(gcloud billing projects describe "$PROJECT_ID" --format="value(billingAccountName.basename())")
   echo "$PROJECT_ID $BILLING_ACCOUNT"
   ```

2. A budget alert first, before anything can cost money. It emails the billing admins at 50, 90 and 100 percent of USD 10. A budget warns; it does not stop anything.

   ```bash
   # real account only
   gcloud billing budgets create --billing-account="$BILLING_ACCOUNT" --display-name="ai-agent-labs gcp track" \
     --budget-amount=10USD --threshold-rule=percent=0.5 --threshold-rule=percent=0.9 --threshold-rule=percent=1.0 \
     --filter-projects="projects/$PROJECT_ID"
   ```

   **You should see:** `Created budget [billingAccounts/.../budgets/...]`. Your account needs the **Billing Account Administrator** or **Billing Account Costs Manager** role.

3. A service account that may call Gemini, and nothing else:

   ```bash
   # real account only
   gcloud iam service-accounts create cloudops-agent --display-name="CloudOps assistant (ai-agent-labs G11)"
   gcloud projects add-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:cloudops-agent@$PROJECT_ID.iam.gserviceaccount.com" \
     --role="roles/aiplatform.user" --condition=None
   ```

4. Deploy to Cloud Run from the build folder. Cloud Build makes the image from the Dockerfile and stores it in Artifact Registry (repository `cloud-run-source-deploy`):

   ```bash
   # real account only
   gcloud run deploy cloudops-agent --source=lab-files/g11/build --region=asia-southeast1 \
     --service-account="cloudops-agent@$PROJECT_ID.iam.gserviceaccount.com" --no-allow-unauthenticated \
     --min-instances=0 --max-instances=1 --memory=1Gi --cpu=1 --cpu-throttling \
     --set-env-vars="CLOUDOPS_MODEL=gemini,GOOGLE_GENAI_USE_VERTEXAI=TRUE,GOOGLE_CLOUD_PROJECT=$PROJECT_ID,GOOGLE_CLOUD_LOCATION=asia-southeast1" \
     --labels=course=ai-agent-labs,track=gcp,lab=g11 --quiet
   ```

   **You should see**, after 3 to 5 minutes, `Service [cloudops-agent] revision [cloudops-agent-00001-xyz] has been deployed and is serving 100 percent of traffic.` and its URL.

5. Ask it a question. Only callers with `roles/run.invoker` get in; you are the project owner, so send your identity token:

   ```bash
   # real account only
   URL=$(gcloud run services describe cloudops-agent --region=asia-southeast1 --format="value(status.url)")
   TOKEN=$(gcloud auth print-identity-token)
   curl -s -X POST "$URL/apps/cloudops_agent/users/lab-user/sessions/s1" -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{}' > /dev/null
   curl -s -X POST "$URL/run" -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
     -d '{"app_name": "cloudops_agent", "user_id": "lab-user", "session_id": "s1", "new_message": {"role": "user", "parts": [{"text": "Which VMs are running in prod?"}]}}' \
     | python3 -c "import json, sys; print(json.load(sys.stdin)[-1]['content']['parts'][0]['text'])"
   curl -s -o /dev/null -w "Without a token: HTTP %{http_code}\n" "$URL/list-apps"
   ```

   **You should see** Gemini's answer naming web-01 and web-02, then `Without a token: HTTP 403`.

6. Deploy the same agent to Agent Runtime, with its own Agent Identity (lab G09). It needs a staging bucket in Singapore:

   ```bash
   # real account only
   export STAGING_BUCKET="gs://$PROJECT_ID-ai-agent-labs-g11"
   gcloud storage buckets create "$STAGING_BUCKET" --location=asia-southeast1 --uniform-bucket-level-access
   gcloud storage buckets update "$STAGING_BUCKET" --update-labels=course=ai-agent-labs,track=gcp,lab=g11
   python lab-files/g11/deploy_runtime.py deploy
   ```

   **You should see**, after 5 to 10 minutes, `Deployed projects/.../reasoningEngines/<id>`, its id, and its identity. Keep the id: `export RUNTIME_ID=<id>`.

7. Ask the agent on Agent Runtime:

   ```bash
   # real account only
   python lab-files/g11/deploy_runtime.py ask "$RUNTIME_ID" "Which certificates expire soon?"
   ```

   **You should see** a `calls get_inventory` line and an answer naming cert-shop. Look at it in the console too: **Agent Platform > Agent Runtime**, region `asia-southeast1`, with its sessions and traces.

8. Tear down. First the parts you know by name:

   ```bash
   # real account only
   python lab-files/g11/deploy_runtime.py delete "$RUNTIME_ID"
   gcloud run services delete cloudops-agent --region=asia-southeast1 --quiet
   gcloud artifacts docker images delete "asia-southeast1-docker.pkg.dev/$PROJECT_ID/cloud-run-source-deploy/cloudops-agent" --delete-tags --quiet
   gcloud storage rm --recursive "$STAGING_BUCKET"
   gcloud projects remove-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:cloudops-agent@$PROJECT_ID.iam.gserviceaccount.com" \
     --role="roles/aiplatform.user" --condition=None
   gcloud iam service-accounts delete "cloudops-agent@$PROJECT_ID.iam.gserviceaccount.com" --quiet
   ```

9. Then let the track's clean-up kit look for anything with the course labels, from every lab of the track:

   ```bash
   # real account only
   bash gcp/cleanup-track.sh
   ```

   **You should see** every line say `none`, and `0 item(s) found.` If something is listed, run `bash gcp/cleanup-track.sh --yes`, type your project id, and wait for `PASS`. The budget stays: it costs nothing, and it keeps watching. Check the bill the next day (gcp-practicals lab 12): **Billing > Reports**, grouped by SKU, filtered on the label `course: ai-agent-labs`.

### Optional: the Cloud Run path with Terraform

The same deployment as code, instead of paid steps 3 to 5. Terraform makes the repository first; Cloud Build pushes the image into it; then Terraform makes the rest.

```bash
# real account only
cp gcp/G11-deploy-cost/terraform/terraform.tfvars.example gcp/G11-deploy-cost/terraform/terraform.tfvars
# Edit terraform.tfvars: your project id, image, your own email as invoker, and BILLING_ACCOUNT if you want the budget.
terraform -chdir=gcp/G11-deploy-cost/terraform init
terraform -chdir=gcp/G11-deploy-cost/terraform apply -target=google_artifact_registry_repository.agent
gcloud builds submit lab-files/g11/build --region=asia-southeast1 --tag="asia-southeast1-docker.pkg.dev/$PROJECT_ID/cloudops/agent:v1"
terraform -chdir=gcp/G11-deploy-cost/terraform apply
terraform -chdir=gcp/G11-deploy-cost/terraform output url
```

When you are done: `terraform -chdir=gcp/G11-deploy-cost/terraform destroy`, then `bash gcp/cleanup-track.sh` to check. `terraform.tfvars` and the state files are in `.gitignore`: never commit them.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Built ... with 26 files` and the service answers `No resources match` | TODO 1 is open: no scenario data in the build | Step 2 |
| `ERROR: [Errno 98] ... address already in use` in `server.log` | Port 8080 is taken | Run the clean-up script, or use another port in step 4 |
| `Not up after 30 seconds: http://127.0.0.1:8080/list-apps` | The server stopped at start | `cat lab-files/g11/server.log` |
| `Error: Failed to query available provider packages` from Terraform | No network to the Terraform registry | Run step 6 in Cloud Shell, which has Terraform and the network |
| `PERMISSION_DENIED: ... billing.budgets.create` (paid part) | You need a billing role on the billing account | Ask the billing admin, or set the budget in the console (gcp-practicals lab 01) |
| `ERROR: (gcloud.run.deploy) Build failed` (paid part) | The image did not build | Open the build log link it prints; run step 5 with Docker first to find the error |
| Cloud Run answers HTTP 403 with your token (paid part) | Your account lacks `roles/run.invoker` | `gcloud run services add-iam-policy-binding cloudops-agent --region=asia-southeast1 --member="user:YOUR_EMAIL" --role="roles/run.invoker"` |
| `deploy_runtime.py` stops with `KeyError: 'STAGING_BUCKET'` (paid part) | The variable is not set | Paid step 6, the `export` line |

## Check

```bash
bash gcp/G11-deploy-cost/check.sh
```

**You should see:** `PASS: the build folder is complete, and the service answers on your machine`

## Clean up

```bash
bash gcp/G11-deploy-cost/cleanup.sh
```

**You should see:** `Stopped the local service and deleted lab-files/g11`

For the cloud, paid steps 8 and 9 are the clean-up. To clean up after the whole track at once: `bash gcp/cleanup-track.sh` (dry run), then `bash gcp/cleanup-track.sh --yes`.

## New words

- **Cloud Run:** Google Cloud's service that runs a container for each request and scales to zero when idle.
- **Agent Runtime:** Agent Platform's managed runtime for agents, with sessions, memory, identity and tracing built in. It was called Agent Engine.
- **Build context:** the folder a container image is built from. Only what is in it can get into the image.
- **Scale to zero:** no requests, no running instances, no compute cost.
- **Budget alert:** an email when spend reaches a share of an amount you set. It does not stop spend.
- **Teardown:** deleting everything you made, then checking that nothing billable is left.

## What you learned

- How to package an ADK agent with only what it needs, and serve it with ADK's own API.
- How to run the same build on your machine, in Docker, on Cloud Run and on Agent Runtime.
- How to estimate cost per question, and why the model is most of it.
- How to set a budget first and tear down to zero last.

**Try it yourself:** the service does not need `scenario/golden.jsonl` (the test questions). Add `scenario/golden.jsonl` to `gcp/G11-deploy-cost/solution/app/.dockerignore` in your own copy, build again, and check with step 4 and the clean-up kit that the service still answers. Every file you leave out is one less thing to leak and to patch.
