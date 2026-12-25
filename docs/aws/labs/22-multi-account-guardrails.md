# Lab 22: Multi-account guardrails

## What you will build

A **service control policy** (SCP) with three classic guardrails: stay in Singapore, never leave the organization, and never use a member account's root user. You check it with **IAM Access Analyzer** and the **IAM policy simulator**, for free, without changing your account. In the **Optional part** you make a real **AWS Organization**, an **organizational unit** (OU), and attach the guardrails to it.

```text
Organization (root)                         SCP practicals-guardrails
 |-- management account  (you; SCPs never apply here)     - Deny every action outside ap-southeast-1 (except global services)
 |-- OU practicals-sandbox  <-- SCP attached             - Deny organizations:LeaveOrganization
      |-- member accounts (dev, test, ...)                - Deny everything to a member account's root user
```

## Before you start

- [ ] Labs 01 to 03 are done. Lab 03 explained users, roles and policies.
- [ ] You are in CloudShell as your admin user, in `~/aws-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0. IAM Access Analyzer's policy checks and the IAM policy simulator are free. |
| **Optional part** (a real organization) | USD 0: AWS Organizations, OUs and SCPs are free. But **creating or joining an organization moves an account on the Free plan to the Paid plan** at once, and that cannot be undone. Your credits still apply, but AWS no longer stops usage for you when they run out. Read [Choosing a plan](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html) first. |

## Why this matters

Real companies use **many AWS accounts**: one per team, app or stage (dev, test, prod), plus accounts for security, logging and networking. An account is the strongest wall AWS has: a mistake or a breach in one stays there. **AWS Organizations** groups the accounts, pays one bill, and lets you set **guardrails** that no one inside a member account can switch off, not even its administrators:

| | IAM policy | Service control policy (SCP) |
| --- | --- | --- |
| Attached to | Users, groups, roles | The organization root, OUs, accounts |
| Grants permissions | Yes | **Never**. It only sets the outer limit |
| Applies to the management account | Yes | **No** |
| Who can change it | Admins in that account | Only the management account |

What someone can do = what their IAM policies allow, **inside** what every SCP above their account allows. **AWS Control Tower** sets up a whole multi-account landing zone with such guardrails for you; **IAM Identity Center** gives people one login with **permission sets** for every account.

## Steps

### Step 1: Set up the shell

```bash
export AWS_REGION=ap-southeast-1
mkdir -p lab-files
echo "Region: $AWS_REGION"
```

**You should see:** `Region: ap-southeast-1`

### Step 2: Write the guardrails

```bash
cat > lab-files/guardrails-scp.json <<'JSON'
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "StayInSingapore",
      "Effect": "Deny",
      "NotAction": [
        "iam:*", "organizations:*", "account:*", "sts:*", "sso:*", "support:*", "health:*",
        "budgets:*", "ce:*", "cur:*", "route53:*", "route53domains:*", "cloudfront:*",
        "waf:*", "wafv2:*", "shield:*", "globalaccelerator:*",
        "s3:ListAllMyBuckets", "s3:GetBucketLocation"
      ],
      "Resource": "*",
      "Condition": {
        "StringNotEquals": {"aws:RequestedRegion": ["ap-southeast-1"]},
        "ArnNotLike": {"aws:PrincipalArn": "arn:aws:iam::*:role/practicals-breakglass"}
      }
    },
    {
      "Sid": "NeverLeaveTheOrganization",
      "Effect": "Deny",
      "Action": "organizations:LeaveOrganization",
      "Resource": "*"
    },
    {
      "Sid": "NoRootUserInMemberAccounts",
      "Effect": "Deny",
      "Action": "*",
      "Resource": "*",
      "Condition": {"StringLike": {"aws:PrincipalArn": "arn:aws:iam::*:root"}}
    }
  ]
}
JSON
python3 -m json.tool lab-files/guardrails-scp.json > /dev/null && echo "Valid JSON, $(wc -c < lab-files/guardrails-scp.json) characters"
```

**You should see:** `Valid JSON, 1xxx characters`. An SCP may be at most 5,120 characters.

Read it statement by statement:

- **StayInSingapore:** deny every action **not** in the list, when the request is for a region other than Singapore. The list holds **global services** (IAM, Route 53, CloudFront, billing, ...), which live in `us-east-1` and would break otherwise. A **break-glass** role is exempt, for emergencies.
- **NeverLeaveTheOrganization:** a member account cannot walk away from the guardrails.
- **NoRootUserInMemberAccounts:** member accounts' root users can do nothing. People use IAM Identity Center instead.

### Step 3: Check it with IAM Access Analyzer

Access Analyzer reads a policy like a strict reviewer: errors, security warnings and suggestions.

```bash
# real account only
aws accessanalyzer validate-policy --policy-type SERVICE_CONTROL_POLICY \
  --policy-document file://lab-files/guardrails-scp.json \
  --query "findings[].[findingType,issueCode]" --output text
