# Lab 08: Serverless

## What you will build

A tiny web API, written as one Python function, that you first run in Cloud Shell and then put on the internet with **Cloud Run functions**. There is no server to start, patch or stop.

## Before you start

- [ ] Labs 01 and 02 are done.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. Cloud Run is always free up to 2 million requests, 180,000 vCPU-seconds and 360,000 GB-seconds a month. Building uses Cloud Build (2,500 free build-minutes a month) and stores the result in Artifact Registry (0.5 GB free). This lab uses a tiny part of each. The **Optional paid part** has its own cost line. |

## Steps

### Step 1: Set up the shell

```bash
export PROJECT_ID=$(gcloud config get project)
export REGION=asia-southeast1
mkdir -p lab-files
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com
echo "Project: $PROJECT_ID  Region: $REGION"
```

**You should see:** `Project: practicals-1225-a1b2c3  Region: asia-southeast1`

### Step 2: Read the code

```bash
cat labs/08-serverless/app/main.py labs/08-serverless/app/requirements.txt
```

**You should see** a function called `hello`. It reads `name` from the web address (for example `?name=Asha`) and answers with a short JSON message. `requirements.txt` names the one library it needs, `functions-framework`, which turns a Python function into a small web server.

### Step 3: Run it in Cloud Shell first

Always try code on your own machine before you put it in the cloud. It is faster and free.

```bash
python3 -m venv lab-files/venv
. lab-files/venv/bin/activate
pip install --quiet -r labs/08-serverless/app/requirements.txt
functions-framework --source=labs/08-serverless/app/main.py --target=hello --port=8080 \
  > lab-files/function.log 2>&1 &
FUNCTION_PID=$!
sleep 3
curl -s --retry 5 --retry-connrefused "http://localhost:8080/?name=Asha"; echo
curl -s "http://localhost:8080/"; echo
kill "$FUNCTION_PID"
```

**You should see:**

```text
{"message":"Hello, Asha!"}
{"message":"Hello, world!"}
```

The `&` at the end of the `functions-framework` line runs it in the background, so you can call it with `curl`. `kill` stops it again.

### Step 4: Give the build robot its role

When you deploy from source code, Google builds your code into a container first. In new projects, the build runs as the **Compute Engine default service account**, and that account needs the **Cloud Run Builder** role to do it.

```bash
export PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format="value(projectNumber)")
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
  --role="roles/run.builder" --condition=None --format=none
```

**You should see:** `Updated IAM policy for project [practicals-1225-a1b2c3].`

### Step 5: Put it on the internet

```bash
gcloud run deploy practicals-hello \
  --source=labs/08-serverless/app --function=hello --base-image=python313 \
  --region="$REGION" --allow-unauthenticated --max-instances=2 \
  --labels=course=gcp-practicals,lab=08
```

The first time, it asks:

```text
Deploying from source requires an Artifact Registry Docker repository to store built containers. A repository named [cloud-run-source-deploy] in region [asia-southeast1] will be created.

Do you want to continue (Y/n)?
```

Type `Y` and press Enter.

**You should see**, after two to four minutes:

```text
Building using Buildpacks and deploying container to Cloud Run service [practicals-hello] in project [practicals-1225-a1b2c3] region [asia-southeast1]
OK Building and deploying new service... Done.
  OK Uploading sources...
  OK Building Container...
  OK Creating Revision...
  OK Routing traffic...
  OK Setting IAM Policy...
Done.
Service [practicals-hello] revision [practicals-hello-00001-abc] has been deployed and is serving 100 percent of traffic.
Service URL: https://practicals-hello-123456789012.asia-southeast1.run.app
```

(Your screen may show tick marks instead of `OK`.)

What the options mean:

- `--source` and `--function=hello`: build this folder, and call the function `hello`.
- `--base-image=python313`: run it on Google's Python 3.13 base, which Google keeps patched for you.
- `--allow-unauthenticated`: anyone with the address may call it. Right for a public web API, wrong for private data.
- `--max-instances=2`: never run more than two copies, so a flood of calls cannot run up a bill.

### Step 6: Call it

```bash
export URL=$(gcloud run services describe practicals-hello --region="$REGION" --format="value(status.url)")
echo "Your API: $URL"
```

```bash
# real account only
curl -s "$URL/?name=Asha"; echo
```

**You should see:** `{"message":"Hello, Asha!"}`. You can open the address in your browser too.

### Step 7: Read its logs

Everything your function prints, and every call to it, goes to Cloud Logging by itself.

```bash
gcloud run services logs read practicals-hello --region="$REGION" --limit=10
```

