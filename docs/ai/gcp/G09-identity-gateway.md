# Lab G09: Agent identity, a registry and a gateway

## What you will build

The three governance pieces Google added to Agent Platform in 2026, built small on your machine first:

- **Agent Identity:** each agent has its own identity, a principal string, instead of borrowing a person's login or a shared service account.
- **Agent Registry:** one list of the agents, the MCP servers they may use, and which agent may call which.
- **Agent Gateway:** a checkpoint between the agent and everything it calls. Every call is checked against the registry, and blocked if it is not allowed.

```text
$ python lab-files/g09/gateway.py demo
Caller: 1002 (cost-analyst)
get_cost: Total cost USD 378.81 from 2026-12-18 to 2026-12-24. ...
get_inventory: The gateway blocked get_inventory: this agent may not use cloudops-inventory/get_inventory.
```

The rule is written twice, in Python and in Rego (lab S3), and a test proves they agree on every case. The optional paid part makes a real Agent Identity in Singapore, grants it one role, and sets up an Agent Gateway; lab G11 deploys the agent with that identity.

## Before you start

- [ ] Labs G01 to G03 are done, and you did lab S3 (policy as code).
- [ ] You are in the `ai-agent-labs` folder.
- [ ] For the optional paid part only: the paid part of lab G01, and gcp-practicals lab 03 (IAM roles and service accounts).

## Time and cost

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0. **Optional paid part:** an identity with no running code, and a gateway with a handful of requests: under USD 0.01. |

## Steps

### Step 1: Set up the shell

```bash
. gcp/.venv/bin/activate
export CLOUDOPS_MODEL=fake
mkdir -p lab-files/g09
cp -r gcp/G09-identity-gateway/${FROM:-start}/. lab-files/g09/
ls lab-files/g09
```

**You should see:** `gateway.py  paid_identity.py`

### Step 2: Read the registry

```bash
sed -n '5,12p' gcp/G09-identity-gateway/policy/registry.yaml
```

**You should see:**

```text
trust_domain: agents.global.proj-123456789012.system.id.goog
agents:
  cloudops-assistant:
    principal: principal://agents.global.proj-123456789012.system.id.goog/resources/aiplatform/projects/123456789012/locations/asia-southeast1/reasoningEngines/1001
    mcp:
      cloudops-inventory: [get_inventory, get_cost]
    a2a: [cost-analyst]
  cost-analyst:
```

The principal has the shape Agent Identity gives an agent on Agent Runtime: a **trust domain** for your project (or organisation), then the agent's own resource path. It is the name you grant IAM roles to, and the name every log line shows. Two copies of the same agent code deployed twice get two identities.

Three agents are registered. `cloudops-assistant` may use both inventory tools and call the cost analyst. `cost-analyst` may only read cost. `report-bot` may do nothing yet. The MCP server `ticket-system` is registered, but no agent may use it.

### Step 3: Fill the gaps

Open `lab-files/g09/gateway.py`.

**TODO 1** (in `decide`): allow the call when the tool is on this agent's list for that server. Replace the two TODO comment lines with:

```python
        if tool in agent["mcp"].get(server, []):
            return Decision(True, "tool allowed for this agent")
```

**TODO 2** (in `Gateway.run`): block the call when the decision says no. Replace the two TODO comment lines with:

```python
        if not decision.allow:
            return {"error": f"blocked by the gateway: {decision.reason}",
                    "summary": f"The gateway blocked {name}: {decision.reason}."}
```

Everything that is not on the list is denied: **default deny**. A new agent can do nothing until someone registers what it may do.

### Step 4: Calls through the gateway

```bash
python lab-files/g09/gateway.py demo
```

**You should see:**

```text
Caller: 1002 (cost-analyst)
get_cost: Total cost USD 378.81 from 2026-12-18 to 2026-12-24. Biggest: compute USD 246.89 (+80 percent on the 7 days before).
get_inventory: The gateway blocked get_inventory: this agent may not use cloudops-inventory/get_inventory.
ALLOW  cloudops-inventory/get_cost: tool allowed for this agent
DENY   cloudops-inventory/get_inventory: this agent may not use cloudops-inventory/get_inventory
```

The tool never ran for the blocked call, and both decisions are in the log with the reason. That log is what you show an auditor.

### Step 5: Who may do what

```bash
python lab-files/g09/gateway.py table
```

**You should see:**

```text
cloudops-assistant   get_inventory   ALLOW  tool allowed for this agent
cloudops-assistant   get_cost        ALLOW  tool allowed for this agent
cloudops-assistant   a2a cost-analyst ALLOW  agent allowed for this agent
cost-analyst         get_inventory   DENY   this agent may not use cloudops-inventory/get_inventory
cost-analyst         get_cost        ALLOW  tool allowed for this agent
cost-analyst         a2a cost-analyst DENY   this agent may not call agent cost-analyst
report-bot           get_inventory   DENY   this agent may not use cloudops-inventory/get_inventory
report-bot           get_cost        DENY   this agent may not use cloudops-inventory/get_cost
report-bot           a2a cost-analyst DENY   this agent may not call agent cost-analyst
```

