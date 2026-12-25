# Lab 04: Storage

## What you will build

A private Cloud Storage bucket that nobody on the internet can read, keeps old versions of your files, and deletes old versions by itself after 30 days.

## Before you start

- [ ] Labs 01 to 03 are done.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 40 minutes | Less than USD 0.01. A few small files for one day cost a tiny fraction of a cent. The always-free Cloud Storage amount covers only US regions, so this small use comes from your trial credit. |

## Steps

### Step 1: Set up the shell

```bash
export PROJECT_ID=$(gcloud config get project)
export REGION=asia-southeast1
export BUCKET="practicals-lab04-${PROJECT_ID}"
mkdir -p lab-files
echo "Your bucket will be called: $BUCKET"
```

**You should see:** `Your bucket will be called: practicals-lab04-practicals-1225-a1b2c3`

Bucket names must be unique across all of Google Cloud, in every project. Putting your project ID in the name makes it unique.

### Step 2: Make the bucket

```bash
gcloud storage buckets create "gs://$BUCKET" --location="$REGION" \
  --uniform-bucket-level-access --public-access-prevention \
  --default-storage-class=STANDARD \
  --labels=course=gcp-practicals,lab=04
```

**You should see:** `Creating gs://practicals-lab04-practicals-1225-a1b2c3/...`

What the options mean:

- `--location`: the bucket lives in Singapore. Your files never leave that region unless you copy them.
- `--uniform-bucket-level-access`: access is decided only by IAM on the whole bucket (lab 03), not file by file. Simpler and safer.
- `--public-access-prevention`: the bucket can **never** be made public, even by mistake.
- `--default-storage-class=STANDARD`: the class for files you read often.

### Step 3: Look at the bucket's settings

```bash
gcloud storage buckets describe "gs://$BUCKET" \
  --format="yaml(name, location, public_access_prevention, uniform_bucket_level_access)"
```

**You should see:**

```text
location: ASIA-SOUTHEAST1
name: practicals-lab04-practicals-1225-a1b2c3
public_access_prevention: enforced
uniform_bucket_level_access: true
```

### Step 4: Upload a file

```bash
echo "Hello from version 1" > lab-files/hello.txt
gcloud storage cp lab-files/hello.txt "gs://$BUCKET/hello.txt"
gcloud storage ls -l "gs://$BUCKET/"
```

**You should see:**

```text
Copying file://lab-files/hello.txt to gs://practicals-lab04-practicals-1225-a1b2c3/hello.txt
  Completed files 1/1 | 21.0B/21.0B
        21  2026-12-25T03:10:02Z  gs://practicals-lab04-practicals-1225-a1b2c3/hello.txt
TOTAL: 1 objects, 21 bytes (21 B)
```

### Step 5: Prove the file is private

Every file in Cloud Storage has a web address. Try to open it without signing in:

```bash
# real account only
curl -s -o /dev/null -w "%{http_code}\n" "https://storage.googleapis.com/$BUCKET/hello.txt"
```

**You should see:** `403`. That number means "forbidden". Good: strangers cannot read your file.

### Step 6: Turn on versioning

With **versioning**, Cloud Storage keeps the old copy when you overwrite or delete a file. Each copy has its own **generation** number.

```bash
gcloud storage buckets update "gs://$BUCKET" --versioning
echo "Hello from version 2" > lab-files/hello.txt
gcloud storage cp lab-files/hello.txt "gs://$BUCKET/hello.txt"
gcloud storage ls -a "gs://$BUCKET/hello.txt"
```

**You should see** two lines. The number after `#` is the generation. The older one is first:

```text
gs://practicals-lab04-practicals-1225-a1b2c3/hello.txt#1766632202123456
gs://practicals-lab04-practicals-1225-a1b2c3/hello.txt#1766632530654321
```

Without `-a`, you see only the newest (the **live**) version. The older one is now **noncurrent**.

### Step 7: Get the old version back

Copy the old generation on top of the live file:

