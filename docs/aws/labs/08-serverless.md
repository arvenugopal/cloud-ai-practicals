# Lab 08: Serverless

## What you will build

A tiny web API, written in Python, that runs only when someone calls it. You never start or patch a server. It answers at a web address like this:

```text
https://abc123xyz.lambda-url.ap-southeast-1.on.aws/?name=Asha
{"message": "Hello, Asha", "runtime": "AWS Lambda"}
```

## Before you start

- [ ] Labs 01 to 03 are done.
- [ ] You are in CloudShell as your admin user, in `~/aws-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | Free tier. Lambda's always-free tier includes 1 million requests a month. |

## Steps

### Step 1: Set up the shell

```bash
export AWS_REGION=ap-southeast-1
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
FUNCTION=practicals-hello
mkdir -p lab-files/lambda
echo "Function: $FUNCTION"
```

**You should see:** `Function: practicals-hello`

### Step 2: Write the code

```bash
cat > lab-files/lambda/app.py <<'PY'
import json


def handler(event, context):
    params = event.get("queryStringParameters") or {}
    name = params.get("name", "world")
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"message": f"Hello, {name}", "runtime": "AWS Lambda"}),
    }
PY
cd lab-files/lambda && python3 -m zipfile -c ../function.zip app.py && cd - > /dev/null
ls -l lab-files/function.zip
```

**You should see** a line ending in `lab-files/function.zip`. Lambda takes code as a zip file.

The function is called `handler`. Lambda gives it the request as `event` and sends back whatever it returns.

### Step 3: Give the function a role

Every Lambda function runs with a role. This one may only write its own logs.

```bash
cat > lab-files/lambda-trust.json <<'JSON'
{
  "Version": "2012-10-17",
  "Statement": [{"Effect": "Allow", "Principal": {"Service": "lambda.amazonaws.com"}, "Action": "sts:AssumeRole"}]
}
JSON
ROLE_ARN=$(aws iam create-role --role-name practicals-lambda \
  --assume-role-policy-document file://lab-files/lambda-trust.json \
  --tags Key=Project,Value=aws-practicals --query Role.Arn --output text)
aws iam attach-role-policy --role-name practicals-lambda \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
echo "$ROLE_ARN"
```

**You should see:** `arn:aws:iam::123456789012:role/practicals-lambda`

New roles take a few seconds to be ready everywhere:

```bash
# real account only
sleep 10
```

### Step 4: Create the function

```bash
aws lambda create-function --function-name "$FUNCTION" \
  --runtime python3.13 --handler app.handler \
  --role "$ROLE_ARN" --zip-file fileb://lab-files/function.zip \
  --timeout 5 --memory-size 128 \
  --tags Project=aws-practicals,Lab=08 \
  --query "[FunctionName,Runtime,State]" --output text
aws lambda wait function-active-v2 --function-name "$FUNCTION"
echo "Function is active"
```

**You should see:** `practicals-hello  python3.13  Pending`, then `Function is active`.

`app.handler` means "the file `app.py`, the function `handler`". `fileb://` tells the CLI to send the file as raw bytes.

### Step 5: Call it from the command line

```bash
# real account only
aws lambda invoke --function-name "$FUNCTION" \
  --cli-binary-format raw-in-base64-out \
  --payload '{"queryStringParameters": {"name": "CLI"}}' lab-files/out.json > /dev/null
cat lab-files/out.json; echo
```

**You should see:**

```text
{"statusCode": 200, "headers": {"Content-Type": "application/json"}, "body": "{\"message\": \"Hello, CLI\", \"runtime\": \"AWS Lambda\"}"}
```

### Step 6: Give it a public web address

A **function URL** is a web address for one function. `NONE` means anyone with the link can call it, so this lab deletes it at the end. AWS needs two permissions for a public function URL.

```bash
URL=$(aws lambda create-function-url-config --function-name "$FUNCTION" \
  --auth-type NONE --query FunctionUrl --output text)
aws lambda add-permission --function-name "$FUNCTION" \
  --statement-id public-url --action lambda:InvokeFunctionUrl \
  --principal "*" --function-url-auth-type NONE > /dev/null
echo "$URL"
```

**You should see:** `https://abc123xyz.lambda-url.ap-southeast-1.on.aws/`

```bash
# real account only
aws lambda add-permission --function-name "$FUNCTION" \
  --statement-id public-invoke --action lambda:InvokeFunction \
  --principal "*" --invoked-via-function-url > /dev/null
echo "Second permission added"
```

**You should see:** `Second permission added`

### Step 7: Call it from the internet

```bash
# real account only
curl -s "${URL}?name=Asha"; echo
```

**You should see:** `{"message": "Hello, Asha", "runtime": "AWS Lambda"}`

Open the same address in your browser and change the name at the end.

### Step 8: Read the function's log

Every call writes to CloudWatch Logs. Lab 11 goes deeper.

```bash
# real account only
aws logs tail "/aws/lambda/$FUNCTION" --since 10m
```

**You should see** lines with `START RequestId`, `END` and `REPORT ... Duration: 1.52 ms`. The duration is how long your code ran, and you pay by that time.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `InvalidParameterValueException: The role defined for the function cannot be assumed by Lambda` | The role is too new | Wait 10 seconds and run step 4 again |
| `ResourceConflictException: Function already exist` | You made it before | Carry on with step 5 |
| `curl` shows `{"Message":"Forbidden"}` | One of the two permissions in step 6 is missing | Run both `add-permission` commands in step 6 again |
| `Runtime.ImportModuleError: No module named 'app'` | The zip has a folder inside it, or the file is not called `app.py` | Run step 2 again exactly as written, then `aws lambda update-function-code --function-name practicals-hello --zip-file fileb://lab-files/function.zip` |
| `Invalid base64` in step 5 | The CLI tried to read your JSON as base64 | Keep `--cli-binary-format raw-in-base64-out` in the command |

## Check

```bash
bash labs/08-serverless/check.sh
```

**You should see:** `PASS: practicals-hello is active on python3.13 with a public function URL`

On a real account, the check also calls the URL.

## Clean up

```bash
bash labs/08-serverless/cleanup.sh
```

**You should see:** `Deleted the lab 08 function, its URL, role and logs`

## New words

- **Serverless:** you give AWS code, and it runs the code only when needed. No server to manage.
- **Lambda:** AWS's serverless functions.
- **Handler:** the Python function that Lambda calls.
- **Event:** the input Lambda passes to your handler, for example the web request.
- **Function URL:** a built-in web address for one Lambda function.
- **Execution role:** the role your function runs as.
- **Cold start:** the short extra wait the first time a function runs after a quiet period.

## What you learned

- How to ship Python code to Lambda and give it a web address.
- That a function's role should allow only what the code needs (here, just logging).
- That public endpoints need clear permissions, and should be deleted when you are done.

**Try it yourself:** change the message to include the time, using `from datetime import datetime`. Zip the file again and run `aws lambda update-function-code`.
