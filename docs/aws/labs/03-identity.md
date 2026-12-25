# Lab 03: Identity

## What you will build

A daily admin login that is not the root user, plus a read-only role that proves AWS really blocks what a user is not allowed to do.

## Before you start

- [ ] Labs 01 and 02 are done.
- [ ] You are signed in as the root user, with MFA.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. IAM and IAM Identity Center are free. |

## Why this matters

The root user can close the account and change billing. If its password leaks, everything is lost. So you use root only for account tasks, and you make a normal admin login for everyday work. This is the first thing any cloud security review checks.

## Steps

### Part A: Make your everyday admin login (in the browser)

1. In the search bar, type **IAM Identity Center** and open it.
2. Click **Enable**. If AWS asks, choose to enable it for an **organization**.
3. In the left menu, click **Users**, then **Add user**.
4. Username: your first name plus `-admin`, for example `ravi-admin`. Use your own email. Click **Next** twice, then **Add user**.
5. In the left menu, click **Permission sets**, then **Create permission set**. Choose **Predefined permission set**, pick **AdministratorAccess**, click **Next** twice, then **Create**.
6. In the left menu, click **AWS accounts**. Tick your account, click **Assign users or groups**, pick your user, click **Next**, pick **AdministratorAccess**, click **Next**, then **Submit**.
7. Open the email from AWS, click **Accept invitation**, set a password, and set up MFA with your phone app.
8. On the **Settings** page of IAM Identity Center, copy the **AWS access portal URL**. Save it in your browser bookmarks.
9. Sign out of the root user. Open the access portal URL and sign in as your new admin user. Click your account, then **AdministratorAccess**, then **Management console**.

**You should see:** the console again, but the top right corner now shows `AdministratorAccess/ravi-admin`.

From now on, use this login for every lab. Use root only when a lab says so.

### Part B: Set up the shell

Open CloudShell as your new admin user and run:

```bash
cd ~/aws-practicals 2>/dev/null || true
export AWS_REGION=ap-southeast-1
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
aws sts get-caller-identity --query Arn --output text
```

**You should see** an ARN that has `assumed-role/AWSReservedSSO_AdministratorAccess` in it, not `root`.

### Part C: A group for read-only people

AWS gives permissions with **policies**. A good habit is to attach policies to a **group**, and put people in the group.

1. Make the group and give it AWS's own read-only policy:

```bash
aws iam create-group --group-name practicals-readers
aws iam attach-group-policy --group-name practicals-readers \
  --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
```

**You should see** a short JSON block about the new group, then nothing after the second command.

2. Make a user and put them in the group. This user has no password and no keys yet, so nobody can sign in as them. It is only for practice.

```bash
aws iam create-user --user-name practicals-reader \
  --tags Key=Project,Value=aws-practicals
aws iam add-user-to-group --user-name practicals-reader --group-name practicals-readers
aws iam get-group --group-name practicals-readers --query "Users[].UserName" --output text
```

**You should see:** `practicals-reader`

### Part D: A read-only role, and proof that it is blocked

A **role** is a set of permissions that someone can borrow for a short time. Nobody owns a password for it.

1. Write the trust policy. It says who may borrow the role: anyone in your own account who is allowed to.

```bash
mkdir -p lab-files
cat > lab-files/trust.json <<JSON
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"AWS": "arn:aws:iam::${ACCOUNT_ID}:root"},
    "Action": "sts:AssumeRole"
  }]
}
JSON
cat lab-files/trust.json
```

**You should see** the JSON with your 12-digit account number in it.

2. Make the role and give it read-only rights:

```bash
aws iam create-role --role-name practicals-readonly \
  --assume-role-policy-document file://lab-files/trust.json \
  --tags Key=Project,Value=aws-practicals \
  --query Role.Arn --output text
aws iam attach-role-policy --role-name practicals-readonly \
  --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
```

**You should see:** `arn:aws:iam::123456789012:role/practicals-readonly`

3. Borrow the role. These commands save its short-lived keys into three variables:

```bash
creds=$(aws sts assume-role \
  --role-arn "arn:aws:iam::${ACCOUNT_ID}:role/practicals-readonly" \
  --role-session-name lab03 \
  --query "Credentials.[AccessKeyId,SecretAccessKey,SessionToken]" --output text)
read -r RO_KEY RO_SECRET RO_TOKEN <<< "$creds"
echo "Got keys that start with ${RO_KEY:0:4}"
```

**You should see:** `Got keys that start with ASIA`. Keys that start with `ASIA` are temporary.

4. Try to read, then try to create, using the read-only keys:

```bash
# real account only
AWS_ACCESS_KEY_ID=$RO_KEY AWS_SECRET_ACCESS_KEY=$RO_SECRET AWS_SESSION_TOKEN=$RO_TOKEN \
  aws s3 ls
AWS_ACCESS_KEY_ID=$RO_KEY AWS_SECRET_ACCESS_KEY=$RO_SECRET AWS_SESSION_TOKEN=$RO_TOKEN \
  aws s3 mb "s3://practicals-should-fail-${ACCOUNT_ID}"
```

**You should see:** the first command works (it may print nothing if you have no buckets). The second one fails:

```text
make_bucket failed: s3://practicals-should-fail-123456789012 An error occurred (AccessDenied) when calling the CreateBucket operation: User: arn:aws:sts::123456789012:assumed-role/practicals-readonly/lab03 is not authorized to perform: s3:CreateBucket ...
```

That error is the whole point of this lab: the role can look, but it cannot change anything.

### Part E (optional): Sign in from your laptop the safe way

If you installed the CLI on your laptop in lab 02, run this there and answer the questions with your access portal URL and the region `ap-southeast-1`:

```bash
# real account only
aws configure sso
```

This gives your laptop short-lived keys through your admin login, so you never store long-lived keys on disk.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `EntityAlreadyExists` | You made this group, user or role before | Fine. Carry on with the next command |
| `Roles may not be assumed by root accounts` | You are still signed in as root | Sign in through the access portal as your admin user (Part A step 9) |
| `MalformedPolicyDocument` | `trust.json` has no account number | Run Part B again, then Part D step 1 |
| `AccessDenied` on `create-group` | Your login is not an admin | Use the AdministratorAccess login from Part A |
| The invitation email never came | It went to spam, or the address had a typo | In IAM Identity Center, open the user and click **Send email verification link** |

## Check

```bash
bash labs/03-identity/check.sh
```

**You should see:** `PASS: group, user and read-only role are set up`

## Clean up

Delete the practice group, user and role. Keep your admin login from Part A.

```bash
bash labs/03-identity/cleanup.sh
```

**You should see:** `Deleted practice identities from lab 03`

## New words

- **IAM (Identity and Access Management):** the AWS service that decides who can do what.
- **IAM Identity Center:** the place to make human logins with MFA and short-lived access.
- **Policy:** a JSON document that lists allowed or denied actions.
- **Group:** a set of users that share the same policies.
- **Role:** permissions that can be borrowed for a short time, with no password.
- **Least privilege:** give each person or program only the rights it needs.

## What you learned

- Root is for account tasks only. Daily work uses a separate admin login with MFA.
- Policies go on groups and roles, not on each person.
- AWS really blocks actions that a policy does not allow, and the error tells you exactly which action.

**Try it yourself:** find which AWS policy gives read-only access to S3 only. Hint: `aws iam list-policies --scope AWS --query "Policies[?contains(PolicyName,'S3')].PolicyName"`.
