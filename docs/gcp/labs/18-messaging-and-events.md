# Lab 18: Messaging and events

## What you will build

A **Pub/Sub** topic for orders, with a **pull subscription** that you read yourself, a **dead-letter topic** that catches messages nobody can handle, and a **push subscription** that delivers each order to a private Cloud Run service. Then an **Eventarc** trigger that calls the same service every time a file lands in a Cloud Storage bucket.

## Before you start

- [ ] Labs 01 to 04 and 08 are done. Lab 08 (Cloud Run functions) matters most.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | USD 0. Pub/Sub's first 10 GiB of messages a month are free. Eventarc does not charge for events from Google sources like Cloud Storage, and its first 50,000 chargeable events a month are free. Cloud Run, Cloud Build and Artifact Registry stay inside their free tiers, as in lab 08. |

## Steps

### Step 1: Set up the shell

```bash
export PROJECT_ID=$(gcloud config get project)
export REGION=asia-southeast1
export PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format="value(projectNumber)")
mkdir -p lab-files
gcloud services enable pubsub.googleapis.com run.googleapis.com cloudbuild.googleapis.com \
  artifactregistry.googleapis.com eventarc.googleapis.com
echo "Project: $PROJECT_ID  Number: $PROJECT_NUMBER"
```

**You should see:** `Project: practicals-1225-a1b2c3  Number: 123456789012`

### Step 2: Make a topic and a pull subscription

**Pub/Sub** passes messages between programs that do not know each other. A **publisher** sends a message to a **topic**. Each **subscription** on the topic gets its own copy of every message. The sender does not wait for the receivers, so they are **decoupled**: one can be slow or down without breaking the other.

```bash
gcloud pubsub topics create practicals-orders --labels=course=gcp-practicals,lab=18
gcloud pubsub subscriptions create practicals-orders-pull --topic=practicals-orders \
  --ack-deadline=10 --labels=course=gcp-practicals,lab=18
```

**You should see:** `Created topic [projects/practicals-1225-a1b2c3/topics/practicals-orders].` and `Created subscription [projects/practicals-1225-a1b2c3/subscriptions/practicals-orders-pull].`

A **pull subscription** keeps messages until a program asks for them. The **ack deadline** (10 seconds here) is how long a reader has to say "done" (to **acknowledge**, or **ack**) before Pub/Sub delivers the message again.

### Step 3: Publish and pull

```bash
gcloud pubsub topics publish practicals-orders --message='{"order": 1, "item": "notebook"}' \
  --attribute=source=lab18
gcloud pubsub topics publish practicals-orders --message='{"order": 2, "item": "pen"}' \
  --attribute=source=lab18
sleep 3
gcloud pubsub subscriptions pull practicals-orders-pull --auto-ack --limit=5
```

**You should see** two `messageIds:` lines, then a table:

```text
DATA                              MESSAGE_ID         ORDERING_KEY  ATTRIBUTES    DELIVERY_ATTEMPT  ACK_STATUS
{"order": 1, "item": "notebook"}  17171717171717171                source=lab18                    SUCCESS
{"order": 2, "item": "pen"}       17171717171717172                source=lab18                    SUCCESS
```

`--auto-ack` acknowledges them at once, so they are gone. Run the pull again: it shows `Listed 0 items.` If only one message shows the first time, run it again to get the other.

### Step 4: Add a dead-letter topic

Sometimes a message can never be handled, for example because it is broken. Without help it would be delivered again and again forever. A **dead-letter topic** catches a message after a number of failed deliveries, so you can look at it later.

```bash
gcloud pubsub topics create practicals-orders-dead --labels=course=gcp-practicals,lab=18
gcloud pubsub subscriptions create practicals-orders-dead-sub --topic=practicals-orders-dead \
  --labels=course=gcp-practicals,lab=18
gcloud pubsub subscriptions update practicals-orders-pull \
  --dead-letter-topic=practicals-orders-dead --max-delivery-attempts=5
```

**You should see:** two `Created ...` lines and `Updated subscription [...practicals-orders-pull].`

Pub/Sub moves the message with its own **service agent**, a Google-run service account. It needs the right to publish to the dead-letter topic and to read from your subscription:

```bash
export PUBSUB_AGENT="service-${PROJECT_NUMBER}@gcp-sa-pubsub.iam.gserviceaccount.com"
gcloud pubsub topics add-iam-policy-binding practicals-orders-dead \
  --member="serviceAccount:$PUBSUB_AGENT" --role="roles/pubsub.publisher" --format=none
gcloud pubsub subscriptions add-iam-policy-binding practicals-orders-pull \
  --member="serviceAccount:$PUBSUB_AGENT" --role="roles/pubsub.subscriber" --format=none
```

**You should see:** `Updated IAM policy for topic [practicals-orders-dead].` and `Updated IAM policy for subscription [practicals-orders-pull].`

### Step 5: Send a broken message and refuse it five times

You play a reader that cannot handle the message: you pull it, then give it back at once instead of acking it (this is a **nack**: an ack deadline of 0).

