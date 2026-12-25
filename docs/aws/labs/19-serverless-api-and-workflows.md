# Lab 19: Serverless API and workflows

## What you will build

A small serverless back end with no servers to manage:

1. An **HTTP API** in **API Gateway** that calls a **Lambda** function, with two routes and a speed limit.
2. A **Step Functions** state machine that checks an order: it calls the function, **retries** when it fails, makes a **choice**, and **catches** errors.
3. An **EventBridge Scheduler** schedule that starts the workflow by itself, once, and then deletes itself.

```text
browser --GET /hello, POST /orders--> API Gateway (HTTP API) --> Lambda practicals-orders-fn
EventBridge Scheduler --at a time--> Step Functions practicals-order-flow
    CheckStock (Lambda, retry 3x) --> InStock? --no--> OutOfStock (fail)
                                             --yes, total >= 100--> NeedsReview
                                             --yes, otherwise-----> Approved
```

## Before you start

- [ ] Labs 01 to 03 and 08 are done. Lab 08 made a Lambda function with a function URL.
- [ ] You are in CloudShell as your admin user, in `~/aws-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | USD 0. Always free every month: 1 million Lambda requests, 4,000 Step Functions state transitions and 14 million EventBridge Scheduler invocations. HTTP APIs cost USD 1.25 per million requests in Singapore; this lab makes about 20, far less than one cent. Nothing costs money while idle. |

Prices are from the [API Gateway](https://aws.amazon.com/api-gateway/pricing/), [Lambda](https://aws.amazon.com/lambda/pricing/), [Step Functions](https://aws.amazon.com/step-functions/pricing/) and [EventBridge](https://aws.amazon.com/eventbridge/pricing/) pricing pages, checked in December 2026. This lab has no optional paid part.

## Why this matters

**Serverless** means you pay per request and AWS runs, scales and patches everything. The usual building blocks are: **API Gateway** in front (routes, throttling, auth), **Lambda** for the code, **Step Functions** for anything with several steps, waits, retries or human review, and **EventBridge** for things that happen on a schedule or in response to events. Keeping each function small and putting the flow in Step Functions makes failures visible and retries free of extra code.

## Steps

### Step 1: Set up the shell

```bash
export AWS_REGION=ap-southeast-1
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
mkdir -p lab-files/lambda19
echo "Account: $ACCOUNT_ID"
```

**You should see:** `Account: 123456789012`

### Step 2: Write the function

One small function serves both the API (events from API Gateway have a `requestContext`) and the workflow (a plain order). When the item is `flaky`, it fails half the time, so you can watch Step Functions retry.

```bash
cat > lab-files/lambda19/app.py <<'PY'
import json
import random


def handler(event, context):
    if "requestContext" in event:  # a call through API Gateway
        route = event["requestContext"]["http"]["method"] + " " + event["rawPath"]
        if route == "POST /orders":
            order = json.loads(event.get("body") or "{}")
            body = {"received": order, "next": "the order flow checks it"}
        else:
            name = (event.get("queryStringParameters") or {}).get("name", "world")
            body = {"message": f"Hello, {name}!", "route": route}
        return {"statusCode": 200, "headers": {"content-type": "application/json"}, "body": json.dumps(body)}
    # a call from Step Functions: is the item in stock?
    if event.get("item") == "flaky" and random.random() < 0.5:
        raise RuntimeError("stock service is busy, try again")
    return {"inStock": event.get("item") != "unicorn"}
PY
(cd lab-files/lambda19 && python3 -m zipfile -c ../orders-fn.zip app.py)
python3 -m zipfile -l lab-files/orders-fn.zip
```

**You should see** one line for `app.py` with its date and size.

### Step 3: Make the function

```bash
cat > lab-files/lambda-trust.json <<'JSON'
{"Version": "2012-10-17",
 "Statement": [{"Effect": "Allow", "Principal": {"Service": "lambda.amazonaws.com"}, "Action": "sts:AssumeRole"}]}
JSON
FN_ROLE=$(aws iam create-role --role-name practicals-orders-fn \
  --assume-role-policy-document file://lab-files/lambda-trust.json \
  --tags Key=Project,Value=aws-practicals Key=Lab,Value=19 --query Role.Arn --output text)
aws iam attach-role-policy --role-name practicals-orders-fn \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
sleep 10   # a new role takes a few seconds to be usable
FN_ARN=$(aws lambda create-function --function-name practicals-orders-fn \
  --runtime python3.13 --handler app.handler --role "$FN_ROLE" \
  --zip-file fileb://lab-files/orders-fn.zip --timeout 10 \
  --tags Project=aws-practicals,Lab=19 --query FunctionArn --output text)
