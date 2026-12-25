# Lab 23: Backup and disaster recovery

## What you will build

Backups for three kinds of data, and a plan for when things go wrong. A disk with a daily **snapshot schedule**, a manual snapshot, and a restore into another zone. A **dual-region** Cloud Storage bucket (Singapore and Taiwan) with **object versioning**. A Firestore database with **point-in-time recovery**, an export and a daily backup schedule. Then you learn **RTO** and **RPO**, and the four common **disaster recovery (DR) patterns**.

## Before you start

- [ ] Labs 01 to 07 are done. Lab 04 (versions) and lab 07 (Firestore) matter most.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 50 minutes | About USD 0.01. Two 10 GB standard disks in Singapore cost USD 0.044 per GB a month (about USD 0.0012 an hour together). Snapshots cost USD 0.061 per GB a month of data stored, and empty disks hold almost no data. Dual-region storage in Singapore costs USD 0.022 per GB a month, and these files are a few bytes. A second Firestore database with a few documents costs far less than a cent. |

## Steps

### Step 1: Set up the shell

```bash
export PROJECT_ID=$(gcloud config get project)
export REGION=asia-southeast1
export ZONE="${REGION}-b"
mkdir -p lab-files
gcloud services enable compute.googleapis.com firestore.googleapis.com
echo "Project: $PROJECT_ID  Zone: $ZONE"
```

**You should see:** `Project: practicals-1225-a1b2c3  Zone: asia-southeast1-b`

### Step 2: Know RTO and RPO

Two numbers drive every backup decision:

- **RPO (recovery point objective):** how much data you can afford to lose, measured in time. "RPO 24 hours" means a daily backup is enough: in the worst case you lose one day of changes.
- **RTO (recovery time objective):** how long you can afford to be down. "RTO 4 hours" means you must be running again within four hours.

Smaller numbers cost more. A shop's order database might need RPO 0 (lose nothing) and RTO minutes, while a monthly report can live with RPO 1 day and RTO 2 days. Keep these two numbers in mind for every step below.

### Step 3: Make a disk and a snapshot schedule

A **snapshot** is a backup of a disk at one moment. Snapshots are stored outside the disk's zone, so they survive the loss of that zone. A **snapshot schedule** takes them for you and deletes old ones.

```bash
gcloud compute disks create practicals-data-disk --zone="$ZONE" --size=10GB --type=pd-standard \
  --labels=course=gcp-practicals,lab=23
gcloud compute resource-policies create snapshot-schedule practicals-daily-snap --region="$REGION" \
  --daily-schedule --start-time=18:00 --max-retention-days=3 --storage-location="$REGION" \
  --snapshot-labels=course=gcp-practicals,lab=23 --description="gcp-practicals lab 23"
gcloud compute disks add-resource-policies practicals-data-disk --zone="$ZONE" \
  --resource-policies=practicals-daily-snap
gcloud compute disks describe practicals-data-disk --zone="$ZONE" --format="value(resourcePolicies.basename())"
```

**You should see** the disk and the schedule created, and then `practicals-daily-snap`. Every day at 18:00 UTC (02:00 in Singapore), a snapshot is taken and kept for 3 days. The disk alone is enough here: a server would use it the same way.

### Step 4: Take a snapshot now and restore it in another zone

Do not wait for 18:00: take one by hand, then build a new disk from it in zone `c`, as you would if zone `b` failed.

```bash
gcloud compute snapshots create practicals-manual-snap --source-disk=practicals-data-disk \
  --source-disk-zone="$ZONE" --storage-location="$REGION" --labels=course=gcp-practicals,lab=23
gcloud compute disks create practicals-restored-disk --zone="${REGION}-c" \
  --source-snapshot=practicals-manual-snap --type=pd-standard --labels=course=gcp-practicals,lab=23
gcloud compute disks list --filter="labels.lab=23" --format="table(name, zone.basename(), sizeGb, sourceSnapshot.basename())"
```

**You should see:**

```text
NAME                     ZONE               SIZE_GB  SOURCE_SNAPSHOT
practicals-data-disk     asia-southeast1-b  10
practicals-restored-disk asia-southeast1-c  10       practicals-manual-snap
```

Your RPO with daily snapshots is up to one day. Your RTO is the time to make a disk from a snapshot and start a server on it: minutes.

### Step 5: Make a dual-region bucket with versions

A **dual-region** bucket keeps every file in **two regions**. If Singapore has an outage, the bucket still works from Taiwan, with the same name. **Object versioning** (lab 04) protects against the other big risk: someone deleting or overwriting a file by mistake.

