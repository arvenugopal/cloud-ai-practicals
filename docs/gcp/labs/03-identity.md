# Lab 03: Identity

## What you will build

A **service account** (a robot identity for programs) that may only read files in Cloud Storage, and proof that it is stopped when it tries anything else. If you have a second Google account, you also give it read-only access to your project.

## Before you start

- [ ] Labs 01 and 02 are done.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.
- [ ] Optional: a second Google account (a friend's, or another Gmail of yours) for Part A.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. IAM and service accounts are free. |

## How access works in Google Cloud

Google Cloud asks three questions every time anyone does anything:

1. **Who?** A **principal**: a person (`user:you@gmail.com`), a group, or a service account.
2. **What may they do?** A **role**: a named list of permissions, like **Viewer** or **Storage Object Viewer**.
3. **Where?** The project, or one bucket, server or other resource.

A **role binding** joins the three: "this principal has this role on this project". All the bindings on a project make up its **IAM policy**. If no binding allows an action, the answer is no.

## Steps

### Step 1: Set up the shell

```bash
export PROJECT_ID=$(gcloud config get project)
export REGION=asia-southeast1
export ME=$(gcloud config get account)
echo "Project: $PROJECT_ID  You: $ME"
```

**You should see:** `Project: practicals-1225-a1b2c3  You: you@gmail.com`

### Step 2: See who has access today

```bash
gcloud projects get-iam-policy "$PROJECT_ID" \
  --flatten="bindings[].members" \
  --format="table(bindings.role, bindings.members)"
```

**You should see** a short list. Your own account has `roles/owner`, which allows everything. Google also adds a few service accounts of its own, such as `service-123456789012@compute-system.iam.gserviceaccount.com`. Leave those alone.

### Part A (optional): Give a second person read-only access

Skip this part if you do not have a second Google account. Nothing later depends on it.

1. Put the other person's Google email address in a variable, then give them the **Viewer** role:

```bash
export FRIEND_EMAIL="friend@gmail.com"   # change this to the second account
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="user:$FRIEND_EMAIL" --role="roles/viewer" \
  --condition=None --format=none
```

**You should see:** `Updated IAM policy for project [practicals-1225-a1b2c3].`

2. Ask them to open the [console](https://console.cloud.google.com), choose the project **GCP practicals**, open **Cloud Storage**, and click **Create**.

**They should see** the project and its pages, but when they try to create something, an error like `You need additional access to the project` or `Permission 'storage.buckets.create' denied`. Viewer means look, never change.

### Step 3: Make a service account

A **service account** is an identity for a program, not a person. It has no password. Programs on Google Cloud use it to call other services.

```bash
gcloud iam service-accounts create practicals-reader \
  --display-name="Practicals reader (lab 03)" \
  --description="Can only read files in Cloud Storage. Made by gcp-practicals lab 03."
export SA_EMAIL="practicals-reader@${PROJECT_ID}.iam.gserviceaccount.com"
gcloud iam service-accounts list --filter="email:practicals-reader" \
  --format="table(email, displayName)"
```

**You should see:**

```text
Created service account [practicals-reader].
EMAIL                                                            DISPLAY_NAME
practicals-reader@practicals-1225-a1b2c3.iam.gserviceaccount.com  Practicals reader (lab 03)
```

### Step 4: Give it one narrow role

**Storage Object Viewer** (`roles/storage.objectViewer`) lets it list and read files in buckets. Nothing else: it cannot make buckets, delete files, or even list the buckets themselves.

```bash
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:$SA_EMAIL" --role="roles/storage.objectViewer" \
  --condition=None --format=none
gcloud projects get-iam-policy "$PROJECT_ID" \
  --flatten="bindings[].members" --filter="bindings.members:practicals-reader" \
  --format="table(bindings.role)"
```

**You should see:**

```text
Updated IAM policy for project [practicals-1225-a1b2c3].
ROLE
roles/storage.objectViewer
```

To see every permission inside a role, run `gcloud iam roles describe roles/storage.objectViewer`.

### Step 5: Let yourself act as the service account

To prove what the service account can and cannot do, you will **impersonate** it: run commands as the service account instead of as yourself.

Impersonating needs one more role, **Service Account Token Creator** (`roles/iam.serviceAccountTokenCreator`), on that one service account. Even the project Owner does not have it by default, because acting as someone else is a strong power. You give it only to yourself, and only on this one service account.

```bash
gcloud iam service-accounts add-iam-policy-binding "$SA_EMAIL" \
  --member="user:$ME" --role="roles/iam.serviceAccountTokenCreator" \
  --format=none
echo "Waiting 60 seconds for the change to reach every Google server ..."
sleep 60
```

**You should see:** `Updated IAM policy for serviceAccount [practicals-reader@...].` and then the waiting line.

### Step 6: Prove the narrow identity is stopped

1. Try to make a bucket as the service account:

```bash
gcloud storage buckets create "gs://practicals-lab03-$PROJECT_ID" --location="$REGION" \
  --impersonate-service-account="$SA_EMAIL"
```

**You should see** a warning that the command uses impersonation, then an error:

```text
WARNING: This command is using service account impersonation. All API calls will be executed as [practicals-reader@practicals-1225-a1b2c3.iam.gserviceaccount.com].
ERROR: (gcloud.storage.buckets.create) HTTPError 403: practicals-reader@practicals-1225-a1b2c3.iam.gserviceaccount.com does not have storage.buckets.create access to the Google Cloud project. Permission 'storage.buckets.create' denied on resource (or it may not exist).
```

That error is the success of this step. The role has no `storage.buckets.create` permission, so the answer is no.

2. Try to list servers as the service account:

```bash
gcloud compute instances list --impersonate-service-account="$SA_EMAIL"
```

**You should see:**

```text
ERROR: (gcloud.compute.instances.list) Some requests did not succeed:
 - Required 'compute.instances.list' permission for 'projects/practicals-1225-a1b2c3'
```

3. Now run a command as yourself, with no impersonation:

```bash
gcloud compute instances list
```

**You should see:** `Listed 0 items.` You are the Owner, so you may list servers. You have none yet.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Permission 'iam.serviceAccounts.getAccessToken' denied` | The Token Creator role from step 5 has not reached every server yet, or step 5 was skipped | Wait two minutes and try again. If it still fails, run step 5 again |
| `Service account practicals-reader already exists` | You ran step 3 before | Fine. Run the `export SA_EMAIL=...` line from step 3 and go on |
| `INVALID_ARGUMENT: User ... does not exist` in Part A | The email in `FRIEND_EMAIL` is not a Google account | Check the address. It must be a Google account, such as a Gmail address |
| `INVALID_ARGUMENT: Policy members must be of the form "<type>:<value>"` | A variable is empty because Cloud Shell restarted | Run step 1 again, and the `export SA_EMAIL=...` line from step 3 |
| The bucket in step 6 **was** made | You forgot `--impersonate-service-account`, so it ran as you | Delete it with `gcloud storage buckets delete gs://practicals-lab03-$PROJECT_ID` and run step 6 again |
| `API [iam.googleapis.com] not enabled` | Lab 02 Part D was skipped | Run `gcloud services enable iam.googleapis.com` |

## Check

```bash
bash labs/03-identity/check.sh
```

**You should see:** `PASS: practicals-reader exists and has only roles/storage.objectViewer on the project`

## Clean up

The clean-up removes the role bindings first, then deletes the service account. It also removes any `roles/viewer` you gave to a person in Part A.

```bash
bash labs/03-identity/cleanup.sh
```

**You should see:** `Deleted service account practicals-reader and its role bindings`

## New words

- **IAM (Identity and Access Management):** decides who may do what, where.
- **Principal:** who is asking: a user, a group or a service account.
- **Role:** a named list of permissions, like `roles/viewer`.
- **Permission:** one action, like `storage.buckets.create`.
- **Role binding:** "this principal has this role here".
- **IAM policy:** all the role bindings on a project or resource.
- **Service account:** an identity for a program. It has an email address but no password.
- **Impersonation:** running a command as a service account, to act with its rights.
- **Service Account Token Creator:** the role that allows impersonation of one service account.
- **Least privilege:** give each identity only the rights it needs, nothing more.

## What you learned

- Every action is checked against the IAM policy. No binding means no.
- Service accounts are for programs, and should get one narrow role each.
- You can test a narrow identity safely by impersonating it.

**Try it yourself:** list the files in a bucket as the service account. Do lab 04 first, keep this service account (run its clean-up later), then run `gcloud storage ls "gs://practicals-lab04-$PROJECT_ID" --impersonate-service-account="$SA_EMAIL"`. It works, because listing files is inside Storage Object Viewer.