```bash
gcloud pubsub topics publish practicals-orders --message='this is not JSON' --attribute=source=lab18
for attempt in 1 2 3 4 5 6; do
  sleep 3
  ack=$(gcloud pubsub subscriptions pull practicals-orders-pull --limit=1 --format="value(ackId)")
  if [[ -n "$ack" ]]; then
    gcloud pubsub subscriptions modify-message-ack-deadline practicals-orders-pull \
      --ack-ids="$ack" --ack-deadline=0
    echo "Attempt $attempt: refused the message"
  else
    echo "Attempt $attempt: nothing to pull"
  fi
done
```

**You should see** `refused the message` four or five times, then `nothing to pull`: Pub/Sub gave up after 5 deliveries and moved the message.

### Step 6: Find it in the dead-letter subscription

```bash
sleep 5
gcloud pubsub subscriptions pull practicals-orders-dead-sub --auto-ack --limit=5
```

**You should see** `this is not JSON` in the `DATA` column. In a real system, someone looks at these messages, fixes the cause, and sends them again. If the table is empty, wait 10 seconds and run it again.

### Step 7: Deploy a private Cloud Run function that receives messages

Look at the receiver first. It prints one line per message or event:

```bash
cat labs/18-messaging-and-events/app/main.py
```

Give the build robot its role (as in lab 08, step 4), then deploy it. `--no-allow-unauthenticated` makes it **private**: only callers with the **Cloud Run Invoker** role may call it.

```bash
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
  --role="roles/run.builder" --condition=None --format=none
gcloud run deploy practicals-events \
  --source=labs/18-messaging-and-events/app --function=receive --base-image=python313 \
  --region="$REGION" --no-allow-unauthenticated --max-instances=2 \
  --labels=course=gcp-practicals,lab=18
export URL=$(gcloud run services describe practicals-events --region="$REGION" --format="value(status.url)")
echo "Receiver: $URL"
```

**You should see**, after one or two minutes, `Service [practicals-events] revision [practicals-events-00001-abc] has been deployed` and `Receiver: https://practicals-events-123456789012.asia-southeast1.run.app`.

### Step 8: Push messages to the receiver

A **push subscription** does not wait to be asked: Pub/Sub calls your web address with each message. Pub/Sub signs each call as a service account of yours, and only that account may call the receiver.

```bash
gcloud iam service-accounts create practicals-push-invoker \
  --display-name="gcp-practicals lab 18: Pub/Sub push"
export INVOKER="practicals-push-invoker@${PROJECT_ID}.iam.gserviceaccount.com"
gcloud run services add-iam-policy-binding practicals-events --region="$REGION" \
  --member="serviceAccount:$INVOKER" --role="roles/run.invoker" --format=none
gcloud pubsub subscriptions create practicals-orders-push --topic=practicals-orders \
  --push-endpoint="$URL" --push-auth-service-account="$INVOKER" \
  --labels=course=gcp-practicals,lab=18
gcloud pubsub topics publish practicals-orders --message='{"order": 3, "item": "stapler"}' \
  --attribute=source=lab18
```

**You should see** `Created service account [practicals-push-invoker].`, `Created subscription [...practicals-orders-push].` and a `messageIds:` line.

Wait 30 seconds, then read the receiver's logs:

```bash
sleep 30
gcloud run services logs read practicals-events --region="$REGION" --limit=20 | grep -E "PUBSUB|POST" \
  || echo "Nothing yet. Wait 30 seconds and run this again."
```

**You should see** a line like `PUBSUB id=17171717171717173 data={"order": 3, "item": "stapler"} attributes={"source": "lab18"}` and a `POST 200` line. The topic now has two subscriptions, pull and push. The pull subscription got its own copy of order 3, and keeps it until you pull it.

### Step 9: Make a bucket and let it send events

**Eventarc** turns things that happen in Google Cloud into calls to your service. Here: "a file was written to this bucket" becomes a call to `practicals-events`. Cloud Storage sends its events through Pub/Sub, so its own service agent needs the right to publish.

```bash
export BUCKET="practicals-events-$PROJECT_ID"
gcloud storage buckets create "gs://$BUCKET" --location="$REGION" \
  --uniform-bucket-level-access --public-access-prevention
gcloud storage buckets update "gs://$BUCKET" --update-labels=course=gcp-practicals,lab=18
export GCS_AGENT=$(gcloud storage service-agent --project="$PROJECT_ID")
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:$GCS_AGENT" --role="roles/pubsub.publisher" --condition=None --format=none
```

**You should see:** `Creating gs://practicals-events-.../...` and `Updated IAM policy for project [...]`.

### Step 10: Make the Eventarc trigger

The trigger runs as its own service account, which may receive events and call the receiver:

```bash
gcloud iam service-accounts create practicals-trigger \
  --display-name="gcp-practicals lab 18: Eventarc trigger"
export TRIGGER_SA="practicals-trigger@${PROJECT_ID}.iam.gserviceaccount.com"
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:$TRIGGER_SA" --role="roles/eventarc.eventReceiver" --condition=None --format=none
gcloud run services add-iam-policy-binding practicals-events --region="$REGION" \
  --member="serviceAccount:$TRIGGER_SA" --role="roles/run.invoker" --format=none
gcloud eventarc triggers create practicals-upload --location="$REGION" \
  --destination-run-service=practicals-events --destination-run-region="$REGION" \
  --event-filters="type=google.cloud.storage.object.v1.finalized" \
  --event-filters="bucket=$BUCKET" \
  --service-account="$TRIGGER_SA" --labels=course=gcp-practicals,lab=18
```

**You should see**, after a minute, `Creating trigger [practicals-upload] in project [...], location [asia-southeast1]...done.` If you see a permission error, the roles above have not reached every server yet: wait two minutes and run the last command again.

`google.cloud.storage.object.v1.finalized` means "a file was written". The trigger and the bucket must be in the same region.

### Step 11: Upload a file and see the event

```bash
echo "hello events" > lab-files/upload.txt
gcloud storage cp lab-files/upload.txt "gs://$BUCKET/upload.txt"
sleep 30
gcloud run services logs read practicals-events --region="$REGION" --limit=20 | grep "EVENT" \
  || echo "Nothing yet. Wait a minute and run this again."
```

**You should see** a line like `EVENT type=google.cloud.storage.object.v1.finalized bucket=practicals-events-... object=upload.txt`. If nothing shows, wait a minute and run the last command again: a new trigger can take a few minutes to start sending.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Listed 0 items.` on the first pull | The message is not ready yet, or another pull took it | Run the pull again. Pull can return fewer messages than exist |
| `Attempt 6: refused the message` and nothing in the dead-letter subscription | The service agent roles from step 4 are missing | Run the two commands at the end of step 4, then step 5 again |
| `INVALID_ARGUMENT: max_delivery_attempts must be between 5 and 100` | The number is too small | Use 5 or more |
| `PERMISSION_DENIED ... missing required IAM permissions` during deploy | The build robot role is missing | Run the first command of step 7 again, wait two minutes |
| `POST 403` in the receiver's logs | The push account cannot call the service | Run the `add-iam-policy-binding` command of step 8 again. If your project was made before April 2021, also give `service-PROJECT_NUMBER@gcp-sa-pubsub.iam.gserviceaccount.com` the role `roles/iam.serviceAccountTokenCreator` |
| `Invalid resource state for "": Permission denied while using the Eventarc Service Agent` | Eventarc was just switched on | Wait two minutes and run the trigger command again |
| `The Cloud Storage service account for your bucket is unable to publish to Cloud Pub/Sub topics` | Step 9's role is missing | Run the last command of step 9, wait two minutes, then step 10 again |
| No `EVENT` line after several minutes | The trigger is in a different region from the bucket, or is still starting | Both must be `asia-southeast1`. Upload another file and wait two minutes |

## Check

```bash
bash labs/18-messaging-and-events/check.sh
```

**You should see:** `PASS: topic practicals-orders has pull, dead-letter and push subscriptions, and trigger practicals-upload sends bucket events to practicals-events`

## Clean up

The script deletes the trigger, the subscriptions, the topics, the Cloud Run service, the bucket, both service accounts and the roles you gave. When no other Cloud Run service is left in the region, it also deletes what the source deploy made (as lab 08's clean-up does).

```bash
bash labs/18-messaging-and-events/cleanup.sh
```

**You should see:** `Deleted the lab 18 topics, subscriptions, trigger, service, bucket and service accounts`

## New words

- **Pub/Sub:** Google's messaging service. Publishers send to topics, subscribers read from subscriptions.
- **Topic:** a named channel that messages are sent to.
- **Subscription:** one reader's copy of every message on a topic.
- **Pull subscription:** messages wait until a program asks for them.
- **Push subscription:** Pub/Sub calls your web address with each message.
- **Acknowledge (ack):** telling Pub/Sub "done, delete it". A **nack** gives the message back.
- **Ack deadline:** how long a reader has to ack before the message is delivered again.
- **Dead-letter topic:** where messages go after too many failed deliveries.
- **Decoupled:** sender and receiver do not depend on each other being up or fast.
- **Service agent:** a Google-run service account that a Google service uses in your project.
- **Event:** a record that something happened, like "a file was written".
- **Eventarc:** sends events from Google Cloud services to your Cloud Run services.
- **Trigger:** an Eventarc rule: which events, and where to send them.

## What you learned

- Topics and subscriptions decouple programs, and each subscription gets every message.
- Pull, push and dead-letter subscriptions solve different problems: work at your own pace, get called, and park broken messages.
- Eventarc reacts to things that happen in your project without any polling.

**Try it yourself:** add a filter so a new pull subscription only gets messages from lab 18: `gcloud pubsub subscriptions create practicals-orders-filtered --topic=practicals-orders --message-filter='attributes.source = "lab18"' --labels=course=gcp-practicals,lab=18`. Publish one message with `--attribute=source=lab18` and one without, then pull from the new subscription. The clean-up deletes it too.