```bash
export DR_BUCKET="practicals-dr-$PROJECT_ID"
gcloud storage buckets create "gs://$DR_BUCKET" --location=ASIA \
  --placement=asia-southeast1,asia-east1 \
  --uniform-bucket-level-access --public-access-prevention --default-storage-class=STANDARD
gcloud storage buckets update "gs://$DR_BUCKET" --versioning --update-labels=course=gcp-practicals,lab=23
gcloud storage buckets describe "gs://$DR_BUCKET" --format="yaml(location, data_locations, rpo)"
```

**You should see** `location: ASIA`, `data_locations` with `ASIA-EAST1` and `ASIA-SOUTHEAST1`, and `rpo: DEFAULT`. `DEFAULT` replication copies most new files to the second region within an hour. **Turbo replication** (`--rpo=ASYNC_TURBO`) promises 15 minutes, for an extra charge.

### Step 6: Overwrite and delete a file, then get it back

```bash
echo "orders for Monday" > lab-files/orders.txt
gcloud storage cp lab-files/orders.txt "gs://$DR_BUCKET/orders.txt"
echo "OOPS, wrong file" > lab-files/orders.txt
gcloud storage cp lab-files/orders.txt "gs://$DR_BUCKET/orders.txt"
gcloud storage rm "gs://$DR_BUCKET/orders.txt"
gcloud storage ls --all-versions "gs://$DR_BUCKET/orders.txt"
```

**You should see** two lines, each ending in `#` and a long number (the **generation**). The live file is gone, but both old versions are kept. Copy the first (oldest) one back:

```bash
export FIRST=$(gcloud storage ls --all-versions "gs://$DR_BUCKET/orders.txt" | head -n 1)
gcloud storage cp "$FIRST" "gs://$DR_BUCKET/orders.txt"
gcloud storage cat "gs://$DR_BUCKET/orders.txt"
```

**You should see:** `orders for Monday`. Versioning turned a mistake into a one-line fix.

### Step 7: Make a Firestore database with point-in-time recovery

**Point-in-time recovery (PITR)** keeps every version of every document for 7 days, so you can read the database as it was at any minute in that window.

```bash
gcloud firestore databases create --database=practicals-dr --location="$REGION" \
  --type=firestore-native --enable-pitr
gcloud firestore databases describe --database=practicals-dr \
  --format="value(pointInTimeRecoveryEnablement, versionRetentionPeriod)"
```

**You should see** `Success! Created database [practicals-dr]` (or the database details), then `POINT_IN_TIME_RECOVERY_ENABLED	604800s`. 604,800 seconds is 7 days. Without PITR, the window is 1 hour.

### Step 8: Add documents

You add two orders through Firestore's web API, with `curl` and your own sign-in token:

```bash
for n in 1 2; do
  curl -s -X POST -H "Authorization: Bearer $(gcloud auth print-access-token)" \
    -H "Content-Type: application/json" \
    "https://firestore.googleapis.com/v1/projects/$PROJECT_ID/databases/practicals-dr/documents/orders?documentId=order-$n" \
    -d "{\"fields\": {\"item\": {\"stringValue\": \"item $n\"}, \"quantity\": {\"integerValue\": \"$n\"}}}" \
    | grep -o '"name": "[^"]*"' || true
done
```

**You should see** two lines like `"name": "projects/practicals-1225-a1b2c3/databases/practicals-dr/documents/orders/order-1"`.

### Step 9: Export the database to Cloud Storage

An **export** writes the whole database to files in a bucket. It is a backup you can keep for as long as you want, and import into another project.

```bash
export EXPORT_BUCKET="practicals-fsexport-$PROJECT_ID"
gcloud storage buckets create "gs://$EXPORT_BUCKET" --location="$REGION" \
  --uniform-bucket-level-access --public-access-prevention
gcloud storage buckets update "gs://$EXPORT_BUCKET" --update-labels=course=gcp-practicals,lab=23
gcloud firestore export "gs://$EXPORT_BUCKET/export-1" --database=practicals-dr
gcloud storage ls "gs://$EXPORT_BUCKET/export-1/"
```

**You should see** the export finish (`done: true` or `Waiting for [...] to finish...done.`), then files like `export-1.overall_export_metadata` and a folder `all_namespaces/`.

With PITR on, you could export the database **as it was** at an earlier minute, with `--snapshot-time` set to a whole minute within the last 7 days, for example after an accidental delete.

### Step 10: Schedule daily backups

A Firestore **backup schedule** makes a backup every day and keeps it for the time you choose. Restoring a backup makes a new database.