echo "Access Analyzer finished"
```

**You should see** only `Access Analyzer finished` (no findings), or a `SUGGESTION` line. An `ERROR` line names the problem, for example `MISSING_VERSION`.

### Step 4: Try it out in the policy simulator

The simulator answers "would this be allowed?" without doing anything. Give it an allow-everything policy (like an admin's) plus your guardrails, and ask about starting a server in Singapore and in Virginia:

```bash
# real account only
cat > lab-files/allow-all.json <<'JSON'
{"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Action": "*", "Resource": "*"}]}
JSON
for region in ap-southeast-1 us-east-1; do
  aws iam simulate-custom-policy \
    --policy-input-list file://lab-files/allow-all.json file://lab-files/guardrails-scp.json \
    --action-names ec2:RunInstances s3:ListAllMyBuckets organizations:LeaveOrganization \
    --context-entries "ContextKeyName=aws:RequestedRegion,ContextKeyValues=$region,ContextKeyType=string" \
    --query "EvaluationResults[].[EvalActionName,EvalDecision]" --output text | sed "s/^/$region  /"
done
```

**You should see:**

```text
ap-southeast-1  ec2:RunInstances                  allowed
ap-southeast-1  s3:ListAllMyBuckets               allowed
ap-southeast-1  organizations:LeaveOrganization   explicitDeny
us-east-1       ec2:RunInstances                  explicitDeny
us-east-1       s3:ListAllMyBuckets               allowed
us-east-1       organizations:LeaveOrganization   explicitDeny
```

A server outside Singapore is denied; the global S3 list is not; leaving is denied everywhere. An **explicit deny** always wins over any allow.

### Step 5: Know the multi-account building blocks

| Building block | What it does |
| --- | --- |
| **Management account** | Creates the organization, pays the bill, sets SCPs. Keep it nearly empty: no apps. |
| **Member account** | Where workloads run. Made from the management account, or invited. |
| **Organizational unit (OU)** | A folder of accounts, such as `Security`, `Sandbox`, `Workloads/Prod`. Policies on an OU apply to everything inside it. |
| **SCP** | The outer limit of what any identity in an account can do. |
| **IAM Identity Center** | One login (with MFA) for people. A **permission set** (for example `ReadOnly` or `Admin`) is assigned to a user or group **for chosen accounts**, and becomes a role in each. |
| **AWS Control Tower** | Builds a landing zone: the OUs, a log archive account, an audit account and ready-made guardrails. |
| **Delegated administrator** | Lets a member account (for example `Security`) run a service such as GuardDuty for the whole organization. |

## Optional part: A real organization

Do this part only if you are happy for this account to be a **management account** and to move from the Free plan to the **Paid plan** (see [Time and cost](#time-and-cost)). Organizations itself costs nothing. Skip it and nothing later in the course breaks: no other lab needs it. If this account is already in an organization (for example at work), skip it.

| Cost | |
| --- | --- |
| AWS Organizations, OUs, SCPs | USD 0 |
| Effect on a Free plan account | Moves to the Paid plan at once, for good. Credits still apply. |

#### Optional step 1: Make the organization

```bash
aws organizations create-organization --feature-set ALL --query "Organization.[Id,FeatureSet]" --output text
touch lab-files/lab22-made-the-organization
ROOT_ID=$(aws organizations list-roots --query "Roots[0].Id" --output text)
aws organizations enable-policy-type --root-id "$ROOT_ID" --policy-type SERVICE_CONTROL_POLICY \
  --query "Root.PolicyTypes[].[Type,Status]" --output text
```

**You should see:** `o-abc123def4  ALL`, then `SERVICE_CONTROL_POLICY  ENABLED` (or `PENDING_ENABLE` for a few seconds). AWS emails you to confirm the organization's email address. `ALL` features means SCPs and other policies can be used, not only one bill.

The file `lab-files/lab22-made-the-organization` tells the clean-up that this lab made the organization, so it may delete it again.

#### Optional step 2: Make an OU and attach the guardrails

```bash
OU_ID=$(aws organizations create-organizational-unit --parent-id "$ROOT_ID" --name practicals-sandbox \
  --tags Key=Project,Value=aws-practicals Key=Lab,Value=22 --query OrganizationalUnit.Id --output text)
