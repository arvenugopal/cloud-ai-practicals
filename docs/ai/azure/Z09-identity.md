# Lab Z09: Identity for agents, and least privilege

## What you will build

A checker that answers one question: **can the CloudOps agent's identity do more than its tools need?** It reads the agent's Azure role assignments and a list of what each tool needs, and reports roles that are too wide, forbidden, not needed, or missing. Then it asks the shared tool policy what this identity may call.

```text
$ python3 lab-files/z09/identity_check.py azure/Z09-identity/assignments-example.yaml
5 role assignment(s) for cloudops-agent:
  too wide    Cost Management Reader on subscription: the tool needs only resource_group
  never       Contributor on resource_group: an agent must never hold this role
  not needed  Storage Blob Data Owner on resource: no tool needs it
  missing     Cosmos DB Built-in Data Contributor for remember_preferences: ...
  missing     Storage Queue Data Message Sender for create_change_request: ...
5 problem(s) found.
```

The optional paid part gives a real **managed identity** least-privilege roles, reads the **Entra agent identity** that Foundry makes for a prompt agent, and runs the checker on what Azure really has. Lab Z11 uses the same rules for the deployed agent.

## Before you start

- [ ] Labs [Z01](Z01-model-calls.md) and [Z02](Z02-first-agent.md) are done.
- [ ] Shared lab [S3](../shared/S3-evals-tracing-guards.md) step 11 (the tool policy in Rego).
- [ ] [azure-practicals](../../azure/index.md) lab 03 (identity and roles): you know what a role, a scope and a role assignment are.

## Time and cost

| Time | Cost |
| --- | --- |
| 30 minutes free part, 25 minutes paid part | USD 0. Managed identities and role assignments cost nothing. The paid part's prompt agent uses a few hundred gpt-4.1-mini tokens at most. |

## How an agent gets an identity in Azure

Read this before the steps. Three kinds of identity matter for an agent:

| Identity | What it is | When you use it |
| --- | --- | --- |
| **Managed identity** | an identity in Microsoft Entra ID that Azure gives a resource (a container app, a function app). No secret: the platform hands out tokens. | your own code running in Azure, like lab Z11's container |
| **Entra agent identity** (Entra Agent ID) | a special service principal for one agent, made from an **agent identity blueprint**. Foundry makes one for every prompt agent and hosted agent. | Foundry agents calling tools and Azure services |
| **Project managed identity** | the Foundry project's own managed identity | platform work, like pulling a hosted agent's image |

Foundry's documentation is clear on one point: a new agent identity **starts with no permissions**. Foundry does not grant it roles. You grant each role yourself, at the narrowest **scope** that works: a single resource before a resource group, a resource group before a subscription. That is **least privilege**, and it is what this lab checks.

## Steps

### Step 1: Set up the shell

```bash
. .venv/bin/activate
mkdir -p lab-files/z09
cp azure/Z09-identity/start/identity_check.py lab-files/z09/identity_check.py
grep -n "TODO" lab-files/z09/identity_check.py || echo "No TODO left: the gaps are filled."
```

**You should see** two gaps in `check()`.

### Step 2: Read what each tool needs

```bash
cat azure/Z09-identity/needs.yaml
```

**You should see** one built-in role per tool, with a `scope` and a `why`. `search_runbooks` needs only **Search Index Data Reader** on the one search service, not Reader on everything. `create_change_request` can only **send** a message to the approval queue: it can never approve or run the change. The list `never_for_agents` holds roles that can change anything or grant access.

### Step 3: Fill gap 1, roles no tool needs

Replace the `pass` line under `# TODO 1` with:

```python
        if a["role"] not in wanted:
            problems.append(f"not needed  {a['role']} on {kind}: no tool needs it")
            continue
```

### Step 4: Fill gap 2, scopes wider than needed

`WIDTH` ranks scopes from a single resource (0) to a management group (3). Replace the `pass` line under `# TODO 2` with:

```python
        if WIDTH[kind] > WIDTH[wanted[a["role"]]["scope"]]:
            problems.append(f"too wide    {a['role']} on {kind}: the tool needs only {wanted[a['role']]['scope']}")
```

