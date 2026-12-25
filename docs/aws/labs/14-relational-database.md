# Lab 14: Relational database

## What you will build

A managed **PostgreSQL** database on **Amazon RDS**, in private subnets that the internet cannot reach, with a firewall that lets in only your own apps, an encrypted disk, a password that AWS keeps in Secrets Manager, and a snapshot you can restore from. In the **Optional paid part** you make it survive the loss of a whole availability zone (**Multi-AZ**) and add a **read replica**.

```text
VPC 10.14.0.0/16 (no internet gateway)
  private subnet ap-southeast-1a --+
                                   +-- DB subnet group --> RDS PostgreSQL db.t4g.micro
  private subnet ap-southeast-1b --+                       firewall: port 5432 only from "practicals-db-client"
```

## Before you start

- [ ] Labs 01 to 05 and 07 are done. Lab 05 explained private subnets; lab 07 used DynamoDB, a non-relational database.
- [ ] You are in CloudShell as your admin user, in `~/aws-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes (the database takes about 10 minutes to start) | About USD 0.03 an hour, taken from your Free plan credits: the `db.t4g.micro` database costs USD 0.025 an hour single-AZ in Singapore, its 20 GB gp3 disk USD 0.138 per GB a month (about USD 0.004 an hour), and its Secrets Manager password USD 0.40 a month (under USD 0.001 an hour). A snapshot up to the size of the disk is free. Accounts that joined the Free Tier before 15 July 2025 get 750 free hours a month of this size instead. Delete it the same day. |
| **Optional paid part** (Multi-AZ and read replica) | About USD 0.06 an hour more while both run. |

Prices are from the [RDS for PostgreSQL pricing page](https://aws.amazon.com/rds/postgresql/pricing/) and the [Secrets Manager pricing page](https://aws.amazon.com/secrets-manager/pricing/), checked in December 2026.

## Why this matters

Most business apps keep their data in a **relational database**: tables, rows, SQL, transactions. Running one yourself means installing, patching, backing up and replacing broken servers. **RDS** does that for you. The architect's job is to put it in the right place (private subnets, tight firewall, encrypted) and to pick the right protection: **backups and snapshots** against mistakes, **Multi-AZ** against an AZ failure, and **read replicas** for more reading power.

## Steps

### Step 1: Set up the shell

```bash
export AWS_REGION=ap-southeast-1
TAGS='{Key=Project,Value=aws-practicals},{Key=Lab,Value=14}'
mkdir -p lab-files
echo "Region: $AWS_REGION"
```

**You should see:** `Region: ap-southeast-1`

### Step 2: Make a private network with two subnets

A database subnet group needs subnets in at least two AZs, even for a single-AZ database, so RDS has somewhere to go if it must move.

```bash
VPC_ID=$(aws ec2 create-vpc --cidr-block 10.14.0.0/16 \
  --tag-specifications "ResourceType=vpc,Tags=[$TAGS,{Key=Name,Value=practicals-lab14}]" \
  --query Vpc.VpcId --output text)
aws ec2 modify-vpc-attribute --vpc-id "$VPC_ID" --enable-dns-hostnames
DB_SUBNET_A=$(aws ec2 create-subnet --vpc-id "$VPC_ID" --cidr-block 10.14.1.0/24 \
  --availability-zone ap-southeast-1a \
  --tag-specifications "ResourceType=subnet,Tags=[$TAGS,{Key=Name,Value=practicals-lab14-db-a}]" \
  --query Subnet.SubnetId --output text)
DB_SUBNET_B=$(aws ec2 create-subnet --vpc-id "$VPC_ID" --cidr-block 10.14.2.0/24 \
  --availability-zone ap-southeast-1b \
  --tag-specifications "ResourceType=subnet,Tags=[$TAGS,{Key=Name,Value=practicals-lab14-db-b}]" \
  --query Subnet.SubnetId --output text)
echo "VPC: $VPC_ID  Subnets: $DB_SUBNET_A $DB_SUBNET_B"
```

**You should see:** `VPC: vpc-0abc...  Subnets: subnet-0aaa... subnet-0bbb...`

This VPC has **no internet gateway**, so nothing in it can be reached from the internet.

### Step 3: Make two firewalls

The database's firewall allows port 5432 (PostgreSQL) **only from another firewall**, `practicals-db-client`. Any app (or CloudShell, in step 7) that wears the client firewall can connect; nothing else can, even inside the VPC.

```bash
CLIENT_SG=$(aws ec2 create-security-group --group-name practicals-db-client \
  --description "Apps that may use the practicals database" --vpc-id "$VPC_ID" \
  --tag-specifications "ResourceType=security-group,Tags=[$TAGS]" --query GroupId --output text)
