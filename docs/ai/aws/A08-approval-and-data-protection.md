# Lab A08: Human approval with Step Functions, and personal data protection

## What you will build

A real approval workflow for the agent's change requests. The agent raises a request; an **AWS Step Functions** workflow publishes it to approvers and then waits, for up to a day, on a **task token**; a person approves or rejects it; only then does the workflow go on. Personal data is removed from the request before anyone else sees it.

```text
$ python3 lab-files/a08/approvals.py approve CR-0001 --as cloudops-assistant
BLOCKED: nobody may approve their own request
$ python3 lab-files/a08/approvals.py approve CR-0001 --as alice
CR-0001 approved by alice. Workflow: SUCCEEDED. Change request: done (simulated)
```

```text
agent --create_change_request--> store (CR-0001, pending)
      --start_execution--> Step Functions: AskForApproval --sns:publish.waitForTaskToken--> SNS topic --> SQS inbox / email
                                         (waits)  <--send_task_success / send_task_failure-- approver
                                         Execute (simulated) or Rejected
```

The free path runs real boto3 calls against **moto**, a fake AWS that runs on your machine, including Step Functions with the task token. The optional paid part runs the same code against your AWS account, and adds Amazon Comprehend for finding personal data.

## Before you start

- [ ] Lab [A02](A02-first-strands-agent.md) is done, and you did shared lab [S3](../shared/S3-evals-tracing-guards.md), step 10 (a person approves).
- [ ] For the optional paid part only: [aws-practicals](../../aws/index.md) labs 01 to 03, and lab 19 (serverless API and workflows) helps.

## Time and cost

| Time | Cost |
| --- | --- |
| 50 minutes | USD 0 for the steps. The optional paid part costs less than USD 0.01. |

## Steps

### Step 1: Set up the shell and copy the start file

```bash
. .venv/bin/activate
export CLOUDOPS_STATE_DIR=lab-files/a08/state
mkdir -p lab-files/a08
cp aws/A08-approval-and-data-protection/start/approvals.py lab-files/a08/
echo "Model: ${CLOUDOPS_MODEL:-fake}"
```

**You should see:** `Model: fake`

### Step 2: Start a fake AWS on your machine

`moto_server` answers AWS API calls on a local port. Step Functions in moto only stores workflows unless you switch on running them, which the `curl` line does. The three `export` lines send boto3 to moto with made-up keys: nothing reaches AWS.

```bash
moto_server -p 5088 > lab-files/a08/moto.log 2>&1 &
echo $! > lab-files/a08/moto.pid
cloudops wait-for http://127.0.0.1:5088/moto-api/
curl -s -X POST http://127.0.0.1:5088/moto-api/config -d '{"stepfunctions": {"execute_state_machine": true}}' > /dev/null
export AWS_ENDPOINT_URL=http://127.0.0.1:5088
export AWS_ACCESS_KEY_ID=testing AWS_SECRET_ACCESS_KEY=testing AWS_REGION=ap-southeast-1
```

**You should see:** `Up: http://127.0.0.1:5088/moto-api/`

### Step 3: Read the workflow

```bash
python3 -c "
import json
asl = json.load(open('aws/A08-approval-and-data-protection/approval.asl.json'))
for name, state in asl['States'].items():
    print(name, '|', state['Type'], '|', state.get('Resource', ''))"
```

**You should see:**

```text
AskForApproval | Task | arn:aws:states:::sns:publish.waitForTaskToken
Execute | Pass |
Rejected | Fail |
```

The workflow is written in Amazon States Language. `.waitForTaskToken` on the end of the SNS resource changes everything: Step Functions publishes the message, puts a one-time **task token** in it (`$$.Task.Token`), and then waits. Nothing moves until someone sends that token back with `SendTaskSuccess` or `SendTaskFailure`, or a day passes (`TimeoutSeconds`). The workflow costs nothing while it waits.

### Step 4: Fill the gaps

Open `lab-files/a08/approvals.py`.

`TODO 1` in `request`: the reason a user typed can hold a phone number or an email address, and the approval message goes to a whole team. Send a redacted copy:

```python
        message = {**cr, "reason": redact(cr["reason"])}
```

`TODO 2` in `decide`: ask the shared policy from lab S3 before anything else, so the agent (or anyone without the approver role) can not approve:

```python
    decision = check_tool_call("approve_change_request", {"id": cr_id}, caller, store.get(cr_id))
    if not decision.allow:
        print(f"BLOCKED: {decision.reason}")
        return
```

`TODO 3` in `decide`: send the token back to the waiting workflow:

```python
        sfn.send_task_success(taskToken=tokens[cr_id]["token"], output=json.dumps({"approved": True, "by": person}))
```

### Step 5: Make the topic, inbox, role and workflow

```bash
python3 lab-files/a08/approvals.py setup
```

**You should see:**

