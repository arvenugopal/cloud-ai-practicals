# Lab 14: Managed SQL database

## What you will build

A PostgreSQL database with a small `orders` table. First you run PostgreSQL in a container in Cloud Shell, for free, to learn the commands: make a table, add and change rows, back it up and get it back after a mistake. Then you learn what **Cloud SQL** does for you. The **Optional paid part** builds a real Cloud SQL for PostgreSQL instance with a private address, backups and high availability.

## Before you start

- [ ] Labs 01 to 05 are done. Lab 07 (Firestore) helps, so you can compare a NoSQL and a SQL database.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes (plus 30 for the Optional paid part) | USD 0. PostgreSQL runs in a container in Cloud Shell. The **Optional paid part** (Cloud SQL) has its own cost line. |

## Steps

### Step 1: Set up the shell

```bash
export PROJECT_ID=$(gcloud config get project)
export REGION=asia-southeast1
mkdir -p lab-files
echo "Project: $PROJECT_ID  Region: $REGION"
```

**You should see:** `Project: practicals-1225-a1b2c3  Region: asia-southeast1`

### Step 2: Start PostgreSQL in a container

**PostgreSQL** is a popular open-source SQL database. You run the official image in Cloud Shell. `POSTGRES_HOST_AUTH_METHOD=trust` means "no password", which is fine only because the database is reachable from this Cloud Shell alone (`127.0.0.1`) and is deleted at the end.

```bash
# needs docker
docker rm -f practicals-pg > /dev/null 2>&1 || true
docker run -d --name practicals-pg -p 127.0.0.1:5432:5432 \
  -e POSTGRES_HOST_AUTH_METHOD=trust \
  mirror.gcr.io/library/postgres:16-alpine
for i in $(seq 1 30); do
  if docker exec practicals-pg pg_isready -U postgres -h 127.0.0.1 > /dev/null 2>&1; then break; fi
  sleep 2
done
docker exec practicals-pg pg_isready -U postgres -h 127.0.0.1
```

**You should see** a long container ID, and then `127.0.0.1:5432 - accepting connections`. The loop waits up to a minute for the database to finish starting.

`psql` is PostgreSQL's command-line tool. It is inside the container, so every command below starts with `docker exec`.

### Step 3: Make a database and a table

A **database** holds **tables**. A table has fixed **columns**, and each **row** is one record. This is the big difference from Firestore (lab 07), where every document can have different fields.

```bash
# needs docker
docker exec practicals-pg psql -U postgres -c "CREATE DATABASE shop;"
docker exec -i practicals-pg psql -U postgres -d shop -v ON_ERROR_STOP=1 \
  < labs/14-managed-sql/shop.sql
```

**You should see:** `CREATE DATABASE`, then `CREATE TABLE` and `INSERT 0 3`.

Look at the file to see the SQL you just ran: `cat labs/14-managed-sql/shop.sql`. `SERIAL PRIMARY KEY` gives each row a unique number. `CHECK (quantity > 0)` stops bad data at the door.

### Step 4: Read, filter and change rows

```bash
# needs docker
docker exec practicals-pg psql -U postgres -d shop -c "SELECT id, customer, item, quantity FROM orders ORDER BY id;"
docker exec practicals-pg psql -U postgres -d shop -c "UPDATE orders SET quantity = 3 WHERE customer = 'Asha';"
docker exec practicals-pg psql -U postgres -d shop -c "SELECT customer, quantity FROM orders WHERE quantity > 2;"
```

**You should see:**

```text
 id | customer |   item   | quantity
----+----------+----------+----------
  1 | Asha     | notebook |        2
  2 | Ben      | pen      |       10
  3 | Chen     | stapler  |        1
(3 rows)

UPDATE 1
 customer | quantity
----------+----------
 Asha     |        3
 Ben      |       10
(2 rows)
```

### Step 5: See the database protect your data

A **transaction** is a group of changes that all happen, or none do. Here the second change breaks the `CHECK` rule, so the first change is undone too.

```bash
# needs docker
docker exec practicals-pg psql -U postgres -d shop -c "BEGIN; UPDATE orders SET quantity = 5 WHERE customer = 'Ben'; UPDATE orders SET quantity = 0 WHERE customer = 'Chen'; COMMIT;" || true
docker exec practicals-pg psql -U postgres -d shop -c "SELECT customer, quantity FROM orders WHERE customer IN ('Ben', 'Chen') ORDER BY customer;"
```

**You should see** `ERROR:  new row for relation "orders" violates check constraint "orders_quantity_check"`, and then Ben still has `10` and Chen still has `1`. Nothing was half-done.

