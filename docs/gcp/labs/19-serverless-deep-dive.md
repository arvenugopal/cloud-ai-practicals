# Lab 19: Serverless deep dive

## What you will build

A private Cloud Run API in two versions, **blue** and **green**, where you test green on its own address, send it 20% of the traffic, then all of it, and roll back in one command. A **Cloud Run job** that splits work across three tasks. A **Cloud Run function** that looks up prices. A **workflow** that calls the API and the function in order, and a **Cloud Scheduler** job that starts the workflow every morning.

## Before you start

- [ ] Labs 01 to 03, 08 and 09 are done. Lab 08 (Cloud Run functions) and lab 09 (revisions) matter most.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 75 minutes | USD 0. Cloud Run, Cloud Build and Artifact Registry stay inside their free tiers, as in labs 08 and 09. Workflows' first 5,000 steps a month are free (this lab uses about 20). Cloud Scheduler's first 3 jobs per billing account are free. |

## Steps

### Step 1: Set up the shell

```bash
export PROJECT_ID=$(gcloud config get project)
export REGION=asia-southeast1
export PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format="value(projectNumber)")
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com \
  workflows.googleapis.com workflowexecutions.googleapis.com cloudscheduler.googleapis.com
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
  --role="roles/run.builder" --condition=None --format=none
echo "Project: $PROJECT_ID  Region: $REGION"
```

**You should see:** `Project: practicals-1225-a1b2c3  Region: asia-southeast1`. The last command gives the build robot its role, as in lab 08.

### Step 2: Deploy the blue version

Look at the API: it answers with its `COLOR` and the name of the **revision** that served the call.

```bash
cat labs/19-serverless-deep-dive/api/main.py
gcloud run deploy practicals-api \
  --source=labs/19-serverless-deep-dive/api --function=api --base-image=python313 \
  --region="$REGION" --no-allow-unauthenticated --max-instances=2 \
  --set-env-vars=COLOR=blue --tag=blue --labels=course=gcp-practicals,lab=19
export URL=$(gcloud run services describe practicals-api --region="$REGION" --format="value(status.url)")
export BLUE_REV=$(gcloud run services describe practicals-api --region="$REGION" \
  --format="value(status.latestReadyRevisionName)")
echo "API: $URL  Blue revision: $BLUE_REV"
```

**You should see**, after one or two minutes, `Service [practicals-api] revision [practicals-api-00001-abc] has been deployed and is serving 100 percent of traffic.` and then `API: https://practicals-api-123456789012.asia-southeast1.run.app  Blue revision: practicals-api-00001-abc`.

### Step 3: Call the private API

The service is private (`--no-allow-unauthenticated`). You are the project Owner, so you may call it, but you must show who you are with an **identity token**:

```bash
# real account only
curl -s -H "Authorization: Bearer $(gcloud auth print-identity-token)" "$URL"; echo
```

**You should see:** `{"color":"blue","revision":"practicals-api-00001-abc"}`. Without the header, you get `403 Forbidden`.

### Step 4: Deploy green without sending it traffic

`--no-traffic` makes a new revision but keeps all traffic on blue. `--tag=green` gives the new revision its own address, so you can test it first.

```bash
gcloud run services update practicals-api --region="$REGION" \
  --update-env-vars=COLOR=green --no-traffic --tag=green
export GREEN_URL="${URL/https:\/\//https://green---}"
echo "Green test address: $GREEN_URL"
```

**You should see** `Service [practicals-api] revision [practicals-api-00002-xyz] has been deployed and is serving 0 percent of traffic.` and `The revision can be reached directly at https://green---practicals-api-....run.app`.

```bash
# real account only
curl -s -H "Authorization: Bearer $(gcloud auth print-identity-token)" "$GREEN_URL"; echo
curl -s -H "Authorization: Bearer $(gcloud auth print-identity-token)" "$URL"; echo
```

**You should see** `"color":"green"` from the test address, and still `"color":"blue"` from the main address. Users see no change yet.

### Step 5: Send 20% of traffic to green (a canary)

A **canary** release gives the new version a small share of real users first, so a bad version hurts few people.

```bash
gcloud run services update-traffic practicals-api --region="$REGION" --to-tags=green=20
gcloud run services describe practicals-api --region="$REGION" \
  --format="table(status.traffic[].revisionName, status.traffic[].percent, status.traffic[].tag)"
```

**You should see** blue's revision with `80` and green's with `20`.

```bash
# real account only
for i in $(seq 1 10); do
  curl -s -H "Authorization: Bearer $(gcloud auth print-identity-token)" "$URL" | grep -o '"color":"[a-z]*"'
done
```

