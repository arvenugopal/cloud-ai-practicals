# Lab G08: Human approval and data protection

## What you will build

Two kinds of human approval for the CloudOps assistant, and the data protection around them:

1. **Tool confirmation:** ADK stops before a tool runs and asks the person in the chat "yes or no?".
2. **An approval workflow:** the agent raises a change request and puts it on an approvals queue. Later, a different person with the approver role approves it. The agent picks up the decision and carries on. Its tool is a **long-running tool**: it answers "pending" at once, and the real answer arrives minutes or days later.
3. **Data protection:** personal data is redacted before it is stored or sent, and every paid service is pinned to Singapore.

```text
$ python lab-files/g08/approvals.py request "Resize db-orders, it is slow"
Answer: Sent CR-0002 (resize db-orders) to the approvers. Waiting for a decision.
$ python lab-files/g08/approvals.py approve CR-0002 --by alice
APPROVED: CR-0002 by alice. The decision is on the queue.
$ python lab-files/g08/approvals.py resume
Answer: CR-0002 was approved by alice. It can now be carried out.
```

The queue is a folder of files on the free path, the **Pub/Sub emulator** if you have Docker, and real **Pub/Sub** in the optional paid part, with **Sensitive Data Protection** (the service once called Cloud DLP).

## Before you start

- [ ] Labs G01 and G02 are done, and you did lab S3 (change requests and the approval policy).
- [ ] You are in the `ai-agent-labs` folder.
- [ ] For the optional paid part only: the paid part of lab G01, and gcp-practicals lab 18 (Pub/Sub).

## Time and cost

| Time | Cost |
| --- | --- |
| 50 minutes | USD 0. **Optional paid part:** Pub/Sub and Sensitive Data Protection, both inside their free tiers: USD 0. |

## Steps

### Step 1: Set up the shell

```bash
. gcp/.venv/bin/activate
export CLOUDOPS_MODEL=fake G08_DIR=lab-files/g08 CLOUDOPS_STATE_DIR=lab-files/g08/state
mkdir -p lab-files/g08
cp -r gcp/G08-approval-data-protection/${FROM:-start}/. lab-files/g08/
ls lab-files/g08
```

**You should see:** `approvals.py  protect.py`

`CLOUDOPS_STATE_DIR` is where change requests are kept (lab S3). `G08_DIR` holds this lab's queue and its sessions.

### Step 2: Fill the gaps

Open `lab-files/g08/approvals.py`.

**TODO 1** (in `confirm_agent`): make ADK ask the person before the tool runs. Replace the TODO line and the `tools=[...]` line under it with:

```python
                 tools=[FunctionTool(create_change_request, require_confirmation=True)])
```

**TODO 2** (in `approval_agent`): make the tool long-running. Replace the TODO line and the `tools=[...]` line under it with:

```python
                 tools=[LongRunningFunctionTool(create_change_request)])
```

### Step 3: Tool confirmation, no and yes

```bash
python lab-files/g08/approvals.py confirm "Restart report-01, its CPU is high" --answer no
python lab-files/g08/approvals.py confirm "Restart report-01, its CPU is high" --answer yes
```

**You should see:**

```text
cloudops_assistant: calls create_change_request {"resource_id": "report-01", "action": "restart", "reason": "Asked by the user: Restart report-01, its CPU is high"}
ADK asks the person: Please approve or reject the tool call create_change_request() by responding with a Functi
The person answers: no
Answer: {"error": "This tool call is rejected."}
Change requests now: 0
cloudops_assistant: calls create_change_request {"resource_id": "report-01", "action": "restart", "reason": "Asked by the user: Restart report-01, its CPU is high"}
ADK asks the person: Please approve or reject the tool call create_change_request() by responding with a Functi
The person answers: yes
Answer: Raised change request CR-0001 to restart report-01 (staging). Status: pending. A person must approve it before anything changes.
Change requests now: 1
```

The model asked for the tool both times. ADK did not run it; it sent the app a special call, `adk_request_confirmation`, and waited. The app (here, the `--answer` flag; in a real app, a button) sent back `{"confirmed": false}` or `{"confirmed": true}`. Only then did the tool run, or not.

Tool confirmation is for the person in the chat: "do you really want me to do this?". It is not an approval: the same person who asked says yes. For a change in prod you need a second person. That is the next step.

### Step 4: Raise a request that waits for an approver

```bash
python lab-files/g08/approvals.py request "Resize db-orders, it is slow"
cut -c1-120 lab-files/g08/bus/cloudops-approvals.jsonl
```

**You should see:**

```text
cloudops_assistant: calls create_change_request {"resource_id": "db-orders", "action": "resize", "reason": "Asked by the user: Resize db-orders, it is slow"}
Answer: Sent CR-0002 (resize db-orders) to the approvers. Waiting for a decision.
{"id": "CR-0002", "action": "resize", "resource_id": "db-orders", "environment": "prod", "reason": "Asked by the user: R
```

