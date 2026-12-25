# Lab 04: Storage

## What you will build

A private S3 bucket that keeps old versions of your files, cleans up old versions by itself, and can share one file safely for a few minutes.

## Before you start

- [ ] Labs 01 to 03 are done.
- [ ] You are signed in as your admin user (not root), in CloudShell, in `~/aws-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0. A few small files are well inside the free credits. |

## Steps

### Step 1: Set up the shell

```bash
export AWS_REGION=ap-southeast-1
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export BUCKET="practicals-${ACCOUNT_ID}-lab04"
mkdir -p lab-files
echo "Your bucket will be called: $BUCKET"
```

**You should see:** `Your bucket will be called: practicals-123456789012-lab04`

Bucket names must be unique across all of AWS, in every account. Putting your account number in the name makes it unique.

### Step 2: Make the bucket

```bash
aws s3api create-bucket --bucket "$BUCKET" \
  --create-bucket-configuration LocationConstraint=ap-southeast-1
```

**You should see:**

```text
{
    "Location": "http://practicals-123456789012-lab04.s3.amazonaws.com/"
}
```

### Step 3: Make sure nobody on the internet can read it

New buckets are already private, but we set it on purpose so you know where the switch is.

```bash
aws s3api put-public-access-block --bucket "$BUCKET" \
  --public-access-block-configuration \
  BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aws s3api put-bucket-tagging --bucket "$BUCKET" \
  --tagging 'TagSet=[{Key=Project,Value=aws-practicals},{Key=Lab,Value=04}]'
```

**You should see:** nothing. No output means it worked.

### Step 4: Upload a file

```bash
echo "Hello from version 1" > lab-files/hello.txt
aws s3 cp lab-files/hello.txt "s3://$BUCKET/hello.txt"
aws s3 ls "s3://$BUCKET/"
```

**You should see:**

```text
upload: lab-files/hello.txt to s3://practicals-123456789012-lab04/hello.txt
2026-12-26 10:15:02         21 hello.txt
```

### Step 5: Prove the file is private

Every S3 file has a web address. Try to open it without signing in:

```bash
# real account only
curl -s -o /dev/null -w "%{http_code}\n" "https://$BUCKET.s3.ap-southeast-1.amazonaws.com/hello.txt"
```

**You should see:** `403`. That number means "forbidden". Good: strangers cannot read your file.

### Step 6: Turn on versioning

With versioning, S3 keeps the old copy when you overwrite or delete a file.

```bash
aws s3api put-bucket-versioning --bucket "$BUCKET" \
  --versioning-configuration Status=Enabled
echo "Hello from version 2" > lab-files/hello.txt
aws s3 cp lab-files/hello.txt "s3://$BUCKET/hello.txt"
aws s3api list-object-versions --bucket "$BUCKET" --prefix hello.txt \
  --query "Versions[].{Version:VersionId,Latest:IsLatest,Size:Size}" --output table
```

**You should see** two versions. The one with `Latest` set to `True` is version 2:

```text
-------------------------------------------------------------
|                     ListObjectVersions                    |
+---------+--------+----------------------------------------+
| Latest  | Size   | Version                                |
+---------+--------+----------------------------------------+
|  True   |  21    |  3HL4kqtJlcpXroDTDmJ+rmSpXd3dIbrHY     |
|  False  |  21    |  null                                  |
+---------+--------+----------------------------------------+
```

The first upload shows `null` because versioning was off when you made it.

### Step 7: Get the old version back

```bash
OLD=$(aws s3api list-object-versions --bucket "$BUCKET" --prefix hello.txt \
  --query "Versions[?IsLatest==\`false\`] | [0].VersionId" --output text)
aws s3api copy-object --bucket "$BUCKET" --key hello.txt \
  --copy-source "$BUCKET/hello.txt?versionId=$OLD" > /dev/null
aws s3 cp "s3://$BUCKET/hello.txt" -
```

**You should see:** `Hello from version 1`. You just undid a mistake.

### Step 8: Let S3 delete old versions by itself

Old versions cost money too. A lifecycle rule deletes them after 30 days.

```bash
cat > lab-files/lifecycle.json <<'JSON'
{
  "Rules": [{
    "ID": "delete-old-versions",
    "Status": "Enabled",
    "Filter": {"Prefix": ""},
    "NoncurrentVersionExpiration": {"NoncurrentDays": 30},
    "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 7}
  }]
}
JSON
aws s3api put-bucket-lifecycle-configuration --bucket "$BUCKET" \
  --lifecycle-configuration file://lab-files/lifecycle.json
aws s3api get-bucket-lifecycle-configuration --bucket "$BUCKET" --query "Rules[].ID" --output text
```

**You should see:** `delete-old-versions`

### Step 9: Share one file for five minutes

A pre-signed link lets one person download one file for a short time, while the bucket stays private.

```bash
LINK=$(aws s3 presign "s3://$BUCKET/hello.txt" --expires-in 300)
echo "$LINK" | cut -c1-90
```

**You should see** a long web address that starts with `https://practicals-...`.

```bash
# real account only
curl -s "$LINK"
```

**You should see:** `Hello from version 1`. After 5 minutes the same link returns an error.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `BucketAlreadyOwnedByYou` | You made this bucket before | Fine. Carry on with step 3 |
| `BucketAlreadyExists` | Someone else has this name | Change `BUCKET` in step 1, for example add `-2` at the end |
| `IllegalLocationConstraintException` | The region in the command and in your shell differ | Run step 1 again, so `AWS_REGION` is `ap-southeast-1` |
| `NoSuchBucket` | `$BUCKET` is empty because you opened a new shell | Run step 1 again |
| `curl` returns `200` in step 5 | The file is public | Run step 3 again, then check again |

## Check

```bash
bash labs/04-storage/check.sh
```

**You should see:** `PASS: bucket practicals-123456789012-lab04 is private, versioned and has a lifecycle rule`

## Clean up

A bucket with versioning must have every version deleted before the bucket itself can go. The script does both.

```bash
bash labs/04-storage/cleanup.sh
```

**You should see:** `Deleted bucket practicals-123456789012-lab04`

## New words

- **S3 (Simple Storage Service):** AWS file storage. Files are called objects and live in buckets.
- **Bucket:** a top-level folder in S3 with a name unique across all of AWS.
- **Block Public Access:** four switches that stop a bucket from ever becoming public.
- **Versioning:** S3 keeps every old copy of a file.
- **Lifecycle rule:** an instruction that moves or deletes files after a number of days.
- **Pre-signed URL:** a link that works for one file, for a short time.

## What you learned

- Buckets are private unless you make them public, and you can lock that.
- Versioning lets you undo overwrites and deletes.
- Lifecycle rules stop old data from costing money forever.

**Try it yourself:** delete `hello.txt` with `aws s3 rm`, then list the versions. You will see a **delete marker**. Remove the marker to bring the file back.
