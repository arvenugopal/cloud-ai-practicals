# Lab 08: Serverless

## What you will build

A tiny web API written in Python that answers `GET /api/hello?name=Asha` with a JSON greeting. It runs on **Azure Functions**, so there is no server for you to start, patch or pay for while nobody is calling it.

## Before you start

- [ ] Labs 01, 02 and 04 are done (you know what a storage account is).
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | Free tier. The **Flex Consumption** plan gives every subscription 250,000 calls and 100,000 GB-seconds of run time free each month. The storage account and the logs cost less than one cent for this lab. Log Analytics gives the first 5 GB of logs each month free. |

## Steps

### Step 1: Set up the shell

```bash
export LOCATION=southeastasia
export RG=practicals-lab08-rg
export SUB_ID=$(az account show --query id -o tsv)
export SHORT=$(echo "$SUB_ID" | tr -d '-' | cut -c1-8)
export STORAGE="practicals${SHORT}08"
export APP="practicals-${SHORT}-lab08"
mkdir -p lab-files
az group create --name "$RG" --location "$LOCATION" \
  --tags Project=azure-practicals Lab=08 -o none
echo "Function app: $APP  Storage: $STORAGE"
```

**You should see:** `Function app: practicals-1a2b3c4d-lab08  Storage: practicals1a2b3c4d08`

### Step 2: Check Singapore offers the Flex Consumption plan

```bash
az functionapp list-flexconsumption-locations --query "[?name=='southeastasia'].name" -o tsv
az functionapp list-flexconsumption-runtimes --location "$LOCATION" --runtime python \
  --query "[].version" -o tsv
```

**You should see** `southeastasia`, then a list of Python versions such as `3.11` and `3.12`. If the first command prints nothing, use `export LOCATION=eastasia` (Hong Kong) and run step 1 again. If `3.11` is not in the list, use the newest version shown in step 5.

### Step 3: Read the code

```bash
ls -a labs/08-serverless/app
cat labs/08-serverless/app/function_app.py
```

**You should see** five files (plus `.` and `..`) and the Python code. The important part is:

```text
@app.route(route="hello", methods=["GET"])
def hello(req: func.HttpRequest) -> func.HttpResponse:
```

`@app.route` turns the Python function into a web address, `/api/hello`. The function reads `name` from the address and returns JSON. `requirements.txt` lists the libraries it needs, and `host.json` holds settings for the Functions runtime.

### Step 4: Make the storage account and the log workspace

A function app keeps its code package in a storage account. The **Log Analytics workspace** collects its logs.

```bash
az storage account create --name "$STORAGE" --resource-group "$RG" --location "$LOCATION" \
  --sku Standard_LRS --min-tls-version TLS1_2 --allow-blob-public-access false \
  --tags Project=azure-practicals Lab=08 -o none
az monitor log-analytics workspace create --resource-group "$RG" --name practicals-lab08-logs \
  --location "$LOCATION" --tags Project=azure-practicals Lab=08 -o none
echo "Storage and logs ready"
```

**You should see:** `Storage and logs ready`

### Step 5: Make the function app

```bash
az functionapp create --resource-group "$RG" --name "$APP" \
  --storage-account "$STORAGE" --flexconsumption-location "$LOCATION" \
  --runtime python --runtime-version 3.11 --instance-memory 512 \
  --workspace practicals-lab08-logs \
  --tags Project=azure-practicals Lab=08 \
  --query "{Name:name, State:state, Host:defaultHostName}" -o table
```

**You should see**, after one to two minutes:

```text
Name                       State    Host
-------------------------  -------  ------------------------------------------
practicals-1a2b3c4d-lab08  Running  practicals-1a2b3c4d-lab08.azurewebsites.net
```

The app is running but empty. `--instance-memory 512` asks for the smallest size, so your free seconds last longest. The command also makes **Application Insights**, which watches every call.

### Step 6 (optional): Run it in Cloud Shell first

Cloud Shell has **Azure Functions Core Tools** (`func`), which runs functions on your own machine. Try it before you deploy.

```bash
# needs func
cp -r labs/08-serverless/app lab-files/hello-func
cd lab-files/hello-func
python3 -m venv .venv && . .venv/bin/activate
pip install --quiet -r requirements.txt
func start --port 7071 > ../func.log 2>&1 &
sleep 30
curl -s "http://localhost:7071/api/hello?name=Asha"; echo
kill %1; deactivate; cd ../..
```