### Step 6: Back up the database

`pg_dump` writes the whole database as SQL commands into one file. That file is a **logical backup**.

```bash
# needs docker
docker exec practicals-pg pg_dump -U postgres --no-owner shop > lab-files/shop-backup.sql
grep -c "INSERT\|COPY" lab-files/shop-backup.sql
ls -l lab-files/shop-backup.sql
```

**You should see** a number of 1 or more, and a file of a few KB.

### Step 7: Make a mistake, then restore

Delete the table by "accident", then bring it back from the backup into a new database:

```bash
# needs docker
docker exec practicals-pg psql -U postgres -d shop -c "DROP TABLE orders;"
docker exec practicals-pg psql -U postgres -c "CREATE DATABASE shop_restored;"
docker exec -i practicals-pg psql -U postgres -d shop_restored -v ON_ERROR_STOP=1 -q \
  < lab-files/shop-backup.sql
docker exec practicals-pg psql -U postgres -d shop_restored -c "SELECT count(*) FROM orders;"
```

**You should see** `DROP TABLE`, `CREATE DATABASE`, and then a count of `3`. Your data is back, as it was when you made the backup. Anything written after the backup would be lost: that gap is your **recovery point**, and lab 23 calls it RPO.

### Step 8: Know what Cloud SQL does for you

You just did by hand what a database team does every day. **Cloud SQL** is Google's managed service for PostgreSQL, MySQL and SQL Server. It runs the same PostgreSQL, and also does the work around it:

| You did by hand | Cloud SQL does it for you |
| --- | --- |
| Started a server | Makes the server, patches it, and restarts it in a **maintenance window** you choose |
| `pg_dump` once | **Automated backups** every day, kept for 7 days by default, plus **point-in-time recovery**: get the database back as it was at any second in the last days, from its change log |
| One copy in one place | **High availability (HA)**: a standby copy in a second zone, kept in step with every write. If the first zone fails, Cloud SQL **fails over** to the standby, usually within a minute, at the same address |
| Port 5432 on 127.0.0.1 | A **private IP** address inside your VPC, so the database is never on the internet |
| | **Read replicas** for extra read traffic, encryption at rest, IAM sign-in, and metrics in Cloud Monitoring |

**Editions and sizes.** Cloud SQL has two editions. **Enterprise Plus** has faster machines and a 99.99% uptime promise. **Enterprise** has smaller and cheaper machines, including the shared-core tiers `db-f1-micro` and `db-g1-small`, which are fine for learning but not covered by the uptime promise. The Optional paid part uses Enterprise with `db-f1-micro`.

**HA costs double.** An HA instance runs two machines and two copies of the disk, so it costs about twice as much. Use HA for production. Use a single zone (`ZONAL`) for learning and testing.

## Optional paid part: Cloud SQL for PostgreSQL

Do this only if you want to. Nothing later in the course depends on it.

