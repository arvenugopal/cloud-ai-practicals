# Lab 21: Key Vault and encryption

## What you will build

An **Azure Key Vault** that holds a **secret** (a database password) and a **key** (for encryption), with access controlled by **Azure RBAC** roles. A small server reads the one secret it is allowed to read with its **managed identity**, and is refused the other. Finally, a storage account encrypts its data with **your own key** from the vault (a **customer-managed key**), instead of Microsoft's.

## Before you start

- [ ] Labs 01 to 06 and lab 15 are done (roles, managed identities, servers, IMDS).
- [ ] No other lab's server is running. This lab's server uses one of the two free 64 GB disks.
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | Free tier. A new account's 12-month free amounts include 10,000 Key Vault operations a month (Standard tier, RSA 2048-bit keys and secrets); without them, operations cost USD 0.03 per 10,000, so this lab's few dozen cost far less than one cent. Software-protected keys have no monthly charge. The server (`Standard_B2ats_v2`, 64 GB disk, no public address) is free tier (USD 0.0118 an hour and USD 10.21 a month for the disk without it). The storage account and identity cost nothing. |

This lab has no optional paid part. For comparison, a key protected by a hardware security module (Premium tier) costs USD 1 a key a month, and an automatic **key rotation** USD 1 each time.

## Why this matters

Passwords, connection strings and API keys end up in code, config files and chat messages, and then leak. Architects keep them in a vault, give each app an identity, and grant that identity only the secrets it needs. Data is always encrypted at rest in Azure with keys Microsoft manages; some rules (banks, health care) require that **you** hold the key, so you can see every use and revoke it. Key Vault does both.

## Steps

### Step 1: Set up the shell

```bash
export LOCATION=southeastasia
export RG=practicals-lab21-rg
export SUB_ID=$(az account show --query id -o tsv)
export SHORT=$(echo "$SUB_ID" | tr -d '-' | cut -c1-8)
export VAULT="practicals-kv-$SHORT"
export STORAGE="practicals${SHORT}21"
export VM=practicals-lab21-vm
export ME=$(az ad signed-in-user show --query id -o tsv)
mkdir -p lab-files
az group create --name "$RG" --location "$LOCATION" \
  --tags Project=azure-practicals Lab=21 -o none
echo "Vault: $VAULT  Storage: $STORAGE"
```

**You should see:** `Vault: practicals-kv-1a2b3c4d  Storage: practicals1a2b3c4d21`

### Step 2: Make the vault

```bash
az keyvault create --resource-group "$RG" --name "$VAULT" --location "$LOCATION" \
  --sku standard --enable-rbac-authorization true \
  --retention-days 7 --enable-purge-protection true \
  --tags Project=azure-practicals Lab=21 \
  --query "{Vault:name, Rbac:properties.enableRbacAuthorization, KeepDeletedDays:properties.softDeleteRetentionInDays, PurgeProtection:properties.enablePurgeProtection}" -o table
```

**You should see:**

```text
Vault                  Rbac    KeepDeletedDays    PurgeProtection
---------------------  ------  -----------------  -----------------
practicals-kv-1a2b3c4d  True    7                  True
```

- `--enable-rbac-authorization true`: who may read or write secrets and keys is decided by Azure **roles**, like everything else (the older way was **access policies** inside the vault).
- **Soft delete** (always on): a deleted vault, secret or key is kept for 7 days and can be recovered.
- **Purge protection**: nobody, not even you, can erase it for good before those 7 days end. A customer-managed key needs this (step 8), so a mistake cannot destroy the key and make the data unreadable. It also means that after the clean-up, the name `practicals-kv-...` stays reserved for 7 days.

### Step 3: Give yourself two roles on the vault

Even the subscription owner cannot read secrets until given a **data** role.

