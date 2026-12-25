# Lab A09: Identity and policy with Cedar

## What you will build

Rules, written in **Cedar**, that decide for every tool call: is this caller allowed to call this tool, with these arguments? The agent checks them before each call, so a denied call never runs:

```text
$ python3 lab-files/a09/policy_agent.py ask "Which VMs are running in prod?"
policy: DENY get_inventory {"resource_type": "vm", "environment": "prod", "status": "running"} for user/alice (prod-needs-oncall)
Answer: Denied by policy: prod-needs-oncall.
```

The policies are written in the exact form **AgentCore Policy** uses at a gateway. The free path checks them on your machine with `cedarpy`. The optional paid part loads the same files into an AgentCore policy engine and attaches it to your gateway from lab A03, so AWS checks every call, whoever wrote the agent.

## Before you start

- [ ] Labs [A02](A02-first-strands-agent.md) and [A03](A03-mcp-and-a2a.md) are done. You know what a gateway target and a `<target>___<tool>` name are.
- [ ] You did shared lab [S3](../shared/S3-evals-tracing-guards.md), step 11 (policy as code in Rego).
- [ ] For the optional paid part only: the A03 gateway, with its target `READY`. If you deleted it, do A03 P1 to P7 again first.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0 for the steps. The optional paid part costs less than USD 0.01, plus the A03 gateway if you made it again. |

## Steps

### Step 1: Set up the shell and copy the start file

```bash
. .venv/bin/activate
export CLOUDOPS_STATE_DIR=lab-files/a09/state
mkdir -p lab-files/a09
cp aws/A09-identity-and-policy/start/policy_agent.py lab-files/a09/
echo "Model: ${CLOUDOPS_MODEL:-fake}"
```

**You should see:** `Model: fake`

### Step 2: Read the three policies

```bash
cat aws/A09-identity-and-policy/policies/prod-needs-oncall.cedar
```

**You should see:**

```text
// Only the on-call role may look at prod: everyone else is refused, whatever other policies allow.
forbid (
  principal is AgentCore::IamEntity,
  action == AgentCore::Action::"inventory___get_inventory",
  resource == AgentCore::Gateway::"GATEWAY_ARN"
)
when {
  context.input has environment && context.input.environment == "prod" &&
  !(principal.id like "*:assumed-role/cloudops-oncall/*")
};
```

Every Cedar policy answers four questions:

| Part | Here | Means |
| --- | --- | --- |
| **principal** | `AgentCore::IamEntity` | who calls. With the gateway's IAM login (A03), its `id` is the caller's IAM ARN |
| **action** | `AgentCore::Action::"inventory___get_inventory"` | which tool, named `<target>___<tool>` |
| **resource** | `AgentCore::Gateway::"..."` | which gateway |
| **when** | `context.input.environment == "prod"` | a condition on the call's arguments, which arrive as `context.input` |

The other two files `permit` reading the inventory and reading cost for at most 7 days. Cedar's rules are simple: if no `permit` matches, the answer is no, and a `forbid` that matches always wins over any `permit`. `GATEWAY_ARN` and `ACCOUNT_ID` are filled in when the policies are loaded.

### Step 3: Build the request Cedar is asked

Open `lab-files/a09/policy_agent.py`. Fill `TODO 1` in `decide`:

```python
    request = {"principal": f'AgentCore::IamEntity::"{who}"',
               "action": f'AgentCore::Action::"{TARGET}___{tool}"',
               "resource": f'AgentCore::Gateway::"{GATEWAY_ARN}"',
               "context": {"input": tool_input}}
```

This is what a gateway sends its policy engine for each tool call: the caller from the SigV4 signature, the tool, the gateway, and the tool's arguments.

### Step 4: Run the test cases

`cases.json` has eight calls and the answer each one should get. Write the tests first, then the policy: it is the only way to know a rule does what you think.

```bash
python3 lab-files/a09/policy_agent.py cases
```

**You should see:**

