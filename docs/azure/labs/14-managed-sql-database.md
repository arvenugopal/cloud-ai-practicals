# Lab 14: Managed SQL database

## What you will build

An **Azure SQL Database** on the **free offer**: a real Microsoft SQL Server database that Azure runs, patches and backs up for you. You lock it behind a firewall, connect from Cloud Shell, make a table, and query it. You then read how architects make a database survive the loss of a zone or a whole region. In the **Optional paid part** you build a copy in Hong Kong with **geo-replication** and switch over to it.

## Before you start

- [ ] Labs 01 to 03 and lab 07 are done.
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals`. Cloud Shell has the `sqlcmd` tool this lab uses.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | USD 0. The SQL Database **free offer** gives each database 100,000 vCore-seconds of compute, 32 GB of data and 32 GB of backups every month, for the life of the subscription (not only 12 months). You can have up to 10 such databases in a subscription. When the free amount runs out, this lab's database pauses until next month instead of billing you. The server itself costs nothing. |
| **Optional paid part** | USD 0.161 a day for each Basic database (about USD 4.90 a month). The part uses two: one in Singapore, one in Hong Kong, so USD 0.322 a day. Doing the part and deleting both within an hour costs about USD 0.02. |

Check the free offer on [Microsoft Learn](https://learn.microsoft.com/en-us/azure/azure-sql/database/free-offer) on the day you do this lab.

## Why this matters

Most apps keep their important data in a relational database: tables, rows and SQL. Running your own database server means patching, backups and fail-over. A **managed database** (platform as a service) does all of that for you. As an architect you still choose three things: who can reach it (firewall and private access), how it survives failures (zones and regions), and what it costs (compute model and tier).

## Steps

### Step 1: Set up the shell

```bash
export LOCATION=southeastasia
export RG=practicals-lab14-rg
export SUB_ID=$(az account show --query id -o tsv)
export SHORT=$(echo "$SUB_ID" | tr -d '-' | cut -c1-8)
export SERVER="practicals-sql-$SHORT"
export DB=practicals-db
az group create --name "$RG" --location "$LOCATION" \
  --tags Project=azure-practicals Lab=14 -o none
echo "Server: $SERVER.database.windows.net"
```

**You should see:** `Server: practicals-sql-1a2b3c4d.database.windows.net`. The server name must be unique in all of Azure, so it uses part of your subscription ID.

### Step 2: Make the logical server

A SQL **logical server** is not a machine. It is a name and a set of settings (sign-in, firewall) that holds your databases.

The admin password is made here from random letters and numbers, and kept only in your shell. If you lose it (for example, Cloud Shell restarts), step 9 shows how to set a new one.

```bash
export SQL_ADMIN=practicalsadmin
export SQL_PASSWORD="Lab14-$(openssl rand -hex 12)"
az sql server create --resource-group "$RG" --name "$SERVER" --location "$LOCATION" \
  --admin-user "$SQL_ADMIN" --admin-password "$SQL_PASSWORD" \
  --minimal-tls-version 1.2 --tags Project=azure-practicals Lab=14 \
  --query "{Server:fullyQualifiedDomainName, Tls:minimalTlsVersion, Public:publicNetworkAccess}" -o table
```

**You should see**, after one to two minutes:

```text
Server                                       Tls    Public
-------------------------------------------  -----  --------
practicals-sql-1a2b3c4d.database.windows.net  1.2    Enabled
```

`Public` `Enabled` means the server has a public name, but its firewall still blocks everyone until you add a rule (step 4).

### Step 3: Make the free database

```bash
az sql db create --resource-group "$RG" --server "$SERVER" --name "$DB" \
  --edition GeneralPurpose --compute-model Serverless --family Gen5 --capacity 2 \
  --use-free-limit --free-limit-exhaustion-behavior AutoPause \
  --backup-storage-redundancy Local --tags Project=azure-practicals Lab=14 \
  --query "{Database:name, Sku:currentServiceObjectiveName, Free:useFreeLimit, WhenFreeRunsOut:freeLimitExhaustionBehavior, PauseAfterMinutes:autoPauseDelay}" -o table
