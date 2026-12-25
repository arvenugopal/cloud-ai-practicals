# Lab 18: Messaging and events

## What you will build

Three ways for parts of a system to talk without calling each other directly:

1. A **Service Bus queue**: one sender, one worker, and a **dead-letter queue** that catches messages the worker keeps failing on.
2. A **Service Bus topic** with two **subscriptions**: one sender, many readers, and a **filter** so one reader only gets important messages.
3. **Event Grid**: a storage account announces "a file was uploaded", and the event lands in a queue, with no code.

In the **Optional paid part** you send a stream of readings to **Event Hubs**.

## Before you start

- [ ] Labs 01 to 04 and lab 08 are done.
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals`. Cloud Shell has Python 3.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | Free tier. A new account's 12-month free amounts include 750 hours and 13 million operations of a Service Bus **Standard** namespace. Event Grid gives 100,000 operations a month free, always. The storage account holds a few tiny files and messages: less than one US cent. Without the free amounts, a Standard namespace costs USD 10 a month (USD 0.0134 an hour) plus USD 0.80 per million operations after the first 13 million. |
| **Optional paid part** (Event Hubs) | Basic tier: USD 0.015 an hour for one throughput unit, plus USD 0.028 per million events. About USD 0.02 if deleted within an hour. |

## Why this matters

When one part of an app calls another directly, both must be up at the same time, and a slow part slows everything. **Messaging** decouples them: the sender drops a message and moves on, and the receiver works at its own pace, even if it was down for a while. Architects choose between three Azure services:

| Service | Shape | Use it for | Example |
| --- | --- | --- | --- |
| **Service Bus** | Messages, each handled once, in order if needed, with retries and dead-lettering | Business work that must not be lost | "Charge this order" |
| **Event Grid** | Small events pushed to many handlers, as they happen | Reacting to things that happened | "A file was uploaded" |
| **Event Hubs** | A huge stream of events kept for a while, read by many readers at their own pace | Telemetry and logs, millions per second | "Sensor 42 is at 31 degrees" |

## Steps

### Step 1: Set up the shell

```bash
export LOCATION=southeastasia
export RG=practicals-lab18-rg
export SUB_ID=$(az account show --query id -o tsv)
export SHORT=$(echo "$SUB_ID" | tr -d '-' | cut -c1-8)
export BUS="practicals-sb-$SHORT"
export STORAGE="practicals${SHORT}18"
export ME=$(az ad signed-in-user show --query id -o tsv)
mkdir -p lab-files
az group create --name "$RG" --location "$LOCATION" \
  --tags Project=azure-practicals Lab=18 -o none
echo "Service Bus: $BUS  Storage: $STORAGE"
```

**You should see:** `Service Bus: practicals-sb-1a2b3c4d  Storage: practicals1a2b3c4d18`

### Step 2: Install the Service Bus library

The script `labs/18-messaging-and-events/bus.py` sends and receives messages. It needs Microsoft's Python libraries. `--user` installs them in your own home folder.

```bash
# real account only
pip install --user --quiet azure-servicebus azure-identity
python3 -c "import azure.servicebus; print('Service Bus library', azure.servicebus.__version__)"
```

**You should see:** `Service Bus library 7.14.2` (or a newer number).

```bash
python3 labs/18-messaging-and-events/bus.py --help
```

**You should see** the script's help: the actions `send` and `receive`, and its options.

### Step 3: Make a Service Bus namespace and give yourself a data role

A **namespace** is your own Service Bus, with its own name, holding queues and topics. `--disable-local-auth true` turns off shared keys: only Entra ID sign-ins with a role can send or receive.

```bash
az servicebus namespace create --resource-group "$RG" --name "$BUS" --location "$LOCATION" \
  --sku Standard --disable-local-auth true --tags Project=azure-practicals Lab=18 -o none
export BUS_ID=$(az servicebus namespace show --resource-group "$RG" --name "$BUS" --query id -o tsv)
az role assignment create --assignee "$ME" --role "Azure Service Bus Data Owner" --scope "$BUS_ID" -o none
az servicebus namespace show --resource-group "$RG" --name "$BUS" \
  --query "{Namespace:name, Tier:sku.name, KeysAllowed:!disableLocalAuth}" -o table
```

**You should see:**

```text
Namespace             Tier      KeysAllowed
--------------------  --------  -------------
practicals-sb-1a2b3c4d  Standard  False
```

### Step 4: Make a queue with a dead-letter rule

```bash
az servicebus queue create --resource-group "$RG" --namespace-name "$BUS" --name orders \
  --max-delivery-count 2 --default-message-time-to-live PT1H \
  --enable-dead-lettering-on-message-expiration true -o none
