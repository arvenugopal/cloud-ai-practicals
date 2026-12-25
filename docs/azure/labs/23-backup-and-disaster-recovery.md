# Lab 23: Backup and disaster recovery

## What you will build

The pieces architects use to get data and apps back after something goes wrong:

- a **Recovery Services vault** with its storage redundancy and soft-delete settings, and its **backup policies**;
- a storage account with **read-access geo-redundant storage** (RA-GRS), whose second copy lives in Hong Kong, and its last sync time;
- a written **RTO** and **RPO** for an app, and the disaster-recovery pattern that meets them, including **Azure Site Recovery**.

In the **Optional paid part** you back up an Azure file share, delete a file, and restore it from the backup.

## Before you start

- [ ] Labs 01 to 04 and lab 14 (step 7, RTO and RPO) are done.
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | Free tier. An empty Recovery Services vault costs nothing: you pay only for what it protects. The RA-GRS storage account holds one tiny file: less than one US cent. Backup policies and settings are free. |
| **Optional paid part** (Azure Files backup) | USD 3 a month for the protected storage account (Microsoft charges 60 % of USD 5 for an account under 250 GB), plus the snapshots, which are tiny here. If you stop protection the same day, you pay a small part of that; in the worst case one month, USD 3. |

For comparison (Southeast Asia): backing up a server costs USD 5 a month (up to 50 GB) or USD 10 (50 to 500 GB), plus storage from USD 0.0224 per GB a month (LRS); **Azure Site Recovery** costs USD 25 a month for each protected server, plus storage in the second region.

## Why this matters

Three kinds of bad day need three different answers:

| Bad day | Example | What protects you |
| --- | --- | --- |
| Data is damaged or deleted | A wrong script deletes rows, ransomware encrypts files | **Backups**, kept separately, with soft delete so attackers cannot delete them too |
| A building fails | Power loss in one availability zone | **Zone redundancy** (labs 13 and 14) |
| A whole region fails | A disaster takes out Singapore | **Geo-redundancy** and **disaster recovery** to another region |

Redundancy is not backup: a redundant copy faithfully copies a deletion too. You need both.

## Steps

### Step 1: Set up the shell

```bash
export LOCATION=southeastasia
export RG=practicals-lab23-rg
export VAULT=practicals-lab23-rsv
export SUB_ID=$(az account show --query id -o tsv)
export SHORT=$(echo "$SUB_ID" | tr -d '-' | cut -c1-8)
export STORAGE="practicals${SHORT}23"
mkdir -p lab-files
az group create --name "$RG" --location "$LOCATION" \
  --tags Project=azure-practicals Lab=23 -o none
echo "Vault: $VAULT  Storage: $STORAGE"
```

**You should see:** `Vault: practicals-lab23-rsv  Storage: practicals1a2b3c4d23`

### Step 2: Make a Recovery Services vault

A **Recovery Services vault** keeps backups of servers, file shares and databases, separate from the things it protects, with its own access control.

```bash
az backup vault create --resource-group "$RG" --name "$VAULT" --location "$LOCATION" \
  --tags Project=azure-practicals Lab=23 -o none
az backup vault show --resource-group "$RG" --name "$VAULT" \
  --query "{Vault:name, Region:location, State:properties.provisioningState}" -o table
```

**You should see** the vault in `southeastasia`, `Succeeded`.

### Step 3: Choose the vault's storage redundancy and soft delete

These must be set **before** the vault protects anything.

```bash
az backup vault backup-properties show --resource-group "$RG" --name "$VAULT" \
  --query "{Redundancy:properties.storageModelType, CrossRegionRestore:properties.crossRegionRestoreFlag}" -o table
az backup vault backup-properties set --resource-group "$RG" --name "$VAULT" \
  --backup-storage-redundancy LocallyRedundant --soft-delete-feature-state Disable -o none
az backup vault backup-properties show --resource-group "$RG" --name "$VAULT" \
  --query "{Redundancy:properties.storageModelType, SoftDelete:properties.softDeleteFeatureState}" -o table
```

**You should see** `GeoRedundant` first (the default), then `LocallyRedundant` and soft delete `Disabled`.

- **Geo-redundant** backups (the default) are copied to the paired region, so they survive a region loss, and **Cross Region Restore** can restore them there. They cost twice as much as locally redundant ones. A lab does not need that.
- **Soft delete** keeps deleted backups for 14 more days, so an attacker (or a mistake) cannot destroy them at once. Always keep it on in real life. It is off here only so the clean-up can delete the vault the same day.