aws lambda wait function-active-v2 --function-name practicals-orders-fn
echo "Function: $FN_ARN"
```

**You should see:** `Function: arn:aws:lambda:ap-southeast-1:123456789012:function:practicals-orders-fn`

### Step 4: Make the HTTP API

An **HTTP API** has **routes** (method and path), **integrations** (what a route calls) and a **stage** (a deployed version). The `$default` stage with auto-deploy puts every change live at once.

```bash
API_ID=$(aws apigatewayv2 create-api --name practicals-orders-api --protocol-type HTTP \
  --tags Project=aws-practicals,Lab=19 --query ApiId --output text)
INTEGRATION_ID=$(aws apigatewayv2 create-integration --api-id "$API_ID" --integration-type AWS_PROXY \
  --integration-uri "$FN_ARN" --payload-format-version 2.0 --query IntegrationId --output text)
for route in "GET /hello" "POST /orders"; do
  aws apigatewayv2 create-route --api-id "$API_ID" --route-key "$route" \
    --target "integrations/$INTEGRATION_ID" --query RouteKey --output text
done
aws apigatewayv2 create-stage --api-id "$API_ID" --stage-name '$default' --auto-deploy \
  --default-route-settings ThrottlingBurstLimit=10,ThrottlingRateLimit=5 --query StageName --output text