**You should see** mostly `"color":"blue"`, and about two `"color":"green"`.

### Step 6: Roll forward, then roll back

All traffic to the newest revision:

```bash
gcloud run services update-traffic practicals-api --region="$REGION" --to-latest
```

**You should see:** `Traffic: ... 100% LATEST (currently practicals-api-00002-xyz)`.

Now pretend green has a bug. Send everything back to blue in one command. Nothing is rebuilt: the old revision is still there, ready.

```bash
gcloud run services update-traffic practicals-api --region="$REGION" --to-revisions="$BLUE_REV=100"
gcloud run revisions list --service=practicals-api --region="$REGION"
```

**You should see** 100% on `practicals-api-00001-abc`, and both revisions in the list.

### Step 7: Run a Cloud Run job

A **service** waits for web requests. A **job** runs to the end and stops: good for batch work like reports, imports or clean-ups. A job can run several **tasks** at once, and each task gets its own number (`CLOUD_RUN_TASK_INDEX`), so each can do its own part. Try the program in Cloud Shell first, as task 2 of 3:

```bash
cat labs/19-serverless-deep-dive/job/main.py
CLOUD_RUN_TASK_INDEX=1 CLOUD_RUN_TASK_COUNT=3 python3 labs/19-serverless-deep-dive/job/main.py
```

**You should see:** `Task 2 of 3: packing order-2, order-5`

Now build it with its `Dockerfile` and run it in the cloud with three tasks:

```bash
gcloud run jobs deploy practicals-job --source=labs/19-serverless-deep-dive/job \
  --region="$REGION" --tasks=3 --max-retries=1 --task-timeout=5m \
  --labels=course=gcp-practicals,lab=19
gcloud run jobs execute practicals-job --region="$REGION" --wait
gcloud run jobs executions list --job=practicals-job --region="$REGION"
```

**You should see**, after two or three minutes, `Execution [practicals-job-abcde] has successfully completed.` and an execution with `3/3` tasks complete.

```bash
sleep 30
gcloud logging read 'resource.type="cloud_run_job" AND resource.labels.job_name="practicals-job"' \
  --limit=10 --format="value(textPayload)" --freshness=1h
```

**You should see** three lines, one per task, like `Task 1 of 3: packing order-1, order-4`. If nothing shows, wait a minute: logs can take a little while.

### Step 8: Deploy a Cloud Run function

```bash
cat labs/19-serverless-deep-dive/price/main.py
gcloud run deploy practicals-price \
  --source=labs/19-serverless-deep-dive/price --function=price --base-image=python313 \
  --region="$REGION" --no-allow-unauthenticated --max-instances=2 \
  --labels=course=gcp-practicals,lab=19
export PRICE_URL=$(gcloud run services describe practicals-price --region="$REGION" --format="value(status.url)")
echo "Price function: $PRICE_URL"
```

**You should see** `Service [practicals-price] revision [...] has been deployed` and the function's address.

### Step 9: Make a workflow that calls both

**Workflows** runs a list of steps you write in YAML: call this service, then that one, pass results along, retry on errors. Here it asks the API for its color, then the function for a price.

```bash
cat labs/19-serverless-deep-dive/workflow.yaml
```

The workflow runs as its own service account, which may call the two private services:

```bash
gcloud iam service-accounts create practicals-flow --display-name="gcp-practicals lab 19: workflow"
export FLOW_SA="practicals-flow@${PROJECT_ID}.iam.gserviceaccount.com"
for svc in practicals-api practicals-price; do
  gcloud run services add-iam-policy-binding "$svc" --region="$REGION" \
    --member="serviceAccount:$FLOW_SA" --role="roles/run.invoker" --format=none
done
gcloud workflows deploy practicals-flow --location="$REGION" \
  --source=labs/19-serverless-deep-dive/workflow.yaml --service-account="$FLOW_SA" \
  --set-env-vars="API_URL=$URL,PRICE_URL=$PRICE_URL" --labels=course=gcp-practicals,lab=19
```

**You should see:** `Created service account [practicals-flow].` and the workflow's details with `state: ACTIVE`.

### Step 10: Run the workflow

```bash
gcloud workflows run practicals-flow --location="$REGION" --format="value(state, result)"
```

**You should see:**

```text
SUCCEEDED	{"color":"blue","item":"notebook","price":3.5,"revision":"practicals-api-00001-abc"}
```

The workflow called both private services with its own identity, and joined their answers.

### Step 11: Start the workflow on a schedule

**Cloud Scheduler** is a managed `cron`: it calls an address on a schedule. Here it starts the workflow every day at 09:00 Singapore time, signing in as the workflow's service account, which needs the right to start workflows:

```bash
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:$FLOW_SA" --role="roles/workflows.invoker" --condition=None --format=none
gcloud scheduler jobs create http practicals-daily-flow --location="$REGION" \
  --schedule="0 9 * * *" --time-zone="Asia/Singapore" \
  --uri="https://workflowexecutions.googleapis.com/v1/projects/$PROJECT_ID/locations/$REGION/workflows/practicals-flow/executions" \
  --http-method=POST --message-body="{}" \
  --oauth-service-account-email="$FLOW_SA" \
  --description="gcp-practicals lab 19"
```

**You should see** the job's details with `schedule: 0 9 * * *` and `state: ENABLED`.

`0 9 * * *` means "minute 0, hour 9, every day". Do not wait until tomorrow: run it now, then see the new execution:

```bash
gcloud scheduler jobs run practicals-daily-flow --location="$REGION"
sleep 20
gcloud workflows executions list practicals-flow --location="$REGION" --limit=3
```

**You should see** two executions, both `SUCCEEDED`: one from step 10, one from the scheduler.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `PERMISSION_DENIED ... missing required IAM permissions` during deploy | The build robot role is missing | Run the last command of step 1 again, wait two minutes |
| `403 Forbidden` from `curl` | No identity token, or it expired | Copy the whole `curl` line again. Tokens last one hour |
| `Revision ... is not ready and cannot serve traffic` | The new revision failed to start | Run `gcloud run revisions list --service=practicals-api --region="$REGION"` and read the logs with `gcloud run services logs read practicals-api --region="$REGION"` |
| `Tag green already exists` | You ran step 4 before | Fine. Go on with step 5 |
| `Execution ... failed` for the job | A task failed twice | Read the job's logs (step 7, last command) |
| Workflow `FAILED` with `HTTP server responded with error code 403` | The workflow's account cannot call a service yet | Run the `for` loop of step 9 again, wait two minutes, then step 10 |
| `INVALID_ARGUMENT: ... sys.get_env ... not found` | The workflow was deployed without its settings | Run the `gcloud workflows deploy` command of step 9 again: `URL` and `PRICE_URL` must be set |
| `Location asia-southeast1 is not found or access is unauthorized` from Scheduler | Cloud Scheduler is not available there for your project | Use `--location=asia-southeast2` in step 11 and in the clean-up |
| Scheduler run `PERMISSION_DENIED` | The `workflows.invoker` role is missing | Run the first command of step 11 again, wait two minutes |

## Check

```bash
bash labs/19-serverless-deep-dive/check.sh
```

**You should see:** `PASS: practicals-api has 2 revisions with blue and green tags, practicals-job and practicals-price exist, practicals-flow is ACTIVE and practicals-daily-flow is ENABLED`

## Clean up

The script deletes the scheduler job, the workflow, both services, the job, the service account and its roles. When no other Cloud Run service or job is left in the region, it also deletes what the source deploy made, and gives back the build robot role.

```bash
bash labs/19-serverless-deep-dive/cleanup.sh
```

**You should see:** `Deleted the lab 19 scheduler job, workflow, services, job and service account`

## New words

- **Revision:** one deployed version of a Cloud Run service. Old revisions stay, ready to take traffic again.
- **Traffic splitting:** sharing requests between revisions by percent.
- **Tag:** a name for a revision, with its own test address, like `green---...run.app`.
- **Blue/green deployment:** run the new version beside the old one, test it, then switch.
- **Canary release:** give a new version a small share of real traffic first.
- **Rollback:** send traffic back to the old revision.
- **Identity token:** a short-lived signed proof of who you are, used to call private services.
- **Cloud Run job:** a container that runs to the end and stops.
- **Task:** one running copy of a job. A job can run many tasks at once.
- **Workflows:** runs steps written in YAML, calling services in order.
- **Cloud Scheduler:** a managed `cron` that calls an address on a schedule.
- **Cron schedule:** five fields, like `0 9 * * *`: minute, hour, day of month, month, day of week.

## What you learned

- Ship safely on Cloud Run: deploy without traffic, test on a tag, send a canary share, roll forward or back in one command.
- Services, jobs and functions fit different work: answering requests, batch work, and small single-purpose code.
- Workflows joins services into a process, and Cloud Scheduler starts it on time, each with its own narrow identity.

**Try it yourself:** pause the schedule with `gcloud scheduler jobs pause practicals-daily-flow --location="$REGION"`, check that it says `PAUSED` with `gcloud scheduler jobs describe practicals-daily-flow --location="$REGION" --format="value(state)"`, then resume it with `gcloud scheduler jobs resume practicals-daily-flow --location="$REGION"`.