### Step 4: Read the backup policies

A **backup policy** says when backups run and how long they are kept. New vaults come with some.

```bash
az backup policy list --resource-group "$RG" --vault-name "$VAULT" \
  --query "[].{Policy:name, For:properties.backupManagementType}" -o table
az backup policy show --resource-group "$RG" --vault-name "$VAULT" --name DefaultPolicy \
  --query "{RunsAt:properties.schedulePolicy.scheduleRunTimes[0], KeepDays:properties.retentionPolicy.dailySchedule.retentionDuration.count}" -o table
```

**You should see** a few policies such as `DefaultPolicy` and `EnhancedPolicy` for `AzureIaasVM` (servers), then that `DefaultPolicy` runs once a day and keeps each backup for 30 days. Real policies often keep daily backups for 30 days, weekly for 12 weeks, monthly for 12 months and yearly for 7 years.

### Step 5: Make a storage account with a copy in another region

**RA-GRS** keeps three copies in Singapore, copies everything to the **paired region** (Hong Kong) a few minutes behind, keeps three more there, and lets you read the Hong Kong copy at a second address.

```bash
az storage account create --name "$STORAGE" --resource-group "$RG" --location "$LOCATION" \
  --sku Standard_RAGRS --kind StorageV2 --min-tls-version TLS1_2 --allow-blob-public-access false \
  --tags Project=azure-practicals Lab=23 -o none
az storage account show --name "$STORAGE" --resource-group "$RG" \
  --query "{Sku:sku.name, Primary:primaryLocation, Secondary:secondaryLocation, SecondaryRead:secondaryEndpoints.blob}" -o yaml
```

**You should see:**

```text
Primary: southeastasia
SecondaryRead: https://practicals1a2b3c4d23-secondary.blob.core.windows.net/
Secondary: eastasia
Sku: Standard_RAGRS
```

### Step 6: See how far behind the second copy is

The copy to Hong Kong is **asynchronous**: Singapore does not wait for it. The **last sync time** says up to when the second copy is complete. Everything written after it could be lost if Singapore disappeared right now: that gap is your storage RPO.

```bash
az storage account show --name "$STORAGE" --resource-group "$RG" --expand geoReplicationStats \
  --query "geoReplicationStats.{Status:status, LastSync:lastSyncTime, CanFailOver:canFailover}" -o table
```

**You should see** `Live`, a time a few minutes ago, and `True`. On a brand-new account the status may be `Bootstrap` for a while; run it again in 10 minutes.

If Singapore were lost, you (or Microsoft) could run a **failover**: `az storage account failover --name "$STORAGE"`. Hong Kong would become the primary, as locally redundant, and anything newer than the last sync time would be gone. Do not run it in this lab: it takes about an hour and changes the account.

### Step 7: Compare the storage redundancy options

Nothing to type in this step.

| Option | Copies | Survives | Read from the second region |
| --- | --- | --- | --- |
| **LRS** (locally redundant) | 3 in one building | A disk or server failure | No |
| **ZRS** (zone-redundant) | 3, one in each zone | A building (zone) failure | No |
| **GRS** (geo-redundant) | LRS here + LRS in the paired region | A region failure (after a failover) | No |
| **RA-GRS** | Same as GRS | Same as GRS | Yes, at the `-secondary` address |
| **GZRS / RA-GZRS** | ZRS here + LRS in the paired region | A zone failure with no downtime, and a region failure | No / Yes |

Each step down the table costs more per GB. Pick by the bad days in **Why this matters**.

### Step 8: Write down RTO and RPO, and pick a pattern

Nothing to type in this step, but write your answers in a file if you like (`nano lab-files/lab23-dr-plan.md`).

**RTO** is how long the app may be down. **RPO** is how much data, measured in time, you may lose. The tighter they are, the more the design costs:

| Pattern | How it works | Typical RTO | Typical RPO | Cost |
| --- | --- | --- | --- | --- |
| **Backup and restore** | Restore from backups into a new region when needed | Hours to days | Hours (time since the last backup) | Lowest |
| **Pilot light** | Data is replicated (like geo-replication in lab 14); servers are made only during a disaster | Hours | Minutes | Low |
| **Warm standby** | A small copy of the whole app runs in the second region and is scaled up during a disaster | Minutes to an hour | Seconds to minutes | Medium |
| **Active-active** | Full copies run in two regions, with Front Door (lab 17) sending users to both | Seconds to near zero | Near zero | Highest |