az servicebus queue show --resource-group "$RG" --namespace-name "$BUS" --name orders \
  --query "{Queue:name, MaxDeliveries:maxDeliveryCount, KeepFor:defaultMessageTimeToLive, DeadLetterOnExpiry:deadLetteringOnMessageExpiration}" -o table
```

**You should see:**

```text
Queue    MaxDeliveries    KeepFor    DeadLetterOnExpiry
-------  ---------------  ---------  --------------------
orders   2                PT1H       True
```

- `--max-delivery-count 2`: if a worker takes a message and gives it back twice, Service Bus stops trying and moves it to the **dead-letter queue**.
- `--default-message-time-to-live PT1H`: a message not handled within one hour expires (`PT1H` is the standard way to write "1 hour").
- `--enable-dead-lettering-on-message-expiration true`: expired messages go to the dead-letter queue instead of disappearing.

### Step 5: Send and receive

Role assignments take a minute or two to reach Service Bus. If the first command says `Unauthorized`, wait and try again.

```bash
# real account only
python3 labs/18-messaging-and-events/bus.py send --namespace "$BUS" --queue orders --count 3
python3 labs/18-messaging-and-events/bus.py receive --namespace "$BUS" --queue orders
```

**You should see:**

```text
sent: order 1 (priority=high)
sent: order 2 (priority=low)
sent: order 3 (priority=high)
received: order 1 (priority=high)
received: order 2 (priority=low)
received: order 3 (priority=high)
done: 3 message(s) completed
```

The worker **completes** each message, which tells Service Bus to delete it. Each message is handled by exactly one worker.

### Step 6: Make the worker fail, and find the dead letters

`--fail` pretends the work fails: the worker **abandons** every message, which gives it back to the queue. Each try adds one to the message's delivery count.

```bash
# real account only
python3 labs/18-messaging-and-events/bus.py send --namespace "$BUS" --queue orders --count 2
python3 labs/18-messaging-and-events/bus.py receive --namespace "$BUS" --queue orders --fail
python3 labs/18-messaging-and-events/bus.py receive --namespace "$BUS" --queue orders --dead-letter
```

**You should see:**

```text
sent: order 1 (priority=high)
sent: order 2 (priority=low)
failed: order 1 (delivery 0, priority=high)
failed: order 2 (delivery 0, priority=low)
failed: order 1 (delivery 1, priority=high)
failed: order 2 (delivery 1, priority=low)
done: 0 message(s) completed
dead-lettered: order 1 (reason: MaxDeliveryCountExceeded)
dead-lettered: order 2 (reason: MaxDeliveryCountExceeded)
done: 2 message(s) completed
```

Your delivery numbers may start at 1 instead of 0. After two failed tries, the messages left the main queue and waited in the dead-letter queue, with the reason. A "poison" message can no longer block the queue, and nothing is lost: someone can look at it and fix the cause.

### Step 7: Make a topic with a filtered subscription

A **topic** sends a copy of every message to each of its **subscriptions**. A **filter** decides which messages a subscription keeps. Every new subscription has a rule named `$Default` that keeps everything, so for `high` you swap it for your own rule.

```bash
az servicebus topic create --resource-group "$RG" --namespace-name "$BUS" --name events -o none
az servicebus topic subscription create --resource-group "$RG" --namespace-name "$BUS" \
  --topic-name events --name all -o none
az servicebus topic subscription create --resource-group "$RG" --namespace-name "$BUS" \
  --topic-name events --name high -o none
az servicebus topic subscription rule create --resource-group "$RG" --namespace-name "$BUS" \
  --topic-name events --subscription-name high --name only-high \
  --filter-sql-expression "priority = 'high'" -o none
az servicebus topic subscription rule delete --resource-group "$RG" --namespace-name "$BUS" \
  --topic-name events --subscription-name high --name '$Default'
az servicebus topic subscription rule list --resource-group "$RG" --namespace-name "$BUS" \
  --topic-name events --subscription-name high \
  --query "[].{Rule:name, Filter:sqlFilter.sqlExpression}" -o table
```

**You should see** one rule, `only-high`, with the filter `priority = 'high'`.

```bash
# real account only
python3 labs/18-messaging-and-events/bus.py send --namespace "$BUS" --topic events --count 4
python3 labs/18-messaging-and-events/bus.py receive --namespace "$BUS" --topic events --subscription all
python3 labs/18-messaging-and-events/bus.py receive --namespace "$BUS" --topic events --subscription high
```

**You should see** four messages sent, all four received by `all`, and only `order 1` and `order 3` (the `high` ones) received by `high`.

### Step 8: Make a storage account that announces uploads

**Event Grid** is built into many Azure services. Each one publishes events to a **system topic**, and you **subscribe** a handler to the events you care about. Here the handler is a plain storage queue.

```bash
az storage account create --name "$STORAGE" --resource-group "$RG" --location "$LOCATION" \
  --sku Standard_LRS --kind StorageV2 --min-tls-version TLS1_2 --allow-blob-public-access false \
  --tags Project=azure-practicals Lab=18 -o none
