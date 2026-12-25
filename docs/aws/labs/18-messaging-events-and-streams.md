# Lab 18: Messaging, events and streams

## What you will build

The pieces that let parts of a system talk without waiting for each other:

1. An **SQS queue** with a **dead-letter queue** that catches a message nobody can process.
2. A **FIFO queue** that keeps order and drops duplicates.
3. An **SNS topic** that **fans out** one message to two queues, with a **filter** on one of them.
4. An **EventBridge rule** that sends only big orders to a queue.
5. In the **Optional paid part**, a **Kinesis data stream** for a flood of small records.

```text
shop --> SNS topic practicals-orders --+--> SQS practicals-billing    (every order)
                                       +--> SQS practicals-shipping   (only ship=yes)
shop --> EventBridge (default bus) --rule total >= 100--> SQS practicals-big-orders
worker <-- SQS practicals-orders --(fails 3 times)--> SQS practicals-orders-dlq
```

## Before you start

- [ ] Labs 01 to 03 and 11 are done. Lab 11 used an SNS topic to send email.
- [ ] You are in CloudShell as your admin user, in `~/aws-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 50 minutes | USD 0. Always free every month: 1 million SQS requests, 1 million SNS publishes (and 1 million deliveries to SQS), and EventBridge events from AWS services. Custom events cost USD 1 per million; this lab sends a handful. Queues, topics and rules cost nothing while idle. |
| **Optional paid part** (Kinesis Data Streams) | One provisioned shard: USD 0.0184 an hour in Singapore, plus USD 0.0195 per million records put. About USD 0.02 if you delete it within an hour. |

Prices are from the [SQS](https://aws.amazon.com/sqs/pricing/), [SNS](https://aws.amazon.com/sns/pricing/), [EventBridge](https://aws.amazon.com/eventbridge/pricing/) and [Kinesis Data Streams](https://aws.amazon.com/kinesis/data-streams/pricing/) pricing pages, checked in December 2026.

## Why this matters

When the shop calls billing, shipping and email directly, one slow service slows them all, and one broken service loses orders. Put a **queue** or a **topic** in the middle and each part works at its own pace: this is **loose coupling**, and it is behind most "decouple", "buffer" and "fan out" exam answers.

| | SQS queue | SNS topic | EventBridge | Kinesis Data Streams |
| --- | --- | --- | --- | --- |
| Pattern | One message, one worker | One message, many subscribers (push) | Events routed by their content | Ordered stream, many readers, replay |
| Keeps messages | Up to 14 days, until deleted | No (delivers at once) | No (can archive) | 24 hours to 365 days, readers keep their place |
| Typical use | Work queue, buffer | Fan-out, alerts | Reacting to AWS and app events | Clicks, logs, IoT, real-time analytics |

## Steps

### Step 1: Set up the shell

```bash
export AWS_REGION=ap-southeast-1
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
mkdir -p lab-files
queue_arn() { aws sqs get-queue-attributes --queue-url "$1" --attribute-names QueueArn --query Attributes.QueueArn --output text; }
echo "Account: $ACCOUNT_ID"
```

**You should see:** `Account: 123456789012`

`queue_arn` is a small helper you made: give it a queue's URL, and it prints the queue's ARN.

### Step 2: Make a queue with a dead-letter queue

A message that fails again and again (a **poison message**) should not block the queue forever. After 3 failed tries, SQS moves it to the **dead-letter queue** (DLQ), where a person can look at it.

```bash
DLQ_URL=$(aws sqs create-queue --queue-name practicals-orders-dlq \
  --tags Project=aws-practicals,Lab=18 --query QueueUrl --output text)
DLQ_ARN=$(queue_arn "$DLQ_URL")
cat > lab-files/orders-queue.json <<JSON
{
  "VisibilityTimeout": "5",
  "MessageRetentionPeriod": "86400",
  "RedrivePolicy": "{\"deadLetterTargetArn\":\"${DLQ_ARN}\",\"maxReceiveCount\":\"3\"}"
}
JSON
ORDERS_URL=$(aws sqs create-queue --queue-name practicals-orders --attributes file://lab-files/orders-queue.json \
  --tags Project=aws-practicals,Lab=18 --query QueueUrl --output text)
echo "Queue: $ORDERS_URL"
```

**You should see:** `Queue: https://sqs.ap-southeast-1.amazonaws.com/123456789012/practicals-orders`

