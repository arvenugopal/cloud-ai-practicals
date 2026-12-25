# Lab 04: Storage

## What you will build

A private storage account that keeps old versions of your files, cleans up old versions by itself, and can share one file safely for five minutes.

## Before you start

- [ ] Labs 01 to 03 are done.
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0. A storage account has no monthly fee. You pay only for what you store, and a few small files cost less than one cent. The free account also covers 5 GB of this kind of storage for 12 months. |

## Steps

### Step 1: Set up the shell

```bash
export LOCATION=southeastasia
export RG=practicals-lab04-rg
export SUB_ID=$(az account show --query id -o tsv)
export SA="practicals$(echo "$SUB_ID" | tr -d '-' | cut -c1-8)04"
mkdir -p lab-files
echo "Your storage account will be called: $SA"
```

**You should see:** `Your storage account will be called: practicals1a2b3c4d04`

Storage account names must be unique across all of Azure, use only lowercase letters and numbers (no dashes), and have 3 to 24 characters. Putting part of your subscription ID in the name makes it unique.

### Step 2: Make the resource group and the storage account

```bash
az group create --name "$RG" --location "$LOCATION" \
  --tags Project=azure-practicals Lab=04 -o none
az storage account create --name "$SA" --resource-group "$RG" --location "$LOCATION" \
  --sku Standard_LRS --kind StorageV2 \
  --min-tls-version TLS1_2 --allow-blob-public-access false \
  --tags Project=azure-practicals Lab=04 \
  --query "{Name:name, Sku:sku.name, PublicBlobs:allowBlobPublicAccess, Tls:minimumTlsVersion}" -o table
```

**You should see**, after about 30 seconds:

```text
Name                 Sku           PublicBlobs    Tls
-------------------  ------------  -------------  ------
practicals1a2b3c4d04 Standard_LRS  False          TLS1_2
```

- `Standard_LRS` keeps three copies of your data in one data centre. It is the cheapest choice.
- `--allow-blob-public-access false` means nobody can ever make a file in this account public by mistake.
- `--min-tls-version TLS1_2` refuses old, weak encryption.

### Step 3: Give yourself the right to read and write files

Being the **Owner** of the subscription lets you manage the account, but Azure keeps reading and writing the files themselves as a separate right. Give it to yourself, on this account only:

```bash
export ME=$(az ad signed-in-user show --query id -o tsv)
export SA_ID=$(az storage account show --name "$SA" --resource-group "$RG" --query id -o tsv)
az role assignment create --assignee-object-id "$ME" --assignee-principal-type User \
  --role "Storage Blob Data Contributor" --scope "$SA_ID" -o none
echo "Waiting one minute for the new role to reach the storage service ..."
sleep 60
echo "Ready"
```

**You should see:** `Ready` after one minute.

### Step 4: Turn on versioning

With **versioning**, Azure keeps the old copy every time you overwrite or delete a file.

```bash
az storage account blob-service-properties update --account-name "$SA" --resource-group "$RG" \
  --enable-versioning true --query isVersioningEnabled -o tsv
```

**You should see:** `true`

### Step 5: Make a private container and upload a file

A **container** is a folder inside the storage account. A file in it is called a **blob**.

```bash
az storage container create --account-name "$SA" --name files \
  --public-access off --auth-mode login -o none
echo "Hello from version 1" > lab-files/hello.txt
az storage blob upload --account-name "$SA" --container-name files --name hello.txt \
  --file lab-files/hello.txt --overwrite --auth-mode login -o none
az storage blob list --account-name "$SA" --container-name files --auth-mode login \
  --query "[].{Name:name, Size:properties.contentLength}" -o table
```

**You should see:**

```text
Name       Size
---------  ------
hello.txt  21
```

`--auth-mode login` means "use my Azure login", not a secret account key.

### Step 6: Prove the file is private

Every blob has a web address. Try to open it without signing in:

```bash
# real account only
curl -s -o /dev/null -w "%{http_code}\n" "https://$SA.blob.core.windows.net/files/hello.txt"
```

**You should see:** `409` (some accounts show `404`). Both numbers mean "no". Good: strangers cannot read your file.

### Step 7: Overwrite the file and see both versions

```bash
echo "Hello from version 2" > lab-files/hello.txt
az storage blob upload --account-name "$SA" --container-name files --name hello.txt \
  --file lab-files/hello.txt --overwrite --auth-mode login -o none
az storage blob list --account-name "$SA" --container-name files --include v --auth-mode login \
  --query "[].{Name:name, Version:versionId, Current:isCurrentVersion}" -o table
```

**You should see** two versions. The one with `Current` set to `True` is version 2:

```text
Name       Version                       Current
---------  ----------------------------  ---------
hello.txt  2026-12-26T10:15:02.1234567Z
hello.txt  2026-12-26T10:16:40.7654321Z  True
```

A version ID is the date and time that version was written.

### Step 8: Get the old version back

```bash
OLD=$(az storage blob list --account-name "$SA" --container-name files --include v --auth-mode login \
  --query "[?isCurrentVersion!=\`true\`] | [0].versionId" -o tsv)
az storage blob download --account-name "$SA" --container-name files --name hello.txt \
  --version-id "$OLD" --file lab-files/old.txt --auth-mode login -o none
az storage blob upload --account-name "$SA" --container-name files --name hello.txt \
  --file lab-files/old.txt --overwrite --auth-mode login -o none
az storage blob download --account-name "$SA" --container-name files --name hello.txt \
  --file lab-files/now.txt --auth-mode login -o none
cat lab-files/now.txt
```

**You should see:** `Hello from version 1`. You just undid a mistake. (Version 2 is still kept as an old version.)

### Step 9: Let Azure delete old versions by itself

Old versions cost money too. A **lifecycle rule** deletes them 30 days after they stop being the current version.

```bash
cat > lab-files/policy.json <<'JSON'
{
  "rules": [{
    "name": "delete-old-versions",
    "enabled": true,
    "type": "Lifecycle",
    "definition": {
      "filters": {"blobTypes": ["blockBlob"]},
      "actions": {"version": {"delete": {"daysAfterCreationGreaterThan": 30}}}
    }
  }]
}
JSON
az storage account management-policy create --account-name "$SA" --resource-group "$RG" \
  --policy @lab-files/policy.json --query "policy.rules[].name" -o tsv
```

**You should see:** `delete-old-versions`

Azure checks lifecycle rules about once a day, so nothing happens straight away.

### Step 10: Share one file for five minutes

A **SAS link** (shared access signature) lets one person download one file for a short time, while the account stays private. This one is signed with your login, not with an account key, and runs out after five minutes.

```bash
EXPIRY=$(date -u -d "+5 minutes" +%Y-%m-%dT%H:%MZ)
LINK=$(az storage blob generate-sas --account-name "$SA" --container-name files --name hello.txt \
  --permissions r --expiry "$EXPIRY" --auth-mode login --as-user --full-uri -o tsv)
echo "$LINK" | cut -c1-90
```

**You should see** a long web address that starts with `https://practicals...blob.core.windows.net/files/hello.txt?`.

```bash
# real account only
curl -s "$LINK"
```

**You should see:** `Hello from version 1`. After five minutes the same link returns an `AuthenticationFailed` error.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `The storage account named ... is already taken` | Someone else has this name | Change `SA` in step 1, for example put `x` before `04`, and go on |
| `You do not have the required permissions needed to perform this operation` | The data role from step 3 has not reached storage yet | Wait two more minutes and run the step again |
| `(AuthorizationPermissionMismatch)` | Same as above, or step 3 was skipped | Run step 3, wait two minutes, and try again |
| `ResourceGroupNotFound` or `--account-name` is empty | Cloud Shell restarted and lost the variables | Run step 1 again (and `export ME=...` from step 3) |
| Only one version in step 7 | Versioning was not on before the upload | Run step 4, then step 7 again |
| `curl` prints `200` in step 6 | The file is public | Run `az storage account update --name "$SA" --resource-group "$RG" --allow-blob-public-access false` |

## Check

```bash
bash labs/04-storage/check.sh
```

**You should see:** `PASS: practicals1a2b3c4d04 is private, uses TLS 1.2, is versioned and has a lifecycle rule`

## Clean up

Deleting the resource group deletes the storage account, every file and every version in it.

```bash
bash labs/04-storage/cleanup.sh
```

**You should see:** `Deleted resource group practicals-lab04-rg`

## New words

- **Storage account:** Azure's file storage. It holds containers, and its name is unique across all of Azure.
- **Container:** a folder inside a storage account.
- **Blob:** one file in a container.
- **LRS (locally redundant storage):** three copies of your data in one data centre.
- **Data role:** a role, like **Storage Blob Data Contributor**, that lets you read and write the files themselves.
- **Versioning:** Azure keeps every old copy of a file.
- **Lifecycle rule:** an instruction that moves or deletes files after a number of days.
- **SAS link (shared access signature):** a link that works for one file, for a short time.

## What you learned

- Turn off public access once, on the whole account, and no file can leak by mistake.
- Versioning lets you undo overwrites and deletes.
- Lifecycle rules stop old data from costing money forever.

**Try it yourself:** delete `hello.txt` with `az storage blob delete`, then list with `--include v`. The file is gone from the normal list, but its versions are still there. Download one of them to get the file back.