```

**You should see:**

```text
Database       Sku          Free    WhenFreeRunsOut    PauseAfterMinutes
-------------  -----------  ------  -----------------  -------------------
practicals-db  GP_S_Gen5_2  True    AutoPause          60
```

What the options mean:

- `--edition GeneralPurpose --compute-model Serverless`: **serverless** compute. The database grows and shrinks its CPU with the load, and **pauses** (costs nothing for compute) after an hour with no connections.
- `--capacity 2`: at most 2 vCores.
- `--use-free-limit`: use the free monthly amount. Only one database per server can, and only 10 per subscription.
- `--free-limit-exhaustion-behavior AutoPause`: if the free amount runs out, pause until next month. `BillOverUsage` would keep it running and bill you.
- `--backup-storage-redundancy Local`: keep backups in Singapore only. Real systems often use `Geo`, so backups survive a region loss.

### Step 4: Open the firewall for your Cloud Shell only

A new server blocks every address. You add a **firewall rule** for the one public address your Cloud Shell uses.

```bash
export MY_IP=$(curl -s https://api.ipify.org)
echo "Cloud Shell's public address: $MY_IP"
az sql server firewall-rule create --resource-group "$RG" --server "$SERVER" \
  --name cloud-shell --start-ip-address "$MY_IP" --end-ip-address "$MY_IP" -o none
az sql server firewall-rule list --resource-group "$RG" --server "$SERVER" \
  --query "[].{Rule:name, From:startIpAddress, To:endIpAddress}" -o table
```

**You should see** your address, then one rule `cloud-shell` with the same address in `From` and `To`.

Cloud Shell gets a new address when it restarts. If you connect later and see `Client with IP address ... is not allowed`, run this step again.

### Step 5: Connect and make a table

`sqlcmd` is Microsoft's command-line tool for SQL Server. `-Q` runs one query and exits.

```bash
# needs sqlcmd
sqlcmd -S "$SERVER.database.windows.net" -d "$DB" -U "$SQL_ADMIN" -P "$SQL_PASSWORD" -Q "
CREATE TABLE dbo.Orders (Id INT IDENTITY PRIMARY KEY, Customer NVARCHAR(50), Amount DECIMAL(9,2));
INSERT INTO dbo.Orders (Customer, Amount) VALUES ('Asha', 25.50), ('Ben', 12.00), ('Asha', 7.25);
SELECT Customer, COUNT(*) AS Orders, SUM(Amount) AS Total FROM dbo.Orders GROUP BY Customer;"
```

**You should see**, after up to a minute the first time (a paused database takes a moment to wake up):

```text
(3 rows affected)
Customer        Orders      Total
--------------- ----------- -----------
Asha                      2       32.75
Ben                       1       12.00

(2 rows affected)
```

If the first try says the database is not available, wait 30 seconds and run it again. It was waking up.

### Step 6: Read the database's settings

```bash
az sql db show --resource-group "$RG" --server "$SERVER" --name "$DB" \
  --query "{Status:status, ZoneRedundant:zoneRedundant, Backups:requestedBackupStorageRedundancy, RestoreFrom:earliestRestoreDate}" -o table
```

**You should see** `Online`, `False`, `Local`, and a date and time a few minutes ago. `RestoreFrom` is the **earliest point-in-time restore**: Azure takes backups by itself, and you could make a copy of the database as it was at any minute since then (up to 7 days back by default).

### Step 7: Learn how a database survives failures

Nothing to type in this step. Architects write down two numbers for every system (lab 23 goes deeper):

- **RTO** (recovery time objective): how long the app may be down.
- **RPO** (recovery point objective): how much data, measured in time, you may lose.

| Failure | What protects you | Typical RPO and RTO | Extra cost |
| --- | --- | --- | --- |
| A server or disk inside Azure dies | Built in: Azure keeps copies and moves the database | Zero data lost, seconds | None |
| A whole availability zone goes down | **Zone redundancy** (`--zone-redundant true`): copies in three zones | Zero data lost, seconds | Yes. Not allowed on the free offer |
| A whole region goes down | **Active geo-replication** or a **failover group**: a readable copy in another region, kept up to date | Seconds of data, about an hour or less to switch | A second database, billed in full |
| Someone deletes rows by mistake | **Point-in-time restore** from the automatic backups | Back to any minute in the last 7 days | Backup storage beyond the free amount |
| A region is lost and you have no replica | **Geo-restore** from geo-redundant backups (`Geo` in step 3) | Up to about an hour of data, hours to restore | Geo backup storage |

A **failover group** wraps geo-replication with two fixed names (one always points at the writable copy), so the app does not need a new connection string after a switch.

### Step 8: Turn off public access

The most secure setting is no public access at all: apps reach the server through a **private endpoint** inside a virtual network (lab 15). See what happens when you turn public access off:

```bash
az sql server update --resource-group "$RG" --name "$SERVER" --enable-public-network false \
  --query publicNetworkAccess -o tsv
```

**You should see:** `Disabled`

```bash
# needs sqlcmd
sqlcmd -S "$SERVER.database.windows.net" -d "$DB" -U "$SQL_ADMIN" -P "$SQL_PASSWORD" -Q "SELECT 1" || echo "Blocked, as expected"
```

**You should see** an error that says the connection was denied because public network access is off, then `Blocked, as expected`. Your firewall rule no longer matters: nothing from outside gets in.

Turn it back on for the rest of the lab:

```bash
az sql server update --resource-group "$RG" --name "$SERVER" --enable-public-network true \
  --query publicNetworkAccess -o tsv
```

**You should see:** `Enabled`

### Step 9: If you lost the password

Only do this step if `SQL_PASSWORD` is empty (`echo "$SQL_PASSWORD"` prints nothing), for example after Cloud Shell restarted. Run step 1 first.

```bash
export SQL_ADMIN=practicalsadmin
export SQL_PASSWORD="Lab14-$(openssl rand -hex 12)"
az sql server update --resource-group "$RG" --name "$SERVER" --admin-password "$SQL_PASSWORD" -o none
echo "New password set"
```

**You should see:** `New password set`. In lab 21 you learn to keep secrets like this in **Key Vault** instead of in your shell.

## Optional paid part: A copy in another region

Do this part only if you want to see geo-replication and a switch-over. Skip it and nothing later in the course breaks: no other lab needs it.

| Cost | |
| --- | --- |
| Basic database in Singapore | USD 0.161 a day (about USD 4.90 a month) |
| Basic geo-replica in Hong Kong (`eastasia`) | USD 0.161 a day |
| Second logical server | USD 0 |
| This part, if you delete both databases within an hour | About USD 0.02 (databases are billed by the hour) |

The free database cannot be geo-replicated, so this part uses a small **Basic** database.

#### Paid step 1: Make a Basic database and a second server in Hong Kong

```bash
export DR_LOCATION=eastasia
export DR_SERVER="practicals-sql-dr-$SHORT"
az sql db create --resource-group "$RG" --server "$SERVER" --name practicals-geo-db \
  --edition Basic --backup-storage-redundancy Local --tags Project=azure-practicals Lab=14 -o none
az sql server create --resource-group "$RG" --name "$DR_SERVER" --location "$DR_LOCATION" \
  --admin-user "$SQL_ADMIN" --admin-password "$SQL_PASSWORD" \
  --minimal-tls-version 1.2 --tags Project=azure-practicals Lab=14 -o none
echo "Primary: $SERVER  Secondary: $DR_SERVER"
```

**You should see:** `Primary: practicals-sql-1a2b3c4d  Secondary: practicals-sql-dr-1a2b3c4d`. The money clock starts now.

#### Paid step 2: Start geo-replication

```bash
az sql db replica create --resource-group "$RG" --server "$SERVER" --name practicals-geo-db \
  --partner-server "$DR_SERVER" --partner-resource-group "$RG" --backup-storage-redundancy Local -o none
az sql db replica list-links --resource-group "$RG" --server "$SERVER" --name practicals-geo-db \
  --query "[].{Partner:partnerServer, PartnerRegion:partnerLocation, ThisRole:role, State:replicationState}" -o table
```

**You should see**, after two to five minutes:

```text
Partner                      PartnerRegion    ThisRole    State
---------------------------  ---------------  ----------  -------
practicals-sql-dr-1a2b3c4d   East Asia        Primary     CATCH_UP
```

`CATCH_UP` means the copy in Hong Kong is up to date and keeps receiving every change.

#### Paid step 3: Switch over to Hong Kong

A planned **failover** makes the copy the writable primary. You run it on the server that should become primary.

```bash
az sql db replica set-primary --resource-group "$RG" --server "$DR_SERVER" --name practicals-geo-db
az sql db replica list-links --resource-group "$RG" --server "$DR_SERVER" --name practicals-geo-db \
  --query "[].{Partner:partnerServer, ThisRole:role}" -o table
```

**You should see**, after a minute or two, that `practicals-sql-dr-...` is now `Primary` and its partner in Singapore is the secondary.

#### Paid step 4: Stop paying

```bash
az sql db delete --resource-group "$RG" --server "$SERVER" --name practicals-geo-db --yes
az sql db delete --resource-group "$RG" --server "$DR_SERVER" --name practicals-geo-db --yes
az sql db list --resource-group "$RG" --server "$DR_SERVER" --query "[?name!='master'].name" -o tsv
```

**You should see** an empty line: no database is left on the Hong Kong server. The clean-up deletes the empty server.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `The server name ... is already in use` or `NameAlreadyExists` | Someone else has this name | Add a letter to `SERVER` in step 1, for example `practicals-sql-x$SHORT` |
| `Password validation failed` | The password is too simple | Copy step 2 again. It makes a strong password |
| `A free database already exists` or `FreeDatabaseCountExceeded` | You already use the free offer on another database in this subscription | Delete the other one, or skip `--use-free-limit` (it then costs money) |
| `ProvisioningDisabled` or `RegionDoesNotAllowProvisioning` | Singapore takes no new SQL servers on your subscription right now | Run step 1 with `export LOCATION=eastasia` |
| `Client with IP address '...' is not allowed to access the server` | The firewall rule is for another address | Run step 4 again |
| `Database 'practicals-db' on server ... is not currently available` | The database was paused and is waking up | Wait 30 seconds and try again |
| `Login failed for user 'practicalsadmin'` | `SQL_PASSWORD` is empty or old | Run step 9 |
| `sqlcmd: command not found` | You are not in Cloud Shell | Use Cloud Shell, or install `sqlcmd` from Microsoft Learn |
| `Deny Public Network Access is set to Yes` | Step 8 turned public access off | Run the last block of step 8 |

## Check

```bash
bash labs/14-managed-sql-database/check.sh
```

**You should see:** `PASS: practicals-db is on the free offer (pauses when the free amount runs out), with 1 firewall rule(s)`

## Clean up

Deleting the group deletes the server, the database, its backups, and the Hong Kong server if you made one.

```bash
bash labs/14-managed-sql-database/cleanup.sh
```

**You should see:** `Deleted resource group practicals-lab14-rg`

## New words

- **Azure SQL Database:** Microsoft SQL Server as a managed service.
- **Logical server:** a name, sign-in and firewall that holds SQL databases. Not a machine.
- **Serverless (SQL):** compute that grows and shrinks with load, and pauses when idle.
- **vCore:** one virtual CPU. SQL Database prices compute in vCores.
- **Free offer (SQL):** 100,000 vCore-seconds, 32 GB of data and 32 GB of backups a month for each of up to 10 databases.
- **Server firewall rule:** an address range allowed to reach the server.
- **Public network access:** whether the server takes connections from outside private networks at all.
- **Point-in-time restore:** make a copy of a database as it was at an earlier minute.
- **Zone redundancy:** copies of the database in three availability zones.
- **Active geo-replication:** a readable copy of the database in another region, kept up to date.
- **Failover group:** geo-replication with fixed names, so apps follow the primary after a switch.
- **Failover:** making the copy the new primary.
- **RTO and RPO:** how long you may be down, and how much data (in time) you may lose.

## What you learned

- A managed database removes patching and backups, but you still design access, resilience and cost.
- Serverless compute with auto-pause, plus the free offer, makes a real SQL database cost nothing for small work.
- Firewall rules and turning off public access are the first and strongest locks.
- Zones protect against a building failure, geo-replication against a region failure, and backups against mistakes.

**Try it yourself:** run `SELECT name, create_date FROM sys.tables;` with `sqlcmd` (copy the step 5 command and change the query). Then look up `sys.dm_db_resource_stats` on Microsoft Learn and query it to see how hard the database worked in the last hour.