- **Visibility timeout** (5 seconds here): after a worker takes a message, SQS hides it for this long. If the worker does not **delete** it in time, the message comes back for another try.
- **maxReceiveCount 3:** after 3 tries, the message goes to the DLQ.

### Step 3: Fail a message three times

```bash
aws sqs send-message --queue-url "$ORDERS_URL" --message-body '{"order": 1, "item": "broken teapot"}' \
  --query MessageId --output text
for try in 1 2 3 4; do
  aws sqs receive-message --queue-url "$ORDERS_URL" --wait-time-seconds 2 --visibility-timeout 0 \
    --attribute-names ApproximateReceiveCount \
    --query "Messages[0].Attributes.ApproximateReceiveCount" --output text
done
aws sqs receive-message --queue-url "$DLQ_URL" --wait-time-seconds 5 --query "Messages[0].Body" --output text
```

**You should see** a message ID, then `1`, `2`, `3`, `None`, then `{"order": 1, "item": "broken teapot"}`.

The "worker" took the message three times and never deleted it (as if it crashed). On the fourth try SQS moved it to the DLQ. A real worker calls `aws sqs delete-message` when it has finished, and the message is gone for good.

### Step 4: A FIFO queue keeps order and drops duplicates

```bash
FIFO_URL=$(aws sqs create-queue --queue-name practicals-orders.fifo \
  --attributes FifoQueue=true,ContentBasedDeduplication=true \
  --tags Project=aws-practicals,Lab=18 --query QueueUrl --output text)
for step in "1 paid" "2 packed" "3 shipped" "3 shipped"; do
  aws sqs send-message --queue-url "$FIFO_URL" --message-group-id order-42 --message-body "order 42: $step" > /dev/null
done
aws sqs receive-message --queue-url "$FIFO_URL" --max-number-of-messages 10 --wait-time-seconds 2 \
  --query "Messages[].Body" --output text | tr '\t' '\n'
```

**You should see** three lines, in order: `order 42: 1 paid`, `order 42: 2 packed`, `order 42: 3 shipped`. The fourth message was the same as the third, so **content-based deduplication** dropped it.

| | Standard queue | FIFO queue |
| --- | --- | --- |
| Order | Best effort | Strict, within each **message group** |
| Duplicates | A message can, rarely, arrive twice | Dropped within 5 minutes |
| Speed | Nearly unlimited | Up to 300 messages a second per API action (more with batching and high-throughput mode) |
| Name | Any | Must end in `.fifo` |

### Step 5: Fan out with SNS

Make a topic and two queues. Each queue needs a **queue policy** that lets this topic (and, for the next step, EventBridge) send to it.

```bash
TOPIC_ARN=$(aws sns create-topic --name practicals-orders \
  --tags Key=Project,Value=aws-practicals Key=Lab,Value=18 --query TopicArn --output text)
RULE_ARN="arn:aws:events:${AWS_REGION}:${ACCOUNT_ID}:rule/practicals-big-orders"
make_queue() { # $1 = name; prints the queue URL
  local url arn
  url=$(aws sqs create-queue --queue-name "$1" --tags Project=aws-practicals,Lab=18 --query QueueUrl --output text)
  arn=$(queue_arn "$url")
  cat > "lab-files/$1-policy.json" <<JSON
{"Policy": "{\"Version\":\"2012-10-17\",\"Statement\":[{\"Effect\":\"Allow\",\"Principal\":{\"Service\":[\"sns.amazonaws.com\",\"events.amazonaws.com\"]},\"Action\":\"sqs:SendMessage\",\"Resource\":\"${arn}\",\"Condition\":{\"ArnEquals\":{\"aws:SourceArn\":[\"${TOPIC_ARN}\",\"${RULE_ARN}\"]}}}]}"}
JSON
  aws sqs set-queue-attributes --queue-url "$url" --attributes "file://lab-files/$1-policy.json"
  echo "$url"
}
BILLING_URL=$(make_queue practicals-billing)
SHIPPING_URL=$(make_queue practicals-shipping)
aws sns subscribe --topic-arn "$TOPIC_ARN" --protocol sqs --notification-endpoint "$(queue_arn "$BILLING_URL")" \
  --attributes RawMessageDelivery=true --query SubscriptionArn --output text
aws sns subscribe --topic-arn "$TOPIC_ARN" --protocol sqs --notification-endpoint "$(queue_arn "$SHIPPING_URL")" \
  --attributes '{"RawMessageDelivery": "true", "FilterPolicy": "{\"ship\": [\"yes\"]}"}' \
  --query SubscriptionArn --output text
```