The program ended. The request is on the queue, and the conversation is saved in `lab-files/g08/sessions.db` (lab G05), waiting. Nothing changed in the "cloud".

### Step 5: The approver's inbox

```bash
python lab-files/g08/approvals.py inbox
```

**You should see:**

```text
CR-0001  restart report-01 (staging)  asked by cloudops-assistant
CR-0002  resize db-orders (prod)  asked by cloudops-assistant
2 request(s) wait for an approver.
```

### Step 6: Approve, the wrong way and the right way

```bash
python lab-files/g08/approvals.py approve CR-0002 --by cloudops-assistant --kind agent || echo "exit code $?"
python lab-files/g08/approvals.py approve CR-0002 --by alice
```

**You should see:**

```text
BLOCKED: CR-0002 not approved: only a person may approve a change request
exit code 3
APPROVED: CR-0002 by alice. The decision is on the queue.
```

The approval goes through the same policy as lab S3: only a person with the approver role, and never the one who asked.

### Step 7: The agent picks up the decision

```bash
python lab-files/g08/approvals.py resume
python lab-files/g08/approvals.py resume
```

**You should see:**

```text
Answer: CR-0002 was approved by alice. It can now be carried out.
No decisions yet.
```

`resume` read the decision from the queue and sent it to the waiting conversation as the long-running tool's final result, with the same call id. The model read it and answered. The second `resume` found nothing new: each message is read once.

### Step 8: Carry it out

```bash
cloudops cr execute CR-0002
cloudops cr execute CR-0001 || echo "exit code $?"
```

**You should see:**

```text
EXECUTED (simulated): CR-0002 resize db-orders. Status: done (simulated)
BLOCKED: CR-0001 blocked: the request is pending, not approved. A person must approve it first.
exit code 3
```

### Step 9 (optional): The same queue on the Pub/Sub emulator

The Pub/Sub emulator runs Pub/Sub on your machine, free. The Python client talks to it when `PUBSUB_EMULATOR_HOST` is set, with no other change.

```bash
# needs docker
docker run -d --name ai-labs-pubsub -p 8085:8085 gcr.io/google.com/cloudsdktool/google-cloud-cli:emulators \
  gcloud beta emulators pubsub start --project=ai-agent-labs-local --host-port=0.0.0.0:8085
sleep 8
export PUBSUB_EMULATOR_HOST=localhost:8085
python lab-files/g08/approvals.py request "Stop gpu-test-01, nobody uses it"
python lab-files/g08/approvals.py approve CR-0003 --by alice
python lab-files/g08/approvals.py resume
unset PUBSUB_EMULATOR_HOST
docker rm -f ai-labs-pubsub
```

**You should see** the same three answers as steps 4, 6 and 7, for CR-0003. The image is about 1 GB the first time. In Cloud Shell, use `gcloud beta emulators pubsub start --project=ai-agent-labs-local` in a second tab instead of Docker.

### Step 10: Keep personal data out

Approvals carry free text, and free text carries names, emails and phone numbers. Redact before you store or send:

```bash
python lab-files/g08/protect.py redact "Page alice@example.com on +65 9123 4567 about web-01"
```

**You should see:**

```text
Backend: presidio, patterns only
Page <EMAIL_ADDRESS> on <PHONE_NUMBER> about web-01
```

That is Microsoft Presidio, the same redactor as lab S3. The paid part sends the same text to Sensitive Data Protection instead.

### Step 11: Know where your data lives

```bash
python lab-files/g08/protect.py residency
```

**You should see:**

```text
Region for every paid part: asia-southeast1
  Gemini calls (G01 to G11)          genai.Client(vertexai=True, location=asia-southeast1) regional endpoint
  Model Armor (G07)                  modelarmor.asia-southeast1.rep.googleapis.com        regional endpoint
  Sensitive Data Protection (G08)    parent=projects/P/locations/asia-southeast1          processing location
  Pub/Sub approvals (G08)            --message-storage-policy-allowed-regions=asia-southeast1 where messages are stored
  Sessions and Memory Bank (G05)     Agent Runtime instance in asia-southeast1            regional resource
  BigQuery vectors (G06)             dataset location asia-southeast1                     regional dataset
  Cloud Run service (G11)            --region=asia-southeast1                             regional service
```

**Data residency** means the data is stored and processed only in the places you allow. Each service has its own switch, and one forgotten switch breaks the promise. Pub/Sub is global by default, so its topics need a message storage policy. Gemini's global endpoint is cheaper for some models but may process anywhere. For a whole organisation, the **resource locations** organisation policy (gcp-practicals lab 22) blocks resources outside the regions you list.

## Optional paid part: Pub/Sub and Sensitive Data Protection in Singapore

**Cost** (pricing pages checked December 2026). Pub/Sub: the first 10 GiB of messages a month are free; this lab sends a few KB. Sensitive Data Protection: the first 1 GiB of content inspected and transformed a month is free; this lab sends a few hundred bytes (each request counts at least 1 KB). Topics and subscriptions with no messages cost nothing. USD 0.

