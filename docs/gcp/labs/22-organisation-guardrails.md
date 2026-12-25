# Lab 22: Organisation guardrails

## What you will build

A clear picture of Google Cloud's **resource hierarchy** (organisation, folders, projects) and of where your own project sits in it. An **IAM condition** that gives a service account access to some buckets only, and only until tomorrow, which you test. You read the **organisation policy** that applies to your project. The optional part, which needs a (free) organisation, makes a folder and sets a policy that allows new resources only in Singapore.

## Before you start

- [ ] Labs 01 to 04 are done. Lab 03 (IAM and impersonation) matters most.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0. IAM, IAM conditions, organisation policies and folders are free. Two empty buckets with one tiny file cost far less than a cent. Cloud Identity Free, used for an organisation in the optional part, is free. |

## Steps

### Step 1: Set up the shell

```bash
export PROJECT_ID=$(gcloud config get project)
export REGION=asia-southeast1
mkdir -p lab-files
gcloud services enable cloudresourcemanager.googleapis.com orgpolicy.googleapis.com iam.googleapis.com
echo "Project: $PROJECT_ID"
```

**You should see:** `Project: practicals-1225-a1b2c3`

### Step 2: Learn the resource hierarchy

Google Cloud arranges everything in a tree:

```text
Organisation (example.com)              <- the company. Policies here apply to everything below.
├── Folder: Production                   <- a department, a team, or an environment
│   ├── Project: shop-prod               <- billing, APIs and resources live in projects
│   └── Project: payments-prod
└── Folder: Development
    └── Project: shop-dev
        └── Resources: buckets, servers, databases ...
```

Two rules make this tree useful:

- **IAM is inherited:** a role given on a folder works in every project inside it.
- **Organisation policies are inherited:** a rule set on the organisation, like "only Singapore", applies to every folder and project below, unless a lower level is allowed to change it.

### Step 3: See where your project sits

```bash
gcloud projects get-ancestors "$PROJECT_ID"
gcloud organizations list
```

**You should see**, on a personal Free Trial account:

```text
ID                      TYPE
practicals-1225-a1b2c3  project
Listed 0 items.
```

Your project has **no organisation** above it. On a company account you would also see `folder` and `organization` lines. Everything in this lab except the optional part works either way.

### Step 4: Read the organisation policies on your project

An **organisation policy** is a guardrail: a rule about **what** may be made, whoever asks. IAM decides **who** may act. Google provides many **constraints**, like `gcp.resourceLocations` (where resources may live) or `iam.disableServiceAccountKeyCreation` (no downloadable keys).

```bash
gcloud org-policies list --project="$PROJECT_ID"
gcloud org-policies describe gcp.resourceLocations --project="$PROJECT_ID" --effective
```

**You should see** a short list, or `Listed 0 items.` on a personal account, and then a policy with `name: projects/123456789012/policies/gcp.resourceLocations` and no rules: nothing limits where you can make things. If you see `NOT_FOUND` or `PERMISSION_DENIED`, your project has no organisation or you may not read its policies: that is fine, go on.

Newer Google Cloud organisations get some guardrails switched on by themselves, like blocking service account keys and public buckets. They are called **secure-by-default** policies.

### Step 5: Make a service account and a condition

In a company, a contractor might need to read one team's buckets for one day. An **IAM condition** adds an "only if" to a role. This one says: only buckets whose name starts with `practicals-guard-`, and only until this time tomorrow.

```bash
gcloud iam service-accounts create practicals-contractor \
  --display-name="gcp-practicals lab 22: contractor"
export SA_EMAIL="practicals-contractor@${PROJECT_ID}.iam.gserviceaccount.com"
export EXPIRES=$(date -u -d '+1 day' +%Y-%m-%dT%H:%M:%SZ)
sed "s/EXPIRES/$EXPIRES/" labs/22-organisation-guardrails/condition.yaml > lab-files/condition.yaml
cat lab-files/condition.yaml
```

**You should see** `Created service account [practicals-contractor].` and the condition, with tomorrow's date and time in `timestamp("...")`. The **expression** is written in **CEL** (Common Expression Language): `&&` means "and".

### Step 6: Give the role with the condition

```bash
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:$SA_EMAIL" --role="roles/storage.objectViewer" \
  --condition-from-file=lab-files/condition.yaml --format=none
gcloud projects get-iam-policy "$PROJECT_ID" --flatten="bindings[].members" \
  --filter="bindings.members:practicals-contractor" \
  --format="table(bindings.role, bindings.condition.title)"
```

**You should see:**

```text
Updated IAM policy for project [practicals-1225-a1b2c3].
ROLE                          TITLE
roles/storage.objectViewer    practicals-guard-buckets-until-tomorrow
```

### Step 7: Make two buckets to test with

```bash
for name in "practicals-guard-$PROJECT_ID" "practicals-other-$PROJECT_ID"; do
  gcloud storage buckets create "gs://$name" --location="$REGION" \
    --uniform-bucket-level-access --public-access-prevention
  gcloud storage buckets update "gs://$name" --update-labels=course=gcp-practicals,lab=22
  echo "hello from $name" > lab-files/guard.txt
  gcloud storage cp lab-files/guard.txt "gs://$name/hello.txt"
done
gcloud iam service-accounts add-iam-policy-binding "$SA_EMAIL" \
  --member="user:$(gcloud config get account)" --role="roles/iam.serviceAccountTokenCreator" --format=none
```

**You should see** two buckets created, two files copied, and `Updated IAM policy for serviceAccount [...]`. The last command lets you act as the contractor, as in lab 03.

### Step 8: Test the condition as the contractor

Wait two minutes for the roles to reach every server, then:

```bash
# real account only
gcloud storage cat "gs://practicals-guard-$PROJECT_ID/hello.txt" --impersonate-service-account="$SA_EMAIL"
gcloud storage cat "gs://practicals-other-$PROJECT_ID/hello.txt" --impersonate-service-account="$SA_EMAIL" \
  || echo "Not allowed: the condition does not match this bucket"
```

**You should see** `hello from practicals-guard-...` for the first bucket, then a `403` error and `Not allowed: the condition does not match this bucket` for the second. The same role, on the same project, works on one bucket and not the other. After tomorrow's time, it works on neither, with no clean-up needed.

### Step 9 (optional, needs an organisation): A folder and a location guardrail

Skip this step unless your project is in an organisation and you are an **Organization Administrator** and **Organization Policy Administrator** there. Nothing later depends on it.

**How to get a free organisation:** sign up for **Cloud Identity Free** with a domain you own (you must prove you own it by adding a DNS record). Google then makes an organisation for that domain. You can move a project into it. The [Cloud Identity Free page](https://docs.cloud.google.com/identity/docs/how-to/set-up-cloud-identity-admin) has the steps. Moving a project into an organisation cannot easily be undone, so use a test project.

1. Find your organisation and make a folder in it:

```bash
export ORG_ID=$(gcloud organizations list --format="value(name.basename())" --limit=1)
gcloud resource-manager folders create --display-name=practicals-dev --organization="$ORG_ID"
gcloud resource-manager folders list --organization="$ORG_ID" --format="table(displayName, name)"
```

**You should see** `practicals-dev` with a name like `folders/123456789012`.

2. Allow new resources in Singapore only, for this project:

```bash
sed "s/PROJECT_ID/$PROJECT_ID/" labs/22-organisation-guardrails/location-policy.yaml \
  > lab-files/location-policy.yaml
gcloud org-policies set-policy lab-files/location-policy.yaml
```

**You should see** the policy printed back, with `allowedValues: - in:asia-southeast1-locations`.

3. Try to break the rule. Wait two minutes, then ask for a bucket in Iowa:

```bash
# real account only
gcloud storage buckets create "gs://practicals-iowa-$PROJECT_ID" --location=us-central1 \
  || echo "Blocked by the location guardrail"
```

**You should see** an error naming `constraints/gcp.resourceLocations`, then `Blocked by the location guardrail`. Even you, the project Owner, cannot break an organisation policy.

4. Remove the policy and the folder. The lab's clean-up script does this too:

```bash
gcloud org-policies delete gcp.resourceLocations --project="$PROJECT_ID"
export FOLDER=$(gcloud resource-manager folders list --organization="$ORG_ID" \
  --filter="displayName=practicals-dev" --format="value(name.basename())")
gcloud resource-manager folders delete "$FOLDER"
```

**You should see** `Deleted policy [...]` and `Deleted [...folders/...]`. A deleted folder can be restored for 30 days.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Listed 0 items.` from `gcloud organizations list` | Your account has no organisation | Normal for a personal account. Skip step 9 |
| `INVALID_ARGUMENT: ... condition` | The expression in `lab-files/condition.yaml` has a typo | Run step 5 again, so the file is made fresh |
| `Policy members must be of the form "<type>:<value>"` | `$SA_EMAIL` is empty | Run step 5 again |
| The contractor reads the second bucket too | An older role without a condition is still there, or the roles have not reached every server | Run `gcloud projects get-iam-policy "$PROJECT_ID" --flatten="bindings[].members" --filter="bindings.members:practicals-contractor"`. There must be only the one conditional role. Wait two minutes |
| `Permission 'iam.serviceAccounts.getAccessToken' denied` | The Token Creator role has not reached every server yet | Wait two minutes and try again |
| `date: invalid date` | You are not on Linux | Use Cloud Shell |
| `Permission 'orgpolicy.policies.create' denied` in step 9 | You are not an Organization Policy Administrator | Ask your organisation admin, or skip step 9 |

## Check

```bash
bash labs/22-organisation-guardrails/check.sh
```

**You should see:** `PASS: practicals-contractor has roles/storage.objectViewer only with a condition that limits buckets and time`

## Clean up

The script removes the contractor's roles, deletes the service account and both buckets, and, if you did step 9, the location policy and the folder.

```bash
bash labs/22-organisation-guardrails/cleanup.sh
```

**You should see:** `Deleted the lab 22 service account, buckets, policy and folder`

## New words

- **Resource hierarchy:** organisation, then folders, then projects, then resources.
- **Organisation:** the top of the tree, tied to a company's domain.
- **Folder:** a group of projects (or folders), like a department or environment.
- **Inheritance:** roles and policies set higher up apply to everything below.
- **Organisation policy:** a guardrail on what may be made, whoever asks.
- **Constraint:** one kind of organisation policy rule, like `gcp.resourceLocations`.
- **Secure-by-default policies:** guardrails Google switches on in new organisations.
- **IAM condition:** an "only if" on a role, like a time limit or a name prefix.
- **CEL (Common Expression Language):** the small language IAM conditions are written in.
- **Cloud Identity Free:** Google's free sign-in service for a company domain. It gives you an organisation.

## What you learned

- Where IAM (who may act) and organisation policies (what may exist) fit, and how both are inherited down the tree.
- IAM conditions narrow a role to some resources and to a time window, and expire without clean-up.
- Organisation policies stop even an Owner, which is why companies set them high in the tree.

**Try it yourself:** open the [list of organisation policy constraints](https://docs.cloud.google.com/organization-policy/reference/org-policy-constraints) and find `iam.disableServiceAccountKeyCreation`. Write down in one sentence why a company would switch it on. Then read its effective value for your project: `gcloud org-policies describe iam.disableServiceAccountKeyCreation --project="$PROJECT_ID" --effective`.