DB_SG=$(aws ec2 create-security-group --group-name practicals-db \
  --description "The practicals database" --vpc-id "$VPC_ID" \
  --tag-specifications "ResourceType=security-group,Tags=[$TAGS]" --query GroupId --output text)
aws ec2 authorize-security-group-ingress --group-id "$DB_SG" --protocol tcp --port 5432 \
  --source-group "$CLIENT_SG" > /dev/null
echo "Client firewall: $CLIENT_SG  Database firewall: $DB_SG"
```

**You should see:** `Client firewall: sg-0123...  Database firewall: sg-0456...`

### Step 4: Make the DB subnet group

```bash
aws rds create-db-subnet-group --db-subnet-group-name practicals-db-subnets \
  --db-subnet-group-description "Private subnets for the practicals database" \
  --subnet-ids "$DB_SUBNET_A" "$DB_SUBNET_B" \
  --tags Key=Project,Value=aws-practicals Key=Lab,Value=14 \
  --query "DBSubnetGroup.[DBSubnetGroupName,SubnetGroupStatus]" --output text
```

**You should see:** `practicals-db-subnets  Complete`

### Step 5: Make the database

```bash
aws rds create-db-instance --db-instance-identifier practicals-db \
  --engine postgres --db-instance-class db.t4g.micro \
  --allocated-storage 20 --storage-type gp3 --storage-encrypted \
  --master-username practicals --manage-master-user-password \
  --db-name shop \
  --db-subnet-group-name practicals-db-subnets --vpc-security-group-ids "$DB_SG" \
  --no-publicly-accessible --no-multi-az \
  --backup-retention-period 1 --no-deletion-protection \
  --tags Key=Project,Value=aws-practicals Key=Lab,Value=14 \
  --query "DBInstance.[DBInstanceIdentifier,DBInstanceStatus]" --output text
echo "Waiting for the database. This takes 5 to 15 minutes..."
aws rds wait db-instance-available --db-instance-identifier practicals-db
echo "Database ready"
```

**You should see:** `practicals-db  creating`, then, after a while, `Database ready`. The money clock started at `creating`.

What each choice means:

- `db.t4g.micro`: the smallest size (2 vCPUs, 1 GB memory, AWS Graviton). Fine for learning.
- `--storage-encrypted`: the disk, its backups and snapshots are encrypted with an AWS key.
- `--manage-master-user-password`: RDS makes a strong password and keeps it in **Secrets Manager**. You never type or store it.
- `--no-publicly-accessible`: the database gets no public address.
- `--backup-retention-period 1`: RDS takes a daily automated backup and keeps one day, so you can restore to any second in that day (**point-in-time recovery**).

### Step 6: Look at what you made

```bash
aws rds describe-db-instances --db-instance-identifier practicals-db \
  --query "DBInstances[0].{Endpoint:Endpoint.Address,Port:Endpoint.Port,AZ:AvailabilityZone,MultiAZ:MultiAZ,Public:PubliclyAccessible,Encrypted:StorageEncrypted,Engine:EngineVersion}" \
  --output table
DB_HOST=$(aws rds describe-db-instances --db-instance-identifier practicals-db \
  --query "DBInstances[0].Endpoint.Address" --output text)
SECRET_ARN=$(aws rds describe-db-instances --db-instance-identifier practicals-db \
  --query "DBInstances[0].MasterUserSecret.SecretArn" --output text)
echo "Host: $DB_HOST"
```

**You should see** a table with an `Endpoint` like `practicals-db.c1abcdef2345.ap-southeast-1.rds.amazonaws.com`, port `5432`, one AZ, `MultiAZ False`, `Public False`, `Encrypted True`, and the PostgreSQL version. Apps always connect to the **endpoint** name, never to an IP address, because the address changes when RDS moves the database.

### Step 7: Connect and use SQL

The database is private, so the normal CloudShell (which runs outside your VPC) cannot reach it. CloudShell can also start inside your VPC. First, copy two things from the normal CloudShell tab:

```bash
# real account only
echo "Host: $DB_HOST"
aws secretsmanager get-secret-value --secret-id "$SECRET_ARN" \
  --query SecretString --output text