```bash
export VAULT_ID=$(az keyvault show --name "$VAULT" --resource-group "$RG" --query id -o tsv)
az role assignment create --assignee "$ME" --role "Key Vault Secrets Officer" --scope "$VAULT_ID" -o none
az role assignment create --assignee "$ME" --role "Key Vault Crypto Officer" --scope "$VAULT_ID" -o none
echo "Waiting two minutes for the roles to take effect ..."
sleep 120
az role assignment list --scope "$VAULT_ID" --assignee "$ME" --query "[].roleDefinitionName" -o tsv
```

**You should see**, after two minutes, `Key Vault Crypto Officer` and `Key Vault Secrets Officer`.

### Step 4: Store two secrets

```bash
az keyvault secret set --vault-name "$VAULT" --name db-password --value "$(openssl rand -hex 16)" -o none
az keyvault secret set --vault-name "$VAULT" --name api-key --value "$(openssl rand -hex 16)" -o none
az keyvault secret set --vault-name "$VAULT" --name db-password --value "$(openssl rand -hex 16)" \
  --query "{Secret:name, Version:id}" -o table
az keyvault secret list-versions --vault-name "$VAULT" --name db-password \
  --query "[].{Version:id, Created:attributes.created}" -o table
```

**You should see** two versions of `db-password`. Setting a secret again does not overwrite it: it adds a new **version** and makes it the current one. Apps that ask for the secret by name get the newest version, so you can change a password without changing the apps.

### Step 5: Encrypt and decrypt with a key that never leaves the vault

A **key** is different from a secret: you cannot read it. You send data to the vault, and the vault encrypts or decrypts it inside.

```bash
az keyvault key create --vault-name "$VAULT" --name app-key --kty RSA --size 2048 \
  --ops encrypt decrypt wrapKey unwrapKey -o none
export CIPHER=$(az keyvault key encrypt --vault-name "$VAULT" --name app-key --algorithm RSA-OAEP-256 \
  --value "meet at gate 7 at noon" --data-type plaintext --query result -o tsv)
echo "Encrypted: ${CIPHER:0:40}..."
az keyvault key decrypt --vault-name "$VAULT" --name app-key --algorithm RSA-OAEP-256 \
  --value "$CIPHER" --data-type plaintext --query result -o tsv
```

**You should see** `Encrypted:` and 40 characters of scrambled text, then the original: `meet at gate 7 at noon`. The private part of the key never left the vault.

### Step 6: Make a server with a managed identity, allowed one secret only

The role **Key Vault Secrets User** reads secrets. It is given on the **secret** `db-password` itself, not on the vault: the narrowest scope possible.

```bash
az network vnet create --resource-group "$RG" --name practicals-lab21-vnet --location "$LOCATION" \
  --address-prefixes 10.210.0.0/16 --subnet-name app --subnet-prefixes 10.210.1.0/24 \
  --tags Project=azure-practicals Lab=21 -o none
az network vnet subnet update --resource-group "$RG" --vnet-name practicals-lab21-vnet --name app \
  --default-outbound-access true -o none
az vm create --resource-group "$RG" --name "$VM" --location "$LOCATION" \
  --image Canonical:ubuntu-24_04-lts:server:latest --size Standard_B2ats_v2 \
  --os-disk-size-gb 64 --storage-sku Premium_LRS --admin-username azureuser --generate-ssh-keys \
  --vnet-name practicals-lab21-vnet --subnet app --public-ip-address "" --nsg-rule NONE \
  --assign-identity "[system]" --tags Project=azure-practicals Lab=21 -o none
export VM_IDENTITY=$(az vm show --resource-group "$RG" --name "$VM" --query identity.principalId -o tsv)
az role assignment create --assignee-object-id "$VM_IDENTITY" --assignee-principal-type ServicePrincipal \
  --role "Key Vault Secrets User" --scope "$VAULT_ID/secrets/db-password" -o none
echo "The server may read db-password, and nothing else"
```

**You should see**, after two to three minutes: `The server may read db-password, and nothing else`

### Step 7: Read the secrets from the server

The server gets a token for its identity from IMDS (lab 15), this time for Key Vault (`https://vault.azure.net`), and asks for both secrets. It prints only how long each secret is, never the secret itself.

