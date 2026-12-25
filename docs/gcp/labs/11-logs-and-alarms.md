# Lab 11: Logs and alarms

## What you will build

Your own log messages, a **log-based metric** that counts the errors among them, an **alert** that emails you when an error appears, and a **dashboard** that shows the errors on a chart. Then you set off the alert on purpose.

## Before you start

- [ ] Labs 01 and 02 are done.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.
- [ ] An email address you can open now, for the alert.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. The first 50 GiB of logs a month are always free, and this lab writes a few kilobytes. Log-based metrics, email notifications and dashboards are free at this size. Google has said it will start charging for alert policies no sooner than 1 September 2027 (USD 0.35 a month for each metric in a policy), so delete the policy in the clean-up. |

## Steps

### Step 1: Set up the shell

Change the email address to your own first.

```bash
export PROJECT_ID=$(gcloud config get project)
export MY_EMAIL="you@example.com"   # change this to your email
mkdir -p lab-files
gcloud services enable logging.googleapis.com monitoring.googleapis.com
echo "Project: $PROJECT_ID  Alerts go to: $MY_EMAIL"
```

**You should see:** `Project: practicals-1225-a1b2c3  Alerts go to: you@example.com`, with your own email.

### Step 2: Write some log messages

Programs write **log entries**: one line each, with a time, a **severity** (how serious it is) and a message. You can write your own with `gcloud logging write`. A **log name**, here `practicals-log`, groups them.

```bash
gcloud logging write practicals-log "Lab 11 started" --severity=INFO
gcloud logging write practicals-log "Disk is 85 percent full" --severity=WARNING
gcloud logging write practicals-log '{"message": "Payment failed", "order": "A-1001"}' \
  --payload-type=json --severity=ERROR
```

**You should see** three times: `Created log entry.`

The last entry is **structured**: its message is JSON with named fields, which makes it easy to search later.

### Step 3: Read them back

```bash
sleep 10
gcloud logging read "logName=projects/$PROJECT_ID/logs/practicals-log" \
  --freshness=1h --limit=5 \
  --format="table(timestamp, severity, textPayload, jsonPayload.message)"
```

**You should see** (newest first):

```text
TIMESTAMP                    SEVERITY  TEXT_PAYLOAD             MESSAGE
2026-12-25T05:01:12.345678Z  ERROR                              Payment failed
2026-12-25T05:01:10.123456Z  WARNING   Disk is 85 percent full
2026-12-25T05:01:08.012345Z  INFO      Lab 11 started
```

Now only the errors:

```bash
gcloud logging read "logName=projects/$PROJECT_ID/logs/practicals-log AND severity>=ERROR" \
  --freshness=1h --limit=5 --format="table(jsonPayload.message, jsonPayload.order)"
```

**You should see:**

```text
MESSAGE         ORDER
Payment failed  A-1001
```

The text inside the quotes is the **Logging query language**. The same query works in the console's **Logs Explorer**.

### Step 4: Count the errors with a log-based metric

A **log-based metric** turns matching log entries into a number over time, which alerts and charts can use. It counts only entries written **after** you make it.

```bash
gcloud logging metrics create practicals-errors \
  --description="Errors in practicals-log (gcp-practicals lab 11)" \
  --log-filter="logName=projects/$PROJECT_ID/logs/practicals-log AND severity>=ERROR"
gcloud logging metrics list --format="table(name, filter)"
```

**You should see:**

```text
Created [practicals-errors].
NAME               FILTER
practicals-errors  logName=projects/practicals-1225-a1b2c3/logs/practicals-log AND severity>=ERROR
```

### Step 5: Tell Google Cloud where to send alerts

A **notification channel** is where alerts go: email, SMS, Slack and others. The command for it is still in the `beta` group, which Cloud Shell already has.

```bash
gcloud beta monitoring channels create --display-name="practicals-email" \
  --type=email --channel-labels=email_address="$MY_EMAIL" \
  --user-labels=course=gcp-practicals,lab=11
export CHANNEL=$(gcloud beta monitoring channels list \
  --filter='displayName="practicals-email"' --format="value(name)" --limit=1)
echo "Channel: $CHANNEL"
```

**You should see:**

```text
Created notification channel [projects/practicals-1225-a1b2c3/notificationChannels/1234567890123456789].
Channel: projects/practicals-1225-a1b2c3/notificationChannels/1234567890123456789
```

If `gcloud` asks to install the beta component, type `Y`. On your own laptop it may need that once.

### Step 6: Make the alert from a file

An **alert policy** watches a metric and tells the channel when a **condition** is true. This one fires when the error count goes above zero in any minute.

```bash
cat > lab-files/policy.json <<'JSON'
{
  "displayName": "practicals-errors-alert",
  "documentation": {
    "content": "An ERROR was written to practicals-log. Read it with: gcloud logging read 'logName:practicals-log AND severity>=ERROR' --freshness=1h",
    "mimeType": "text/markdown"
  },
  "combiner": "OR",
  "conditions": [
    {
      "displayName": "Errors in practicals-log",
      "conditionThreshold": {
        "filter": "metric.type = \"logging.googleapis.com/user/practicals-errors\" AND resource.type = \"global\"",
        "comparison": "COMPARISON_GT",
        "thresholdValue": 0,
        "duration": "0s",
        "aggregations": [{"alignmentPeriod": "60s", "perSeriesAligner": "ALIGN_DELTA"}]
      }
    }
  ],
  "alertStrategy": {"autoClose": "1800s"},
  "userLabels": {"course": "gcp-practicals", "lab": "11"}
}
JSON
gcloud monitoring policies create --policy-from-file=lab-files/policy.json \
  --notification-channels="$CHANNEL"
gcloud monitoring policies list --filter='displayName="practicals-errors-alert"' \
  --format="table(displayName, enabled, conditions[0].displayName)"
```