```text
Topic:         arn:aws:sns:ap-southeast-1:123456789012:cloudops-approvals
Inbox queue:   http://127.0.0.1:5088/123456789012/cloudops-approvals-inbox
State machine: arn:aws:states:ap-southeast-1:123456789012:stateMachine:cloudops-change-approval
```

The SQS queue is the approvers' inbox here. In the paid part you also get the message by email. `123456789012` is moto's made-up account.

### Step 6: The agent raises two requests

```bash
python3 lab-files/a08/approvals.py request "Restart report-01, its CPU is high. Call me on +65 9123 4567 or mail bob@example.com."
python3 lab-files/a08/approvals.py request "Stop gpu-test-01, nobody uses it."
```

**You should see:**

```text
Agent: Raised change request CR-0001 to restart report-01 (staging). Status: pending. A person must approve it before anything changes.
CR-0001 is waiting for a person. Reason sent to approvers: Asked by the user: Restart report-01, its CPU is high. Call me on <PHONE_NUMBER> or mail <EMAIL_ADDRESS>.
Agent: Raised change request CR-0002 to stop gpu-test-01 (dev). Status: pending. A person must approve it before anything changes.
CR-0002 is waiting for a person. Reason sent to approvers: Asked by the user: Stop gpu-test-01, nobody uses it.
```

The agent's only write tool is `create_change_request`. Each request starts one workflow run, which is now waiting.

### Step 7: Read the inbox, as an approver

```bash
python3 lab-files/a08/approvals.py inbox
```

**You should see:**

```text
CR-0001: restart report-01 (staging), asked by cloudops-assistant. Reason: Asked by the user: Restart report-01, its CPU is high. Call me on <PHONE_NUMBER> or mail <EMAIL_ADDRESS>.
CR-0002: stop gpu-test-01 (dev), asked by cloudops-assistant. Reason: Asked by the user: Stop gpu-test-01, nobody uses it.
```

The phone number and email never left your machine in the message. The task tokens are saved in `lab-files/a08/tokens.json`, not printed: a token is as good as an approval, so treat it like a password.

### Step 8: Approve one, reject one, and let the agent try

```bash
python3 lab-files/a08/approvals.py approve CR-0001 --as cloudops-assistant
python3 lab-files/a08/approvals.py approve CR-0001 --as alice
python3 lab-files/a08/approvals.py reject CR-0002 --as alice
python3 lab-files/a08/approvals.py status
```

**You should see:**

```text
BLOCKED: nobody may approve their own request
CR-0001 approved by alice. Workflow: SUCCEEDED. Change request: done (simulated)
CR-0002 rejected by alice. Workflow: FAILED. Change request: rejected
CR-0002: FAILED
CR-0001: SUCCEEDED
```

Three layers kept the change safe: the agent has no approve tool, the policy refuses an approval from whoever raised the request, and the workflow can not move without the token. `FAILED` for CR-0002 is the workflow's `Rejected` state: a failure on purpose, so your monitoring can count rejections.

### Step 9: See where the personal data is, and is not

```bash
grep -c "9123 4567" lab-files/a08/state/change_requests.json
grep -c "9123 4567" lab-files/a08/tokens.json || true
```

**You should see** `1`, then `0`. The change request store is the system of record and keeps what the user typed; lock it down like any database. Everything that goes out to people, logs and other systems is redacted.

## Optional paid part: Step Functions, SNS and Comprehend in your account

The same program against real AWS. You also subscribe your email to the topic, so you get the approval message, and switch PII detection to **Amazon Comprehend**.

| What | Price in ap-southeast-1 | This part |
| --- | --- | --- |
| Step Functions Standard, state transitions | first 4,000 a month free, then USD 0.000025 each | about 10 |
| Amazon SNS | first 1 million requests and 1,000 emails a month free | a few |
| Amazon SQS | first 1 million requests a month free | about 20 |
| Amazon Comprehend `DetectPiiEntities` | USD 0.0001 per unit of 100 characters, at least 3 units a request | about 10 units |
| Amazon Nova Lite tokens (if you use `CLOUDOPS_MODEL=bedrock`) | USD 0.081 in, USD 0.324 out, per 1 million | about 3,000 tokens |
| **Total** | | **less than USD 0.01** |