POLICY_ID=$(aws organizations create-policy --name practicals-guardrails --type SERVICE_CONTROL_POLICY \
  --description "practicals lab 22: stay in Singapore, stay in the organization, no root user" \
  --content file://lab-files/guardrails-scp.json \
  --tags Key=Project,Value=aws-practicals Key=Lab,Value=22 --query Policy.PolicySummary.Id --output text)
aws organizations attach-policy --policy-id "$POLICY_ID" --target-id "$OU_ID"
aws organizations list-policies-for-target --target-id "$OU_ID" --filter SERVICE_CONTROL_POLICY \
  --query "Policies[].Name" --output text
```

**You should see:** `FullAWSAccess  practicals-guardrails`

`FullAWSAccess` is attached everywhere by default. SCPs only ever take away, so this "allow everything" one is needed for anything to be allowed at all; your guardrails then take away what they deny.

#### Optional step 3: See the organization

```bash
aws organizations describe-organization --query "Organization.[Id,MasterAccountId,FeatureSet]" --output text
aws organizations list-accounts --query "Accounts[].[Id,Name,Status]" --output table
aws organizations list-organizational-units-for-parent --parent-id "$ROOT_ID" --query "OrganizationalUnits[].Name" --output text
```

**You should see** your organization, one account (yours, the management account) and the OU `practicals-sandbox`.

The OU is empty, so the guardrails stop no one yet, and they would never apply to this management account. Adding a member account is one command (`aws organizations create-account --email ... --account-name ...`), but closing an account later takes 90 days to complete and counts against a yearly limit, so this lab does not do it.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `AlreadyInOrganizationException` | This account is already in an organization | Skip the optional part; steps 2 to 4 work anyway |
| `AccessDeniedException` ... `organizations:CreateOrganization` | You are not an admin, or a work SCP stops you | Use your own account's admin user from lab 03 |
| `PolicyTypeAlreadyEnabledException` | SCPs are already on | Carry on with optional step 2 |
| `MalformedPolicyDocumentException` | The SCP has a JSON error | Run step 2 again exactly; check step 2 prints `Valid JSON` |
| `ConstraintViolationException` ... `MAX_POLICY_SIZE` or similar | The SCP is longer than 5,120 characters | Shorten the list of actions |
| `OrganizationNotEmptyException` while cleaning up | The organization still has member accounts | The clean-up only deletes an organization this lab made with no other accounts. Remove other accounts first |

## Check

```bash
bash labs/22-multi-account-guardrails/check.sh
```

**You should see:** `PASS: the guardrails SCP is valid and has the three guardrails` (and, if you did the optional part, `, and it is attached to OU practicals-sandbox`)

## Clean up

```bash
bash labs/22-multi-account-guardrails/cleanup.sh
```

**You should see:** `Deleted the lab 22 SCP and OU (and the organization, if this lab made it)`. Deleting the organization does not move the account back to the Free plan.

## New words

- **AWS Organizations:** groups AWS accounts, with one bill and organization-wide policies.
- **Management account and member account:** the account that runs the organization, and the accounts in it.
- **Organizational unit (OU):** a folder of accounts in an organization.
- **Service control policy (SCP):** an organization policy that sets the most any identity in an account may do. It never grants.
- **Guardrail:** a rule, like an SCP, that keeps everyone inside safe limits.
- **Explicit deny:** a `Deny` statement. It beats every `Allow`.
- **Global service:** a service not tied to one region, such as IAM, Route 53 or CloudFront.
- **Break-glass role:** an emergency role allowed to step outside the guardrails, used rarely and watched closely.
- **IAM Access Analyzer:** checks policies for errors and for access from outside your account.
- **IAM policy simulator:** answers "would this be allowed?" without doing it.
- **IAM Identity Center and permission set:** one login for people across accounts, and the access it gives in each.
- **AWS Control Tower and landing zone:** a ready-made multi-account setup with guardrails.

## What you learned

- Many accounts, grouped in OUs, limit the blast radius of mistakes and attacks.
- SCPs set limits that member-account admins cannot change; they never grant, and never apply to the management account.
- Test policies before you attach them: Access Analyzer for mistakes, the simulator for decisions.

**Try it yourself:** add a fourth statement that denies `cloudtrail:StopLogging` and `cloudtrail:DeleteTrail`, so nobody in a member account can switch off the audit log. Check it again with steps 3 and 4.