```bash
gcloud firestore backups schedules create --database=practicals-dr \
  --recurrence=daily --retention=7d
gcloud firestore backups schedules list --database=practicals-dr
```

**You should see** a schedule with `dailyRecurrence: {}` and `retention: 604800s`.

### Step 11: Pick a DR pattern

You now have backups. A **disaster recovery plan** says how you get the whole app running again, in time. There are four common patterns, from cheap and slow to costly and fast:

| Pattern | What runs in the second region | Typical RTO | Typical RPO | Cost |
| --- | --- | --- | --- | --- |
| **Backup and restore** | Nothing. Only backups (snapshots, exports, dual-region buckets) | Hours to a day | Hours (time since the last backup) | Lowest |
| **Pilot light** | Data is copied all the time (a database replica), servers are off | Tens of minutes to hours | Minutes | Low |
| **Warm standby** | A small copy of the whole app, ready to grow | Minutes | Seconds to minutes | Medium |
| **Active-active (multi-region)** | The full app in both regions, both serving users | Near zero | Near zero | Highest |

Pick the cheapest pattern that meets the RTO and RPO your business needs. A plan you never test does not work: **practise the restore**, as you did in steps 4 and 6.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `The resource '.../disks/practicals-data-disk' already exists` | You ran step 3 before | Fine. Go on with the second command of step 3 |
| `Snapshot schedule ... already attached` | You ran the third command of step 3 before | Fine. Go on with step 4 |
| `The placement ... is not supported` or `Invalid location` | The region pair is wrong | Use exactly `--location=ASIA --placement=asia-southeast1,asia-east1` |
| `head: ... No such file` or `FIRST` is empty | Versioning was not on when the file was written | Run step 5 again, then step 6 from the start |
| `Database ID 'practicals-dr' is not available` or `ALREADY_EXISTS` | The name was used recently, or the database exists | If it exists, go on. Otherwise use another name, like `practicals-dr2`, in steps 7 to 10 and in the clean-up |
| `PERMISSION_DENIED` or `does not have storage.buckets.get access` during export | The Firestore service agent cannot write to the bucket | Give it the role: `gcloud storage buckets add-iam-policy-binding "gs://$EXPORT_BUCKET" --member="serviceAccount:service-$(gcloud projects describe "$PROJECT_ID" --format="value(projectNumber)")@gcp-sa-firestore.iam.gserviceaccount.com" --role=roles/storage.admin`, then run the export again |
| `curl` prints nothing in step 8 | The token or the database name is wrong | Run `gcloud firestore databases list` and check that `practicals-dr` is there, then try again |

## Check

```bash
bash labs/23-backup-and-dr/check.sh
```

**You should see:** `PASS: practicals-data-disk has a daily snapshot schedule, a restored disk exists, the dual-region bucket keeps versions, and practicals-dr has PITR, an export and a backup schedule`

## Clean up

The script deletes the Firestore database and its backups, both buckets (with every version), the snapshots (including any the schedule took), both disks and the schedule.

```bash
bash labs/23-backup-and-dr/cleanup.sh
```

**You should see:** `Deleted the lab 23 disks, snapshots, schedule, buckets and Firestore database`

## New words

- **RPO (recovery point objective):** how much data, in time, you can afford to lose.
- **RTO (recovery time objective):** how long you can afford to be down.
- **Snapshot:** a backup of a disk at one moment, stored outside its zone.
- **Snapshot schedule:** a rule that takes snapshots on a timetable and deletes old ones.
- **Dual-region bucket:** a bucket that keeps every file in two regions.
- **Turbo replication:** faster copying between the two regions of a dual-region bucket, for a fee.
- **Point-in-time recovery (PITR):** read or export a database as it was at an earlier moment.
- **Export:** a copy of a whole database written to files in Cloud Storage.
- **Backup schedule:** daily or weekly automatic backups of a Firestore database.
- **Disaster recovery (DR) plan:** how you bring the whole app back after a disaster, and how fast.
- **Backup and restore, pilot light, warm standby, active-active:** the four DR patterns, from cheapest to fastest.

## What you learned

- RTO and RPO decide how much protection you need, and how much it may cost.
- Snapshots, dual-region buckets, versioning, PITR, exports and backup schedules each protect against different failures: a lost zone, a lost region, or a human mistake.
- A backup is only real once you have restored from it.

**Try it yourself:** restore your Firestore backup into a new database once the first daily backup exists (tomorrow). List backups with `gcloud firestore backups list --location="$REGION"`, then run `gcloud firestore databases restore --source-backup=<the backup's name> --destination-database=practicals-restored`. Delete it afterwards with `gcloud firestore databases delete --database=practicals-restored`.
