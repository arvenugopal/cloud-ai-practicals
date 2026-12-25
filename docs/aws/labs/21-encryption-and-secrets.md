# Lab 21: Encryption and secrets

## What you will build

Your own encryption key in **AWS KMS**, with automatic rotation and a **key policy** that lets data be decrypted only through AWS services. You use it to encrypt an S3 bucket by default (**SSE-KMS**), a **Secrets Manager** secret and a **Parameter Store** `SecureString`, and you see what happens to the data when the key is turned off.

```text
                        customer managed key  alias/practicals-key  (rotates every year)
                         |            |                     |
   S3 bucket (SSE-KMS, bucket key)   Secrets Manager secret   Parameter Store SecureString
   practicals-kms-<account>          practicals/app/db        /practicals/app/api-key
```

## Before you start

- [ ] Labs 01 to 04 are done. Lab 03 explained policies; lab 04 made buckets.
- [ ] You are in CloudShell as your admin user, in `~/aws-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | Under USD 0.25. The key costs USD 1 a month, counted by the hour, until it is deleted; the clean-up schedules it for deletion after 7 days, the shortest wait AWS allows. The first 20,000 KMS requests a month are free. A secret costs USD 0.40 a month, counted by the hour, and new secrets get a 30-day free trial. Standard Parameter Store parameters are free. |

Prices are from the [KMS pricing page](https://aws.amazon.com/kms/pricing/), the [Secrets Manager pricing page](https://aws.amazon.com/secrets-manager/pricing/) and the [Systems Manager pricing page](https://aws.amazon.com/systems-manager/pricing/), checked in December 2026. This lab has no optional paid part.

## Why this matters

Almost every security review asks: is data **encrypted at rest**, who controls the **keys**, and where are the **passwords** kept? On AWS the answers are KMS and Secrets Manager:

| Key type | Who manages it | Key policy you can change | Cost |
| --- | --- | --- | --- |
| AWS owned key | AWS, shared across customers | No (you never see it) | Free |
| AWS managed key (`aws/s3`, `aws/rds`, ...) | AWS, in your account | No | Free to store |
| **Customer managed key** (this lab) | You | Yes: who may use it, rotation, disabling, deletion | USD 1 a month |

With a customer managed key you decide who can decrypt, you can switch it off in an emergency, and CloudTrail records every use.

## Steps

### Step 1: Set up the shell

```bash
export AWS_REGION=ap-southeast-1
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
BUCKET="practicals-kms-${ACCOUNT_ID}"
mkdir -p lab-files
echo "Bucket will be: $BUCKET"
```

**You should see:** `Bucket will be: practicals-kms-123456789012`

### Step 2: Make a key, give it a name, turn on rotation

```bash
KEY_ID=$(aws kms create-key --description "practicals lab 21" \
  --tags TagKey=Project,TagValue=aws-practicals TagKey=Lab,TagValue=21 \
  --query KeyMetadata.KeyId --output text)
aws kms create-alias --alias-name alias/practicals-key --target-key-id "$KEY_ID"
aws kms enable-key-rotation --key-id "$KEY_ID" --rotation-period-in-days 365
aws kms describe-key --key-id alias/practicals-key \
  --query "KeyMetadata.[KeyId,KeySpec,KeyUsage,KeyState]" --output text
aws kms get-key-rotation-status --key-id "$KEY_ID" --query KeyRotationEnabled --output text
```

**You should see:** `0a1b2c3d-...  SYMMETRIC_DEFAULT  ENCRYPT_DECRYPT  Enabled`, then `True`

- An **alias** is a friendly name. Programs can use `alias/practicals-key` instead of the ID.
- **Rotation** makes new key material every year. Old data still decrypts, because KMS keeps the old material; new data uses the new one. Nothing else changes.

### Step 3: Encrypt and decrypt something yourself

```bash
echo -n "card ending 4242" > lab-files/secret.txt
aws kms encrypt --key-id alias/practicals-key --plaintext fileb://lab-files/secret.txt \
  --query CiphertextBlob --output text | base64 -d > lab-files/secret.enc
echo "Encrypted file: $(wc -c < lab-files/secret.enc) bytes"
aws kms decrypt --ciphertext-blob fileb://lab-files/secret.enc --query Plaintext --output text | base64 -d; echo
```

**You should see:** `Encrypted file: 1xx bytes`, then `card ending 4242`

You did not have to say which key to decrypt with: the encrypted blob names its key. KMS encrypts at most 4 KB directly. For bigger data, services use **envelope encryption**: KMS makes a **data key**, the data is encrypted with the data key, and only the small data key is encrypted with your KMS key.

### Step 4: Make a bucket that encrypts everything with your key

```bash
aws s3api create-bucket --bucket "$BUCKET" --create-bucket-configuration LocationConstraint="$AWS_REGION" > /dev/null
aws s3api put-public-access-block --bucket "$BUCKET" --public-access-block-configuration \
  BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aws s3api put-bucket-tagging --bucket "$BUCKET" \
  --tagging 'TagSet=[{Key=Project,Value=aws-practicals},{Key=Lab,Value=21}]'
