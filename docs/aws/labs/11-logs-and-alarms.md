# Lab 11: Logs and alarms

## What you will build

A place for an app's logs, a search that finds the errors, a metric that counts them, a dashboard that shows them, and an alarm that emails you when errors appear.

```text
app log lines --> CloudWatch Logs --metric filter--> error count --alarm--> SNS --> your email
                                                          |
                                                      dashboard
```

## Before you start

- [ ] Labs 01 to 03 are done.
- [ ] You are in CloudShell as your admin user, in `~/aws-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | Free tier. CloudWatch's free tier includes 5 GB of logs, 10 custom metrics, 10 alarms and 3 dashboards. SNS email is free for the first 1,000 emails. |

## Steps

### Step 1: Set up the shell

```bash
export AWS_REGION=ap-southeast-1
export MY_EMAIL="${MY_EMAIL:-you@example.com}"   # change this to your email
LOG_GROUP=/practicals/app
echo "Alarm emails will go to: $MY_EMAIL"
```

**You should see:** `Alarm emails will go to: ` and your email. If it says `you@example.com`, run `export MY_EMAIL=` with your address and run the block again.

### Step 2: Make a log group that deletes old logs

Logs kept forever cost money forever. This group keeps them for 7 days.

```bash
aws logs create-log-group --log-group-name "$LOG_GROUP" --tags Project=aws-practicals,Lab=11
aws logs put-retention-policy --log-group-name "$LOG_GROUP" --retention-in-days 7
aws logs create-log-stream --log-group-name "$LOG_GROUP" --log-stream-name web-1
aws logs describe-log-groups --log-group-name-prefix "$LOG_GROUP" \
  --query "logGroups[0].[logGroupName,retentionInDays]" --output text
```

**You should see:** `/practicals/app  7`

### Step 3: Count errors with a metric filter

A **metric filter** watches new log lines. Every line with the word `ERROR` adds 1 to a metric called `AppErrors`.

```bash
aws logs put-metric-filter --log-group-name "$LOG_GROUP" \
  --filter-name count-errors --filter-pattern "ERROR" \
  --metric-transformations metricName=AppErrors,metricNamespace=Practicals,metricValue=1,defaultValue=0
echo "Filter added"
```

**You should see:** `Filter added`

### Step 4: Write some log lines, like an app would

```bash
NOW=$(date +%s000)
aws logs put-log-events --log-group-name "$LOG_GROUP" --log-stream-name web-1 --log-events \
  "timestamp=$NOW,message=INFO user asha signed in" \
  "timestamp=$((NOW+1)),message=ERROR payment service timed out" \
  "timestamp=$((NOW+2)),message=INFO user ben signed in" \
  "timestamp=$((NOW+3)),message=ERROR payment service timed out" > /dev/null
echo "Wrote 4 log lines"
```

**You should see:** `Wrote 4 log lines`

### Step 5: Search the logs

```bash
aws logs filter-log-events --log-group-name "$LOG_GROUP" --filter-pattern "ERROR" \
  --query "events[].message" --output text
```

**You should see** the two error lines:

```text
ERROR payment service timed out	ERROR payment service timed out
```

On a real account, new log lines can take a few seconds to be searchable. If you see nothing, wait 10 seconds and run it again.

### Step 6: Make a topic that emails you

**SNS** sends messages to subscribers. Here the only subscriber is your email.

```bash
TOPIC_ARN=$(aws sns create-topic --name practicals-alerts \
  --tags Key=Project,Value=aws-practicals Key=Lab,Value=11 --query TopicArn --output text)
aws sns subscribe --topic-arn "$TOPIC_ARN" --protocol email --notification-endpoint "$MY_EMAIL" \
  --query SubscriptionArn --output text