**Azure Site Recovery** (ASR) is Azure's service for the pilot-light and warm-standby patterns for servers: it copies each server's disks to another region continuously (RPO in seconds to minutes), and on a **failover** it makes the servers there from the copies. A **recovery plan** sets the order (database first, then app, then web) and can run scripts. You should run a **test failover** (into an isolated network, with no effect on production) at least twice a year. It costs USD 25 a month for each protected server in Southeast Asia, plus storage, so this lab only describes it.

Now try it on an example: a company's online shop takes USD 2,000 an hour in orders, and the business says losing 10 minutes of orders is acceptable but losing a day is not. What RPO and RTO would you write down, and which pattern fits? (One reasonable answer: RPO 10 minutes, RTO 1 hour, warm standby with geo-replicated SQL and Site Recovery or a scaled-down app copy, plus daily backups against mistakes.)

## Optional paid part: Back up and restore a file share

Do this part only if you want to see a real backup and restore. Skip it and nothing later in the course breaks: no other lab needs it.

| Cost | |
| --- | --- |
| Azure Files backup, storage account under 250 GB | USD 3 a month (60 % of USD 5) for the protected account |
| Share snapshots, kept in your own storage account | A few kilobytes here: far less than one US cent |
| This part, if you stop protection the same day | A small part of USD 3; at worst USD 3 |

#### Paid step 1: Make a file share and put a file in it

```bash
az storage share-rm create --resource-group "$RG" --storage-account "$STORAGE" --name docs --quota 1 -o none
echo "Version 1 of the important notes" > lab-files/lab23-notes.txt
az storage file upload --account-name "$STORAGE" --share-name docs --source lab-files/lab23-notes.txt -o none
az storage file list --account-name "$STORAGE" --share-name docs --query "[].name" -o tsv
```

**You should see:** `lab23-notes.txt`. (The CLI may warn that it used the account key; that is fine here.)

#### Paid step 2: Make a policy and protect the share

```bash
az backup policy create --resource-group "$RG" --vault-name "$VAULT" --name practicals-files-daily \
  --policy @labs/23-backup-and-disaster-recovery/fileshare-policy.json \
  --backup-management-type AzureStorage --workload-type AzureFileShare -o none
az backup protection enable-for-azurefileshare --resource-group "$RG" --vault-name "$VAULT" \
  --storage-account "$STORAGE" --azure-file-share docs --policy-name practicals-files-daily -o none
az backup item list --resource-group "$RG" --vault-name "$VAULT" --backup-management-type AzureStorage \
  --query "[].{Item:properties.friendlyName, State:properties.protectionState, Policy:properties.policyName}" -o table
```

**You should see**, after one to two minutes, the item `docs` with the policy `practicals-files-daily`. The money clock starts now.

#### Paid step 3: Back up now

```bash
export CONTAINER=$(az backup item list --resource-group "$RG" --vault-name "$VAULT" \
  --backup-management-type AzureStorage --query "[0].properties.containerName" -o tsv)
export ITEM=$(az backup item list --resource-group "$RG" --vault-name "$VAULT" \
  --backup-management-type AzureStorage --query "[0].name" -o tsv)
az backup protection backup-now --resource-group "$RG" --vault-name "$VAULT" \
  --container-name "$CONTAINER" --item-name "$ITEM" \
  --backup-management-type AzureStorage --workload-type AzureFileShare \
  --query "properties.{Job:operation, Status:status}" -o table
```

**You should see** a `Backup` job, `InProgress` or `Completed`. It takes about a minute. Check with:

```bash
az backup job list --resource-group "$RG" --vault-name "$VAULT" \
  --query "[0].properties.{Job:operation, Status:status, Item:entityFriendlyName}" -o table
```

**You should see** `Backup`, `Completed`, `docs`.

#### Paid step 4: Lose the file, then restore it

```bash
az storage file delete --account-name "$STORAGE" --share-name docs --path lab23-notes.txt -o none
az storage file list --account-name "$STORAGE" --share-name docs --query "length(@)" -o tsv
export POINT=$(az backup recoverypoint list --resource-group "$RG" --vault-name "$VAULT" \
  --container-name "$CONTAINER" --item-name "$ITEM" \
  --backup-management-type AzureStorage --workload-type AzureFileShare --query "[0].name" -o tsv)
az backup restore restore-azurefiles --resource-group "$RG" --vault-name "$VAULT" \
  --container-name "$CONTAINER" --item-name "$ITEM" --rp-name "$POINT" \
  --restore-mode OriginalLocation --resolve-conflict Overwrite \
  --source-file-type File --source-file-path lab23-notes.txt \
  --query "properties.{Job:operation, Status:status}" -o table
```