**You should see** lines like `GET 200 https://practicals-hello-....run.app/?name=Asha`. `200` means the call worked.

### Step 8: See what the deploy made for you

A source deploy also makes an Artifact Registry repository for the built container, and a Cloud Storage bucket for your uploaded code. They do not start with `practicals-`, so remember them. The clean-up script deletes them.

```bash
gcloud artifacts repositories list --location="$REGION" --format="table(name.basename(), format)"
gcloud storage buckets list --format="value(name)" --filter="name~^run-sources-"
```

**You should see:**

```text
REPOSITORY               FORMAT
cloud-run-source-deploy  DOCKER
run-sources-practicals-1225-a1b2c3-asia-southeast1
```

## Optional paid part: no cold starts

Do this only if you want to. Nothing later in the course depends on it.

When nobody calls your function for a while, Cloud Run stops every copy. The next call then waits a second or two while a copy starts: a **cold start**. Keeping one copy always warm removes that wait, but you pay for it all the time.

**Cost:** one warm copy with 1 vCPU and 512 MiB of memory costs about USD 0.0135 an hour in `asia-southeast1` (USD 0.0000025 per vCPU-second and USD 0.0000025 per GiB-second while idle), about USD 10 a month, before the free monthly amounts. Prices are on the [Cloud Run pricing page](https://cloud.google.com/run/pricing).

1. Keep one copy warm:

```bash
gcloud run services update practicals-hello --region="$REGION" --min-instances=1
gcloud run services describe practicals-hello --region="$REGION" --format=yaml \
  | grep "minScale" || echo "No minimum is set"
```

**You should see:** `autoscaling.knative.dev/minScale: '1'`

2. Call it a few times. Even after ten quiet minutes, it answers at once.

3. Set it back to zero when you are done. The lab's clean-up deletes the whole service too.

```bash
gcloud run services update practicals-hello --region="$REGION" --min-instances=0
```

**You should see:** `Service [practicals-hello] revision [practicals-hello-00003-xyz] has been deployed and is serving 100 percent of traffic.`

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `functions-framework: command not found` | The virtual environment is not active | Run the first three lines of step 3 again |
| `curl: (7) Failed to connect to localhost port 8080` | The function did not start | Run `cat lab-files/function.log` and read the error |
| `Address already in use` in `lab-files/function.log` | Something else uses port 8080 | Run `kill %1` or close and reopen Cloud Shell, then step 3 again |
| `PERMISSION_DENIED: Build failed because the default service account is missing required IAM permissions` | Step 4 was skipped, or has not reached every server yet | Run step 4, wait two minutes, then step 5 again |
| `Building Container... Failed` | The code does not build | Open the link after `Logs are available at` and read the last red lines |
| `Error: Forbidden. Your client does not have permission` when you call the URL | The service is not public | Run step 5 again with `--allow-unauthenticated`. Some work accounts do not allow public services at all |
| `API [run.googleapis.com] not enabled` | Step 1 did not finish | Run step 1 again and wait a minute |

## Check

```bash
bash labs/08-serverless/check.sh
```

**You should see:** `PASS: practicals-hello is ready at https://practicals-hello-123456789012.asia-southeast1.run.app`

On a real account, the check also calls the function.

## Clean up

The script deletes the service, the `cloud-run-source-deploy` repository and the `run-sources-...` bucket that the deploy made (or `..._cloudbuild` with older `gcloud` versions), and the role from step 4.

```bash
bash labs/08-serverless/cleanup.sh
```

**You should see:** `Deleted service practicals-hello and what its deploy made`

## New words

- **Serverless:** you give the cloud your code, and it runs it when called. No server to look after.
- **Cloud Run:** Google Cloud's service that runs containers when they are called.
- **Cloud Run functions:** a Cloud Run service made from one function, built for you.
- **Functions Framework:** a library that turns a function into a small web server, on your machine and in the cloud.
- **Source deploy:** deploying from code. Google builds the container for you with **Cloud Build**.
- **Base image:** the operating system and language a container starts from, like `python313`.
- **Revision:** one deployed version of a Cloud Run service.
- **Cold start:** the short wait when the first copy of a service has to start.
- **Instance:** one running copy of a Cloud Run service.

## What you learned

- Run code on your own machine first, then deploy the same code unchanged.
- Cloud Run starts copies when calls come in, and scales to zero when they stop, so idle costs nothing.
- `--max-instances` puts a ceiling on how much a public service can cost.

**Try it yourself:** change the message in `main.py` to `Hi there, {name}!`, run step 5 again, and call the URL. Then run `gcloud run revisions list --service=practicals-hello --region="$REGION"` to see both revisions.
