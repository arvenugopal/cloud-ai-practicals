# Lab A03: MCP and A2A with Strands, and AgentCore Gateway

## What you will build

A Strands agent that gets its inventory and cost tools from the course's **MCP server**, and hands cost questions to a second agent, the cost analyst, over **A2A**:

```text
$ python3 lab-files/a03/agent.py "Why did our cloud cost go up this week? Ask the cost analyst."
Tools: ask_cost_analyst, get_cost, get_inventory, search_runbooks
tool call: ask_cost_analyst {"question": "Why did our cloud cost go up this week? Ask the cost analyst."}
Answer: The cost analyst agent says: compute went up 80 percent this week ...
```

In the optional paid part, **Amazon Bedrock AgentCore Gateway** turns a small inventory API (an AWS Lambda function) into MCP tools, and the same agent calls them over the internet, signed with your AWS login.

## Before you start

- [ ] Labs [A01](A01-model-calls.md) and [A02](A02-first-strands-agent.md) are done.
- [ ] You did shared lab [S2](../shared/S2-mcp-and-a2a.md), so you know what an MCP server and an agent card are. Its servers are stopped (S2's `cleanup.sh`).
- [ ] For the optional paid part only: [aws-practicals](../../aws/index.md) labs 01 to 03 (account, CLI, IAM) and lab 08 (serverless: a first Lambda function).

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes, plus 30 minutes for the paid part | USD 0 for the steps. The optional paid part costs less than USD 0.01 if you clean up the same day. |

## Steps

### Step 1: Set up the shell and copy the start file

```bash
. .venv/bin/activate
export CLOUDOPS_STATE_DIR=lab-files/a03/state
export CLOUDOPS_MCP_URL=http://127.0.0.1:8775/mcp CLOUDOPS_A2A_URL=http://127.0.0.1:9909
mkdir -p lab-files/a03
cp aws/A03-mcp-and-a2a/start/agent.py lab-files/a03/
echo "MCP: $CLOUDOPS_MCP_URL, A2A: $CLOUDOPS_A2A_URL"
```

**You should see:** `MCP: http://127.0.0.1:8775/mcp, A2A: http://127.0.0.1:9909`

This lab uses ports 8775 and 9909, so it does not clash with lab S2's servers if they are still running.

### Step 2: Start the MCP server

```bash
cloudops-mcp --http --port 8775 > lab-files/a03/mcp.log 2>&1 &
echo $! > lab-files/a03/mcp.pid
cloudops wait-for "$CLOUDOPS_MCP_URL"
```

**You should see:** `Up: http://127.0.0.1:8775/mcp`

It is the same server as in S2, with `get_inventory` and `get_cost`. The process ID goes into `mcp.pid`, so the clean-up can stop it.

### Step 3: Give the agent an MCP client

Open `lab-files/a03/agent.py`. Strands has an MCP client built in, `MCPClient`. It connects to a server, lists its tools, and turns each one into a Strands tool. Fill `TODO 1` in `mcp_client`:

```python
    return MCPClient(url=MCP_URL)
```

and `TODO 2` in `main`:

```python
    tools = [inventory, search_runbooks]
```

You pass the client itself in the tools list. Strands opens the connection when the agent starts, and closes it when the program ends.

### Step 4: Ask a question the MCP tools answer

```bash
python3 lab-files/a03/agent.py "Which VMs are running in prod?"
```

**You should see:**

```text
Tools: get_cost, get_inventory, search_runbooks
tool call: get_inventory {"resource_type": "vm", "environment": "prod", "status": "running"}
Answer: 2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).
```

`get_inventory` and `get_cost` now run in the MCP server, not in your program. Look at the server's log: each tool call is a `POST /mcp`.

```bash
grep -c "POST /mcp" lab-files/a03/mcp.log
```

**You should see** a number of 3 or more: the client starts a session, lists the tools, then calls one.

### Step 5: The same server over stdio

MCP has a second transport: the client starts the server as a child process and talks to it over stdin and stdout. Desktop apps use this for local tools.

```bash
python3 lab-files/a03/agent.py --stdio "What did compute cost in the last 7 days?"
```

**You should see:**

```text
Tools: get_cost, get_inventory, search_runbooks
tool call: get_cost {"service": "compute", "days": 7}
Answer: compute cost USD 246.89 from 2026-12-18 to 2026-12-24, up 80 percent on the 7 days before.
```

Only the transport changed. Look at `mcp_client` in the file: one line picks HTTP or stdio.

### Step 6: Start the cost analyst and read its agent card

```bash
cloudops-a2a --port 9909 > lab-files/a03/a2a.log 2>&1 &
echo $! > lab-files/a03/a2a.pid
cloudops wait-for "$CLOUDOPS_A2A_URL/.well-known/agent-card.json"
curl -s "$CLOUDOPS_A2A_URL/.well-known/agent-card.json" | python3 -c "import json,sys; c=json.load(sys.stdin); print(c['name'], '|', c['skills'][0]['id'])"
```

**You should see:**

```text
Up: http://127.0.0.1:9909/.well-known/agent-card.json
CloudOps cost analyst | explain_cost_change
```

### Step 7: Hand a question to the other agent

`ask_cost_analyst` in your file is a Strands tool whose body sends an A2A message to the cost analyst and returns its reply. The agent only adds it when the analyst answers, so steps 4 and 5 did not have it.

```bash
python3 lab-files/a03/agent.py "Why did our cloud cost go up this week? Ask the cost analyst."
```

**You should see:**

```text
Tools: ask_cost_analyst, get_cost, get_inventory, search_runbooks
tool call: ask_cost_analyst {"question": "Why did our cloud cost go up this week? Ask the cost analyst."}
Answer: The cost analyst agent says: compute went up 80 percent this week (USD 246.89 against USD 136.81). The biggest vm is gpu-test-01 (dev, USD 1095.00 a month, started 22 December, no end date). Next: follow the cost-spike runbook, and raise a change request to stop or resize gpu-test-01 if nobody needs it.
```

MCP and A2A do different jobs. MCP gives an agent **tools**: it calls them and reads the result. A2A lets an agent hand a **task** to another agent, which decides for itself how to do it. Strands also has its own A2A client and server (`strands.agent.a2a_agent`), but it needs an older `a2a-sdk` than the shared labs pin, so this lab calls the shared A2A client from a tool.

## Optional paid part: AgentCore Gateway turns an API into MCP tools

You put the inventory API in an AWS Lambda function, and AgentCore Gateway in front of it. The gateway is a managed MCP server: it lists the function's tools and calls the function when an agent calls a tool. It checks every caller with IAM (SigV4 signatures), so only people and agents in your account can use it.

```text
Strands agent --MCP, signed with SigV4--> AgentCore Gateway --IAM role--> Lambda cloudops-inventory-tools
```

| What | Price in ap-southeast-1 | This part |
| --- | --- | --- |
| AgentCore Gateway API calls (ListTools, InvokeTool) | USD 0.005 per 1,000 | about 20 calls |
| AWS Lambda, arm64, 128 MB | covered by the Lambda free tier (1 million requests a month) | about 10 calls |
| Amazon Nova Lite tokens | USD 0.081 in, USD 0.324 out, per 1 million | about 5,000 tokens |
| CloudWatch Logs for the function | USD 0.70 per GB ingested | a few kilobytes |
| **Total** | | **less than USD 0.01** |

Prices from the [AgentCore pricing page](https://aws.amazon.com/bedrock/agentcore/pricing/), the [Lambda pricing page](https://aws.amazon.com/lambda/pricing/) and the AWS Price List API for `ap-southeast-1`, read on 25 December 2026. A gateway that nobody calls costs nothing, but delete it anyway in P9.

Your IAM user or role needs permission for IAM roles, Lambda, `bedrock-agentcore:*` on gateways, and `bedrock-agentcore:InvokeGateway`. An administrator login from aws-practicals lab 03 has all of them.

**P1. Set the region and your account ID.**

```bash
# real account only
export AWS_REGION=ap-southeast-1
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
echo "ACCOUNT=$ACCOUNT" > lab-files/a03/paid.env
echo "Account $ACCOUNT, region $AWS_REGION"
```

**You should see:** `Account 123456789012, region ap-southeast-1` with your own account ID. `paid.env` keeps what you make, so `cleanup.sh` can delete it later.

**P2. Make the Lambda function's role.** A role is what a service uses instead of a password. This one lets the function write its own logs, nothing else.

```bash
# real account only
aws iam create-role --role-name cloudops-a03-lambda-role \
  --assume-role-policy-document file://aws/A03-mcp-and-a2a/gateway/lambda-trust.json \
  --tags Key=course,Value=ai-agent-labs Key=lab,Value=a03 --query Role.Arn --output text
aws iam attach-role-policy --role-name cloudops-a03-lambda-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

**You should see** the role's ARN, `arn:aws:iam::<account>:role/cloudops-a03-lambda-role`.

**P3. Pack and create the function.** The zip holds `inventory_lambda.py` and the two data files. Read `aws/A03-mcp-and-a2a/gateway/inventory_lambda.py` first: the tool name comes from the Lambda context, the arguments are the event.

```bash
# real account only
mkdir -p lab-files/a03/zip
cp aws/A03-mcp-and-a2a/gateway/inventory_lambda.py shared/scenario/inventory.json shared/scenario/cost.json lab-files/a03/zip/
(cd lab-files/a03/zip && python3 -m zipfile -c ../lambda.zip inventory_lambda.py inventory.json cost.json)
sleep 10
aws lambda create-function --function-name cloudops-inventory-tools --runtime python3.13 --architectures arm64 \
  --handler inventory_lambda.handler --zip-file fileb://lab-files/a03/lambda.zip \
  --role "arn:aws:iam::${ACCOUNT}:role/cloudops-a03-lambda-role" \
  --tags course=ai-agent-labs,lab=a03 --query FunctionArn --output text
aws lambda wait function-active-v2 --function-name cloudops-inventory-tools
```

**You should see** the function's ARN. The `sleep 10` gives IAM time to share the new role; without it the create can fail with `The role defined for the function cannot be assumed by Lambda`.

**P4. Make the gateway's role.** The gateway uses this role to call your function, and only that function.

```bash
# real account only
aws iam create-role --role-name cloudops-a03-gateway-role \
  --assume-role-policy-document file://aws/A03-mcp-and-a2a/gateway/gateway-trust.json \
  --tags Key=course,Value=ai-agent-labs Key=lab,Value=a03 --query Role.Arn --output text
aws iam put-role-policy --role-name cloudops-a03-gateway-role --policy-name invoke-inventory-function \
  --policy-document file://aws/A03-mcp-and-a2a/gateway/gateway-permissions.json
```

**You should see** the role's ARN.

**P5. Create the gateway.** `--authorizer-type AWS_IAM` means every caller must sign requests with AWS credentials from your account.

```bash
# real account only
sleep 10
GATEWAY_ID=$(aws bedrock-agentcore-control create-gateway --name cloudops-gateway \
  --role-arn "arn:aws:iam::${ACCOUNT}:role/cloudops-a03-gateway-role" \
  --protocol-type MCP --authorizer-type AWS_IAM \
  --tags course=ai-agent-labs,lab=a03 --query gatewayId --output text)
echo "GATEWAY_ID=$GATEWAY_ID" >> lab-files/a03/paid.env
until [ "$(aws bedrock-agentcore-control get-gateway --gateway-identifier "$GATEWAY_ID" --query status --output text)" = READY ]; do sleep 5; done
echo "Gateway $GATEWAY_ID is READY"
```

**You should see:** `Gateway cloudops-gateway-<letters> is READY` after up to a minute.

**P6. Add the function as a target.** A **target** is one API behind the gateway. Its tool schema is in `target-template.json`: the same two tools as the local MCP server. The template needs your account ID in the function's ARN.

```bash
# real account only
sed "s/ACCOUNT_ID/${ACCOUNT}/" aws/A03-mcp-and-a2a/gateway/target-template.json > lab-files/a03/target.json
aws bedrock-agentcore-control create-gateway-target --gateway-identifier "$GATEWAY_ID" --name inventory \
  --target-configuration file://lab-files/a03/target.json \
  --credential-provider-configurations '[{"credentialProviderType":"GATEWAY_IAM_ROLE"}]' \
  --query status --output text
```

**You should see:** `CREATING`, then the target is `READY` within a minute. Check with:

```bash
# real account only
aws bedrock-agentcore-control list-gateway-targets --gateway-identifier "$GATEWAY_ID" \
  --query "items[].[name,status]" --output text
```

**You should see:** `inventory	READY`

**P7. Find the gateway's MCP address.**

```bash
# real account only
GATEWAY_URL=$(aws bedrock-agentcore-control get-gateway --gateway-identifier "$GATEWAY_ID" --query gatewayUrl --output text)
echo "$GATEWAY_URL"
```

**You should see** an address like `https://cloudops-gateway-abc123.gateway.bedrock-agentcore.ap-southeast-1.amazonaws.com/mcp`.

**P8. Point your agent at the gateway.** `--gateway` makes `mcp_client` use `MCPClient(url=..., auth_provider=SigV4Auth())`. `SigV4Auth` (in `aws/awslab/sigv4.py`) signs every MCP request with your AWS login, the same way boto3 signs its own calls.

```bash
# real account only
CLOUDOPS_MODEL=bedrock python3 lab-files/a03/agent.py --gateway "$GATEWAY_URL" "Which VMs are running in prod?"
```

**You should see:**

```text
Tools: inventory___get_cost, inventory___get_inventory, search_runbooks
tool call: inventory___get_inventory {"resource_type": "vm", "environment": "prod", "status": "running"}
Answer: ... web-01 and web-02 ...
```

The gateway names each tool `<target>___<tool>`, so two targets can both have a `get_cost`. The answer comes from your Lambda function. Its log is in CloudWatch Logs, in the group `/aws/lambda/cloudops-inventory-tools`.

Try it without a signature, to see the gateway refuse:

```bash
# real account only
curl -s -o /dev/null -w "%{http_code}\n" -X POST "$GATEWAY_URL" -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```

**You should see:** `403` (or another 4xx code). No signature, no tools.

**P9. Delete everything.** `cleanup.sh` reads `paid.env` and deletes the target, the gateway, the function, its log group and both roles, then the local files.

```bash
# real account only
bash aws/A03-mcp-and-a2a/cleanup.sh
```

**You should see** one `Deleted` line for each of them, ending with `Deleted lab-files/a03`. To be sure nothing is left anywhere in the track, run `bash aws/cleanup-track.sh`.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Not up after 30.0 seconds: http://127.0.0.1:8775/mcp` | The server did not start, often because the port is taken | `cat lab-files/a03/mcp.log`. If it says `address already in use`, run this lab's `cleanup.sh` and start again |
| `AttributeError: 'NoneType' object has no attribute ...` | `TODO 1` still returns `None` | Do step 3 |
| `Tools:` shows only `search_runbooks` | `TODO 2` is not done | Do step 3 |
| `AgentCardResolutionError: Network communication error fetching agent card ...` in step 7 | The cost analyst stopped after the agent saw it | Do step 6 again |
| `ValueError: Failed to load tool <strands.tools.mcp.mcp_client.MCPClient ...>: Failed to start MCP client` | The MCP server is not reachable | Do step 2 again, then check `CLOUDOPS_MCP_URL` |
| `The role defined for the function cannot be assumed by Lambda` | The new role was not ready yet | Wait 10 seconds and run the `create-function` command again |
| `AccessDeniedException ... bedrock-agentcore:CreateGateway` | Your login may not create gateways | Use an administrator login, or ask your admin for AgentCore permissions |
| Target status `FAILED` | The gateway could not use the schema or the role | `aws bedrock-agentcore-control get-gateway-target --gateway-identifier "$GATEWAY_ID" --target-id <id> --query statusReasons` |
| `HTTP 403` from the agent in P8 | The signature is missing or for another region | `export AWS_REGION=ap-southeast-1` and check `aws sts get-caller-identity` works |

## Check

```bash
bash aws/A03-mcp-and-a2a/check.sh
```

**You should see:** `PASS: your agent uses MCP tools over HTTP and stdio, and hands cost questions to the cost analyst over A2A`

## Clean up

```bash
bash aws/A03-mcp-and-a2a/cleanup.sh
```

**You should see:** `Stopped the lab's MCP server and cost analyst` and `Deleted lab-files/a03`. If you did the paid part, you also see a `Deleted` line for each AWS resource.

## New words

- **MCP client:** the part of an agent that connects to an MCP server, lists its tools and calls them. Strands has one: `MCPClient`.
- **Transport:** how MCP messages travel: Streamable HTTP (a web address) or stdio (a child process).
- **AgentCore Gateway:** a managed MCP server in AWS that turns APIs, Lambda functions and other MCP servers into tools, and checks who may call them.
- **Target:** one API behind a gateway, with the schema of its tools.
- **SigV4:** AWS Signature Version 4, the way every AWS request proves who sent it.
- **Service role:** an IAM role that an AWS service, such as Lambda or the gateway, uses to act in your account.

## What you learned

- How a Strands agent gets tools from an MCP server, over HTTP or stdio, with one line of code.
- How to hand a task to another agent over A2A, from a tool.
- How AgentCore Gateway puts an API behind MCP, with IAM checking every caller.
- How to record what you create, so one script can delete it.

**Try it yourself:** add a third tool, `get_certificates`, to `inventory_lambda.py` (return the inventory filtered to `type == "certificate"`) and to the schema in `target-template.json`. Locally, check the function works with `python3 -c` and a fake context. If you have a gateway, update the target with `update-gateway-target` and see the new tool appear in `Tools:`.