**You should see** two subscription ARNs: `arn:aws:sns:ap-southeast-1:123456789012:practicals-orders:0a1b...`

The shipping subscription has a **filter policy**: it only gets messages whose `ship` attribute is `yes`. Now publish two orders, one to ship and one download:

```bash
aws sns publish --topic-arn "$TOPIC_ARN" --message '{"order": 7, "item": "teapot"}' \
  --message-attributes '{"ship": {"DataType": "String", "StringValue": "yes"}}' --query MessageId --output text
aws sns publish --topic-arn "$TOPIC_ARN" --message '{"order": 8, "item": "e-book"}' \
  --message-attributes '{"ship": {"DataType": "String", "StringValue": "no"}}' --query MessageId --output text
echo "Billing:";  aws sqs receive-message --queue-url "$BILLING_URL" --max-number-of-messages 10 --wait-time-seconds 3 \
  --query "Messages[].Body" --output text | tr '\t' '\n'
echo "Shipping:"; aws sqs receive-message --queue-url "$SHIPPING_URL" --max-number-of-messages 10 --wait-time-seconds 3 \
  --query "Messages[].Body" --output text | tr '\t' '\n'
```

**You should see:**

```text
Billing:
{"order": 7, "item": "teapot"}
{"order": 8, "item": "e-book"}
Shipping:
{"order": 7, "item": "teapot"}
```

One publish, two copies; the e-book never reached shipping. Adding a third team is one more subscription, with no change to the shop.

### Step 6: Route events with EventBridge

**EventBridge** routes **events** (JSON describing something that happened) by their content. AWS services send events to the **default event bus** by themselves; your apps can send their own.

```bash
BIG_URL=$(make_queue practicals-big-orders)
cat > lab-files/big-orders-pattern.json <<'JSON'
{
  "source": ["practicals.shop"],
  "detail-type": ["OrderPlaced"],
  "detail": {"total": [{"numeric": [">=", 100]}]}
}
JSON
aws events put-rule --name practicals-big-orders --event-pattern file://lab-files/big-orders-pattern.json \
  --tags Key=Project,Value=aws-practicals Key=Lab,Value=18 --query RuleArn --output text
aws events put-targets --rule practicals-big-orders \
  --targets "Id=big-orders-queue,Arn=$(queue_arn "$BIG_URL")" --query FailedEntryCount
cat > lab-files/events.json <<'JSON'
[
  {"Source": "practicals.shop", "DetailType": "OrderPlaced", "Detail": "{\"order\": 9, \"total\": 250}"},
  {"Source": "practicals.shop", "DetailType": "OrderPlaced", "Detail": "{\"order\": 10, \"total\": 20}"}
]
JSON
aws events put-events --entries file://lab-files/events.json --query FailedEntryCount
aws sqs receive-message --queue-url "$BIG_URL" --max-number-of-messages 10 --wait-time-seconds 5 \
  --query "Messages[].Body" --output text | tr '\t' '\n'
```

**You should see** the rule's ARN, `0` (no failed targets), `0` (no failed events), then one event, for order 9 only:

```text
{"version":"0","id":"...","detail-type":"OrderPlaced","source":"practicals.shop",...,"detail":{"order":9,"total":250}}
```

The order for 20 did not match `total >= 100`, so the rule ignored it. The same kind of rule can catch AWS events, for example `"source": ["aws.ec2"]` with `"detail-type": ["EC2 Instance State-change Notification"]`.

## Optional paid part: A Kinesis data stream

Do this part only if you want to try a stream. Skip it and nothing later in the course breaks: no other lab needs it.

| Cost (Singapore, `ap-southeast-1`) | |
| --- | --- |
| One provisioned shard | USD 0.0184 an hour |
| Records put (PUT payload units of 25 KB) | USD 0.0195 per million |
| **This part, if you delete the stream within an hour** | **About USD 0.02**, taken from your Free plan credits |

A **stream** keeps every record, in order within a **shard**, for 24 hours (or longer if you pay). Many readers can read the same records, each at its own pace, and read them again. A **partition key** decides which shard a record goes to.

#### Paid step 1: Make a stream with one shard

```bash
aws kinesis create-stream --stream-name practicals-clicks --shard-count 1 \
  --stream-mode-details StreamMode=PROVISIONED
aws kinesis wait stream-exists --stream-name practicals-clicks
aws kinesis add-tags-to-stream --stream-name practicals-clicks --tags Project=aws-practicals,Lab=18
aws kinesis describe-stream-summary --stream-name practicals-clicks \
  --query "StreamDescriptionSummary.[StreamStatus,OpenShardCount,RetentionPeriodHours]" --output text
```