export SA_ID=$(az storage account show --name "$STORAGE" --resource-group "$RG" --query id -o tsv)
az role assignment create --assignee "$ME" --role "Storage Blob Data Contributor" --scope "$SA_ID" -o none
az role assignment create --assignee "$ME" --role "Storage Queue Data Contributor" --scope "$SA_ID" -o none
echo "Waiting two minutes for the roles to take effect ..."
sleep 120
az storage container create --name uploads --account-name "$STORAGE" --auth-mode login -o none
az storage queue create --name events --account-name "$STORAGE" --auth-mode login -o none
echo "Container uploads and queue events are ready"
```

**You should see**, after two minutes: `Container uploads and queue events are ready`

### Step 9: Subscribe the queue to "blob created" events

```bash
az provider register --namespace Microsoft.EventGrid --wait
az eventgrid system-topic create --resource-group "$RG" --name practicals-lab18-storage-events \
  --location "$LOCATION" --topic-type Microsoft.Storage.StorageAccounts --source "$SA_ID" \
  --tags Project=azure-practicals Lab=18 -o none
az eventgrid system-topic event-subscription create --resource-group "$RG" \
  --system-topic-name practicals-lab18-storage-events --name blob-created-to-queue \
  --endpoint-type storagequeue --endpoint "$SA_ID/queueServices/default/queues/events" \
  --included-event-types Microsoft.Storage.BlobCreated -o none
az eventgrid system-topic event-subscription show --resource-group "$RG" \
  --system-topic-name practicals-lab18-storage-events --name blob-created-to-queue \
  --query "{Subscription:name, Events:join(',', filter.includedEventTypes), Handler:destination.endpointType, State:provisioningState}" -o table
```

**You should see:**

```text
Subscription           Events                          Handler       State
---------------------  ------------------------------  ------------  ---------
blob-created-to-queue  Microsoft.Storage.BlobCreated   StorageQueue  Succeeded
```

### Step 10: Upload a file and read the event

```bash
echo "invoice 1001" > lab-files/lab18-invoice.txt
az storage blob upload --account-name "$STORAGE" --auth-mode login --container-name uploads \
  --name invoice-1001.txt --file lab-files/lab18-invoice.txt --overwrite -o none
sleep 20
az storage message peek --queue-name events --account-name "$STORAGE" --auth-mode login \
  --query "[0].content" -o tsv > lab-files/lab18-event.txt
wc -c < lab-files/lab18-event.txt
```

**You should see** a number of a few hundred or more: the size of the event in characters. If you see `1` or `0`, wait 20 seconds and run the last two lines again.

Event Grid may write the event as plain JSON or encoded as Base64, so this small Python reads either and prints the important parts:

```bash
# real account only
python3 - lab-files/lab18-event.txt <<'PY'
import base64, json, sys
raw = open(sys.argv[1]).read().strip()
try:
    event = json.loads(raw)
except ValueError:
    event = json.loads(base64.b64decode(raw))
print("type:   ", event["eventType"])
print("subject:", event["subject"])
print("size:   ", event["data"]["contentLength"], "bytes")
PY
```

**You should see:**

```text
type:    Microsoft.Storage.BlobCreated
subject: /blobServices/default/containers/uploads/blobs/invoice-1001.txt
size:    13 bytes
```

Nobody wrote code to watch the container. Storage announced the upload, and Event Grid delivered it. In lab 19, a function reads a queue like this one.

## Optional paid part: A stream of events with Event Hubs

Do this part only if you want to see Event Hubs. Skip it and nothing later in the course breaks: no other lab needs it.

| Cost | |
| --- | --- |
| Event Hubs namespace, Basic tier, 1 throughput unit | USD 0.015 an hour (about USD 11 a month). No free amount covers it |
| Events sent in | USD 0.028 per million |
| This part, if you delete it within an hour | About USD 0.02 |

#### Paid step 1: Make a namespace and an event hub

```bash
export HUBS="practicals-eh-$SHORT"
az eventhubs namespace create --resource-group "$RG" --name "$HUBS" --location "$LOCATION" \
  --sku Basic --capacity 1 --disable-local-auth true --tags Project=azure-practicals Lab=18 -o none
az eventhubs eventhub create --resource-group "$RG" --namespace-name "$HUBS" --name telemetry \
  --partition-count 2 --retention-time-in-hours 1 --cleanup-policy Delete -o none
export HUBS_ID=$(az eventhubs namespace show --resource-group "$RG" --name "$HUBS" --query id -o tsv)
az role assignment create --assignee "$ME" --role "Azure Event Hubs Data Owner" --scope "$HUBS_ID" -o none
az eventhubs eventhub show --resource-group "$RG" --namespace-name "$HUBS" --name telemetry \
  --query "{Hub:name, Partitions:partitionCount, KeepHours:retentionDescription.retentionTimeInHours}" -o table