Stuck? Copy the finished file:

```bash
cp azure/Z09-identity/solution/identity_check.py lab-files/z09/identity_check.py
```

### Step 5: Check the example identity

```bash
python3 lab-files/z09/identity_check.py azure/Z09-identity/assignments-example.yaml || echo "The checker found problems (exit code $?)"
```

**You should see** the five problems from the top of this page, then the policy report:

```text
What the tool policy lets this identity do:
  allow  get_inventory            read-only tool
  allow  get_cost                 read-only tool
  allow  search_runbooks          read-only tool
  allow  create_change_request    raising a request changes nothing until a person approves it
  deny   approve_change_request   only a person may approve a change request
  deny   execute_change_request   the request is pending, not approved
The checker found problems (exit code 1)
```

Two layers protect you. Azure RBAC decides what the identity **can reach**. The tool policy decides what the agent **may do** with it. With Contributor on the resource group, a bug or a prompt injection could do real damage even if the tool policy is right.

### Step 6: Check a least-privilege identity

```bash
python3 lab-files/z09/identity_check.py azure/Z09-identity/solution/assignments-fixed.yaml
```

**You should see:** `Least privilege: no problems found.` and exit code 0. Compare the two YAML files: the fixed one has one role per tool, and the Cosmos DB and queue roles are scoped to one container and one queue.

### Step 7: Use it as a gate

Because the checker exits with 1 when it finds a problem, a pipeline can run it before every deployment:

```bash
if python3 lab-files/z09/identity_check.py azure/Z09-identity/assignments-example.yaml > /dev/null; then
  echo "deploy"
else
  echo "blocked: fix the agent's role assignments first"
fi
```

**You should see:** `blocked: fix the agent's role assignments first`

## Optional paid part: real identities and real role assignments

| What | Price |
| --- | --- |
| User-assigned managed identity, role assignments | USD 0 |
| Prompt agent to read its Entra agent identity (from lab Z02) | a few gpt-4.1-mini tokens, less than USD 0.01 |

You need a role that can assign roles on the resource group, such as **Owner** or **Role Based Access Control Administrator**. Contributor alone cannot.

### Step P1: Make a managed identity

```bash
# real account only
. azure/lib/paid-env.sh
az group create --name "$AZ_RG" --location "$AZ_LOCATION" --tags course=ai-agent-labs track=azure lab=z09
az identity create --name agentlabs-z09-mi --resource-group "$AZ_RG" --location "$AZ_LOCATION" \
  --tags course=ai-agent-labs track=azure lab=z09
MI_PRINCIPAL=$(az identity show --name agentlabs-z09-mi --resource-group "$AZ_RG" --query principalId -o tsv)
RG_ID=$(az group show --name "$AZ_RG" --query id -o tsv)
echo "$MI_PRINCIPAL"
```

**You should see** a GUID: the identity's principal (object) ID.

### Step P2: Grant only what the read-only tools need

```bash
# real account only
az role assignment create --assignee-object-id "$MI_PRINCIPAL" --assignee-principal-type ServicePrincipal \
  --role "Reader" --scope "$RG_ID"
az role assignment create --assignee-object-id "$MI_PRINCIPAL" --assignee-principal-type ServicePrincipal \
  --role "Cost Management Reader" --scope "$RG_ID"
```

**You should see** two role assignments, both with `"scope"` ending in `/resourceGroups/rg-agentlabs-azure`. `--assignee-principal-type ServicePrincipal` saves a directory lookup and works the moment the identity exists.

### Step P3: Check what Azure really has

```bash
# real account only
az role assignment list --assignee "$MI_PRINCIPAL" --all -o json > lab-files/z09/assignments.json
python3 lab-files/z09/identity_check.py lab-files/z09/assignments.json --identity agentlabs-z09-mi || true
```

**You should see** `2 role assignment(s)` and no `too wide`, `never` or `not needed` lines. The three `missing` lines are right: this identity has no search service, Cosmos DB container or queue to reach yet.

### Step P4: The Entra agent identity of a Foundry agent

Make the Z02 prompt agent again, read its agent identity, and look it up in Entra ID:

```bash
# real account only
FOUNDRY_PROJECT_ENDPOINT=$(az cognitiveservices account project show --name "$FOUNDRY_NAME" \
  --resource-group "$AZ_RG" --project-name "$FOUNDRY_PROJECT_NAME" \
  --query 'properties.endpoints."AI Foundry API"' -o tsv)
export FOUNDRY_PROJECT_ENDPOINT
cp azure/Z02-first-agent/solution/prompt_agent.py lab-files/z09/prompt_agent.py
AGENT_PRINCIPAL=$(cd lab-files/z09 && python3 -c "
import os, prompt_agent
agent = prompt_agent.create_agent(prompt_agent.make_project(), os.environ['FOUNDRY_MODEL'])
print(agent.instance_identity.principal_id)")
az ad sp show --id "$AGENT_PRINCIPAL" --query "{name: displayName, type: servicePrincipalType}" -o table
az role assignment list --assignee "$AGENT_PRINCIPAL" --all -o table
```

**You should see** a service principal for `cloudops-z02`, and an empty role assignment list: the agent identity starts with no permissions. If you wanted the agent to read the inventory with its own identity, you would grant it `Reader` on the resource group, exactly as in step P2.

### Step P5: Clean up

Delete the prompt agent, the role assignments and the identity:

```bash
# real account only
(cd lab-files/z09 && python3 -c "
import prompt_agent
p = prompt_agent.make_project()
v = p.agents.get('cloudops-z02').versions.latest.version
p.agents.delete_version(agent_name='cloudops-z02', agent_version=v)
print('Deleted prompt agent cloudops-z02 version', v)")
az role assignment delete --assignee "$MI_PRINCIPAL" --scope "$RG_ID"
bash azure/cleanup-track.sh --lab z09 --yes
```

**You should see** `Deleted prompt agent cloudops-z02 version 1`, and then `PASS: nothing from the Azure track (lab z09) is left`.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `KeyError` in `check()` | Gap 1 is empty, so a role no tool needs reaches the scope check | Do step 3 |
| No `too wide` line for Cost Management Reader | Gap 2 is empty | Do step 4 |
| `yaml.scanner.ScannerError` | The YAML file has a tab or a bad indent | Use spaces only, two per level |
| `(AuthorizationFailed) ... roleAssignments/write` | Your user cannot assign roles here | Ask an Owner, or use a subscription where you are Owner |
| `Principal ... does not exist in the directory` | The identity is new and Entra ID has not caught up | Keep `--assignee-principal-type ServicePrincipal`; wait a minute and retry |
| `AttributeError: 'NoneType' object has no attribute 'principal_id'` in step P4 | The agent version came back without an identity yet | Wait a minute, then read it with `az ad sp list --display-name cloudops-z02` |

## Check

```bash
bash azure/Z09-identity/check.sh
```

**You should see:** `PASS: the checker finds wide, forbidden, unneeded and missing roles, and passes least privilege`

## Clean up

```bash
bash azure/Z09-identity/cleanup.sh
```

**You should see:** `Deleted lab-files/z09`.

## New words

- **Managed identity:** an Entra ID identity that Azure gives a resource. No password or key to manage.
- **Entra agent identity (Entra Agent ID):** a service principal made for one AI agent, from an agent identity blueprint.
- **Agent identity blueprint:** the parent object that governs an agent's identities. Foundry makes one per agent.
- **Role assignment:** a role, given to an identity, at a scope.
- **Scope:** where a role applies: a resource, a resource group, a subscription, or a management group.
- **Least privilege:** only the roles a task needs, at the narrowest scope that works.
- **Data-plane role:** a role for the data inside a service, like Search Index Data Reader, as opposed to managing the service.

## What you learned

- The three identities an Azure agent can run as, and which one Foundry makes for you.
- That a new agent identity has no permissions, and you grant each one.
- How to turn least privilege into a check that can block a deployment.
- Why Azure RBAC and the tool policy are two separate locks.

**Try it yourself:** add a tool `restart_vm` to `needs.yaml` with the built-in role `Virtual Machine Contributor` scoped to one VM (`resource`). Then add an assignment of that role on the resource group to `assignments-fixed.yaml`, and see the checker call it `too wide`.