```

**You should see:** `pending confirmation`

```bash
# real account only
echo "Open your email now and click 'Confirm subscription' in the message from AWS Notifications."
```

Until you click that link, no alarm emails reach you.

### Step 7: Make the alarm

The alarm goes off when there is 1 or more error in a 5-minute window, and emails the topic.

```bash
aws cloudwatch put-metric-alarm --alarm-name practicals-app-errors \
  --alarm-description "Errors in the practicals app" \
  --namespace Practicals --metric-name AppErrors --statistic Sum \
  --period 300 --evaluation-periods 1 --threshold 1 \
  --comparison-operator GreaterThanOrEqualToThreshold \
  --treat-missing-data notBreaching \
  --alarm-actions "$TOPIC_ARN" --ok-actions "$TOPIC_ARN"
aws cloudwatch describe-alarms --alarm-names practicals-app-errors \
  --query "MetricAlarms[0].[AlarmName,StateValue]" --output text
```

**You should see:** `practicals-app-errors  INSUFFICIENT_DATA` at first. After a few minutes it becomes `ALARM`, because of the two errors in step 4.

### Step 8: Test the alarm on purpose

You do not want to wait for a real error to learn whether the email works. Force the alarm:

```bash
aws cloudwatch set-alarm-state --alarm-name practicals-app-errors \
  --state-value ALARM --state-reason "Testing the alarm email"
aws cloudwatch describe-alarms --alarm-names practicals-app-errors \
  --query "MetricAlarms[0].[StateValue,StateReason]" --output text
```

**You should see:** `ALARM  Testing the alarm email`. On a real account an email titled `ALARM: "practicals-app-errors" in Asia Pacific (Singapore)` arrives within a minute.

### Step 9: Make a dashboard

```bash
cat > lab-files/dashboard.json <<JSON
{
  "widgets": [{
    "type": "metric", "x": 0, "y": 0, "width": 12, "height": 6,
    "properties": {
      "title": "App errors",
      "region": "${AWS_REGION}",
      "metrics": [["Practicals", "AppErrors"]],
      "stat": "Sum", "period": 300, "view": "timeSeries"
    }
  }]
}
JSON
aws cloudwatch put-dashboard --dashboard-name practicals \
  --dashboard-body file://lab-files/dashboard.json --query DashboardValidationMessages --output text
echo "Dashboard saved"
```

**You should see:** `Dashboard saved` (an empty line before it is fine). Open **CloudWatch** in the console, click **Dashboards**, then **practicals**, to see the graph.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `ResourceAlreadyExistsException` | The log group exists from an earlier try | Carry on with step 3 |
| `InvalidParameterException ... timestamp` | The time was not in milliseconds | Copy step 4 again exactly. `date +%s000` gives milliseconds |
| No email after step 8 | The subscription is not confirmed, or it went to spam | Look in spam, click **Confirm subscription**, then run step 8 again |
| Step 5 shows nothing | Logs are not searchable yet | Wait 10 seconds and try again |
| `Invalid parameter: Email address` | `MY_EMAIL` is empty or has a typo | Run step 1 again with your address |

## Check

```bash
bash labs/11-logs-and-alarms/check.sh
```

**You should see:** `PASS: logs keep 7 days, errors are counted, the alarm emails a topic and the dashboard exists`

## Clean up

```bash
bash labs/11-logs-and-alarms/cleanup.sh
```

**You should see:** `Deleted the lab 11 alarm, dashboard, topic and logs`

## New words

- **CloudWatch Logs:** where AWS services and your apps send log lines.
- **Log group:** a set of logs for one app. **Log stream:** the logs from one source inside it.
- **Retention:** how long logs are kept before they are deleted.
- **Metric:** a number over time, like errors per 5 minutes.
- **Metric filter:** turns matching log lines into a metric.
- **Alarm:** watches a metric and acts when it crosses a line.
- **SNS (Simple Notification Service):** sends messages to email, phones, apps or other services.
- **Dashboard:** a page of graphs.

## What you learned

- Always set how long logs are kept.
- How to turn log lines into a number you can alarm on.
- Test alarms on purpose, so you know the email really arrives.

**Try it yourself:** add a second metric filter that counts lines with `signed in`, and add it to the dashboard as a second line.