```bash
{ echo "VAULT=$VAULT"; cat <<'SCRIPT'
token=$(curl -s -H Metadata:true \
  "http://169.254.169.254/metadata/identity/oauth2/token?api-version=2018-02-01&resource=https://vault.azure.net" \
  | python3 -c 'import json, sys; print(json.load(sys.stdin)["access_token"])')
for name in db-password api-key; do
  answer=$(curl -s -w ' HTTP %{http_code}' -H "Authorization: Bearer $token" \
    "https://$VAULT.vault.azure.net/secrets/$name?api-version=7.4")
  code=${answer##* HTTP }
  if [ "$code" = "200" ]; then
    length=$(echo "${answer% HTTP *}" | python3 -c 'import json, sys; print(len(json.load(sys.stdin)["value"]))')
    echo "$name: allowed, read a secret of $length characters"
  else
    echo "$name: refused (HTTP $code)"
  fi
done
SCRIPT
} > lab-files/lab21-read-secrets.sh
sleep 60
az vm run-command invoke --resource-group "$RG" --name "$VM" --command-id RunShellScript \
  --scripts @lab-files/lab21-read-secrets.sh --query "value[0].message" -o tsv
```

**You should see:**

```text
Enable succeeded:
[stdout]
db-password: allowed, read a secret of 32 characters
api-key: refused (HTTP 403)
```

No password was stored on the server. If the server is ever broken into, the attacker gets only `db-password`, and you can change it in one place.

### Step 8: Encrypt a storage account with your own key

Azure always encrypts stored data. By default Microsoft manages the key (**platform-managed key**). Here the storage account uses a key from your vault instead (**customer-managed key**, CMK). The storage account reaches the key with a **user-assigned managed identity**, which gets the role **Key Vault Crypto Service Encryption User** on that one key.

```bash
az keyvault key create --vault-name "$VAULT" --name storage-key --kty RSA --size 2048 -o none
az identity create --resource-group "$RG" --name practicals-lab21-cmk-id --location "$LOCATION" \
  --tags Project=azure-practicals Lab=21 -o none
export CMK_ID=$(az identity show --resource-group "$RG" --name practicals-lab21-cmk-id --query id -o tsv)
export CMK_PRINCIPAL=$(az identity show --resource-group "$RG" --name practicals-lab21-cmk-id --query principalId -o tsv)
az role assignment create --assignee-object-id "$CMK_PRINCIPAL" --assignee-principal-type ServicePrincipal \
  --role "Key Vault Crypto Service Encryption User" --scope "$VAULT_ID/keys/storage-key" -o none
echo "Waiting one minute for the role to take effect ..."
sleep 60
export VAULT_URI=$(az keyvault show --name "$VAULT" --resource-group "$RG" --query properties.vaultUri -o tsv)
az storage account create --name "$STORAGE" --resource-group "$RG" --location "$LOCATION" \
  --sku Standard_LRS --kind StorageV2 --min-tls-version TLS1_2 --allow-blob-public-access false \
  --identity-type UserAssigned --user-identity-id "$CMK_ID" \
  --encryption-key-source Microsoft.Keyvault --encryption-key-vault "$VAULT_URI" \
  --encryption-key-name storage-key --key-vault-user-identity-id "$CMK_ID" \
  --tags Project=azure-practicals Lab=21 -o none
az storage account show --name "$STORAGE" --resource-group "$RG" \
  --query "{KeySource:encryption.keySource, Key:encryption.keyVaultProperties.keyName, InUse:encryption.keyVaultProperties.currentVersionedKeyIdentifier}" -o yaml
```

**You should see:**

```text
InUse: https://practicals-kv-1a2b3c4d.vault.azure.net/keys/storage-key/3f2a...
Key: storage-key
KeySource: Microsoft.Keyvault
```

No key **version** was given, so the account always follows the newest version of `storage-key`.

### Step 9: Make a new key version and see the account follow it

```bash
az keyvault key create --vault-name "$VAULT" --name storage-key --kty RSA --size 2048 \
  --query key.kid -o tsv
az keyvault key list-versions --vault-name "$VAULT" --name storage-key --query "length(@)" -o tsv
```

