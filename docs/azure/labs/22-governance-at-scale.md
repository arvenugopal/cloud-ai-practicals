# Lab 22: Governance at scale

## What you will build

The guard rails a company puts around all its Azure subscriptions:

- a **management group**, the level above subscriptions, so rules can be set once for many subscriptions;
- two **Azure Policy** assignments: resources may only be made in Singapore, and every resource must carry a `Project` tag. You see Azure refuse resources that break them, and read a **compliance** report;
- a **custom role** that may start and stop servers but not delete them;
- a **resource lock** that stops anyone, even an owner, from deleting a resource group by mistake.

## Before you start

- [ ] Labs 01 to 03 are done (roles and scopes).
- [ ] You signed up for Azure yourself (lab 01), so you own the subscription. With a work or school account, some steps may be refused: see **If it goes wrong**.
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | USD 0. Management groups, Azure Policy (for Azure resources), custom roles and locks are free. The only resources this lab makes are user-assigned managed identities, which are free too. |

This lab has no optional paid part.

## Why this matters

With one subscription and one person, you can check everything by eye. With 50 subscriptions and 200 people, you cannot. **Governance** is how architects make the right thing automatic and the wrong thing impossible:

| Tool | Answers | Example |
| --- | --- | --- |
| **Management groups** | Where do rules apply? | All production subscriptions under one group |
| **Azure Policy** | What may be made, and how? | Only in Singapore; always tagged; no public storage |
| **RBAC** (roles) | Who may do what? | The operations team may restart servers, not delete them |
| **Locks** | What must never be deleted or changed by mistake? | The production database group |
| **Cost Management and budgets** (lab 01, lab 24) | How much may we spend? | Email at 80 % of USD 500 |

Everything you set on a management group flows down to its subscriptions, their resource groups and their resources. That flow is called **inheritance**.

```text
Tenant root group
└── practicals-mg                 <- policies and roles set here apply to everything below
    └── your subscription
        └── practicals-lab22-rg   <- this lab assigns its policies here, to keep them small
            └── resources
```

## Steps

### Step 1: Set up the shell

```bash
export LOCATION=southeastasia
export RG=practicals-lab22-rg
export MG=practicals-mg
export SUB_ID=$(az account show --query id -o tsv)
mkdir -p lab-files
az group create --name "$RG" --location "$LOCATION" \
  --tags Project=azure-practicals Lab=22 -o none
export RG_ID=$(az group show --name "$RG" --query id -o tsv)
echo "Group: $RG_ID"
```

**You should see:** `Group: /subscriptions/1a2b3c4d-.../resourceGroups/practicals-lab22-rg`

### Step 2: Make a management group

```bash
az account management-group create --name "$MG" --display-name "Practicals" -o none
az account management-group show --name "$MG" \
  --query "{Group:name, Shown:displayName, Parent:details.parent.displayName}" -o table
```

**You should see**, after up to a minute:

```text
Group          Shown       Parent
-------------  ----------  -----------------
practicals-mg  Practicals  Tenant Root Group
```

The first management group in a directory also makes the **Tenant Root Group**, the top of the tree. It can take a few minutes the first time.

### Step 3: Move your subscription into it

Moving a subscription changes which rules it inherits. Nothing in this lab is assigned on the management group itself, so the move changes nothing for your resources. The clean-up moves it back.

```bash
az account management-group subscription add --name "$MG" --subscription "$SUB_ID"
az account management-group show --name "$MG" --expand \
  --query "children[].{Child:displayName, Type:type}" -o table
```

**You should see** your subscription's name, with the type `/subscriptions`. If this step is refused (for example on a company account), skip it: the rest of the lab works without it.

### Step 4: Make a resource with no tag, before any rule exists

This shows what policy does to things that were already there.

```bash
az identity create --resource-group "$RG" --name practicals-lab22-old --location "$LOCATION" -o none
az identity show --resource-group "$RG" --name practicals-lab22-old --query "{Name:name, Tags:tags}" -o json
```

**You should see** `"Tags": {}` (or `null`): no tags at all.

### Step 5: Find two built-in policies

Azure has hundreds of built-in **policy definitions**. Each has a fixed ID.

```bash
az policy definition show --name e56962a6-4747-49cd-b67b-bf8b01975c4c \
  --query "{Policy:displayName, Effect:policyRule.then.effect}" -o table
az policy definition show --name 871b6d14-10aa-478d-b590-94f262ecfa99 \
  --query "{Policy:displayName, Effect:policyRule.then.effect}" -o table
```

**You should see:**

```text
Policy             Effect
-----------------  --------
Allowed locations  deny
Policy                     Effect
-------------------------  --------
Require a tag on resources  deny
```

