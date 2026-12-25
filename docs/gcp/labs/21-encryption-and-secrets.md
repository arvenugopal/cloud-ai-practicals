# Lab 21: Encryption and secrets

## What you will build

Your own encryption key in **Cloud KMS**, used to encrypt a file and to protect a bucket (**CMEK**: customer-managed encryption keys). You switch the key off and watch the bucket's files become unreadable, then switch it on again and rotate it. Then a secret in **Secret Manager** with two versions, readable by one service account only.

## Before you start

- [ ] Labs 01 to 04 are done. Lab 03 (service accounts and impersonation) matters most.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | Under USD 0.01. A software key version costs USD 0.06 a month, counted for the time it is active (a few hours cost a fraction of a cent), and the clean-up destroys it. The few encrypt and decrypt calls cost far less than a cent. Secret Manager's first 6 secret versions and 10,000 reads a month are free. |

**One thing is permanent:** Google never deletes a KMS key ring or key, only the key **versions** inside them, so no key can be used after the clean-up. An empty key ring and a key with only destroyed versions cost nothing. This is on purpose, so nobody can reuse a key name to trick you.

## Steps

### Step 1: Set up the shell

```bash
export PROJECT_ID=$(gcloud config get project)
export REGION=asia-southeast1
export KEY="projects/$PROJECT_ID/locations/$REGION/keyRings/practicals-keyring/cryptoKeys/practicals-key"
mkdir -p lab-files
gcloud services enable cloudkms.googleapis.com secretmanager.googleapis.com
echo "Project: $PROJECT_ID  Region: $REGION"
```

**You should see:** `Project: practicals-1225-a1b2c3  Region: asia-southeast1`

### Step 2: Make a key ring and a key

Google already encrypts everything you store, with keys it manages. With **Cloud KMS** you hold your **own** key: you decide who may use it, when it rotates, and you can switch it off. A **key ring** is a folder for keys in one location. A key has **versions**: the **primary** version encrypts new data, older versions still decrypt old data.

```bash
gcloud kms keyrings create practicals-keyring --location="$REGION"
gcloud kms keys create practicals-key --keyring=practicals-keyring --location="$REGION" \
  --purpose=encryption --rotation-period=90d \
  --next-rotation-time="$(date -u -d '+90 days' +%Y-%m-%dT%H:%M:%SZ)" \
  --destroy-scheduled-duration=1d --labels=course=gcp-practicals,lab=21
gcloud kms keys versions list --key=practicals-key --keyring=practicals-keyring --location="$REGION"
```

**You should see** one version:

```text
NAME                                                                                                   STATE
projects/practicals-1225-a1b2c3/locations/asia-southeast1/keyRings/practicals-keyring/cryptoKeys/practicals-key/cryptoKeyVersions/1  ENABLED
```

`--rotation-period=90d` makes a new primary version every 90 days. `--destroy-scheduled-duration=1d` means a destroyed version waits one day (the shortest wait) before it is gone for good, so you can still undo a mistake.

### Step 3: Encrypt and decrypt a file

```bash
echo "Account 12-345 has a credit limit of 5000" > lab-files/plain.txt
gcloud kms encrypt --key=practicals-key --keyring=practicals-keyring --location="$REGION" \
  --plaintext-file=lab-files/plain.txt --ciphertext-file=lab-files/plain.txt.enc
head -c 48 lab-files/plain.txt.enc | base64; echo
gcloud kms decrypt --key=practicals-key --keyring=practicals-keyring --location="$REGION" \
  --ciphertext-file=lab-files/plain.txt.enc --plaintext-file=-
```

**You should see** random-looking characters (the **ciphertext**), then your sentence again. The key itself never leaves Google: you send data to KMS, and KMS sends back the result.

### Step 4: Let Cloud Storage use your key

Cloud Storage encrypts files with your key through its own **service agent**. Give that agent the right to use the key:

```bash
gcloud storage service-agent --project="$PROJECT_ID" --authorize-cmek="$KEY"
```

**You should see:** `Authorized project practicals-1225-a1b2c3 to encrypt and decrypt with key: projects/.../practicals-key`

### Step 5: Make a bucket that uses your key