**You should see:** `ACTIVE  1  24`. The money clock started when you made the stream.

#### Paid step 2: Put records, then read them

```bash
for page in home menu cart checkout; do
  printf '{"user": "u-1", "page": "%s"}' "$page" > lab-files/click.json
  aws kinesis put-record --stream-name practicals-clicks --partition-key u-1 \
    --data fileb://lab-files/click.json --query SequenceNumber --output text
done
ITERATOR=$(aws kinesis get-shard-iterator --stream-name practicals-clicks --shard-id shardId-000000000000 \
  --shard-iterator-type TRIM_HORIZON --query ShardIterator --output text)
for data in $(aws kinesis get-records --shard-iterator "$ITERATOR" --query "Records[].Data" --output text); do
  base64 -d <<< "$data"; echo
done
```

**You should see** four long sequence numbers, then the four clicks, in the order you sent them:

```text
{"user": "u-1", "page": "home"}
{"user": "u-1", "page": "menu"}
{"user": "u-1", "page": "cart"}
{"user": "u-1", "page": "checkout"}
```

`TRIM_HORIZON` means "from the oldest record". Run the last block again: the records are still there. A queue would have handed each one out once.

#### Paid step 3: Stop paying

```bash
aws kinesis delete-stream --stream-name practicals-clicks
echo "Stream deleted"
```

**You should see:** `Stream deleted`

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `QueueAlreadyExists` ... `already exists with different attributes` | You made the queue before with other settings | Run the clean-up, wait 60 seconds, and start again |
| `AWS.SimpleQueueService.QueueDeletedRecently` ... `You must wait 60 seconds after deleting a queue before you can create another with the same name` | The clean-up just deleted it | Wait a minute and try again |
| Step 3 shows `None` for the DLQ | The fourth receive came before SQS moved it | Run the last command of step 3 again |
| Nothing arrives in the billing or shipping queue | The queue policy is missing, or the subscription is not raw | Run step 5 again; check `aws sns list-subscriptions-by-topic --topic-arn "$TOPIC_ARN"` |
| `InvalidParameterValue` ... `The queue should either have ContentBasedDeduplication enabled or MessageDeduplicationId provided explicitly` | The FIFO queue was made without content-based deduplication | Run the clean-up and step 4 again |
| `ResourceInUseException` on `create-stream` | The stream exists already | Carry on with paid step 2 |

## Check

```bash
bash labs/18-messaging-events-and-streams/check.sh
```

**You should see:** `PASS: queue with DLQ, FIFO queue, SNS fan-out with a filter, and an EventBridge rule to SQS are set up`

## Clean up

```bash
bash labs/18-messaging-events-and-streams/cleanup.sh
```

**You should see:** `Deleted the lab 18 queues, topic, rule and stream`

## New words

- **Loose coupling:** parts of a system that talk through a queue, topic or bus instead of calling each other directly.
- **SQS queue:** holds messages until a worker takes and deletes them.
- **Visibility timeout:** how long a taken message stays hidden from other workers.
- **Dead-letter queue (DLQ):** where messages go after failing too many times.
- **FIFO queue:** a queue that keeps order within a message group and drops duplicates.
- **Message group ID:** the key that FIFO uses to keep related messages in order.
- **SNS topic and subscription:** a topic pushes each message to every subscriber: queues, functions, email, HTTPS.
- **Fan-out:** one message copied to many queues.
- **Filter policy:** a rule on a subscription that picks which messages it gets.
- **EventBridge, event bus, rule, target:** a router for events; the channel they travel on; the pattern that picks events; where matching events go.
- **Kinesis data stream, shard, partition key:** an ordered, replayable stream; one lane of it; the value that picks the lane.

## What you learned

- Queues buffer work and survive failures; DLQs catch poison messages.
- SNS fans out one message to many, with filters; EventBridge routes events by their content.
- Streams keep records in order for replay by many readers, and cost per shard hour, even when idle.

**Try it yourself:** move the poison message back from the DLQ to the main queue with a **redrive**: `aws sqs start-message-move-task --source-arn "$DLQ_ARN"`, then receive it from `practicals-orders` and delete it with `aws sqs delete-message --queue-url "$ORDERS_URL" --receipt-handle ...`.
