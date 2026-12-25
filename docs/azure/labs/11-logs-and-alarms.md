# Lab 11: Logs and alarms

## What you will build

A **Log Analytics workspace** that collects the logs of a storage account, a few questions you ask those logs in **KQL**, an alert that emails you when the storage account gets busy, and a **workbook** (a page of charts) you can open any time.

## Before you start

- [ ] Labs 01, 02 and 04 are done.
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals`.
- [ ] You can open your email now. The alert in Part D sends you two emails.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. Log Analytics gives the first 5 GB of logs each month free (after that, USD 2.99 per GB in Southeast Asia), and this lab sends a few kilobytes. Metric alerts are free for the first 10 watched metrics (time series) a month, and this lab watches one; after 10, each costs USD 0.10 a month. Alert emails (up to 1,000 a month) are free. |

## Why this matters

When something breaks at 3 a.m., logs tell you what happened, and alerts wake you before your users notice. Azure has three places to look:

- **Activity log:** who made, changed or deleted resources. Kept for 90 days, free.
- **Metrics:** numbers over time, like "calls per minute". Free, and fast.
- **Resource logs:** a line for every single call, sent to a Log Analytics workspace that you choose. You ask questions with **KQL** (Kusto Query Language).

## Steps

### Part A: Something to watch

#### Step 1: Set up the shell

```bash
export LOCATION=southeastasia
export RG=practicals-lab11-rg
export MY_EMAIL="you@example.com"   # change this to your email
export SUB_ID=$(az account show --query id -o tsv)
export SA="practicals$(echo "$SUB_ID" | tr -d '-' | cut -c1-8)11"
mkdir -p lab-files
az extension add --name log-analytics --upgrade --yes
az group create --name "$RG" --location "$LOCATION" \
  --tags Project=azure-practicals Lab=11 -o none
echo "Storage account to watch: $SA"
```

**You should see:** `Storage account to watch: practicals1a2b3c4d11`. The `az extension add` line adds the `az monitor log-analytics query` command to the CLI.

#### Step 2: Make the storage account

```bash
export SA_ID=$(az storage account create --name "$SA" --resource-group "$RG" --location "$LOCATION" \
  --sku Standard_LRS --min-tls-version TLS1_2 --allow-blob-public-access false \
  --tags Project=azure-practicals Lab=11 --query id -o tsv)
az storage container create --account-name "$SA" --name files --auth-mode key -o none
echo "Watching $SA_ID"
```

**You should see:** `Watching /subscriptions/.../storageAccounts/practicals1a2b3c4d11`

`--auth-mode key` lets the CLI fetch the account key for you. It is quicker than the data role from lab 04, and fine for a lab.

### Part B: Collect logs

#### Step 3: Make the workspace

```bash
export WS_ID=$(az monitor log-analytics workspace create --resource-group "$RG" \
  --name practicals-lab11-logs --location "$LOCATION" --retention-time 30 \
  --tags Project=azure-practicals Lab=11 --query id -o tsv)
export WS_GUID=$(az monitor log-analytics workspace show --resource-group "$RG" \
  --name practicals-lab11-logs --query customerId -o tsv)
echo "Workspace: $WS_GUID"
```

**You should see:** `Workspace: 5e6f7a8b-...`. That is the workspace ID you use for questions. `--retention-time 30` keeps logs for 30 days, which is the free amount.

#### Step 4: Send the storage logs to the workspace

A **diagnostic setting** tells a resource where to send its logs. Blob logs belong to the account's blob service, so the target ends with `/blobServices/default`.

```bash
az monitor diagnostic-settings create --name send-to-logs \
  --resource "$SA_ID/blobServices/default" --workspace "$WS_ID" \
  --logs '[{"category":"StorageRead","enabled":true},{"category":"StorageWrite","enabled":true},{"category":"StorageDelete","enabled":true}]' \
  --metrics '[{"category":"Transaction","enabled":true}]' \
  --query name -o tsv
```

**You should see:** `send-to-logs`

#### Step 5: Make some activity

```bash
for i in 1 2 3 4 5; do
  echo "log test $i" > "lab-files/log-$i.txt"
  az storage blob upload --account-name "$SA" --container-name files --name "log-$i.txt" \
    --file "lab-files/log-$i.txt" --overwrite --auth-mode key -o none
done
az storage blob list --account-name "$SA" --container-name files --auth-mode key --query "[].name" -o tsv
```

**You should see** five names, `log-1.txt` to `log-5.txt`.

#### Step 6: Read the activity log

The activity log needs no set-up. It records every change to your resources.

```bash
az monitor activity-log list --resource-group "$RG" --offset 1h \
  --query "[].{Time:eventTimestamp, Action:operationName.localizedValue, Status:status.value}" -o table | head -n 12
```

**You should see** rows such as `Create/Update Storage Account` and `Create or update resource diagnostic setting`, each with `Succeeded`.

#### Step 7: Ask the logs a question with KQL

Logs take 5 to 10 minutes to arrive the first time. Wait, then run:

```bash
az monitor log-analytics query --workspace "$WS_GUID" \
  --analytics-query "StorageBlobLogs | where TimeGenerated > ago(1h) | summarize Calls = count() by OperationName | order by Calls desc" \
  -o table