```bash
export BUCKET="practicals-cmek-$PROJECT_ID"
gcloud storage buckets create "gs://$BUCKET" --location="$REGION" \
  --uniform-bucket-level-access --public-access-prevention --default-encryption-key="$KEY"
gcloud storage buckets update "gs://$BUCKET" --update-labels=course=gcp-practicals,lab=21
echo "secret report" > lab-files/report.txt
gcloud storage cp lab-files/report.txt "gs://$BUCKET/report.txt"
gcloud storage objects describe "gs://$BUCKET/report.txt" --format="value(kms_key)"
```

**You should see** the key's full name ending in `cryptoKeyVersions/1`: the file is encrypted with version 1 of **your** key.

### Step 6: Switch the key off, and the data is locked

Disabling a key version is a big red button: every file it protects becomes unreadable at once, for everyone, until you switch it back on.

```bash
gcloud kms keys versions disable 1 --key=practicals-key --keyring=practicals-keyring --location="$REGION"
sleep 20
gcloud storage cat "gs://$BUCKET/report.txt" || echo "Locked: the key version is disabled"
```

**You should see** an error that names the key version, and then `Locked: the key version is disabled`. If you still see `secret report`, the change has not reached every server yet: wait one minute and run the last command again.

Switch it on again:

```bash
gcloud kms keys versions enable 1 --key=practicals-key --keyring=practicals-keyring --location="$REGION"
sleep 20
gcloud storage cat "gs://$BUCKET/report.txt"
```

**You should see:** `secret report`. Destroying the version instead of disabling it would lock the data **forever**. That is called **crypto-shredding**: a fast way to make data unreadable without finding every copy.

### Step 7: Rotate the key

Make a new primary version, as automatic rotation does every 90 days:

```bash
gcloud kms keys versions create --key=practicals-key --keyring=practicals-keyring \
  --location="$REGION" --primary
echo "new report" > lab-files/report2.txt
gcloud storage cp lab-files/report2.txt "gs://$BUCKET/report2.txt"
gcloud storage objects describe "gs://$BUCKET/report.txt" --format="value(kms_key)"
gcloud storage objects describe "gs://$BUCKET/report2.txt" --format="value(kms_key)"
```

**You should see** `report.txt` still on `cryptoKeyVersions/1`, and `report2.txt` on `cryptoKeyVersions/2`. Rotation does not re-encrypt old data. Old versions must stay enabled for as long as old data uses them.

### Step 8: Make a secret with two versions

Passwords, API keys and other **secrets** never belong in code or in files. **Secret Manager** keeps them encrypted, with versions, and with IAM on each secret. These values are made up for the lab.

```bash
gcloud secrets create practicals-demo-secret --replication-policy=user-managed \
  --locations="$REGION" --labels=course=gcp-practicals,lab=21
printf 'demo-value-1' | gcloud secrets versions add practicals-demo-secret --data-file=-
printf 'demo-value-2' | gcloud secrets versions add practicals-demo-secret --data-file=-
gcloud secrets versions list practicals-demo-secret
```

**You should see:**

```text
Created secret [practicals-demo-secret].
Created version [1] of the secret [practicals-demo-secret].
Created version [2] of the secret [practicals-demo-secret].
NAME  STATE    CREATED              DESTROYED
2     enabled  2026-12-25T10:20:00  -
1     enabled  2026-12-25T10:19:58  -
```

`--replication-policy=user-managed --locations=asia-southeast1` keeps the secret in Singapore only. `--data-file=-` reads the value from the pipe, so it never shows in your shell history as an argument.

### Step 9: Read versions, and retire the old one

```bash
gcloud secrets versions access latest --secret=practicals-demo-secret; echo
gcloud secrets versions access 1 --secret=practicals-demo-secret; echo
gcloud secrets versions disable 1 --secret=practicals-demo-secret
gcloud secrets versions access 1 --secret=practicals-demo-secret || echo "Version 1 is disabled"
```

**You should see** `demo-value-2`, `demo-value-1`, `Disabled version [1]`, then an error and `Version 1 is disabled`. Apps that ask for `latest` move to a new value by themselves. This is how you change a password safely: add a new version, move the apps, then disable the old version.

### Step 10: Let one service account read this one secret

Least privilege again (lab 03): the app's service account may read **this** secret, and nothing else.