aws lambda add-permission --function-name practicals-orders-fn --statement-id api-gateway \
  --action lambda:InvokeFunction --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${API_ID}/*" > /dev/null
API_URL=$(aws apigatewayv2 get-api --api-id "$API_ID" --query ApiEndpoint --output text)
echo "API: $API_URL"
```

**You should see:** `GET /hello`, `POST /orders`, `$default`, then `API: https://a1b2c3d4e5.execute-api.ap-southeast-1.amazonaws.com`

- **Throttling** (5 requests a second, bursts of 10) protects the function and your bill from a flood of calls. Extra calls get `429 Too Many Requests`.
- `add-permission` is a **resource-based policy** on the function: "API Gateway, for this API only, may call me".

### Step 5: Call the API

```bash
# real account only
curl -s "$API_URL/hello?name=Priya"; echo
curl -s -X POST "$API_URL/orders" -H 'content-type: application/json' -d '{"item": "teapot", "total": 30}'; echo
curl -s -o /dev/null -w "Unknown route: HTTP %{http_code}\n" "$API_URL/nothing-here"
```

**You should see:**

```text
{"message": "Hello, Priya!", "route": "GET /hello"}
{"received": {"item": "teapot", "total": 30}, "next": "the order flow checks it"}
Unknown route: HTTP 404
```

### Step 6: Give Step Functions a role

The workflow's role may call this one function, and nothing else.

```bash
cat > lab-files/states-trust.json <<'JSON'
{"Version": "2012-10-17",
 "Statement": [{"Effect": "Allow", "Principal": {"Service": "states.amazonaws.com"}, "Action": "sts:AssumeRole"}]}
JSON
FLOW_ROLE=$(aws iam create-role --role-name practicals-order-flow \
  --assume-role-policy-document file://lab-files/states-trust.json \
  --tags Key=Project,Value=aws-practicals Key=Lab,Value=19 --query Role.Arn --output text)
cat > lab-files/flow-policy.json <<JSON
{"Version": "2012-10-17",
 "Statement": [{"Effect": "Allow", "Action": "lambda:InvokeFunction", "Resource": ["${FN_ARN}", "${FN_ARN}:*"]}]}
JSON
aws iam put-role-policy --role-name practicals-order-flow --policy-name invoke-orders-fn \
  --policy-document file://lab-files/flow-policy.json
echo "Role: $FLOW_ROLE"
```

**You should see:** `Role: arn:aws:iam::123456789012:role/practicals-order-flow`

### Step 7: Write and make the state machine

A state machine is written in **Amazon States Language** (JSON). Read it: each state says what it does and which state comes next.

```bash
cat > lab-files/order-flow.json <<JSON
{
  "Comment": "practicals lab 19: check an order",
  "StartAt": "CheckStock",
  "States": {
    "CheckStock": {
      "Type": "Task",
      "Resource": "arn:aws:states:::lambda:invoke",
      "Parameters": {"FunctionName": "${FN_ARN}", "Payload.$": "$"},
      "ResultSelector": {"inStock.$": "$.Payload.inStock"},
      "ResultPath": "$.stock",
      "Retry": [{"ErrorEquals": ["States.ALL"], "IntervalSeconds": 1, "MaxAttempts": 3, "BackoffRate": 2}],
      "Catch": [{"ErrorEquals": ["States.ALL"], "ResultPath": "$.error", "Next": "StockServiceDown"}],
      "Next": "InStock"
    },
    "InStock": {
      "Type": "Choice",
      "Choices": [
        {"Variable": "$.stock.inStock", "BooleanEquals": false, "Next": "OutOfStock"},
        {"Variable": "$.total", "NumericGreaterThanEquals": 100, "Next": "NeedsReview"}
      ],
      "Default": "Approved"
    },
    "NeedsReview": {"Type": "Pass", "Result": "a person checks big orders", "ResultPath": "$.decision", "End": true},
    "Approved": {"Type": "Pass", "Result": "approved automatically", "ResultPath": "$.decision", "End": true},
    "OutOfStock": {"Type": "Fail", "Error": "OutOfStock", "Cause": "We do not sell unicorns"},
    "StockServiceDown": {"Type": "Fail", "Error": "StockServiceDown", "Cause": "Still failing after 3 retries"}
  }
}
JSON
sleep 10   # the new role takes a few seconds to be usable
FLOW_ARN=$(aws stepfunctions create-state-machine --name practicals-order-flow \
  --definition file://lab-files/order-flow.json --role-arn "$FLOW_ROLE" --type STANDARD \
  --tags key=Project,value=aws-practicals key=Lab,value=19 --query stateMachineArn --output text)
echo "State machine: $FLOW_ARN"
```

**You should see:** `State machine: arn:aws:states:ap-southeast-1:123456789012:stateMachine:practicals-order-flow`

- **Retry:** if the function fails, try again after 1, 2 and 4 seconds (backoff rate 2).
- **Catch:** if it still fails, go to `StockServiceDown` instead of crashing.
- **Choice:** branch on the data. **Pass** and **Fail** states end the run with a result or an error.

### Step 8: Run four orders

```bash
run_order() { # $1 = order JSON
  local arn status
  arn=$(aws stepfunctions start-execution --state-machine-arn "$FLOW_ARN" --input "$1" \
    --name "order-$(date +%s)-$RANDOM" --query executionArn --output text)
  for _ in $(seq 1 15); do
    status=$(aws stepfunctions describe-execution --execution-arn "$arn" --query status --output text)
    [[ "$status" != RUNNING ]] && break
    sleep 1
  done
  echo "$1 -> $status $(aws stepfunctions describe-execution --execution-arn "$arn" --query 'output || error' --output text)"
}
run_order '{"item": "teapot", "total": 30}'
run_order '{"item": "teapot", "total": 250}'
run_order '{"item": "unicorn", "total": 10}'
run_order '{"item": "flaky", "total": 5}'
```

**You should see:**

```text
{"item": "teapot", "total": 30} -> SUCCEEDED {"item":"teapot","total":30,"stock":{"inStock":true},"decision":"approved automatically"}
{"item": "teapot", "total": 250} -> SUCCEEDED {"item":"teapot","total":250,"stock":{"inStock":true},"decision":"a person checks big orders"}
{"item": "unicorn", "total": 10} -> FAILED OutOfStock
{"item": "flaky", "total": 5} -> SUCCEEDED {"item":"flaky","total":5,"stock":{"inStock":true},"decision":"approved automatically"}
```

The flaky order may have failed once or twice before it worked. In the console, open **Step Functions**, **practicals-order-flow**, the last execution, and look at the **graph** and the **events**: each `LambdaFunctionFailed` is followed by a retry. Once in a while (1 in 16) all retries fail and the run ends in `StockServiceDown`, which is the `Catch` doing its job.

### Step 9: Start the workflow on a schedule

**EventBridge Scheduler** starts a target at a time or on a repeating schedule. This one runs once, three minutes from now, then deletes itself.

```bash
cat > lab-files/scheduler-trust.json <<'JSON'
{"Version": "2012-10-17",
 "Statement": [{"Effect": "Allow", "Principal": {"Service": "scheduler.amazonaws.com"}, "Action": "sts:AssumeRole"}]}
JSON
SCHEDULER_ROLE=$(aws iam create-role --role-name practicals-scheduler \
  --assume-role-policy-document file://lab-files/scheduler-trust.json \
  --tags Key=Project,Value=aws-practicals Key=Lab,Value=19 --query Role.Arn --output text)
aws iam put-role-policy --role-name practicals-scheduler --policy-name start-order-flow \
  --policy-document "{\"Version\":\"2012-10-17\",\"Statement\":[{\"Effect\":\"Allow\",\"Action\":\"states:StartExecution\",\"Resource\":\"${FLOW_ARN}\"}]}"
sleep 10
RUN_AT=$(date -u -d '+3 minutes' +%Y-%m-%dT%H:%M:%S)
cat > lab-files/schedule-target.json <<JSON
{"Arn": "${FLOW_ARN}", "RoleArn": "${SCHEDULER_ROLE}", "Input": "{\"item\": \"teapot\", \"total\": 42}"}
JSON
aws scheduler create-schedule --name practicals-order-once \
  --schedule-expression "at($RUN_AT)" --schedule-expression-timezone UTC \
  --flexible-time-window Mode=OFF --action-after-completion DELETE \
  --target file://lab-files/schedule-target.json --query ScheduleArn --output text
aws scheduler create-schedule --name practicals-nightly-report \
  --schedule-expression "cron(0 2 * * ? *)" --schedule-expression-timezone Asia/Singapore \
  --flexible-time-window Mode=FLEXIBLE,MaximumWindowInMinutes=15 --state DISABLED \
  --target file://lab-files/schedule-target.json --query ScheduleArn --output text
aws scheduler list-schedules --name-prefix practicals- --query "Schedules[].[Name,State]" --output text
```

**You should see** two schedule ARNs, then `practicals-order-once  ENABLED` and `practicals-nightly-report  DISABLED`.

- `at(...)`: once, at that time. `rate(5 minutes)` and `cron(0 2 * * ? *)` repeat. The cron one means "02:00 every day, Singapore time"; it is **disabled**, so it never runs: it is there to show the syntax.
- `--action-after-completion DELETE`: a one-time schedule removes itself after it runs.

Four minutes later:

```bash
# real account only
aws stepfunctions list-executions --state-machine-arn "$FLOW_ARN" --max-items 1 \
  --query "executions[0].[status,startDate]" --output text
aws scheduler list-schedules --name-prefix practicals- --query "Schedules[].Name" --output text
```

**You should see** a `SUCCEEDED` execution that started on the schedule (nobody ran it), and only `practicals-nightly-report` left in the list.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `InvalidParameterValueException` ... `The role defined for the function cannot be assumed by Lambda` | The new role was not ready yet | Wait 10 seconds and run the `create-function` line again |
| `{"message":"Internal Server Error"}` from the API | API Gateway may not call the function, or the function crashed | Check the `add-permission` line ran. Read the function's log: `aws logs tail /aws/lambda/practicals-orders-fn --since 10m` |
| `{"message":"Not Found"}` | The route does not exist | Use `/hello` or `POST /orders` exactly |
| `{"message":"Too Many Requests"}` | The throttling limit did its job | Wait a second and call again |
| `AccessDeniedException` ... `Neither the global service principal states.amazonaws.com, nor the regional one is authorized to assume the provided role` | The workflow role was not ready yet | Wait 10 seconds and run the `create-state-machine` line again |
| An execution `FAILED` with `Lambda.AWSLambdaException` ... `not authorized to perform: lambda:InvokeFunction` | The workflow role cannot call the function | Run step 6 again |
| `ValidationException` on the `at(...)` schedule | The time was already in the past: more than three minutes passed after `RUN_AT=` | Run step 9 again from `RUN_AT=` |

## Check

```bash
bash labs/19-serverless-api-and-workflows/check.sh
```

**You should see:** `PASS: HTTP API practicals-orders-api calls practicals-orders-fn, and practicals-order-flow retries, chooses and catches`

## Clean up

```bash
bash labs/19-serverless-api-and-workflows/cleanup.sh
```

**You should see:** `Deleted the lab 19 schedules, state machine, API, function, roles and logs`

## New words

- **API Gateway:** a managed front door for APIs: routes, throttling, auth, stages.
- **HTTP API:** the simpler, cheaper kind of API in API Gateway (the other is the REST API).
- **Route, integration, stage:** a method and path; what it calls; a deployed version of the API.
- **Payload format 2.0:** the shape of the event API Gateway sends to Lambda (`rawPath`, `requestContext.http`).
- **Throttling:** a limit on requests per second. Extra requests get `429`.
- **Resource-based policy:** a policy on the thing being used (here the function) that says who may use it.
- **Step Functions and state machine:** AWS's workflow service, and one workflow in it.
- **Amazon States Language:** the JSON that describes a state machine.
- **Task, Choice, Pass, Fail states:** do work; branch; pass data on; stop with an error.
- **Retry and Catch:** try a failed step again; go somewhere else when it keeps failing.
- **Execution:** one run of a state machine.
- **EventBridge Scheduler:** starts targets at a time, a rate or a cron expression.

## What you learned

- API Gateway plus Lambda is a full web API with no servers; throttling and resource policies keep it safe.
- Step Functions moves retries, branches and error handling out of your code, where you can see them.
- Schedules start work on time with no server running a timer.

**Try it yourself:** add a `Wait` state of 5 seconds before `NeedsReview` with `aws stepfunctions update-state-machine --state-machine-arn "$FLOW_ARN" --definition file://lab-files/order-flow.json` (after you edit the file), and watch the graph pause on a big order.