The **effect** says what happens to a resource that breaks the rule: `deny` refuses it. Other effects are `audit` (allow, but report it), `modify` (fix it, for example add a tag), `append`, and `deployIfNotExists` (add something that is missing, like a diagnostic setting).

### Step 6: Assign the two policies to the lab's resource group

A definition does nothing until you **assign** it to a scope, with **parameters**.

```bash
az policy assignment create --name practicals-allowed-locations --display-name "Practicals: Singapore only" \
  --policy e56962a6-4747-49cd-b67b-bf8b01975c4c --scope "$RG_ID" \
  --params '{"listOfAllowedLocations": {"value": ["southeastasia"]}}' -o none
az policy assignment create --name practicals-require-project-tag --display-name "Practicals: Project tag required" \
  --policy 871b6d14-10aa-478d-b590-94f262ecfa99 --scope "$RG_ID" \
  --params '{"tagName": {"value": "Project"}}' -o none
az policy assignment list --scope "$RG_ID" \
  --query "[].{Assignment:name, Shown:displayName}" -o table
```

**You should see** the two assignments. A new assignment takes about 5 to 30 minutes to start refusing resources. Wait 10 minutes before step 7.

### Step 7: Try to break the rules

Each test makes a free managed identity. `|| echo` prints a note when Azure refuses it.

```bash
az identity create --resource-group "$RG" --name practicals-lab22-hk --location eastasia \
  --tags Project=azure-practicals Lab=22 -o none || echo "Refused: wrong region, as expected"
az identity create --resource-group "$RG" --name practicals-lab22-notag --location "$LOCATION" \
  -o none || echo "Refused: no Project tag, as expected"
az identity create --resource-group "$RG" --name practicals-lab22-good --location "$LOCATION" \
  --tags Project=azure-practicals Lab=22 -o none && echo "Allowed: Singapore, with the tag"
```

**You should see**, for the first two, an error with `RequestDisallowedByPolicy` that names the assignment (`Practicals: Singapore only`, then `Practicals: Project tag required`), each followed by `Refused: ...`, and then `Allowed: Singapore, with the tag`.

If the first two are allowed, the assignments are not active yet. Wait 10 more minutes and run the step again (delete the two identities first with `az identity delete --resource-group "$RG" --name <name>`).

### Step 8: Read the compliance report

Policy also checks what already exists. A **compliance scan** runs about once a day by itself; this asks for one now.

```bash
az policy state trigger-scan --resource-group "$RG"
az policy state summarize --resource-group "$RG" \
  --query "policyAssignments[].{Assignment:policyAssignmentId, NotCompliant:results.nonCompliantResources}" -o table
az policy state list --resource-group "$RG" --filter "complianceState eq 'NonCompliant'" \
  --query "[].{Resource:resourceId, Rule:policyAssignmentName}" -o table
```

**You should see**, after the scan finishes (up to 10 minutes), the tag assignment with `1` resource not compliant: `practicals-lab22-old` from step 4. Deny rules do not delete what is already there; they report it, so you can fix it.

Fix it, and the next scan reports it compliant:

```bash
az identity update --resource-group "$RG" --name practicals-lab22-old --tags Project=azure-practicals Lab=22 -o none
echo "Tagged practicals-lab22-old"
```

**You should see:** `Tagged practicals-lab22-old`

### Step 9: Make a custom role

Built-in roles like **Virtual Machine Contributor** can also delete servers. This **custom role** may only see, start, restart and deallocate them. Read it first:

```bash
cat labs/22-governance-at-scale/custom-role.json
sed "s/SUBSCRIPTION_ID/$SUB_ID/" labs/22-governance-at-scale/custom-role.json > lab-files/lab22-role.json
az role definition create --role-definition @lab-files/lab22-role.json \
  --query "{Role:roleName, Type:roleType, Actions:length(permissions[0].actions)}" -o table
```

**You should see:**

```text
Role                    Type        Actions
----------------------  ----------  ---------
Practicals VM Operator  CustomRole  6
```

`AssignableScopes` says where the role may be assigned: here, anywhere in your subscription. You would assign it like any role, for example `az role assignment create --assignee <user> --role "Practicals VM Operator" --scope <group>`.

### Step 10: Lock the group, and try to delete something in it

```bash
az lock create --name practicals-no-delete --lock-type CanNotDelete --resource-group "$RG" \
  --notes "Lab 22: protects this group from deletion" -o none
az identity delete --resource-group "$RG" --name practicals-lab22-good || echo "Refused by the lock, as expected"
```