**You should see:**

```text
Created alert policy [projects/practicals-1225-a1b2c3/alertPolicies/9876543210987654321].
DISPLAY_NAME             ENABLED  CONDITIONS[0].DISPLAY_NAME
practicals-errors-alert  True     Errors in practicals-log
```

What the file says:

- `metric.type = "logging.googleapis.com/user/practicals-errors"`: watch your metric from step 4.
- `resource.type = "global"`: log entries from `gcloud logging write` belong to the `global` resource.
- `COMPARISON_GT` and `thresholdValue: 0`: fire when the count is greater than zero.
- `ALIGN_DELTA` over `60s`: count the errors in each minute.
- `autoClose: 1800s`: close the alert by itself after 30 quiet minutes.

### Step 7: Make a dashboard from a file

A **dashboard** is a page of charts.

```bash
cat > lab-files/dashboard.json <<'JSON'
{
  "displayName": "practicals-lab11",
  "mosaicLayout": {
    "columns": 48,
    "tiles": [
      {
        "width": 24,
        "height": 16,
        "widget": {
          "title": "Errors in practicals-log, per minute",
          "xyChart": {
            "dataSets": [
              {
                "timeSeriesQuery": {
                  "timeSeriesFilter": {
                    "filter": "metric.type=\"logging.googleapis.com/user/practicals-errors\" resource.type=\"global\"",
                    "aggregation": {"alignmentPeriod": "60s", "perSeriesAligner": "ALIGN_DELTA"}
                  }
                },
                "plotType": "STACKED_BAR"
              }
            ]
          }
        }
      }
    ]
  }
}
JSON
gcloud monitoring dashboards create --config-from-file=lab-files/dashboard.json
gcloud monitoring dashboards list --filter='displayName="practicals-lab11"' --format="value(displayName)"
```

**You should see:** `Created [...dashboards/...].` and then `practicals-lab11`.

### Step 8: Set off the alert

Write three errors. Wait a minute between the metric's creation and this step, so the metric is ready.

```bash
for order in A-1002 A-1003 A-1004; do
  gcloud logging write practicals-log "{\"message\": \"Payment failed\", \"order\": \"$order\"}" \
    --payload-type=json --severity=ERROR
done
```

**You should see** three times: `Created log entry.`

Within about five minutes, you get an email from Google Cloud Alerting with the subject `[ALERT - No severity] Errors in practicals-log on global`, or similar, and the text from `documentation` in the policy.

### Step 9: See it in the console

1. In the console search bar, type **Alerting** and open **Monitoring > Alerting**. Under **Incidents** you see one open incident for `practicals-errors-alert`.
2. Type **Dashboards** in the search bar, open **Monitoring > Dashboards**, and click **practicals-lab11**. The chart shows a bar for the minute you wrote the errors.
3. Type **Logs Explorer** in the search bar. Paste `logName:"practicals-log" AND severity>=ERROR` in the query box and click **Run query**.

The incident closes by itself 30 minutes after the last error.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Invalid choice: 'beta'` or a question about installing components | The beta commands are missing (only on a laptop) | Run `gcloud components install beta`, or use Cloud Shell |
| `CHANNEL` is empty, or `--notification-channels` is rejected | Step 5 did not finish, or Cloud Shell restarted | Run the `export CHANNEL=...` lines from step 5 again |
| `Cannot find metric(s) that match type = "logging.googleapis.com/user/practicals-errors"` | The new metric is not ready yet | Wait two minutes, then run step 6 again |
| `Metric practicals-errors already exists` | You ran step 4 before | Fine. Go on with step 5 |
| No email after ten minutes | The metric counts only errors written after step 4, or the email went to spam | Check your spam folder. Then run step 8 again, and look at **Monitoring > Alerting** |
| `INVALID_ARGUMENT` when you make the policy | The JSON was changed, or not copied whole | Copy the whole step 6 block again |
| `gcloud logging read` shows nothing | Logs take a few seconds to arrive, or `--freshness=1h` is too short | Wait 30 seconds, or use `--freshness=1d` |

## Check

```bash
bash labs/11-logs-and-alarms/check.sh
```

**You should see:** `PASS: the practicals-errors metric, the practicals-errors-alert policy and the practicals-lab11 dashboard exist`

## Clean up

The clean-up deletes the alert policy first, then the notification channel, the dashboard, the metric and the log entries.

```bash
bash labs/11-logs-and-alarms/cleanup.sh
```

**You should see:** `Deleted the lab 11 alert, channel, dashboard, metric and log`

## New words

- **Cloud Logging:** collects log entries from Google Cloud and from your programs.
- **Log entry:** one line in a log, with a time, a severity and a message.
- **Severity:** how serious an entry is: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`.
- **Structured log:** a log entry whose message is JSON with named fields.
- **Logs Explorer:** the console page to search logs.
- **Cloud Monitoring:** collects numbers (metrics) over time, and makes charts and alerts.
- **Metric:** a number measured over time, like errors per minute.
- **Log-based metric:** a metric that counts matching log entries.
- **Notification channel:** where an alert is sent, like an email address.
- **Alert policy:** a rule that watches a metric and notifies a channel.
- **Incident:** one firing of an alert, open until the condition is false again.
- **Dashboard:** a page of charts.

## What you learned

- Programs write logs, and you can search them with a query.
- A log-based metric turns "an error happened" into a number that alerts can watch.
- Alerts and dashboards can be kept as JSON files and made with one command.

**Try it yourself:** add a second tile to the dashboard that counts `WARNING` entries. Make a metric `practicals-warnings` with `severity=WARNING`, copy the tile in `lab-files/dashboard.json`, and update the dashboard in the console with **Edit** and **JSON**.
