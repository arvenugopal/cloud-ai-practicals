# Lab 23: Shared files, backup and disaster recovery

## What you will build

1. An **EFS** file system that servers in two availability zones share, with a **mount target** in each AZ. Two servers mount it, one writes a file and the other reads it.
2. Backups of a DynamoDB table three ways: **point-in-time recovery**, an **on-demand backup**, and an **AWS Backup** plan with a vault, plus a **restore** from each.
3. A plan for **disaster recovery** (DR): the four standard strategies, with their **RTO** and **RPO**.

```text
            EFS practicals-efs (regional, encrypted)
            /                          \
 mount target 1a                   mount target 1b
      |                                   |
 server A writes hello.txt         server B reads hello.txt

 DynamoDB practicals-dr-orders --PITR--> restore to any second of the last 7 days
                               --backup--> practicals-dr-orders-b1 --restore--> new table
                               --AWS Backup plan (daily, keep 7 days)--> vault practicals-vault
```

## Before you start

- [ ] Labs 01 to 07 are done. Lab 06 made a server and used Session Manager; lab 07 made a DynamoDB table.
- [ ] You are in CloudShell as your admin user, in `~/aws-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | About USD 0.04 an hour while the two servers run, taken from your Free plan credits (each `t3.micro` USD 0.0132 an hour plus USD 0.005 for its public IPv4 address). EFS Standard storage costs USD 0.36 per GB a month and the file here is a few bytes. DynamoDB backups cost USD 0.114 per GB a month, PITR USD 0.228 per GB a month and restores USD 0.171 per GB: for this tiny table, far less than one cent. |

Prices are from the [EFS](https://aws.amazon.com/efs/pricing/), [DynamoDB](https://aws.amazon.com/dynamodb/pricing/on-demand/) and [AWS Backup](https://aws.amazon.com/backup/pricing/) pricing pages, checked in December 2026. This lab has no optional paid part.

## Why this matters

**Shared files:** EBS disks (lab 06) belong to one server in one AZ. When many servers in many AZs need the same files (uploads, shared content, home folders), you use **EFS**, a managed NFS file system that grows and shrinks by itself.

**Backups and DR:** every architecture review asks two questions. How much data may we lose? That is the **RPO** (recovery point objective). How long may we be down? That is the **RTO** (recovery time objective). The answers decide the backup schedule and the DR strategy, and the cost.

## Steps

### Step 1: Set up the shell

```bash
export AWS_REGION=ap-southeast-1
TAGS='{Key=Project,Value=aws-practicals},{Key=Lab,Value=23}'
mkdir -p lab-files
VPC_ID=$(aws ec2 describe-vpcs --filters Name=is-default,Values=true --query "Vpcs[0].VpcId" --output text)
SUBNET_A=$(aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VPC_ID" Name=availability-zone,Values=ap-southeast-1a \
  Name=default-for-az,Values=true --query "Subnets[0].SubnetId" --output text)
SUBNET_B=$(aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VPC_ID" Name=availability-zone,Values=ap-southeast-1b \
  Name=default-for-az,Values=true --query "Subnets[0].SubnetId" --output text)
echo "VPC: $VPC_ID  Subnets: $SUBNET_A (1a) $SUBNET_B (1b)"
```

**You should see:** `VPC: vpc-0123...  Subnets: subnet-0aaa... (1a) subnet-0bbb... (1b)`

### Step 2: Make two firewalls

NFS uses port 2049. The file system's firewall lets in only servers that wear the client firewall.

```bash
CLIENT_SG=$(aws ec2 create-security-group --group-name practicals-efs-client \
  --description "Servers that may mount the practicals file system" --vpc-id "$VPC_ID" \
  --tag-specifications "ResourceType=security-group,Tags=[$TAGS]" --query GroupId --output text)
EFS_SG=$(aws ec2 create-security-group --group-name practicals-efs \
  --description "The practicals file system" --vpc-id "$VPC_ID" \
  --tag-specifications "ResourceType=security-group,Tags=[$TAGS]" --query GroupId --output text)
aws ec2 authorize-security-group-ingress --group-id "$EFS_SG" --protocol tcp --port 2049 \
  --source-group "$CLIENT_SG" > /dev/null
echo "Client firewall: $CLIENT_SG  File system firewall: $EFS_SG"
```

**You should see:** `Client firewall: sg-0123...  File system firewall: sg-0456...`

### Step 3: Make the file system

```bash
FS_ID=$(aws efs create-file-system --creation-token "practicals-efs-$(date +%s)" \
  --performance-mode generalPurpose --throughput-mode elastic --encrypted \
  --tags Key=Name,Value=practicals-efs Key=Project,Value=aws-practicals Key=Lab,Value=23 \
  --query FileSystemId --output text)
for _ in $(seq 1 30); do
  state=$(aws efs describe-file-systems --file-system-id "$FS_ID" --query "FileSystems[0].LifeCycleState" --output text)
  [[ "$state" == available ]] && break
  sleep 5
done
aws efs put-lifecycle-configuration --file-system-id "$FS_ID" \
  --lifecycle-policies TransitionToIA=AFTER_30_DAYS TransitionToPrimaryStorageClass=AFTER_1_ACCESS > /dev/null
echo "File system $FS_ID is $state"
```

**You should see:** `File system fs-0abc... is available`

- **Regional** (the default): the files are stored in several AZs, so the file system survives an AZ failure. **One Zone** is about half the price, in one AZ.
- **Elastic throughput:** you pay for what you read and write, and it scales by itself.
- **Lifecycle:** files not read for 30 days move to **Infrequent Access**, which costs about a thirteenth as much; reading one moves it back.

### Step 4: Add a mount target in each AZ

A **mount target** is the file system's network address in one AZ. Servers mount the one in their own AZ.

```bash
for subnet in "$SUBNET_A" "$SUBNET_B"; do
  aws efs create-mount-target --file-system-id "$FS_ID" --subnet-id "$subnet" --security-groups "$EFS_SG" \
    --query "[MountTargetId,AvailabilityZoneName,IpAddress]" --output text
done
```

**You should see** two lines: `fsmt-0aaa...  ap-southeast-1a  172.31.x.x` and `fsmt-0bbb...  ap-southeast-1b  172.31.y.y`. They take about a minute to become `available`.

### Step 5: Mount it on two servers, write on one, read on the other

Both servers get a role for Session Manager, so you can run commands on them without SSH. Server A writes a file at start-up.

```bash
# real account only
cat > lab-files/ec2-trust.json <<'JSON'
{"Version": "2012-10-17",
 "Statement": [{"Effect": "Allow", "Principal": {"Service": "ec2.amazonaws.com"}, "Action": "sts:AssumeRole"}]}
JSON
aws iam create-role --role-name practicals-efs-ec2 --assume-role-policy-document file://lab-files/ec2-trust.json \
  --tags Key=Project,Value=aws-practicals Key=Lab,Value=23 > /dev/null
aws iam attach-role-policy --role-name practicals-efs-ec2 --policy-arn arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore
aws iam create-instance-profile --instance-profile-name practicals-efs-ec2 > /dev/null
aws iam add-role-to-instance-profile --instance-profile-name practicals-efs-ec2 --role-name practicals-efs-ec2
aws iam wait instance-profile-exists --instance-profile-name practicals-efs-ec2
sleep 10
AMI_ID=$(aws ssm get-parameter --name /aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64 \
  --query Parameter.Value --output text)
start_server() { # $1 = A or B, $2 = subnet
  cat > "lab-files/efs-userdata-$1.sh" <<SCRIPT
#!/bin/bash
dnf install -y amazon-efs-utils
mkdir -p /mnt/efs
until mount -t efs -o tls ${FS_ID}:/ /mnt/efs; do sleep 10; done
[ "$1" = A ] && echo "written by server A at \$(date -u +%H:%M:%S)" > /mnt/efs/hello.txt
SCRIPT
  aws ec2 run-instances --image-id "$AMI_ID" --instance-type t3.micro --subnet-id "$2" \
    --security-group-ids "$CLIENT_SG" --iam-instance-profile Name=practicals-efs-ec2 \
    --metadata-options HttpTokens=required --user-data "file://lab-files/efs-userdata-$1.sh" \
    --tag-specifications "ResourceType=instance,Tags=[$TAGS,{Key=Name,Value=practicals-efs-$1}]" \
    --query "Instances[0].InstanceId" --output text
}
SERVER_A=$(start_server A "$SUBNET_A")
SERVER_B=$(start_server B "$SUBNET_B")
echo "Servers: $SERVER_A (1a) $SERVER_B (1b). Waiting for them to start..."
aws ec2 wait instance-status-ok --instance-ids "$SERVER_A" "$SERVER_B"
echo "Servers ready"
```

**You should see:** `Servers: i-0aaa... (1a) i-0bbb... (1b). Waiting for them to start...`, then, after three to five minutes, `Servers ready`.

Now ask server **B**, in the other AZ, to read the file that server A wrote:

```bash
# real account only
sleep 60   # give the start-up scripts time to mount
COMMAND_ID=$(aws ssm send-command --instance-ids "$SERVER_B" --document-name AWS-RunShellScript \
  --parameters 'commands=["df -h /mnt/efs | tail -1","cat /mnt/efs/hello.txt"]' \
  --query Command.CommandId --output text)
sleep 10
aws ssm get-command-invocation --command-id "$COMMAND_ID" --instance-id "$SERVER_B" \
  --query StandardOutputContent --output text
```

**You should see** a line like `127.0.0.1:/  8.0E  0  8.0E  0% /mnt/efs` (EFS looks endless) and `written by server A at 10:42:07`. Two servers, two AZs, one set of files.

The servers cost money while they run; the clean-up terminates them. If you want to stop paying now, run `aws ec2 terminate-instances --instance-ids "$SERVER_A" "$SERVER_B"`.

### Step 6: Make a table and turn on point-in-time recovery

```bash
aws dynamodb create-table --table-name practicals-dr-orders \
  --attribute-definitions AttributeName=id,AttributeType=S --key-schema AttributeName=id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --tags Key=Project,Value=aws-practicals Key=Lab,Value=23 \
  --query TableDescription.TableStatus --output text
aws dynamodb wait table-exists --table-name practicals-dr-orders
for n in 1 2 3; do
  aws dynamodb put-item --table-name practicals-dr-orders --item "{\"id\": {\"S\": \"order-$n\"}, \"item\": {\"S\": \"teapot $n\"}}"
done
aws dynamodb update-continuous-backups --table-name practicals-dr-orders \
  --point-in-time-recovery-specification PointInTimeRecoveryEnabled=true,RecoveryPeriodInDays=7 \
  --query "ContinuousBackupsDescription.PointInTimeRecoveryDescription.PointInTimeRecoveryStatus" --output text
```

**You should see:** `CREATING`, then `ENABLED`.

**Point-in-time recovery** (PITR) keeps every change for the recovery period, so you can restore the table as it was at any second, for example one second before someone deleted the wrong items. Here the period is 7 days (it can be 1 to 35).

### Step 7: Take an on-demand backup and restore it

```bash
BACKUP_ARN=$(aws dynamodb create-backup --table-name practicals-dr-orders --backup-name practicals-dr-orders-b1 \
  --query BackupDetails.BackupArn --output text)
aws dynamodb delete-item --table-name practicals-dr-orders --key '{"id": {"S": "order-2"}}'
echo "Oops, order-2 was deleted. Items now: $(aws dynamodb scan --table-name practicals-dr-orders --select COUNT --query Count --output text)"
aws dynamodb restore-table-from-backup --target-table-name practicals-dr-orders-restored --backup-arn "$BACKUP_ARN" \
  --query TableDescription.TableStatus --output text
aws dynamodb wait table-exists --table-name practicals-dr-orders-restored
echo "Items in the restored table: $(aws dynamodb scan --table-name practicals-dr-orders-restored --select COUNT --query Count --output text)"
```

**You should see:** `Oops, order-2 was deleted. Items now: 2`, then `CREATING`, then, after a few minutes, `Items in the restored table: 3`.

A restore always makes a **new** table. Your app (or you) then copies back what was lost, or switches to the new table.

### Step 8: Make an AWS Backup vault and plan

**AWS Backup** is one place to back up many services (EBS, EC2, RDS, DynamoDB, EFS, S3, ...) on a schedule, keep the copies in a **vault**, and copy them to other regions or accounts.

```bash
aws backup create-backup-vault --backup-vault-name practicals-vault \
  --backup-vault-tags Project=aws-practicals,Lab=23 --query BackupVaultName --output text
cat > lab-files/backup-plan.json <<'JSON'
{
  "BackupPlanName": "practicals-daily",
  "Rules": [{
    "RuleName": "daily-keep-7-days",
    "TargetBackupVaultName": "practicals-vault",
    "ScheduleExpression": "cron(0 18 * * ? *)",
    "StartWindowMinutes": 60,
    "CompletionWindowMinutes": 180,
    "Lifecycle": {"DeleteAfterDays": 7}
  }]
}
JSON
PLAN_ID=$(aws backup create-backup-plan --backup-plan file://lab-files/backup-plan.json \
  --backup-plan-tags Project=aws-practicals,Lab=23 --query BackupPlanId --output text)
echo "Plan: $PLAN_ID"
```

**You should see:** `practicals-vault`, then `Plan: 0a1b2c3d-...`

The schedule `cron(0 18 * * ? *)` is 18:00 UTC, which is 02:00 in Singapore, every day. Backups are kept 7 days, then deleted.

The plan backs up what you **select**. This selection picks everything tagged `Lab=23`, with a role that AWS Backup uses:

```bash
# real account only
cat > lab-files/backup-trust.json <<'JSON'
{"Version": "2012-10-17",
 "Statement": [{"Effect": "Allow", "Principal": {"Service": "backup.amazonaws.com"}, "Action": "sts:AssumeRole"}]}
JSON
BACKUP_ROLE=$(aws iam create-role --role-name practicals-backup --assume-role-policy-document file://lab-files/backup-trust.json \
  --tags Key=Project,Value=aws-practicals Key=Lab,Value=23 --query Role.Arn --output text)
for policy in AWSBackupServiceRolePolicyForBackup AWSBackupServiceRolePolicyForRestores; do
  aws iam attach-role-policy --role-name practicals-backup --policy-arn "arn:aws:iam::aws:policy/service-role/$policy"
done
sleep 10
cat > lab-files/backup-selection.json <<JSON
{"SelectionName": "practicals-lab23", "IamRoleArn": "${BACKUP_ROLE}",
 "ListOfTags": [{"ConditionType": "STRINGEQUALS", "ConditionKey": "Lab", "ConditionValue": "23"}]}
JSON
aws backup create-backup-selection --backup-plan-id "$PLAN_ID" --backup-selection file://lab-files/backup-selection.json \
  --query SelectionId --output text
```

**You should see** a selection ID. Tonight the plan would back up the table and the file system, because both carry `Lab=23`. Tag-based selection means new resources are protected the moment they are tagged.

### Step 9: Run a backup now with AWS Backup, and restore it

```bash
# real account only
TABLE_ARN=$(aws dynamodb describe-table --table-name practicals-dr-orders --query Table.TableArn --output text)
JOB_ID=$(aws backup start-backup-job --backup-vault-name practicals-vault --resource-arn "$TABLE_ARN" \
  --iam-role-arn "$BACKUP_ROLE" --query BackupJobId --output text)
for _ in $(seq 1 60); do
  state=$(aws backup describe-backup-job --backup-job-id "$JOB_ID" --query State --output text)
  [[ "$state" == COMPLETED || "$state" == FAILED || "$state" == ABORTED ]] && break
  sleep 10
done
RECOVERY_POINT=$(aws backup describe-backup-job --backup-job-id "$JOB_ID" --query RecoveryPointArn --output text)
echo "Backup job: $state"
RESTORE_ID=$(aws backup start-restore-job --recovery-point-arn "$RECOVERY_POINT" --iam-role-arn "$BACKUP_ROLE" \
  --resource-type DynamoDB --metadata targetTableName=practicals-dr-orders-from-vault --query RestoreJobId --output text)
for _ in $(seq 1 60); do
  state=$(aws backup describe-restore-job --restore-job-id "$RESTORE_ID" --query Status --output text)
  [[ "$state" == COMPLETED || "$state" == FAILED || "$state" == ABORTED ]] && break
  sleep 10
done
echo "Restore job: $state"
aws dynamodb scan --table-name practicals-dr-orders-from-vault --select COUNT --query Count --output text
```

**You should see**, after a few minutes: `Backup job: COMPLETED`, `Restore job: COMPLETED`, then `2` (the backup was taken after order-2 was deleted).

### Step 10: Pick a disaster recovery strategy

A **disaster** here means losing a whole region, or a whole system. Four standard strategies, from cheapest and slowest to dearest and fastest:

| Strategy | What runs in the second region | RPO | RTO | Cost | AWS pieces |
| --- | --- | --- | --- | --- | --- |
| **Backup and restore** | Nothing, only backups | Hours (the time since the last backup) | Hours (rebuild everything) | Lowest | AWS Backup cross-region copy, S3 replication, infrastructure as code (lab 10) |
| **Pilot light** | Data kept in sync; servers off | Seconds to minutes | Tens of minutes (start and scale the servers) | Low | RDS cross-region read replica, DynamoDB global tables, AMIs ready |
| **Warm standby** | A small but working copy | Seconds | Minutes (scale it up) | Medium | Auto Scaling at minimum size, Route 53 failover (lab 17) |
| **Multi-site active/active** | A full copy, taking traffic | Near zero | Near zero | Highest | DynamoDB global tables, Aurora Global Database, Route 53 latency routing |

Pick by asking the business for its RPO and RTO, then choose the cheapest strategy that meets both. Test it: a DR plan nobody has tried is a hope, not a plan.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `FileSystemAlreadyExists` | A file system with the same creation token exists | Run the clean-up, then start again |
| `MountTargetConflict` | The file system already has a mount target in that AZ | Carry on with step 5 |
| `IncorrectFileSystemLifeCycleState` | The file system is still `creating` | Wait a few seconds and try again |
| `mount.nfs4: Connection timed out` in the server's log | The firewalls do not let NFS through | Check step 2: `practicals-efs` allows port 2049 from `practicals-efs-client`, and the servers wear `practicals-efs-client` |
| `InvalidInstanceId` ... `Instances not in a valid state for account` on `send-command` | The server's SSM agent is not connected yet | Wait a minute and run the block again |
| `TableAlreadyExistsException` | The table, or a restored copy, exists from an earlier try | Run the clean-up, then start again |
| Backup job `FAILED` ... `not opted in` or similar | AWS Backup is switched off for DynamoDB in **Settings** | In the AWS Backup console, **Settings**, **Service opt-in**, turn on DynamoDB |

## Check

```bash
bash labs/23-shared-files-backup-and-dr/check.sh
```

**You should see:** `PASS: practicals-efs has mount targets in 2 AZs; practicals-dr-orders has PITR, a backup and a restored copy; AWS Backup plan practicals-daily uses vault practicals-vault`

## Clean up

```bash
bash labs/23-shared-files-backup-and-dr/cleanup.sh
```

**You should see**, after two to five minutes: `Deleted the lab 23 servers, file system, tables, backups, plan and vault`

## New words

- **EFS (Elastic File System):** a managed, shared NFS file system that many servers mount at once.
- **NFS:** the network file system protocol, on port 2049.
- **Mount target:** the file system's network address in one AZ.
- **Throughput mode and storage class:** how EFS speed is set and paid for; Standard or Infrequent Access.
- **Point-in-time recovery (PITR):** restore to any second in a recent period.
- **On-demand backup:** a backup you take yourself, kept until you delete it.
- **AWS Backup, backup plan, backup vault, recovery point:** one service for backups; when and how long; where copies are kept; one copy.
- **Backup selection:** which resources a plan backs up, for example by tag.
- **RPO (recovery point objective):** how much data, in time, you may lose.
- **RTO (recovery time objective):** how long you may be down.
- **Backup and restore, pilot light, warm standby, multi-site:** the four DR strategies, from cheapest to fastest.

## What you learned

- EFS shares files across servers and AZs; EBS belongs to one server in one AZ.
- Restores always make something new; test them, because a backup you never restored is not proven.
- RPO and RTO set the DR strategy; the cheapest one that meets both is the right one.

**Try it yourself:** restore the table as it was **before** you deleted order-2, with point-in-time recovery: `aws dynamodb restore-table-to-point-in-time --source-table-name practicals-dr-orders --target-table-name practicals-dr-orders-pitr --restore-date-time <a time between step 6 and step 7>`. Count its items. The clean-up deletes it too.