Prices from the [Step Functions](https://aws.amazon.com/step-functions/pricing/), [SNS](https://aws.amazon.com/sns/pricing/) and [Comprehend](https://aws.amazon.com/comprehend/pricing/) pricing pages and the AWS Price List API for `ap-southeast-1`, read on 25 December 2026.

**P1. Leave moto.** Stop the fake AWS and remove its settings from this shell, then check you are signed in to the real one.

```bash
# real account only
bash aws/A08-approval-and-data-protection/cleanup.sh
mkdir -p lab-files/a08
cp aws/A08-approval-and-data-protection/solution/approvals.py lab-files/a08/
unset AWS_ENDPOINT_URL AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY
export AWS_REGION=ap-southeast-1 CLOUDOPS_STATE_DIR=lab-files/a08/state
aws sts get-caller-identity --query Account --output text
```

**You should see** your own account ID. If you filled the gaps yourself, copy your file back instead of the solution.

**P2. Make the resources.**

```bash
# real account only
python3 lab-files/a08/approvals.py setup
echo "PAID=yes" > lab-files/a08/paid.env
```

**You should see** the three ARNs, with your account ID in them.

**P3. Get the messages by email too.** Use your own address. AWS sends a confirmation email first; click the link in it.

```bash
# real account only
TOPIC=$(python3 -c "import json; print(json.load(open('lab-files/a08/ids.json'))['topic'])")
aws sns subscribe --topic-arn "$TOPIC" --protocol email --notification-endpoint you@example.com
```

**You should see** `"SubscriptionArn": "pending confirmation"`, and an email from AWS Notifications.

**P4. Raise, read, approve, with Comprehend finding the personal data.**

```bash
# real account only
export CLOUDOPS_PII=comprehend
aws comprehend detect-pii-entities --language-code en --text "Call me on +65 9123 4567 or mail bob@example.com" \
  --query "Entities[].Type" --output text
python3 lab-files/a08/approvals.py request "Restart report-01, its CPU is high. Call me on +65 9123 4567 or mail bob@example.com."
python3 lab-files/a08/approvals.py inbox
python3 lab-files/a08/approvals.py approve CR-0001 --as alice
```

**You should see** `PHONE	EMAIL`, then the request with `<PHONE>` and `<EMAIL>` in the reason (Comprehend's names), then `Workflow: SUCCEEDED`. The email you got has the same redacted text, and a long `token` value.

**P5. Watch the run in the console.** Open the Step Functions console in Singapore, choose `cloudops-change-approval`, and open the execution. The graph shows `AskForApproval` with the time it waited, then `Execute`. Each run's input and output is kept for 90 days.

**P6. Delete it all.**

```bash
# real account only
bash aws/A08-approval-and-data-protection/cleanup.sh
```

**You should see** `Deleted state machine cloudops-change-approval`, the topic, the queue, the role, then `Deleted lab-files/a08`. Deleting the topic also removes your email subscription.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Not up after 30.0 seconds: http://127.0.0.1:5088/moto-api/` | moto did not start; port 5088 may be in use | `cat lab-files/a08/moto.log`, then run this lab's `cleanup.sh` and step 2 again |
| `botocore.exceptions.EndpointConnectionError: Could not connect to the endpoint URL: "http://127.0.0.1:5088/"` | moto stopped, or you are in a new terminal | Step 2 again |
| `FileNotFoundError: ... lab-files/a08/ids.json` | `setup` was not run against this moto | Do step 5 again (moto forgets everything when it stops) |
| `Workflow: RUNNING` after approve | Running workflows is not switched on in moto | Run the `curl` line from step 2, then steps 5 to 8 again |
| `CR-0001 is not in the inbox` | You approved before reading the inbox | Run `inbox` first |
| The phone number shows in step 7 | `TODO 1` is not done | Do step 4 |
| `TaskTimedOut` when you approve | The workflow waited longer than `TimeoutSeconds` | Raise a new request |
| `AccessDeniedException ... comprehend:DetectPiiEntities` | Your login may not use Comprehend | Add the permission, or skip P4's first command and `unset CLOUDOPS_PII` |
| `InvalidToken` from `send-task-success` | The token was already used, or is from another account or region | Each token works once. Raise a new request |

## Check

```bash
bash aws/A08-approval-and-data-protection/check.sh
```

**You should see:** `PASS: requests wait for a person, the agent can not approve its own, rejections stop the workflow, and personal data is redacted`

## Clean up

```bash
bash aws/A08-approval-and-data-protection/cleanup.sh
```

**You should see:** `Stopped moto` and `Deleted lab-files/a08`. If you did the paid part, first a `Deleted` line for each AWS resource.

## New words

- **Step Functions:** AWS's workflow service. A **state machine** is one workflow; an **execution** is one run of it.
- **Amazon States Language (ASL):** the JSON that describes a state machine's steps.
- **Task token:** a one-time key that a waiting step hands out. Whoever sends it back with `SendTaskSuccess` or `SendTaskFailure` decides what happens next.
- **Human in the loop:** a person must act before the agent's request takes effect.
- **moto:** a library and server that pretends to be AWS, for tests and learning.
- **PII (personal data):** anything that identifies a person, such as a name, phone number or email address.
- **Amazon Comprehend:** AWS's language service. `DetectPiiEntities` finds personal data in text.

## What you learned

- How to make an agent's write actions wait for a person, with a Step Functions task token.
- Why the approval needs layers: no approve tool, a policy, and a token.
- How to keep personal data out of what goes to other people and systems, with Presidio or Comprehend.
- How to run real AWS SDK code free against moto, and then unchanged against AWS.

**Try it yourself:** add a second approval step to `approval.asl.json` for prod: a `Choice` state after `AskForApproval` that checks `$.request.environment` and, for `prod`, waits on a second token from another person. Make `decide` refuse the second approval from the person who gave the first one.