1. Do paid steps 1 and 2 of lab G01 if this is a new shell. Switch the two APIs on:

   ```bash
   # real account only
   gcloud services enable pubsub.googleapis.com dlp.googleapis.com
   ```

2. Make the two topics with their messages stored in Singapore only, and their subscriptions, all with the course labels:

   ```bash
   # real account only
   for topic in cloudops-approvals cloudops-decisions; do
     gcloud pubsub topics create "$topic" --message-storage-policy-allowed-regions=asia-southeast1 \
       --labels=course=ai-agent-labs,track=gcp,lab=g08
     gcloud pubsub subscriptions create "$topic-sub" --topic="$topic" --message-retention-duration=1d \
       --labels=course=ai-agent-labs,track=gcp,lab=g08
   done
   ```

   **You should see** `Created topic [projects/.../topics/cloudops-approvals].` and `Created subscription [...]` twice each.

3. Run the approval workflow on real Pub/Sub:

   ```bash
   # real account only
   python lab-files/g08/approvals.py --bus pubsub request "Stop gpu-test-01, nobody uses it"
   python lab-files/g08/approvals.py --bus pubsub approve CR-0003 --by alice
   python lab-files/g08/approvals.py --bus pubsub resume
   ```

   **You should see** the same three answers as steps 4, 6 and 7. Use the request id that `request` printed.

4. Redact with Sensitive Data Protection, processed in Singapore:

   ```bash
   # real account only
   python lab-files/g08/protect.py redact --dlp "Page Alice Tan at alice@example.com on +65 9123 4567 about web-01"
   ```

   **You should see** `Backend: Sensitive Data Protection` and `Page [PERSON_NAME] at [EMAIL_ADDRESS] on [PHONE_NUMBER] about web-01`. It found the name too, which Presidio without a language model cannot.

5. Delete the subscriptions and the topics:

   ```bash
   # real account only
   for topic in cloudops-approvals cloudops-decisions; do
     gcloud pubsub subscriptions delete "$topic-sub" --quiet
     gcloud pubsub topics delete "$topic" --quiet
   done
   ```

   **You should see** `Deleted subscription [...]` and `Deleted topic [...]` twice each. Sensitive Data Protection made nothing to delete.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `confirm` answers without `ADK asks the person:` | TODO 1 is open | Step 2 |
| `request` answers `Raised change request ...` instead of `Sent ... to the approvers` | TODO 2 is open | Step 2 |
| `NOT FOUND: no change request CR-0002` | `CLOUDOPS_STATE_DIR` is not the same as in step 1 | `export CLOUDOPS_STATE_DIR=lab-files/g08/state` |
| `resume` prints `No decisions yet.` after an approval | The decision was already read, or the approval used another `--bus` | Approve again with the same `--bus` as the request |
| `google.api_core.exceptions.ServiceUnavailable: 503 failed to connect to all addresses` | `PUBSUB_EMULATOR_HOST` is set but no emulator runs | `unset PUBSUB_EMULATOR_HOST`, or start the emulator |
| `ERROR: (gcloud.pubsub.topics.create) ... violates constraint constraints/gcp.resourceLocations` (paid part) | An organisation policy forbids that region | Use a region your organisation allows, in every paid part |
| `403 ... dlp.googleapis.com ... has not been used in project` (paid part) | The API is off | Paid step 1 |

## Check

```bash
bash gcp/G08-approval-data-protection/check.sh
```

**You should see:** `PASS: confirmation stops the tool, a person approves through the queue, the agent resumes, and personal data is redacted`

## Clean up

```bash
bash gcp/G08-approval-data-protection/cleanup.sh
```

**You should see:** `Deleted lab-files/g08`

The clean-up also removes the `ai-labs-pubsub` container if it still runs. Paid step 5 deletes the topics; `bash gcp/cleanup-track.sh --lab g08` checks.

## New words

- **Tool confirmation:** ADK pauses before a tool and asks the person in the chat. `FunctionTool(..., require_confirmation=True)`.
- **Long-running tool:** a tool that answers "pending" now and gets its final result later, sent in as a function response with the same id. `LongRunningFunctionTool`.
- **Approval workflow:** a request, a queue, a different person with the right role, and a decision that comes back.
- **Pub/Sub emulator:** Pub/Sub on your own machine, for development. The client uses it when `PUBSUB_EMULATOR_HOST` is set.
- **Sensitive Data Protection:** Google Cloud's service to find and redact personal data. It was called Cloud DLP.
- **Data residency:** keeping data stored and processed only in the regions you choose.

## What you learned

- The difference between "are you sure?" (confirmation) and "someone else agrees" (approval).
- How an agent can wait days for a person, without a program running all that time.
- Why the approval goes through a policy, not through the model.
- How to redact personal data, and how to pin every service to one region.

**Try it yourself:** add a reject command that publishes `{"status": "rejected"}`, and make `resume` tell the agent why. Then make `inbox` show only requests for `prod`, because staging changes may need no approver in your team.