### Step 6: The same rule in Rego

`gcp/G09-identity-gateway/policy/gateway.rego` says the same thing in Rego. Policy as code means the rule is a file you review, test and version, not a setting someone clicked.

```bash
python lab-files/g09/gateway.py agree
```

**You should see:** `Python and Rego agree on 68 of 68 cases.`

The 68 cases are every agent (and one unknown identity), every server (and one unregistered), every tool, every A2A target, and one kind of call that does not exist. Two copies of a rule that drift apart are worse than one, so a test like this belongs in CI.

With the OPA command line (lab S3, **Optional extras**):

```bash
# needs opa
python3 -c "import json, yaml; r = yaml.safe_load(open('gcp/G09-identity-gateway/policy/registry.yaml')); print(json.dumps({'principal': r['agents']['report-bot']['principal'], 'kind': 'mcp', 'server': 'cloudops-inventory', 'tool': 'get_cost', 'registry': r}))" > lab-files/g09/input.json
opa eval -d gcp/G09-identity-gateway/policy/gateway.rego -i lab-files/g09/input.json "data.cloudops.gateway.decision" --format pretty
```

**You should see** `"allow": false` and `"reason": "this agent may not use cloudops-inventory/get_cost"`.

### Step 7: Put the gateway in front of an ADK agent

The same check as an ADK `before_tool_callback`, for an agent that runs as `report-bot`:

```bash
python - <<'PY'
import sys

sys.path.insert(0, "lab-files/g09")
from gateway import Gateway, load_registry
from google.adk.agents import Agent

from cloudops_core.tools import local_toolbox
from gcp_labs.adk_model import model_for_adk
from gcp_labs.adk_tools import CLOUDOPS_TOOLS
from gcp_labs.run import ask

registry = load_registry()
gateway = Gateway(registry, registry["agents"]["report-bot"]["principal"], local_toolbox())
agent = Agent(name="report_bot", model=model_for_adk(), tools=CLOUDOPS_TOOLS,
              before_tool_callback=gateway.before_tool_callback)
ask(agent, "Which VMs are running in prod?")
print("\n".join(gateway.log))
PY
```

**You should see:**

```text
report_bot: calls get_inventory {"resource_type": "vm", "environment": "prod", "status": "running"}
report_bot: get_inventory returned 92 characters
Answer: {"error": "blocked by the gateway: this agent may not use cloudops-inventory/get_inventory"}
DENY   cloudops-inventory/get_inventory: this agent may not use cloudops-inventory/get_inventory
```

The model asked; the gateway said no; the tool never ran. On Google Cloud, Agent Gateway does this outside the agent's process, so even an agent with a bug, or a prompt injection, cannot skip it.

## Optional paid part: a real Agent Identity and Agent Gateway

**Cost.** An Agent Runtime instance with no code runs nothing, so no Agent Compute is billed. Agent Gateway is billed on Agent Compute: USD 0.085 a vCPU-hour, which covers 15,000 requests (Agent Platform pricing page, December 2026); this part makes none or a few. IAM roles and the registry listing cost nothing. Under USD 0.01. Delete everything the same day.

These features are new. If a command below is refused in your project, read the error: some parts may need your project to be allow-listed, or may not be offered in `asia-southeast1` yet. The free part of this lab teaches the same ideas.

1. Do paid steps 1 and 2 of lab G01 if this is a new shell. Switch the APIs on:

   ```bash
   # real account only
   gcloud services enable aiplatform.googleapis.com agentregistry.googleapis.com networkservices.googleapis.com
   ```

2. Make an agent with its own Agent Identity, and read its principal:

   ```bash
   # real account only
   cd lab-files/g09 && python paid_identity.py create; cd ../..
   export RUNTIME_ID=1234567890123456789
   cd lab-files/g09 && python paid_identity.py show "$RUNTIME_ID"; cd ../..
   ```

   Put your own id in the `export` line. **You should see** `Agent identity: agents.global.proj-<your project number>.system.id.goog/resources/aiplatform/projects/.../reasoningEngines/<id>` and the same with `principal://` in front.

3. Grant that identity one narrow role, the way the Agent Identity guide shows, and read it back:

   ```bash
   # real account only
   export AGENT_PRINCIPAL="principal://agents.global.proj-YOUR_PROJECT_NUMBER.system.id.goog/resources/aiplatform/projects/YOUR_PROJECT_NUMBER/locations/asia-southeast1/reasoningEngines/$RUNTIME_ID"
   gcloud projects add-iam-policy-binding "$(gcloud config get-value project)" --member="$AGENT_PRINCIPAL" --role="roles/agentregistry.viewer" --condition=None
   gcloud projects get-iam-policy "$(gcloud config get-value project)" --flatten="bindings[].members" --filter="bindings.members:reasoningEngines" --format="value(bindings.role)"
   ```

   Copy the principal from step 2 into the first line. **You should see** `roles/agentregistry.viewer`. Never give an agent identity a broad role such as `roles/aiplatform.user` on the whole project; give it exactly what its tools need.