```

**You should see** the hub `telemetry` with `2` partitions, kept for `1` hour. The money clock starts now.

- **Partitions** split the stream into lanes, so many readers can read in parallel. Events with the same key always go to the same lane, in order.
- Unlike a queue, reading an event does not remove it. Every reader keeps its own place, until the events are older than the **retention** time.

#### Paid step 2: Send ten readings and read them back

```bash
# real account only
pip install --user --quiet azure-eventhub
python3 labs/18-messaging-and-events/hub.py send --namespace "$HUBS" --hub telemetry --count 10
python3 labs/18-messaging-and-events/hub.py read --namespace "$HUBS" --hub telemetry
```

**You should see** `sent: 10 events in one batch`, then the ten readings, each with the partition it was in (0 or 1), then `done: 10 event(s) read`. Run the `read` line again: you get the same ten events, because reading does not remove them.

#### Paid step 3: Stop paying

```bash
az eventhubs namespace delete --resource-group "$RG" --name "$HUBS"
az eventhubs namespace list --resource-group "$RG" --query "length(@)" -o tsv
```

**You should see:** `0`

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `The specified service namespace is invalid` or `already exists` | Someone else has this name | Add a letter to `BUS` in step 1, for example `practicals-sbx-$SHORT` |
| `Unauthorized` or `401` from `bus.py` | Your data role has not reached Service Bus yet | Wait two minutes and try again. Check step 3 ran |
| `ModuleNotFoundError: No module named 'azure.servicebus'` | Step 2 was skipped, or Cloud Shell restarted | Run step 2 again |
| `CredentialUnavailableError` or `Please run 'az login'` | The script cannot use your Azure CLI sign-in | In Cloud Shell, close and reopen it. On a laptop, run `az login` |
| Step 6 shows `received` instead of `failed` | `--fail` is missing | Copy the command again |
| `high` gets all four messages in step 7 | The `$Default` rule is still there | Run the `rule delete` command of step 7 again. Use single quotes around `'$Default'` |
| Step 10 shows `0` or `1` | The event has not arrived yet | Wait 20 seconds and run the last two lines of step 10 again |
| `MissingSubscriptionRegistration` for `Microsoft.EventGrid` | The provider is not registered | Run the first line of step 9 and wait for it |
| `SubscriptionNotFound` or no events after a few minutes | The event subscription failed | Run step 9 again and check `State` is `Succeeded` |

## Check

```bash
bash labs/18-messaging-and-events/check.sh
```

**You should see:** `PASS: queue orders dead-letters after 2 tries, subscription high has a filter, and blob uploads reach the events queue through Event Grid`

## Clean up

Deleting the group deletes the namespace, its queue, topic and messages, the storage account, the Event Grid topic and subscription, and the Event Hubs namespace if you made one.

```bash
bash labs/18-messaging-and-events/cleanup.sh
```

**You should see:** `Deleted resource group practicals-lab18-rg`

## New words

- **Message:** a piece of data one part of a system sends to another, to be handled once.
- **Event:** a short note that something happened. Many handlers may react to it.
- **Service Bus namespace:** your own Service Bus, holding queues and topics.
- **Queue:** messages wait in order until one receiver takes each one.
- **Complete / abandon:** tell Service Bus a message is done (delete it) / give it back to try again.
- **Delivery count:** how many times a message has been handed out.
- **Dead-letter queue:** where messages go when they cannot be handled or expire, so they are not lost.
- **Time to live (TTL):** how long a message may wait before it expires.
- **Topic and subscription:** a topic gives a copy of each message to every subscription.
- **Filter (rule):** decides which messages a subscription keeps.
- **Event Grid:** pushes events from Azure services (and your own) to handlers.
- **System topic:** the Event Grid topic an Azure service publishes its events to.
- **Event subscription:** which events go to which handler.
- **Event Hubs:** takes in and keeps huge streams of events for many readers.
- **Partition:** one lane of an event stream.
- **Throughput unit:** the unit of capacity (and price) of an Event Hubs namespace.
- **Decoupling:** parts of a system that do not need each other to be up at the same time.

## What you learned

- Queues let a sender and a worker run at different speeds and times. Dead-letter queues keep bad messages from blocking good ones.
- Topics with filtered subscriptions send each message to every reader that wants it.
- Event Grid reacts to things that happen in Azure, with no code that watches.
- Pick Service Bus for work that must not be lost, Event Grid for reacting to events, and Event Hubs for big streams.

**Try it yourself:** add a third subscription `low` to the topic, with the filter `priority = 'low'` (copy step 7 and change the names). Send four messages again. Which subscription gets which messages?