**You should see** an error with `ScopeLocked` (`... cannot perform delete operation because following scope(s) are locked`), then `Refused by the lock, as expected`. A lock on a group protects the group and everything in it. You are the owner, and the lock still stopped you. A lock is a seat belt: it stops mistakes, and anyone allowed to manage locks can remove it on purpose:

```bash
az lock delete --name practicals-no-delete --resource-group "$RG"
az lock list --resource-group "$RG" --query "length(@)" -o tsv
```

**You should see:** `0`

The other kind, `ReadOnly`, blocks every change, not only deletion. It can break things in surprising ways (for example, listing a storage account's keys is a "write"), so use it with care.

### Step 11: Learn how real companies set this up

Nothing to type in this step. Microsoft's **Cloud Adoption Framework** describes **Azure landing zones**: a ready-made management group tree with policies and roles in place before the first app arrives.

```text
Tenant Root Group
└── Company
    ├── Platform        (shared: identity, management, connectivity hub from lab 16)
    ├── Landing zones
    │   ├── Corp        (apps that talk to the company network)
    │   └── Online      (apps open to the internet)
    ├── Sandbox         (free play, loose rules, small budgets)
    └── Decommissioned  (subscriptions on their way out)
```

Good habits: assign policies to management groups, not to each subscription; group policies into **initiatives** (sets of policies, like "ISO 27001"); start new rules with the `audit` effect, then switch to `deny`; give people roles through **groups**, not one by one; and keep `Owner` for very few people.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `AuthorizationFailed` on `management-group create` | Your directory only lets some people make management groups (a hierarchy setting) | Skip steps 2 and 3; the rest works without them |
| Step 3 refused | Moving subscriptions needs rights on both the old and the new parent | Skip step 3 |
| `PolicyDefinitionNotFound` in step 5 | Wrong ID | Copy step 5 again. Or search: `az policy definition list --query "[?displayName=='Allowed locations'].name" -o tsv` |
| Step 7 allows everything | The assignments are not active yet | Wait 10 more minutes and try again |
| Step 8 shows nothing | The scan has not finished | Wait five minutes and run the last two commands of step 8 again |
| `RoleDefinitionWithSameNameExists` in step 9 | You made the role before | Fine. Go on |
| `ScopeLocked` when you run the clean-up | The lock from step 10 is still there | Run `az lock delete --name practicals-no-delete --resource-group "$RG"`. The clean-up script also removes it |

## Check

```bash
bash labs/22-governance-at-scale/check.sh
```

**You should see:** `PASS: management group practicals-mg exists, 2 policy assignment(s) guard practicals-lab22-rg, and the custom role Practicals VM Operator exists`

## Clean up

The clean-up removes the lock (if any), the policy assignments, the resource group, the custom role, moves your subscription back to the Tenant Root Group, and deletes the management group. The Tenant Root Group itself stays; it is free and harmless.

```bash
bash labs/22-governance-at-scale/cleanup.sh
```

**You should see:** `Deleted resource group practicals-lab22-rg`, `Deleted custom role Practicals VM Operator` and `Deleted management group practicals-mg`

## New words

- **Governance:** the rules and controls that keep cloud use safe, legal and affordable.
- **Management group:** a container for subscriptions. Rules set on it apply to everything below.
- **Tenant Root Group:** the top management group of a directory.
- **Inheritance:** rules set at a higher scope flow down to lower ones.
- **Azure Policy:** checks resources against rules when they are made or changed, and on a schedule.
- **Policy definition / assignment:** the rule / the rule applied to a scope, with parameters.
- **Effect:** what a policy does: `deny`, `audit`, `modify`, `append`, `deployIfNotExists`.
- **Initiative:** a named set of policy definitions, assigned together.
- **Compliance:** whether existing resources follow the assigned policies.
- **Custom role:** your own role, with exactly the actions you list.
- **Assignable scopes:** where a custom role may be assigned.
- **Resource lock:** `CanNotDelete` or `ReadOnly`, which even owners must remove before acting.
- **Azure landing zone:** a ready-made, governed set-up of management groups, policies and networks for a company.

## What you learned

- Management groups let you set rules once for many subscriptions.
- Policy refuses or reports resources that break your rules, and shows what already breaks them.
- Custom roles give exactly the rights a job needs.
- Locks protect important things from mistakes, even by owners.

**Try it yourself:** look up the built-in policy **Storage accounts should prevent shared key access** (`az policy definition list --query "[?contains(displayName, 'shared key')].{Name:name, Shown:displayName}" -o table`). Assign it to the lab's group with the effect `Audit` (it takes a parameter named `effect`), run a scan, and read the report.