**Cost (Singapore, Enterprise edition):** the smallest instance, `db-f1-micro` in one zone, costs USD 0.0147 an hour. Its 10 GB SSD disk costs USD 0.238 per GB a month (about USD 0.0033 an hour for 10 GB). Backups cost USD 0.112 per GB a month, and this database is far below 1 GB. So one hour costs about USD 0.02. With high availability (part 8) the machine costs USD 0.0294 an hour and the disk USD 0.476 per GB a month, about USD 0.036 an hour in total. **Delete it the same day**: left running, the small zonal instance costs about USD 13 a month. Making the instance takes about 10 minutes, and you pay from when it starts. Prices are on the [Cloud SQL pricing page](https://cloud.google.com/sql/pricing) and the [SKU list](https://cloud.google.com/skus/?currency=USD&filter=Cloud%20SQL%20for%20PostgreSQL%20Singapore).

1. Switch on the services, and make a network for the database:

```bash
gcloud services enable sqladmin.googleapis.com servicenetworking.googleapis.com compute.googleapis.com
gcloud compute networks create practicals-sql-vpc --subnet-mode=custom \
  --description="gcp-practicals lab 14 optional paid part"
```

**You should see:** `Created [.../networks/practicals-sql-vpc].`

2. Give Google a private address range in your network for its managed databases. This is called **private services access**: Google's database network is joined to yours with a **VPC peering** (lab 15 shows peering in detail).

```bash
gcloud compute addresses create practicals-sql-range --global --purpose=VPC_PEERING \
  --prefix-length=20 --network=practicals-sql-vpc \
  --description="gcp-practicals lab 14: range for Cloud SQL"
gcloud services vpc-peerings connect --service=servicenetworking.googleapis.com \
  --ranges=practicals-sql-range --network=practicals-sql-vpc
```

**You should see:** `Created [.../addresses/practicals-sql-range].` and, after a minute, `Operation "operations/pssn...." finished successfully.`

3. Make the instance: PostgreSQL 16, Enterprise edition, the smallest machine, one zone, a private address only, a daily backup at 18:00 UTC (02:00 in Singapore), and point-in-time recovery. This takes about 10 minutes.

```bash
gcloud sql instances create practicals-pg --database-version=POSTGRES_16 \
  --edition=ENTERPRISE --tier=db-f1-micro --region="$REGION" --availability-type=ZONAL \
  --storage-type=SSD --storage-size=10 --no-storage-auto-increase \
  --network="projects/$PROJECT_ID/global/networks/practicals-sql-vpc" --no-assign-ip \
  --backup-start-time=18:00 --enable-point-in-time-recovery --retained-backups-count=7
```

**You should see:**

```text
Creating Cloud SQL instance for POSTGRES_16...done.
Created [https://sqladmin.googleapis.com/sql/v1beta4/projects/practicals-1225-a1b2c3/instances/practicals-pg].
NAME           DATABASE_VERSION  LOCATION           TIER         PRIMARY_ADDRESS  PRIVATE_ADDRESS  STATUS
practicals-pg  POSTGRES_16       asia-southeast1-b  db-f1-micro  -                10.21.0.3        RUNNABLE
```

`PRIMARY_ADDRESS` is `-`: there is no public address. `PRIVATE_ADDRESS` is inside the range from part 2. The `gcloud sql` command has no label option outside beta, so the clean-up finds the instance by its `practicals-` name.

4. Make the `shop` database:

```bash
gcloud sql databases create shop --instance=practicals-pg
```

**You should see:** `Created database [shop].`

5. With a private address only, Cloud Shell cannot connect to the database directly. Apps in the same VPC can (servers, GKE, Cloud Run with VPC access). To load data from here, you **import** a SQL file from Cloud Storage. Make a bucket, upload the same `shop.sql` you used in step 3, and let the instance read and write the bucket:

```bash
export BUCKET="practicals-sql-$PROJECT_ID"
gcloud storage buckets create "gs://$BUCKET" --location="$REGION" \
  --uniform-bucket-level-access --public-access-prevention \
  --default-storage-class=STANDARD
gcloud storage buckets update "gs://$BUCKET" --update-labels=course=gcp-practicals,lab=14
gcloud storage cp labs/14-managed-sql/shop.sql "gs://$BUCKET/shop.sql"
export SQL_SA=$(gcloud sql instances describe practicals-pg --format="value(serviceAccountEmailAddress)")
gcloud storage buckets add-iam-policy-binding "gs://$BUCKET" \
  --member="serviceAccount:$SQL_SA" --role="roles/storage.objectAdmin" --format=none
```

**You should see:** `Creating gs://practicals-sql-.../...`, `Copying file://labs/14-managed-sql/shop.sql ...` and `Updated IAM policy for bucket [...]`.

6. Import the file into `shop`, then export the table back to the bucket as CSV to prove the rows are there:

```bash
gcloud sql import sql practicals-pg "gs://$BUCKET/shop.sql" --database=shop --user=postgres --quiet
gcloud sql export csv practicals-pg "gs://$BUCKET/orders.csv" --database=shop \
  --query="SELECT id, customer, item, quantity FROM orders ORDER BY id"
gcloud storage cat "gs://$BUCKET/orders.csv"
```

**You should see:**

```text
Importing data into Cloud SQL instance...done.
Exporting Cloud SQL instance...done.
1,"Asha","notebook",2
2,"Ben","pen",10
3,"Chen","stapler",1
```

7. Take a backup now, and look at the backup settings:

```bash
gcloud sql backups create --instance=practicals-pg --description="gcp-practicals lab 14"
gcloud sql backups list --instance=practicals-pg
gcloud sql instances describe practicals-pg \
  --format="yaml(settings.backupConfiguration)"
```

**You should see** `Backup Run ... created`, a list with your backup as `SUCCESSFUL`, and `enabled: true`, `pointInTimeRecoveryEnabled: true` and `startTime: '18:00'`.

8. (Optional, doubles the cost) Turn on high availability, then fail over to the standby on purpose:

```bash
gcloud sql instances patch practicals-pg --availability-type=REGIONAL --quiet
gcloud sql instances describe practicals-pg \
  --format="value(settings.availabilityType, gceZone, secondaryGceZone)"
gcloud sql instances failover practicals-pg --quiet
gcloud sql instances describe practicals-pg --format="value(gceZone, secondaryGceZone)"
```

**You should see** `REGIONAL asia-southeast1-b asia-southeast1-a`, and after the failover the two zones swap places. The private address stays the same, so apps reconnect without any change. The patch restarts the database for a few minutes.

9. Delete everything from this part. The lab's clean-up script does this too:

```bash
bash labs/14-managed-sql/cleanup.sh
```

**You should see:** `Deleted the lab 14 container, Cloud SQL instance, bucket and network`. If it says the private connection is still in use, wait 10 minutes and run it again.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Cannot connect to the Docker daemon` | Docker is not running in this Cloud Shell session | Close Cloud Shell, open it again, and run step 2 again |
| `Bind for 127.0.0.1:5432 failed: port is already allocated` | Another PostgreSQL already uses port 5432 | Run `docker rm -f practicals-pg` and step 2 again |
| `psql: error: ... database "shop" does not exist` | Step 3 was skipped | Run step 3 again |
| `ERROR:  relation "orders" already exists` | You ran step 3 twice | Fine. Go on with step 4 |
| `ERROR: (gcloud.sql.instances.create) ... Failed to create subnetwork. Please create Service Networking connection` | Part 2 did not finish | Run part 2 again and wait for `finished successfully` |
| `The instance or operation is not in an appropriate state to handle the request` | The instance is still being made or changed | Wait two minutes and try again |
| `HTTPError 409: The Cloud SQL instance already exists` or `... name is unavailable` | You used this name before. Google keeps a deleted instance's name for up to a week | Use another name, like `practicals-pg2`, in parts 3 to 8 and in `gcloud sql instances delete` |
| `... does not have permission to access bucket` during import | Part 5's role is missing or not active yet | Run the last command of part 5 again, wait one minute, then part 6 again |
| `Producer services (e.g. CloudSQL, Cloud Memstore, etc.) are still using this connection` during clean-up | Google needs a few minutes after deleting the instance | Wait 10 minutes and run the clean-up again |

## Check

```bash
bash labs/14-managed-sql/check.sh
```

**You should see:** `PASS: PostgreSQL in the container practicals-pg has the shop database restored with 3 orders`

If you skipped Docker and did the Optional paid part instead, the check looks for the Cloud SQL instance: `PASS: Cloud SQL instance practicals-pg is RUNNABLE with a private address only`.

## Clean up

The script deletes the container, and from the Optional paid part the Cloud SQL instance, the bucket, the private connection, the address range and the network.

```bash
bash labs/14-managed-sql/cleanup.sh
```

**You should see:** `Deleted the lab 14 container, Cloud SQL instance, bucket and network`

## New words

- **PostgreSQL:** a popular open-source SQL database.
- **SQL database:** a database of tables with fixed columns. You ask it questions in the SQL language.
- **Table, row, column:** a table is a list of rows (records). Every row has the same columns (fields).
- **Primary key:** the column that names each row uniquely, like `id`.
- **Constraint:** a rule the database enforces, like `quantity > 0`.
- **Transaction:** a group of changes that all happen, or none do.
- **Logical backup (`pg_dump`):** the database written out as SQL commands.
- **Cloud SQL:** Google's managed PostgreSQL, MySQL and SQL Server.
- **Edition and tier:** the Cloud SQL product level (Enterprise or Enterprise Plus) and machine size (like `db-f1-micro`).
- **Point-in-time recovery (PITR):** get a database back as it was at any second in a recent window.
- **High availability (HA):** a standby copy in a second zone that takes over if the first zone fails.
- **Failover:** switching from the main copy to the standby.
- **Private services access:** a private address range in your VPC for Google-managed services like Cloud SQL.
- **Import and export:** loading a SQL or CSV file from Cloud Storage into Cloud SQL, or writing one out.

## What you learned

- How to make tables, change rows, use a transaction, back up with `pg_dump` and restore.
- What Cloud SQL adds: managed servers, automated backups, point-in-time recovery, HA and private addresses.
- HA doubles the cost. Pick it for production, not for learning.

**Try it yourself:** add a table `customers` with columns `name TEXT PRIMARY KEY` and `city TEXT` in the container, add two rows, and join it with `orders`: `docker exec practicals-pg psql -U postgres -d shop_restored -c "SELECT o.item, c.city FROM orders o JOIN customers c ON c.name = o.customer;"`.