```

**You should see** the host, then `{"username":"practicals","password":"..."}`. Keep this tab open; you need the password in a moment. Do not save it anywhere.

Now make a CloudShell **VPC environment** (free):

1. In CloudShell, click **Actions** (or the **+** next to the tab), then **Create VPC environment**.
2. **Name:** `practicals-lab14`. **Virtual private cloud (VPC):** the one named `practicals-lab14`. **Subnet:** either `practicals-lab14-db-...`. **Security group:** `practicals-db-client`.
3. Click **Create**. A new tab opens, inside your VPC.

In the **new tab**, connect (paste your host after `host=`), and type the password when asked. CloudShell already has the `psql` program:

```bash
# real account only
psql "host=PASTE-YOUR-HOST-HERE port=5432 dbname=shop user=practicals sslmode=require"
```

**You should see** `Password for user practicals:`, then, after the password, `shop=>`. Now type SQL:

```text
CREATE TABLE orders (id serial PRIMARY KEY, item text NOT NULL, price numeric(8,2));
INSERT INTO orders (item, price) VALUES ('tea', 3.50), ('cake', 5.00);
SELECT item, price FROM orders ORDER BY price DESC;
\q
```

**You should see** `CREATE TABLE`, `INSERT 0 2`, then a small table with `cake 5.00` and `tea 3.50`.

Close the VPC tab, then delete the environment: **Actions**, **Delete**, type `delete`. It keeps nothing.

### Step 8: Take a snapshot

A **snapshot** is a full copy of the database at one moment, kept until you delete it (automated backups are deleted with the database; snapshots are not).

```bash
aws rds create-db-snapshot --db-instance-identifier practicals-db \
  --db-snapshot-identifier practicals-db-snap-1 \
  --tags Key=Project,Value=aws-practicals Key=Lab,Value=14 \
  --query "DBSnapshot.[DBSnapshotIdentifier,Status]" --output text
aws rds wait db-snapshot-available --db-snapshot-identifier practicals-db-snap-1
aws rds describe-db-snapshots --db-snapshot-identifier practicals-db-snap-1 \
  --query "DBSnapshots[0].[DBSnapshotIdentifier,Status,AllocatedStorage,Encrypted]" --output text
```

**You should see:** `practicals-db-snap-1  creating`, then a few minutes later `practicals-db-snap-1  available  20  True`

To get your data back, you would **restore** the snapshot to a **new** database (`aws rds restore-db-instance-from-db-snapshot`). RDS never overwrites the old one.

### Step 9: Know the three kinds of protection

| | Protects against | How | Extra cost |
| --- | --- | --- | --- |
| Backups and snapshots | Mistakes, like a dropped table | Restore to a new database, at a point in time or from a snapshot | Free up to the size of your disk |
| **Multi-AZ** | Loss of a server or a whole AZ | A **standby** copy in another AZ, kept in step by every write. If the main one fails, RDS switches the endpoint to the standby in one to two minutes | About double the database price |
| **Read replica** | Too many reads for one database | A copy that you can **read** from, with its own endpoint. It lags a little behind | A second database |

A standby is not for reading, and a read replica is not automatic failover. Exam questions love that difference.

## Optional paid part: Multi-AZ and a read replica

Do this part only if you want to see failover and a replica. Skip it and nothing later in the course breaks: no other lab needs it.

| Cost (Singapore, `ap-southeast-1`) | |
| --- | --- |
| Multi-AZ `db.t4g.micro` | USD 0.051 an hour instead of USD 0.025 |
| Multi-AZ gp3 storage | USD 0.276 per GB a month instead of USD 0.138 (about USD 0.004 an hour more for 20 GB) |
| Read replica `db.t4g.micro` with 20 GB | About USD 0.029 an hour |
| **This part, if you undo it within an hour** | **About USD 0.06**, taken from your Free plan credits |

#### Paid step 1: Turn on Multi-AZ

```bash
aws rds modify-db-instance --db-instance-identifier practicals-db --multi-az --apply-immediately \
  --query "DBInstance.PendingModifiedValues" --output text
echo "Adding a standby in another AZ. This takes 10 to 20 minutes..."
sleep 30
aws rds wait db-instance-available --db-instance-identifier practicals-db
aws rds describe-db-instances --db-instance-identifier practicals-db \
  --query "DBInstances[0].[MultiAZ,AvailabilityZone,SecondaryAvailabilityZone]" --output text
```

**You should see:** `True  ap-southeast-1a  ap-southeast-1b` (or the other way round). The database never stopped while the standby was added.

#### Paid step 2: Force a failover

A reboot with failover makes RDS switch to the standby, as it would if an AZ failed:

```bash
# real account only
aws rds reboot-db-instance --db-instance-identifier practicals-db --force-failover \
  --query "DBInstance.DBInstanceStatus" --output text
sleep 30
aws rds wait db-instance-available --db-instance-identifier practicals-db
aws rds describe-db-instances --db-instance-identifier practicals-db \
  --query "DBInstances[0].[AvailabilityZone,SecondaryAvailabilityZone]" --output text
aws rds describe-events --source-identifier practicals-db --source-type db-instance --duration 30 \
  --query "Events[].Message" --output text | tr '\t' '\n' | tail -n 4