```text
ok   ALLOW user/alice               get_inventory     {"environment": "staging"}   read-inventory
ok   DENY  user/alice               get_inventory     {"environment": "prod"}      prod-needs-oncall
ok   ALLOW assumed-role/cloudops-oncall/bob get_inventory     {"environment": "prod"}      read-inventory
ok   ALLOW user/alice               get_cost          {"service": "compute", "days": 7} cost-last-week
ok   DENY  user/alice               get_cost          {"days": 30}                 no policy permits it
ok   ALLOW user/alice               get_cost          {}                           cost-last-week
ok   DENY  user/mallory             get_inventory     {}                           no policy permits it
ok   DENY  user/alice               delete_everything {}                           no policy permits it
8/8 cases as expected
```

Read the last column. Bob may see prod because he signed in through the `cloudops-oncall` role. Mallory is in another AWS account. `delete_everything` is a tool nobody wrote a policy for, so it is denied by default: new tools are safe until someone allows them.

### Step 5: Make the agent ask before every tool call

A Strands **hook** runs your code at fixed points in the agent loop. `PolicyCheck` runs before each tool call. Fill `TODO 2` in `PolicyCheck.check`:

```python
        if verdict == "DENY":
            event.cancel_tool = f"Denied by policy: {', '.join(reasons) or 'no policy permits it'}."
```

Setting `cancel_tool` stops the call. The model gets the message instead of a result, so it can tell the user why.

```bash
python3 lab-files/a09/policy_agent.py ask "Which VMs are running in prod?"
python3 lab-files/a09/policy_agent.py ask --as arn:aws:sts::123456789012:assumed-role/cloudops-oncall/bob "Which VMs are running in prod?"
python3 lab-files/a09/policy_agent.py ask "Which VMs are running in staging?"
```

**You should see:**

```text
policy: DENY get_inventory {"resource_type": "vm", "environment": "prod", "status": "running"} for user/alice (prod-needs-oncall)
Answer: Denied by policy: prod-needs-oncall.
policy: ALLOW get_inventory {"resource_type": "vm", "environment": "prod", "status": "running"} for assumed-role/cloudops-oncall/bob (read-inventory)
Answer: 2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).
policy: ALLOW get_inventory {"resource_type": "vm", "environment": "staging", "status": "running"} for user/alice (read-inventory)
Answer: 1 resource(s) match (type=vm, environment=staging, status=running): report-01 (vm, staging, running, CPU above 90 percent since 21 December).
```

### Step 6: Where each check belongs

You now have three kinds of control. Each catches what the others can not:

| Control | Lab | Decides on | Where it runs |
| --- | --- | --- | --- |
| Guards | A07 | the words in the question and the answer | in your app |
| Policy (Cedar) | A09 | who calls which tool with which arguments | in your app (here), at the gateway (paid part) |
| Approval (Step Functions) | A08 | whether a person said yes to this change | in AWS, outside the agent |

A check in your own app only protects you if every agent uses your app. A check at the gateway protects the tools from every caller, including agents you did not write. That is why AgentCore runs Policy at the gateway.

## Optional paid part: AgentCore Policy and Identity

You load the three policies into an **AgentCore policy engine**, attach it to the A03 gateway, and see the gateway refuse a call that your agent never checked. Then you look at the agent's own identity in **AgentCore Identity**.

| What | Price in ap-southeast-1 | This part |
| --- | --- | --- |
| Policy authorization requests | USD 0.025 per 1,000 (USD 0.000025 each) | about 20 |
| AgentCore Gateway API calls | USD 0.005 per 1,000 | about 30 |
| AgentCore Identity | no charge when used through Runtime or Gateway; else USD 0.010 per 1,000 tokens | 2 tokens |
| Lambda and Nova Lite, as in A03 | | less than USD 0.01 |
| **Total** | | **less than USD 0.01** |