cat > lab-files/bucket-encryption.json <<JSON
{"Rules": [{"ApplyServerSideEncryptionByDefault": {"SSEAlgorithm": "aws:kms", "KMSMasterKeyID": "${KEY_ID}"},
            "BucketKeyEnabled": true}]}
JSON
aws s3api put-bucket-encryption --bucket "$BUCKET" --server-side-encryption-configuration file://lab-files/bucket-encryption.json
echo "Quarterly numbers" > lab-files/report.txt
aws s3 cp lab-files/report.txt "s3://$BUCKET/report.txt" > /dev/null
aws s3api head-object --bucket "$BUCKET" --key report.txt \
  --query "[ServerSideEncryption,SSEKMSKeyId,BucketKeyEnabled]" --output text
```

**You should see:** `aws:kms  arn:aws:kms:ap-southeast-1:123456789012:key/0a1b2c3d-...  True`

- **SSE-KMS:** S3 encrypts each file with a data key protected by your key. Reading the file needs permission on the bucket **and** on the key.
- **Bucket key:** S3 asks KMS for a data key once in a while for the whole bucket, instead of once per file. That cuts KMS requests, and their cost, by up to 99 %.

### Step 5: Allow decrypting only through AWS services

A **key policy** is the first gate for every key: if the key policy does not allow something, no IAM policy can. This one keeps the usual first statement (the account manages the key with IAM policies) and adds a **Deny**: nobody may decrypt with this key **directly**; only S3, Secrets Manager and Parameter Store may, on your behalf.

```bash
cat > lab-files/key-policy.json <<JSON
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "EnableIAMPolicies",
      "Effect": "Allow",
      "Principal": {"AWS": "arn:aws:iam::${ACCOUNT_ID}:root"},
      "Action": "kms:*",
      "Resource": "*"
    },
    {
      "Sid": "DecryptOnlyThroughServices",
      "Effect": "Deny",
      "Principal": {"AWS": "*"},
      "Action": "kms:Decrypt",
      "Resource": "*",
      "Condition": {"StringNotEquals": {"kms:ViaService": [
        "s3.${AWS_REGION}.amazonaws.com",
        "secretsmanager.${AWS_REGION}.amazonaws.com",
        "ssm.${AWS_REGION}.amazonaws.com"
      ]}}
    }
  ]
}
JSON
aws kms put-key-policy --key-id "$KEY_ID" --policy-name default --policy file://lab-files/key-policy.json
aws kms get-key-policy --key-id "$KEY_ID" --policy-name default --query Policy --output text | grep -o '"Sid": *"[A-Za-z]*"'
```

**You should see:** `"Sid": "EnableIAMPolicies"` and `"Sid": "DecryptOnlyThroughServices"`

Now try both ways:

```bash
# real account only
aws kms decrypt --ciphertext-blob fileb://lab-files/secret.enc --query Plaintext --output text
aws s3 cp "s3://$BUCKET/report.txt" -
```

**You should see** `An error occurred (AccessDeniedException) when calling the Decrypt operation: ... with an explicit deny in a resource-based policy`, then `Quarterly numbers`. You are an admin, but the key itself says no to direct decryption, while S3 still works. That is the power of key policies.

### Step 6: Switch the key off, and see the data go dark

```bash
# real account only
aws kms disable-key --key-id "$KEY_ID"
aws s3 cp "s3://$BUCKET/report.txt" - || echo "The file is unreadable while the key is disabled"
aws kms enable-key --key-id "$KEY_ID"
aws s3 cp "s3://$BUCKET/report.txt" -
```

**You should see** an error ending in `KMS.DisabledException` (or `is disabled`), `The file is unreadable while the key is disabled`, then `Quarterly numbers` again after you enable it. Disabling a key is an emergency brake for all the data it protects. **Deleting** a key makes that data unreadable for ever, which is why AWS makes you wait 7 to 30 days.

### Step 7: Keep a password in Secrets Manager

```bash
cat > lab-files/db-secret.json <<'JSON'
{"username": "app", "password": "Change-me-1", "host": "practicals-db.example.internal"}
JSON
SECRET_ARN=$(aws secretsmanager create-secret --name practicals/app/db \
  --description "practicals lab 21: database login for the app" \
  --secret-string file://lab-files/db-secret.json --kms-key-id alias/practicals-key \
  --tags Key=Project,Value=aws-practicals Key=Lab,Value=21 --query ARN --output text)
NEW_PASSWORD=$(aws secretsmanager get-random-password --password-length 24 --exclude-punctuation \
  --query RandomPassword --output text)
printf '{"username": "app", "password": "%s", "host": "practicals-db.example.internal"}' "$NEW_PASSWORD" \
  > lab-files/db-secret.json
aws secretsmanager put-secret-value --secret-id practicals/app/db --secret-string file://lab-files/db-secret.json \
  --query VersionStages --output text