```bash
OLD=$(gcloud storage ls -a "gs://$BUCKET/hello.txt" | head -n 1)
echo "Restoring $OLD"
gcloud storage cp "$OLD" "gs://$BUCKET/hello.txt"
gcloud storage cat "gs://$BUCKET/hello.txt"
```

**You should see:** `Hello from version 1`. You just undid a mistake.

### Step 8: Let Cloud Storage delete old versions by itself

Old versions cost money too. A **lifecycle rule** deletes them for you. This rule deletes a noncurrent version 30 days after it stopped being the live one, and always keeps at most three old versions.

```bash
cat > lab-files/lifecycle.json <<'JSON'
{
  "rule": [
    {"action": {"type": "Delete"}, "condition": {"daysSinceNoncurrentTime": 30}},
    {"action": {"type": "Delete"}, "condition": {"numNewerVersions": 3}}
  ]
}
JSON
gcloud storage buckets update "gs://$BUCKET" --lifecycle-file=lab-files/lifecycle.json
gcloud storage buckets describe "gs://$BUCKET" --format="json(lifecycle_config)"
```

**You should see:**

```text
{
  "lifecycle_config": {
    "rule": [
      {
        "action": {
          "type": "Delete"
        },
        "condition": {
          "daysSinceNoncurrentTime": 30
        }
      },
      {
        "action": {
          "type": "Delete"
        },
        "condition": {
          "numNewerVersions": 3
        }
      }
    ]
  }
}
```

Lifecycle rules run about once a day, not at once.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `HTTPError 409: Your previous request to create the named bucket succeeded and you already own it` | You made this bucket before | Fine. Carry on with step 3 |
| `HTTPError 409: The requested bucket name is not available` | Someone else has this name | Change `BUCKET` in step 1, for example add `-2` at the end |
| `HTTPError 404: The specified bucket does not exist` | `$BUCKET` is empty or wrong because Cloud Shell restarted | Run step 1 again |
| `HTTPError 403: ... does not have storage.buckets.create access` | You are using another account, or still impersonating from lab 03 | Run `gcloud config get account`. It must be your own account |
| `ls -a` shows only one line in step 6 | Versioning was off when you copied | Run step 6 again. Only copies made after `--versioning` keep old versions |
| `curl` shows `200` in step 5 | The file is public | Run `gcloud storage buckets update "gs://$BUCKET" --public-access-prevention`, then step 5 again |

## Check

```bash
bash labs/04-storage/check.sh
```

**You should see:** `PASS: bucket practicals-lab04-practicals-1225-a1b2c3 is private, versioned and has a lifecycle rule`

## Clean up

A bucket with versioning must have every version deleted before the bucket can go. `gcloud storage rm --recursive --all-versions` does both.

```bash
bash labs/04-storage/cleanup.sh
```

**You should see:** `Deleted bucket practicals-lab04-practicals-1225-a1b2c3`

New buckets also have **soft delete**: Google keeps deleted files for 7 days so you can get them back. For a few small files this costs nothing worth counting.

## New words

- **Cloud Storage:** Google Cloud's file storage. Files are called **objects** and live in **buckets**.
- **Bucket:** a top-level folder with a name unique across all of Google Cloud.
- **`gs://`:** the start of a Cloud Storage address, like `https://` for web pages.
- **Uniform bucket-level access:** permissions come only from IAM on the bucket, never per file.
- **Public access prevention:** a switch that stops a bucket from ever becoming public.
- **Versioning:** Cloud Storage keeps old copies of a file when you change or delete it.
- **Generation:** the number that names one version of a file.
- **Live and noncurrent:** the newest version is live. Older versions are noncurrent.
- **Lifecycle rule:** an instruction that deletes or moves files after a condition is met.
- **Soft delete:** deleted files are kept for 7 days in case you need them back.

## What you learned

- Buckets are private by default, and public access prevention locks that.
- Versioning lets you undo overwrites and deletes.
- Lifecycle rules stop old data from costing money forever.

**Try it yourself:** delete the live file with `gcloud storage rm "gs://$BUCKET/hello.txt"`, then run `gcloud storage ls -a "gs://$BUCKET/hello.txt"`. The old generations are still there. Bring one back with step 7.