4. Look in Agent Registry:

   ```bash
   # real account only
   gcloud agent-registry agents list --location=asia-southeast1
   gcloud agent-registry mcp-servers list --location=asia-southeast1
   ```

   **You should see** a table, or `Listed 0 items.` if nothing is registered in this region yet. Agents deployed to Agent Runtime appear here; lab G11's agent will.

5. Make an Agent Gateway for the calls that leave your agents, tied to this project's registry:

   ```bash
   # real account only
   sed "s/PROJECT_ID/$(gcloud config get-value project)/" gcp/G09-identity-gateway/policy/agent-gateway.yaml > lab-files/g09/agent-gateway.yaml
   gcloud network-services agent-gateways import ai-agent-labs-g09 --location=asia-southeast1 --source=lab-files/g09/agent-gateway.yaml
   gcloud network-services agent-gateways describe ai-agent-labs-g09 --location=asia-southeast1
   ```

   **You should see** the gateway with `governedAccessPath: AGENT_TO_ANYWHERE` and your labels. An agent uses it when it is deployed with the gateway in its `agent_gateway_config`; `deploy_runtime.py` in lab G11 shows where that goes. If gcloud rejects a field in the file, compare it with the output of `gcloud network-services agent-gateways export`.

6. Remove the role, the gateway and the identity:

   ```bash
   # real account only
   gcloud projects remove-iam-policy-binding "$(gcloud config get-value project)" --member="$AGENT_PRINCIPAL" --role="roles/agentregistry.viewer" --condition=None
   gcloud network-services agent-gateways delete ai-agent-labs-g09 --location=asia-southeast1 --quiet
   cd lab-files/g09 && python paid_identity.py delete "$RUNTIME_ID"; cd ../..
   ```

   **You should see** `Updated IAM policy for project`, `Deleted agentGateway [ai-agent-labs-g09].` and `Deleted projects/.../reasoningEngines/...`.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `get_cost` is blocked for cost-analyst too | TODO 1 is open: nothing is ever allowed | Step 3 |
| `get_inventory` runs for cost-analyst | TODO 2 is open: the gateway decides but does not block | Step 3 |
| `DIFFERENT: (...)` lines from `agree` | You changed the Python rule or the Rego rule, not both | Make them say the same, then run `agree` again |
| `ModuleNotFoundError: No module named 'regopy'` | The track's environment is not active | `. gcp/.venv/bin/activate` |
| `INVALID_ARGUMENT: ... identity_type` (paid part) | Agent Identity is not available for your project or region yet | Read the Agent Identity page in the Agent Platform docs for where it is offered |
| `ERROR: (gcloud.projects.add-iam-policy-binding) INVALID_ARGUMENT: Invalid principal` (paid part) | The principal string is wrong | Copy it from `paid_identity.py show`, with `principal://` in front |
| `PERMISSION_DENIED` on `agent-gateways import` (paid part) | Your account lacks the Network Services admin role | `roles/networkservices.admin` for the lab |

## Check

```bash
bash gcp/G09-identity-gateway/check.sh
```

**You should see:** `PASS: the gateway allows only what the registry lists, and Python and Rego agree on 68 cases`

## Clean up

```bash
bash gcp/G09-identity-gateway/cleanup.sh
```

**You should see:** `Deleted lab-files/g09`

If you did the paid part: paid step 6 removes everything; `bash gcp/cleanup-track.sh --lab g09` checks for an identity or a gateway left behind.

## New words

- **Principal:** the name of who makes a call: a person, a service account, or an agent identity.
- **Agent Identity:** an identity Agent Platform gives each deployed agent, with a principal you grant IAM roles to.
- **Trust domain:** the first part of an agent principal: which project or organisation vouches for it.
- **Agent Registry:** a catalogue of agents, MCP servers and tools, with what each may reach.
- **Agent Gateway:** a managed checkpoint for calls into and out of agents. It enforces the registry and works with Model Armor.
- **Default deny:** everything not allowed is forbidden.
- **Policy as code:** rules kept as files (Rego, Python), reviewed and tested like any code.

## What you learned

- Why each agent needs its own identity, and what its principal looks like.
- How a registry and a gateway turn "which agent may call what" into one checked list.
- How to keep two copies of a rule honest with a test.
- How to grant an agent identity one narrow role, and remove it again.

**Try it yourself:** register `report-bot` for `get_cost` only, in a copy of `registry.yaml`, and add a rule to both `gateway.py` and `gateway.rego` that denies every call to `ticket-system` from outside office hours (pass the hour in the input). Run `agree` until it says all cases agree.