Prices from the [AgentCore pricing page](https://aws.amazon.com/bedrock/agentcore/pricing/) and the AWS Price List API for `ap-southeast-1`, read on 25 December 2026. Writing policies from plain English (policy generation) costs USD 0.13 per 1,000 input tokens; this lab writes them by hand.

**P1. Find the gateway from A03.**

```bash
# real account only
export AWS_REGION=ap-southeast-1
. lab-files/a03/paid.env
GATEWAY_ARN=$(aws bedrock-agentcore-control get-gateway --gateway-identifier "$GATEWAY_ID" --query gatewayArn --output text)
echo "ACCOUNT=$ACCOUNT" > lab-files/a09/paid.env
echo "$GATEWAY_ARN"
```

**You should see** the gateway's ARN, `arn:aws:bedrock-agentcore:ap-southeast-1:<account>:gateway/cloudops-gateway-...`.

**P2. Let the gateway's role ask a policy engine.** Without these permissions, attaching a policy engine fails and every tool call is denied.

```bash
# real account only
sed "s/ACCOUNT_ID/${ACCOUNT}/g" aws/A09-identity-and-policy/gateway-policy-permissions.json > lab-files/a09/gateway-policy-permissions.json
aws iam put-role-policy --role-name cloudops-a03-gateway-role --policy-name use-policy-engine \
  --policy-document file://lab-files/a09/gateway-policy-permissions.json
```

**P3. Create the policy engine and the three policies.** Each `.cedar` file becomes one policy, with your gateway's ARN and account ID filled in.

```bash
# real account only
ENGINE_ID=$(aws bedrock-agentcore-control create-policy-engine --name cloudops_policy \
  --description "Who may call which CloudOps tool" --tags course=ai-agent-labs,lab=a09 \
  --query policyEngineId --output text)
echo "ENGINE_ID=$ENGINE_ID" >> lab-files/a09/paid.env
aws bedrock-agentcore-control wait policy-engine-active --policy-engine-id "$ENGINE_ID"
for file in aws/A09-identity-and-policy/policies/*.cedar; do
  name=$(basename "$file" .cedar)
  sed -e "s#GATEWAY_ARN#${GATEWAY_ARN}#g" -e "s/ACCOUNT_ID/${ACCOUNT}/g" "$file" \
    | python3 -c "import json,sys; print(json.dumps({'cedar': {'statement': sys.stdin.read()}}))" > lab-files/a09/definition.json
  aws bedrock-agentcore-control create-policy --policy-engine-id "$ENGINE_ID" --name "${name//-/_}" \
    --definition file://lab-files/a09/definition.json --query "[name,status]" --output text
done
```

**You should see** three lines such as `read_inventory	CREATING`. The service checks each policy against your gateway's tools; a policy that names a tool the gateway does not have is refused.

**P4. Attach it in log-only mode first.** In `LOG_ONLY` the gateway records what the policies would decide, but lets every call through. Do this first on anything real, and read the logs before you enforce.

```bash
# real account only
aws bedrock-agentcore-control wait policy-active --policy-engine-id "$ENGINE_ID" \
  --policy-id "$(aws bedrock-agentcore-control list-policies --policy-engine-id "$ENGINE_ID" --query 'policies[0].policyId' --output text)"
ENGINE_ARN=$(aws bedrock-agentcore-control get-policy-engine --policy-engine-id "$ENGINE_ID" --query policyEngineArn --output text)
aws bedrock-agentcore-control update-gateway --gateway-identifier "$GATEWAY_ID" --name cloudops-gateway \
  --role-arn "arn:aws:iam::${ACCOUNT}:role/cloudops-a03-gateway-role" --protocol-type MCP --authorizer-type AWS_IAM \
  --policy-engine-configuration "arn=${ENGINE_ARN},mode=LOG_ONLY" --query status --output text
```

**You should see:** `UPDATING`, then the gateway is `READY` again within a minute.

**P5. Enforce, and call the gateway.** Switch to `ENFORCE`, then ask for prod as yourself. Your agent's own `PolicyCheck` is not used here: the A03 agent has no hook at all.

```bash
# real account only
aws bedrock-agentcore-control update-gateway --gateway-identifier "$GATEWAY_ID" --name cloudops-gateway \
  --role-arn "arn:aws:iam::${ACCOUNT}:role/cloudops-a03-gateway-role" --protocol-type MCP --authorizer-type AWS_IAM \
  --policy-engine-configuration "arn=${ENGINE_ARN},mode=ENFORCE" --query status --output text
sleep 30
GATEWAY_URL=$(aws bedrock-agentcore-control get-gateway --gateway-identifier "$GATEWAY_ID" --query gatewayUrl --output text)
CLOUDOPS_MODEL=bedrock python3 lab-files/a03/agent.py --gateway "$GATEWAY_URL" "Which VMs are running in prod?"
CLOUDOPS_MODEL=bedrock python3 lab-files/a03/agent.py --gateway "$GATEWAY_URL" "Which VMs are running in staging?"
```

**You should see** the prod question fail: the tool call comes back as an error from the gateway, and the model says it is not allowed. The staging question works. If your login is a role session named `cloudops-oncall`, prod works too: that is the policy doing its job.

**P6. The agent's identity.** An agent that runs on AgentCore Runtime (lab A11) or calls tools through a gateway gets a **workload identity**: a name AWS knows it by, used to fetch tokens for other services on its own behalf or a user's. You can make one yourself to see it:

```bash
# real account only
aws bedrock-agentcore-control create-workload-identity --name cloudops-agent \
  --tags course=ai-agent-labs,lab=a09 --query workloadIdentityArn --output text
aws bedrock-agentcore get-workload-access-token --workload-name cloudops-agent \
  --query "length(workloadAccessToken)" --output text
```

**You should see** the identity's ARN, then a number in the hundreds: the length of a short-lived token for that workload. Never print a token itself. In lab A11, `get-agent-runtime` shows the workload identity Runtime made for your agent, under `workloadIdentityDetails`.

**P7. Clean up.** `cleanup.sh` detaches the policy engine from the gateway, deletes the policies, the engine and the workload identity, and removes the extra permissions from the gateway role. The gateway itself belongs to A03: delete it with A03's `cleanup.sh` when you are done with it.

```bash
# real account only
bash aws/A09-identity-and-policy/cleanup.sh
```

**You should see** `Detached the policy engine from the gateway`, a `Deleted` line for each policy, the engine and the identity, then `Deleted lab-files/a09`.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `RuntimeError: Cedar error: ...` | The request is missing a part, or an id is not in double quotes | Copy the `TODO 1` code again |
| `FAIL` lines in step 4 | A policy or a case was changed | `git checkout aws/A09-identity-and-policy` brings the files back |
| `Answer:` shows prod VMs for alice | `TODO 2` is not done, so a denied call still runs | Do step 5 |
| `ValidationException` from `create-policy` that names a tool | The policy names a tool the gateway does not have | Check the A03 target is called `inventory` and is `READY` |
| `InternalServerException` from `update-gateway` | The gateway's role can not reach the policy engine | Do P2, wait a minute, and run P4 again |
| Every gateway call is denied in P5 | No `permit` matches your login: `ACCOUNT_ID` was not filled in | Run P3 again; check `definition.json` has your account ID |
| `ConflictException` from `delete-policy-engine` | It still has policies, or is still attached | Run `cleanup.sh` again: it detaches and deletes the policies first |

## Check

```bash
bash aws/A09-identity-and-policy/check.sh
```

**You should see:** `PASS: 8 of 8 policy cases decide as expected, and the agent can not call a denied tool`

## Clean up

```bash
bash aws/A09-identity-and-policy/cleanup.sh
```

**You should see:** `Deleted lab-files/a09`. If you did the paid part, first the policy engine lines from P7.

## New words

- **Cedar:** an open source language for access rules, made by AWS. A policy says `permit` or `forbid` for a principal, action and resource, `when` a condition holds.
- **Principal, action, resource, context:** who asks, what they want to do, to what, and the details of this request (here, the tool's arguments).
- **Default deny:** if no rule permits a request, it is denied.
- **Policy engine:** AgentCore's store of Cedar policies, attached to a gateway to check every tool call.
- **LOG_ONLY and ENFORCE:** record the decisions without acting on them, or act on them.
- **Hook:** code that a framework runs at a fixed point, such as before every tool call.
- **Workload identity:** the identity AWS gives an agent, so it can get credentials for other services.

## What you learned

- How to write tool-call rules in Cedar, in the form AgentCore Policy uses.
- How to test policies with a table of cases before you rely on them.
- How to enforce them in a Strands agent with a hook, and at the gateway with AgentCore Policy.
- Why a check at the gateway protects tools from every agent, not only yours.

**Try it yourself:** write a fourth policy, `cost-needs-finops.cedar`, that forbids `get_cost` for anyone whose ARN does not contain `finops`, and add two cases for it to a copy of `cases.json`. What happens to the case where alice reads 7 days of cost? Change the case to match, or change the policy, until all cases pass.