**You should see** `0` (the share is empty), then a `Restore` job. After a minute or two:

```bash
# real account only
az storage file download --account-name "$STORAGE" --share-name docs --path lab23-notes.txt \
  --dest /dev/stdout -o none
```

**You should see:** `Version 1 of the important notes`. The file is back, as it was at the backup.

#### Paid step 5: Stop paying

Stopping protection with `--delete-backup-data true` deletes the backups, and unregistering the storage account lets the vault be deleted later.

```bash
az backup protection disable --resource-group "$RG" --vault-name "$VAULT" \
  --container-name "$CONTAINER" --item-name "$ITEM" \
  --backup-management-type AzureStorage --workload-type AzureFileShare \
  --delete-backup-data true --yes -o none
az backup container unregister --resource-group "$RG" --vault-name "$VAULT" \
  --container-name "$CONTAINER" --backup-management-type AzureStorage --yes -o none
az backup item list --resource-group "$RG" --vault-name "$VAULT" --backup-management-type AzureStorage \
  --query "length(@)" -o tsv
```

**You should see:** `0`

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `BMSUserErrorVaultHasProtectedItems` or similar in step 3 | Redundancy can only change before anything is protected | Fine if you did the paid part first; skip that part of step 3 |
| `Soft delete is in AlwaysON state` | The vault was set so soft delete can never be turned off | Make a new vault with another name. The old one can be deleted 14 days after its last backup is deleted |
| Step 6 shows `Bootstrap` or `Unavailable` | The first copy to Hong Kong is still being made | Wait 10 minutes and try again |
| `The specified share already exists` | You ran paid step 1 before | Fine. Go on |
| `UserErrorStorageAccountIsNotRegistered` or similar in paid step 2 | Registration of the storage account with the vault is still running | Wait two minutes and run the `enable-for-azurefileshare` line again |
| Paid step 3 says `BMSUserErrorConflictingProtectionOperation` | A backup is already running | Wait two minutes and check the job list |
| The clean-up says the vault cannot be deleted | It still has backups, or deleted backups kept by soft delete | Run paid step 5. If soft delete was on, the vault can be deleted 14 days later; it costs nothing meanwhile |

## Check

```bash
bash labs/23-backup-and-disaster-recovery/check.sh
```

**You should see:** `PASS: vault practicals-lab23-rsv is ready (LocallyRedundant), and practicals1a2b3c4d23 keeps a readable copy in eastasia`

## Clean up

The clean-up stops protection and deletes backup data for anything the vault still protects, unregisters storage accounts, then deletes the group (the vault and the storage account).

```bash
bash labs/23-backup-and-disaster-recovery/cleanup.sh
```

**You should see:** `Deleted resource group practicals-lab23-rg`

## New words

- **Backup:** a separate copy of data from a point in time, to restore after damage or deletion.
- **Recovery Services vault:** Azure's store for backups of servers, file shares and databases.
- **Backup policy:** when backups run, and how long they are kept.
- **Recovery point:** one backup you can restore from.
- **Protected item / protected instance:** something a vault backs up. Backup is priced per protected instance.
- **Soft delete (backup):** deleted backups are kept 14 more days.
- **Paired region:** the region Azure pairs with yours for geo-redundancy. Southeast Asia's is East Asia (Hong Kong).
- **LRS, ZRS, GRS, RA-GRS, GZRS:** storage redundancy options (step 7).
- **Asynchronous replication:** copying data to a second place shortly after, without waiting for it.
- **Last sync time:** everything written before it is safe in the second region.
- **Failover:** switching to the copy in the second place.
- **Disaster recovery (DR):** the plan and tools to run again after a region-wide disaster.
- **Azure Site Recovery (ASR):** copies servers to another region and fails them over there.
- **Recovery plan / test failover:** the order of a failover / a practice failover with no effect on production.
- **Backup and restore, pilot light, warm standby, active-active:** DR patterns, from cheapest and slowest to dearest and fastest.

## What you learned

- Redundancy protects against hardware and region failures; only backups protect against deletion and damage.
- Settings like backup redundancy and soft delete must be chosen before you protect anything.
- Geo-replication is asynchronous, so the last sync time is your storage RPO.
- Write RTO and RPO first, then pick the cheapest DR pattern that meets them.

**Try it yourself:** read Microsoft Learn's list of **Azure region pairs**. Which region is paired with yours, and why might a company in Singapore pick Southeast Asia and East Asia over Southeast Asia and Australia East?