rm -f lab-files/db-secret.json
aws secretsmanager list-secret-version-ids --secret-id practicals/app/db \
  --query "Versions[].VersionStages[]" --output text
aws secretsmanager get-secret-value --secret-id practicals/app/db --query SecretString --output text | cut -c1-30
```

**You should see:** `AWSCURRENT`, then `AWSCURRENT  AWSPREVIOUS` (in either order), then the first part of the new secret: `{"username": "app", "password"`

- An app asks for `practicals/app/db` when it starts; nobody puts the password in code or in a file.
- Every change makes a new **version**. `AWSCURRENT` is the one apps get; `AWSPREVIOUS` is kept so you can go back.
- **Rotation** changes the password on a schedule, in the secret **and** in the database, with a Lambda function. For RDS, Secrets Manager does it for you (lab 14's `--manage-master-user-password` turned it on, every 7 days). For other systems you write the function, or use one of AWS's templates.

### Step 8: Keep settings in Parameter Store

```bash
aws ssm put-parameter --name /practicals/app/api-key --type SecureString --value "demo-api-key-12345" \
  --key-id alias/practicals-key --tags Key=Project,Value=aws-practicals Key=Lab,Value=21 \
  --query Version --output text
aws ssm put-parameter --name /practicals/app/colour --type String --value "teal" \
  --query Version --output text
aws ssm get-parameter --name /practicals/app/api-key --query Parameter.Value --output text | cut -c1-40
aws ssm get-parameter --name /practicals/app/api-key --with-decryption --query Parameter.Value --output text
aws ssm get-parameters-by-path --path /practicals/app --query "Parameters[].[Name,Type]" --output text
```

**You should see** `1`, `1`, the start of a long encrypted value (`AQICAHi...`), then `demo-api-key-12345`, then both parameter names with `SecureString` and `String`.

| | Secrets Manager | Parameter Store |
| --- | --- | --- |
| For | Passwords and keys that must rotate | Settings, and secrets that do not rotate |
| Rotation | Built in, with Lambda; automatic for RDS | None |
| Cost | USD 0.40 a secret a month | Standard parameters free |
| Encrypted | Always, with KMS | `SecureString` only, with KMS |
| Cross-account sharing, replication to other regions | Yes | No |

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `AlreadyExistsException` ... `alias/practicals-key` | The alias exists from an earlier try | Run the clean-up, then start again |
| `InvalidCiphertextException` | The encrypted file was changed, or is not KMS output | Run step 3 again |
| `MalformedPolicyDocumentException` ... `The new key policy will not allow you to update the key policy in the future` | The policy would lock everyone out of the key | Keep the `EnableIAMPolicies` statement exactly as in step 5 |
| `AccessDeniedException` on `kms:Decrypt` after step 5 | The Deny did its job for direct decryption | Expected. Use S3, Secrets Manager or Parameter Store, which still work |
| `ResourceExistsException` ... `practicals/app/db` ... `already scheduled for deletion` | A deleted secret waits up to 30 days | The clean-up deletes it at once; run the clean-up, then step 7 |
| `ParameterAlreadyExists` | You made the parameter before | Add `--overwrite` to the command |

## Check

```bash
bash labs/21-encryption-and-secrets/check.sh
```

**You should see:** `PASS: alias/practicals-key rotates, encrypts practicals-kms-123456789012, the secret practicals/app/db and the parameter /practicals/app/api-key`

## Clean up

```bash
bash labs/21-encryption-and-secrets/cleanup.sh
```

**You should see:** `Deleted the lab 21 bucket, secret and parameters; the key is scheduled for deletion in 7 days`

## New words

- **Encryption at rest:** data stored in encrypted form, on disks, in buckets, in backups.
- **KMS (Key Management Service):** AWS's service for encryption keys that never leave it unencrypted.
- **Customer managed key:** a KMS key you make, control and pay for.
- **Alias:** a friendly name for a key.
- **Key rotation:** new key material on a schedule; old data still decrypts.
- **Key policy:** the policy on a key itself. It is the first gate; IAM policies count only if it allows them.
- **`kms:ViaService`:** a condition that is true only when an AWS service calls KMS for you.
- **Envelope encryption and data key:** encrypt data with a data key; protect the data key with the KMS key.
- **SSE-KMS and bucket key:** S3 encryption with a KMS key; a bucket-level data key that saves KMS calls.
- **Secrets Manager:** stores secrets with versions and rotation.
- **Parameter Store and SecureString:** stores settings; `SecureString` parameters are encrypted with KMS.

## What you learned

- A customer managed key lets you decide who can decrypt, turn data off in an emergency, and see every use.
- Key policies can say no even to admins, for example to allow decryption only through AWS services.
- Passwords live in Secrets Manager, with rotation; settings in Parameter Store.

**Try it yourself:** run `aws cloudtrail lookup-events --lookup-attributes AttributeKey=EventSource,AttributeValue=kms.amazonaws.com --max-results 5 --query "Events[].[EventName,Username]" --output table` and find your own `Decrypt` calls, the allowed ones and the denied one.