```

**You should see:**

```text
Calls    OperationName    TableName
-------  ---------------  -------------
5        PutBlob          PrimaryResult
3        ListBlobs        PrimaryResult
...
```

If the table is empty, wait five more minutes and try again. Read the KQL from left to right: take the `StorageBlobLogs` table, keep the last hour, count calls for each operation, put the biggest first.

### Part C: Look at a metric

#### Step 8: Read the transactions metric

```bash
az monitor metrics list --resource "$SA_ID" --metric Transactions --interval PT5M \
  --aggregation Total --query "value[0].timeseries[0].data[-3:].{Time:timeStamp, Calls:total}" -o table
```

**You should see** the last three 5-minute slots, and the number of calls in each.

### Part D: An alert that emails you

#### Step 9: Make an action group

An **action group** says who to tell and how. This one sends an email.

```bash
az monitor action-group create --resource-group "$RG" --name practicals-email \
  --short-name practicals --action email me "$MY_EMAIL" \
  --tags Project=azure-practicals Lab=11 --query "emailReceivers[0].emailAddress" -o tsv
```

**You should see** your email address. Azure also sends you an email that says you were added to the action group `practicals`.

#### Step 10: Make the alert

This **metric alert** fires when the storage account gets more than 20 calls in 5 minutes.

```bash
az monitor metrics alert create --resource-group "$RG" --name practicals-busy-storage \
  --scopes "$SA_ID" --condition "total Transactions > 20" \
  --window-size 5m --evaluation-frequency 1m --severity 3 \
  --action practicals-email --description "More than 20 storage calls in 5 minutes" \
  --tags Project=azure-practicals Lab=11 --query "{Name:name, Enabled:enabled, Severity:severity}" -o table
```

**You should see:**

```text
Name                     Enabled    Severity
-----------------------  ---------  ----------
practicals-busy-storage  True       3
```

#### Step 11: Make it fire

```bash
for i in $(seq 1 30); do
  az storage blob list --account-name "$SA" --container-name files --auth-mode key -o none
done
echo "Made 30 calls"
```

**You should see:** `Made 30 calls`. Within 5 to 10 minutes you get an email with the subject `Fired:Sev3 Azure Monitor Alert practicals-busy-storage ...`. About 5 minutes after the calls stop, a second email says `Resolved`.

You can also see it in the portal: search for **Monitor**, then click **Alerts**.

### Part E: A workbook

A **workbook** is a page of charts and tables built from KQL questions. You make this one by clicking.

1. In the portal search bar, type **practicals-lab11-logs** and open the workspace.
2. In the left menu, click **Workbooks**, then **+ New**.
3. Click **Add**, then **Add query**. Paste this and click **Run Query**:

```text
StorageBlobLogs
| where TimeGenerated > ago(1h)
| summarize Calls = count() by bin(TimeGenerated, 5m), OperationName
```

4. Change **Visualization** to **Bar chart**, then click **Done Editing**.
5. Click the save icon. Title: `practicals-lab11`. Resource group: `practicals-lab11-rg`. Click **Apply**.

**You should see** a bar chart of your storage calls, coloured by operation. Open it later from **Workbooks** in the workspace.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `'log-analytics' is misspelled or not recognized` | The extension is not added in this session | Run `az extension add --name log-analytics --yes` |
| The KQL query returns no rows | Logs have not arrived yet | Wait 10 minutes after step 5, then run step 7 again |
| `Failed to resolve table or column expression named 'StorageBlobLogs'` | No blob log has arrived yet, so the table does not exist | Same as above. Check step 4 printed `send-to-logs` |
| `The workspace could not be found` in step 7 | `WS_GUID` is empty because Cloud Shell restarted | Run step 1 and step 3 again |
| No alert email after 15 minutes | The email address is wrong, or the mail went to spam | Run `az monitor action-group show -g "$RG" -n practicals-email --query emailReceivers` and check the address, and look in your spam folder |
| `ShortName ... is invalid` | The short name is longer than 12 letters | Keep `--short-name practicals` |

## Check

```bash
bash labs/11-logs-and-alarms/check.sh
```

**You should see:** `PASS: logs flow to practicals-lab11-logs, and practicals-busy-storage emails you@example.com`

## Clean up

Deleting the group deletes the storage account, the workspace, the action group, the alert and the workbook.

```bash
bash labs/11-logs-and-alarms/cleanup.sh
```

**You should see:** `Deleted resource group practicals-lab11-rg`

## New words

- **Activity log:** a free record of every change to your resources.
- **Metric:** a number over time, like calls per minute.
- **Resource logs:** a line for every call a resource handles.
- **Log Analytics workspace:** where logs are stored and searched.
- **Diagnostic setting:** tells a resource where to send its logs and metrics.
- **KQL (Kusto Query Language):** the language for asking questions of logs. Read it left to right, step by step.
- **Retention:** how long logs are kept before they are deleted.
- **Action group:** who to tell, and how, when an alert fires.
- **Metric alert:** watches a metric and fires when it crosses a line.
- **Workbook:** a page of charts and tables built from queries.

## What you learned

- The activity log is always on. Resource logs need a diagnostic setting.
- KQL turns millions of log lines into a short answer.
- Alerts plus action groups tell you about problems before your users do.

**Try it yourself:** write a KQL query that shows the five most recent calls with their time, operation and status. Hint: `StorageBlobLogs | top 5 by TimeGenerated | project TimeGenerated, OperationName, StatusText`.