**You should see:** `{"message": "Hello, Asha!", "from": "Azure Functions"}`

If `func` is not found, skip this step. It is only a preview.

### Step 7: Package and deploy the code

A **deployment** sends your code to Azure. You zip the folder, and Azure installs the libraries from `requirements.txt` for you (a **remote build**).

```bash
rm -rf lab-files/hello-func lab-files/hello-func.zip
cp -r labs/08-serverless/app lab-files/hello-func
(cd lab-files/hello-func && zip -qr ../hello-func.zip . -x ".venv/*" "local.settings.json")
unzip -l lab-files/hello-func.zip
az functionapp deployment source config-zip --resource-group "$RG" --name "$APP" \
  --src lab-files/hello-func.zip --build-remote true -o none
echo "Deployed"
```

**You should see** the four files in the zip, and then, after one to three minutes, `Deployed`.

### Step 8: Call your API

```bash
export HOST=$(az functionapp show --resource-group "$RG" --name "$APP" --query defaultHostName -o tsv)
az functionapp function list --resource-group "$RG" --name "$APP" --query "[].name" -o tsv
echo "Your API: https://$HOST/api/hello?name=Asha"
```

**You should see** `practicals-1a2b3c4d-lab08/hello`, then your API's address.

```bash
# real account only
curl -s "https://$HOST/api/hello?name=Asha"; echo
curl -s "https://$HOST/api/hello"; echo
```

**You should see:**

```text
{"message": "Hello, Asha!", "from": "Azure Functions"}
{"message": "Hello, world!", "from": "Azure Functions"}
```

The first call after a quiet period can take a few seconds. That is a **cold start**: Azure starts your code only when someone calls it.

### Step 9: See the calls in the logs

1. In the portal search bar, type your function app's name and open it.
2. In the left menu, click **Monitoring**, then **Logs**. Close the window of example queries if one opens.
3. Paste this and click **Run**:

```text
requests
| where timestamp > ago(1h)
| project timestamp, name, resultCode, duration
```

**You should see** one row for each `curl` call in step 8, with `resultCode` `200`. Logs can take two to five minutes to appear.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Website with given name ... already exists` | Someone else has this app name | Add a letter to `APP` in step 1, for example `-lab08x` |
| `The specified location ... does not support Flex Consumption` | The region does not offer this plan yet | Use `export LOCATION=eastasia` and start again from step 1 |
| `Invalid version 3.11 for runtime python` | Azure no longer offers that version | Run step 5 with a version from step 2, such as `3.12` |
| `Deployment was cancelled and another deployment is in progress` | You ran step 7 twice quickly | Wait two minutes and run step 7 again |
| `curl` shows a 404 page | The deploy has not finished, or the zip was empty | Run step 8's first command. If no function is listed, run step 7 again |
| `curl` shows `500 Internal Server Error` | The code failed to start | Open the app in the portal, click **Log stream**, and read the error |

## Check

```bash
bash labs/08-serverless/check.sh
```

**You should see:** `PASS: practicals-1a2b3c4d-lab08 runs on Flex Consumption with 1 function`

On a real account, the check also calls the API.

## Clean up

```bash
bash labs/08-serverless/cleanup.sh
```

**You should see:** `Deleted resource group practicals-lab08-rg`

## New words

- **Serverless:** you give Azure code, and it runs only when it is needed. You do not manage servers.
- **Azure Functions:** Azure's serverless service.
- **Function app:** the container for one or more functions, with one web address.
- **HTTP trigger:** a function that runs when someone calls its web address.
- **Flex Consumption plan:** pay only while your code runs, with a monthly free amount.
- **GB-second:** one second of run time with 1 GB of memory. The unit Functions bills in.
- **Remote build:** Azure installs your Python libraries for you during the deploy.
- **Application Insights:** watches an app and records every call, error and timing.
- **Cold start:** the short extra wait the first time a function runs after a quiet period.

## What you learned

- How to deploy code with no server, and pay only when it runs.
- A function app needs a storage account to keep its code package.
- Application Insights shows every call, so you can see what your users see.

**Try it yourself:** change the message in `labs/08-serverless/app/function_app.py` to say `Good morning` instead of `Hello`, then run step 7 and step 8 again.