**You should see** the new version's ID, then `2`. Within 24 hours (often minutes), step 8's last command shows the new version under `InUse`. Storage does not re-encrypt your data: it re-wraps its own data key with your new key version. That is why changing a key is quick and safe.

If you **disable** the key or remove the role, the storage account can no longer read its data, until you put it back. That is the point of holding the key yourself.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `VaultAlreadyExists` or `is already in use` | Someone else has the name, or your own vault from an earlier try is soft-deleted | Run `az keyvault list-deleted --query "[].name" -o tsv`. If yours is listed, run `az keyvault recover --name "$VAULT"`. Otherwise add a letter to `VAULT` in step 1 |
| `Forbidden` or `Caller is not authorized to perform action` in steps 4 and 5 | Your data roles have not reached the vault yet | Wait two minutes and try again |
| `Operation encrypt is not permitted on this key` | The key was made without that operation | Make it again with step 5's `--ops` list |
| Step 7 shows `refused (HTTP 403)` for `db-password` too | The server's role has not reached the vault yet | Wait two minutes and run step 7's last line again |
| Step 7 shows `KeyError: 'access_token'` | The server has no managed identity | Run `az vm identity assign --resource-group "$RG" --name "$VM"`, then the last three commands of step 6 |
| `The operation failed because the key vault ... has purge protection not enabled` | The vault was made without purge protection | Run `az keyvault update --name "$VAULT" --enable-purge-protection true` |
| `KeyVaultPolicyError` or `Key vault access denied` in step 8 | The identity's role has not reached the vault yet | Wait two minutes and run the `az storage account create` command again |

## Check

```bash
bash labs/21-key-vault-and-encryption/check.sh
```

**You should see:** `PASS: practicals-kv-1a2b3c4d uses RBAC with purge protection, holds db-password, and practicals1a2b3c4d21 is encrypted with storage-key from the vault`

## Clean up

```bash
bash labs/21-key-vault-and-encryption/cleanup.sh
```

**You should see:** `Deleted resource group practicals-lab21-rg`, then a note that the vault is kept, deleted, for 7 days. A deleted vault costs nothing. Because of purge protection it cannot be erased sooner, and its name stays reserved until then. Lab 12's leftover finder lists it as a note, not as a leftover.

## New words

- **Key Vault:** Azure's safe for secrets, keys and certificates.
- **Secret:** a value you store and read back, like a password or connection string.
- **Key (cryptographic):** a value used to encrypt, decrypt, sign or wrap. In Key Vault you use it, but cannot read it.
- **Version:** each change to a secret or key makes a new version. The newest is the current one.
- **RBAC for Key Vault:** using Azure roles, like Key Vault Secrets User, to control access to what is inside a vault.
- **Soft delete:** deleted things are kept for a while and can be recovered.
- **Purge protection:** deleted things cannot be erased for good until the retention days end.
- **Encryption at rest:** stored data is encrypted on disk.
- **Platform-managed key:** Microsoft holds the encryption key. The default.
- **Customer-managed key (CMK):** you hold the encryption key, in your Key Vault.
- **Key wrapping:** encrypting one key with another. Storage wraps its data key with your CMK.
- **User-assigned managed identity:** a managed identity you make on its own and give to one or more resources.
- **Hardware security module (HSM):** tamper-proof hardware that keeps keys. Key Vault Premium and Managed HSM use them.

## What you learned

- Apps should read secrets from a vault with their own managed identity, never from code or config.
- Give each identity the narrowest scope: one secret, not the whole vault.
- Keys are used inside the vault; they never come out.
- Customer-managed keys put you in control of your data's encryption, at the price of looking after the key (soft delete, purge protection, access).

**Try it yourself:** turn the server's access off and on. Remove its role with `az role assignment delete --assignee "$VM_IDENTITY" --role "Key Vault Secrets User" --scope "$VAULT_ID/secrets/db-password"`, wait two minutes, run step 7's last line (both are refused), then add the role back with step 6's last command.