```

**You should see** `rebooting`, then the two AZs **swapped**, and events such as `Multi-AZ instance failover started` and `Multi-AZ instance failover completed`. The endpoint name did not change, so apps reconnect without any change.

#### Paid step 3: Add a read replica

```bash
aws rds create-db-instance-read-replica --db-instance-identifier practicals-db-replica \
  --source-db-instance-identifier practicals-db --db-instance-class db.t4g.micro \
  --no-publicly-accessible --tags Key=Project,Value=aws-practicals Key=Lab,Value=14 \
  --query "DBInstance.DBInstanceStatus" --output text
echo "Making the replica. This takes 10 to 20 minutes..."
aws rds wait db-instance-available --db-instance-identifier practicals-db-replica
aws rds describe-db-instances --db-instance-identifier practicals-db-replica \
  --query "DBInstances[0].[Endpoint.Address,ReadReplicaSourceDBInstanceIdentifier]" --output text
```

**You should see:** `creating`, then the replica's own endpoint (`practicals-db-replica.c1abcdef2345...`) and `practicals-db`. An app sends writes to the main endpoint and reports to the replica's.

#### Paid step 4: Stop paying for the extras

```bash
aws rds delete-db-instance --db-instance-identifier practicals-db-replica --skip-final-snapshot \
  --query "DBInstance.DBInstanceStatus" --output text
aws rds modify-db-instance --db-instance-identifier practicals-db --no-multi-az --apply-immediately \
  --query "DBInstance.DBInstanceIdentifier" --output text
aws rds wait db-instance-deleted --db-instance-identifier practicals-db-replica
echo "Replica deleted, Multi-AZ is being turned off"
```

**You should see:** `deleting`, `practicals-db`, then `Replica deleted, Multi-AZ is being turned off`.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `DBInstanceAlreadyExists` | You made the database before | Carry on from step 6, or run the clean-up and start again |
| `DB Subnet Group doesn't meet availability zone coverage requirement. Please add subnets to cover at least 2 availability zones.` | The subnet group has subnets in only one AZ | Check step 2 made subnets in `ap-southeast-1a` and `ap-southeast-1b` |
| `Waiter DBInstanceAvailable failed: Max attempts exceeded` | The database took longer than 30 minutes | Run the `wait` line again. Check its status in the RDS console |
| `psql: error: connection to server ... failed: Connection timed out` | CloudShell is not in the VPC, or not wearing the client firewall | Check the VPC tab uses `practicals-lab14` and `practicals-db-client`. The normal tab cannot reach a private database |
| `password authentication failed for user "practicals"` | A typo in the password | Copy the password again from step 7, without the quotes |
| `InvalidDBInstanceState` on reboot or modify | The database is busy with an earlier change | Wait until its status is `available`, then try again |
| `Cannot delete ... the DB subnet group ... is in use` | The database is not fully deleted yet | Wait five minutes and run the clean-up again |

## Check

```bash
bash labs/14-relational-database/check.sh
```

**You should see:** `PASS: practicals-db is a private, encrypted PostgreSQL db.t4g.micro in a 2-AZ subnet group, with snapshot practicals-db-snap-1`

## Clean up

A database costs money every hour until it is deleted. Snapshots cost money until they are deleted too.

```bash
bash labs/14-relational-database/cleanup.sh
```

**You should see**, after 5 to 15 minutes: `Deleted the lab 14 database, replica, snapshots, subnet group, firewalls and VPC`

## New words

- **Relational database:** data in tables with rows and columns, used with SQL.
- **RDS (Relational Database Service):** AWS runs, patches and backs up the database for you.
- **DB instance:** one database server in RDS.
- **DB subnet group:** the subnets, in at least two AZs, where RDS may put a database.
- **Endpoint:** the name apps connect to. It stays the same when the server behind it changes.
- **Automated backup and point-in-time recovery:** daily backups plus logs, so you can restore to any second in the retention period.
- **Snapshot:** a copy of the database at one moment, kept until you delete it.
- **Multi-AZ:** a standby copy in another AZ that takes over automatically.
- **Failover:** switching from a failed database to its standby.
- **Read replica:** a read-only copy with its own endpoint, for more reading power.
- **CloudShell VPC environment:** a CloudShell tab that runs inside your VPC, for reaching private resources.

## What you learned

- Put databases in private subnets, behind a firewall that trusts another firewall, not an address range.
- Let RDS keep the password in Secrets Manager, and always encrypt.
- Snapshots protect against mistakes; Multi-AZ protects against failures; read replicas add reading power.

**Try it yourself:** restore the snapshot to a new database with `aws rds restore-db-instance-from-db-snapshot --db-instance-identifier practicals-db-restored --db-snapshot-identifier practicals-db-snap-1 --db-instance-class db.t4g.micro --db-subnet-group-name practicals-db-subnets --vpc-security-group-ids "$DB_SG" --no-publicly-accessible`, connect to it and find your `orders` table. It costs another USD 0.03 an hour; the clean-up deletes it too.