```bash
gcloud iam service-accounts create practicals-secret-reader \
  --display-name="gcp-practicals lab 21: reads one secret"
export SA_EMAIL="practicals-secret-reader@${PROJECT_ID}.iam.gserviceaccount.com"
gcloud secrets add-iam-policy-binding practicals-demo-secret \
  --member="serviceAccount:$SA_EMAIL" --role="roles/secretmanager.secretAccessor" --format=none
gcloud iam service-accounts add-iam-policy-binding "$SA_EMAIL" \
  --member="user:$(gcloud config get account)" --role="roles/iam.serviceAccountTokenCreator" --format=none
```

**You should see:** `Created service account [practicals-secret-reader].` and two `Updated IAM policy` lines.

Wait two minutes for the roles to reach every server, then act as the service account:

```bash
# real account only
gcloud secrets versions access latest --secret=practicals-demo-secret \
  --impersonate-service-account="$SA_EMAIL"; echo
gcloud secrets list --impersonate-service-account="$SA_EMAIL" || echo "Not allowed to list secrets"
```

**You should see** `demo-value-2` (it may read this secret), then `PERMISSION_DENIED` and `Not allowed to list secrets` (it may not even see which other secrets exist).

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `ALREADY_EXISTS: KeyRing ... already exists` | You ran step 2 before (or did this lab before) | Fine. Key rings are never deleted. Run the second and third commands of step 2 |
| `ALREADY_EXISTS: CryptoKey ... already exists` | You did this lab before | Fine. The clean-up destroyed the old versions. Make a new primary version with the first command of step 7 |
| `Permission 'cloudkms.cryptoKeyVersions.useToEncrypt' denied` in step 5 | Step 4 was skipped, or has not reached every server yet | Run step 4, wait one minute, try again |
| `The key ... is not enabled` or `... is destroyed` | The key version is disabled or destroyed | Run `gcloud kms keys versions list --key=practicals-key --keyring=practicals-keyring --location="$REGION"`, and enable a disabled version as in step 6 |
| `date: invalid date` | You are not on Linux (for example a Mac) | Use Cloud Shell, or replace the date with one 90 days ahead, like `2027-03-25T00:00:00Z` |
| `NOT_FOUND: Secret [...] not found or has no versions` | Step 8 was skipped or failed | Run step 8 again |
| `Permission 'iam.serviceAccounts.getAccessToken' denied` | The Token Creator role has not reached every server yet | Wait two minutes and try again |

## Check

```bash
bash labs/21-encryption-and-secrets/check.sh
```

**You should see:** `PASS: practicals-key has 2 versions (primary 2), the bucket uses it, and practicals-demo-secret has 2 versions readable by practicals-secret-reader`

## Clean up

The script deletes the bucket, the secret and the service account, and destroys every version of the key (after one day they are gone for good). The key ring and the key name stay, as explained at the top, and cost nothing.

```bash
bash labs/21-encryption-and-secrets/cleanup.sh
```

**You should see:** `Deleted the lab 21 bucket, secret and service account, and scheduled every key version for destruction`

## New words

- **Encryption:** turning data into unreadable ciphertext that only the right key can turn back.
- **Cloud KMS (Key Management Service):** Google's service that keeps your encryption keys and uses them for you.
- **Key ring:** a folder of keys in one location. It is never deleted.
- **Key version:** one version of a key. The **primary** version encrypts new data.
- **Rotation:** making a new primary version on a schedule.
- **CMEK (customer-managed encryption key):** a Google service encrypts your data with your own KMS key.
- **Disable and destroy:** switch a key version off for now, or delete it for good.
- **Crypto-shredding:** making data unreadable by destroying its key.
- **Secret:** a password, API key or similar value that must stay private.
- **Secret Manager:** Google's store for secrets, with versions and IAM.
- **Secret version:** one value of a secret. `latest` is the newest enabled one.

## What you learned

- With your own KMS key you control who can read data, and can lock it instantly by disabling the key.
- Rotation adds versions. Old data stays on old versions, so keep them enabled until that data is gone.
- Secrets live in Secret Manager, with versions for safe changes and IAM on each secret.

**Try it yourself:** look at who may use your key with `gcloud kms keys get-iam-policy practicals-key --keyring=practicals-keyring --location="$REGION"`. You should see the Cloud Storage service agent from step 4 with the role `roles/cloudkms.cryptoKeyEncrypterDecrypter`.
