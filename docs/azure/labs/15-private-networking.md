# Lab 15: Private networking

## What you will build

A storage account that only one subnet of your virtual network can reach. A small server in that subnet reads a file from it with its own **managed identity**, while your Cloud Shell (on the internet) is turned away. You do it with a free **service endpoint**. In the **Optional paid part** you replace it with a **private endpoint** and a **private DNS zone** (the storage account gets a private address inside your network), and add a **NAT gateway** for outbound internet.

## Before you start

- [ ] Labs 01 to 06 are done (storage, data roles, networks, servers, Run Command).
- [ ] No other lab's server is running. This lab's server uses one of the two free 64 GB disks.
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | Free tier. The server is a `Standard_B2ats_v2` with a 64 GB disk and no public address, covered by a new account's 12-month free amounts (USD 0.0118 an hour and USD 10.21 a month for the disk without them). Service endpoints (the basic kind) are free. The storage account holds one tiny file: less than one US cent. |
| **Optional paid part A** (private endpoint) | Private endpoint: USD 0.01 an hour (a part of an hour counts as a full hour), plus USD 0.01 per GB that goes through it. Private DNS zone: USD 0.50 a month, worked out by the day (about USD 0.02 a day). Doing it and deleting it within an hour costs about USD 0.03. |
| **Optional paid part B** (NAT gateway) | NAT gateway: USD 0.045 an hour plus USD 0.045 per GB. Its public IP address: USD 0.005 an hour. About USD 0.05 if deleted within an hour. |

## Why this matters

By default, Azure services like Storage and SQL have a public name that anyone on the internet can try to reach. Keys and roles keep strangers out, but architects add a **network** lock too, so a stolen key is useless from outside. Azure gives you three ways, from cheapest to strongest:

| | Service endpoint (basic) | Standard service endpoint | Private endpoint (Private Link) |
| --- | --- | --- | --- |
| What it does | Lets the service's firewall recognise traffic from your subnet | Basic, plus network identifiers and network security perimeter support | Gives the service a private address **inside** your network |
| The service's public address | Still exists, firewall decides | Still exists, firewall decides | Can be switched off completely |
| Reachable from on-premises or peered networks | No | No | Yes |
| Needs DNS changes | No | No | Yes: a private DNS zone |
| Price | Free | USD 0.10 per network per hour | USD 0.01 per endpoint per hour, plus traffic |

This lab builds the first one for free, and the third one in the optional paid part.

## Steps

### Step 1: Set up the shell

```bash
export LOCATION=southeastasia
export RG=practicals-lab15-rg
export VNET=practicals-lab15-vnet
export VM=practicals-lab15-vm
export SUB_ID=$(az account show --query id -o tsv)
export SHORT=$(echo "$SUB_ID" | tr -d '-' | cut -c1-8)
export STORAGE="practicals${SHORT}15"
mkdir -p lab-files
az group create --name "$RG" --location "$LOCATION" \
  --tags Project=azure-practicals Lab=15 -o none
echo "Storage account: $STORAGE"
```

**You should see:** `Storage account: practicals1a2b3c4d15`

### Step 2: Make the network, with a service endpoint for Storage

```bash
az network vnet create --resource-group "$RG" --name "$VNET" --location "$LOCATION" \
  --address-prefixes 10.150.0.0/16 --subnet-name app --subnet-prefixes 10.150.1.0/24 \
  --tags Project=azure-practicals Lab=15 -o none
az network vnet subnet update --resource-group "$RG" --vnet-name "$VNET" --name app \
  --service-endpoints Microsoft.Storage --default-outbound-access true \
  --query "{Subnet:name, Endpoints:join(',', serviceEndpoints[].service), OutboundAccess:defaultOutboundAccess}" -o table
```

**You should see:**

```text
Subnet    Endpoints          OutboundAccess
--------  -----------------  ----------------
app       Microsoft.Storage  True
```

`--service-endpoints Microsoft.Storage` tells Azure: when servers in this subnet talk to Storage in this region, send the traffic over Microsoft's own network and label it with the subnet's name, so the storage firewall can recognise it.

### Step 3: Make the storage account and put a file in it

```bash
az storage account create --name "$STORAGE" --resource-group "$RG" --location "$LOCATION" \
  --sku Standard_LRS --kind StorageV2 --min-tls-version TLS1_2 \
  --allow-blob-public-access false --allow-shared-key-access false \
  --tags Project=azure-practicals Lab=15 -o none
export SA_ID=$(az storage account show --name "$STORAGE" --resource-group "$RG" --query id -o tsv)
az role assignment create --assignee "$(az ad signed-in-user show --query id -o tsv)" \
  --role "Storage Blob Data Contributor" --scope "$SA_ID" -o none
echo "Waiting two minutes for the role to take effect ..."
sleep 120
echo "Hello from lab 15" > lab-files/lab15-hello.txt
az storage container create --name notes --account-name "$STORAGE" --auth-mode login -o none
az storage blob upload --container-name notes --name hello.txt --file lab-files/lab15-hello.txt \
  --account-name "$STORAGE" --auth-mode login --overwrite -o none
az storage blob list --container-name notes --account-name "$STORAGE" --auth-mode login \
  --query "[].name" -o tsv
```

**You should see**, after the two-minute wait: `hello.txt`

- `--allow-shared-key-access false`: nobody can use the account's keys. Only Entra ID sign-ins with a data role work (lab 04).
- `sleep 120`: new role assignments take a minute or two to reach the storage service.

### Step 4: Make a server with a managed identity

The server gets a **system-assigned managed identity** (lab 03), and that identity gets the right to read files in this account, and nothing else.

```bash
az vm create --resource-group "$RG" --name "$VM" --location "$LOCATION" \
  --image Canonical:ubuntu-24_04-lts:server:latest --size Standard_B2ats_v2 \
  --os-disk-size-gb 64 --storage-sku Premium_LRS \
  --admin-username azureuser --generate-ssh-keys \
  --vnet-name "$VNET" --subnet app --public-ip-address "" --nsg-rule NONE \
  --assign-identity "[system]" --tags Project=azure-practicals Lab=15 -o none
export VM_IDENTITY=$(az vm show --resource-group "$RG" --name "$VM" --query identity.principalId -o tsv)
az role assignment create --assignee-object-id "$VM_IDENTITY" --assignee-principal-type ServicePrincipal \
  --role "Storage Blob Data Reader" --scope "$SA_ID" -o none
az role assignment list --scope "$SA_ID" --query "[].{Role:roleDefinitionName, Who:principalType}" -o table
```

**You should see**, after one to two minutes, two roles: `Storage Blob Data Contributor` for a `User` (you) and `Storage Blob Data Reader` for a `ServicePrincipal` (the server).

### Step 5: Lock the storage account to the subnet

The storage **firewall** now denies everyone, except traffic that comes through the subnet's service endpoint.

```bash
az storage account network-rule add --resource-group "$RG" --account-name "$STORAGE" \
  --vnet-name "$VNET" --subnet app -o none
az storage account update --resource-group "$RG" --name "$STORAGE" --default-action Deny -o none
az storage account show --resource-group "$RG" --name "$STORAGE" \
  --query "{Default:networkRuleSet.defaultAction, AllowedSubnets:length(networkRuleSet.virtualNetworkRules)}" -o table
```

**You should see:**

```text
Default    AllowedSubnets
---------  ----------------
Deny       1
```

### Step 6: Prove Cloud Shell is turned away

You still have the data role, but you are on the internet, not in the subnet. Changes to the firewall can take a minute.

```bash
sleep 60
az storage blob list --container-name notes --account-name "$STORAGE" --auth-mode login \
  --query "[].name" -o tsv || echo "Blocked, as expected"
```

**You should see** an error with `AuthorizationFailure` and `This request is not authorized to perform this operation`, then `Blocked, as expected`. The role says yes, but the network says no.

### Step 7: Prove the server can read the file

The server asks the **Instance Metadata Service** (a special address, `169.254.169.254`, that only the server can reach) for a token for its own identity, then reads the file with it. No password or key is stored anywhere.

```bash
{ echo "STORAGE=$STORAGE"; cat <<'SCRIPT'
token=$(curl -s -H Metadata:true \
  "http://169.254.169.254/metadata/identity/oauth2/token?api-version=2018-02-01&resource=https://storage.azure.com/" \
  | python3 -c 'import json, sys; print(json.load(sys.stdin)["access_token"])')
getent hosts "$STORAGE.blob.core.windows.net"
curl -s -w '\nHTTP %{http_code}\n' -H "Authorization: Bearer $token" -H "x-ms-version: 2023-11-03" \
  "https://$STORAGE.blob.core.windows.net/notes/hello.txt"
SCRIPT
} > lab-files/lab15-read-blob.sh
az vm run-command invoke --resource-group "$RG" --name "$VM" --command-id RunShellScript \
  --scripts @lab-files/lab15-read-blob.sh --query "value[0].message" -o tsv
```

**You should see:**

```text
Enable succeeded:
[stdout]
20.150.84.36    blob.sin21prdstr02a.store.core.windows.net practicals1a2b3c4d15.blob.core.windows.net
Hello from lab 15
HTTP 200
```

The first line is how the server found the storage account: a **public** address. The traffic still went over the service endpoint, which is why the firewall let it in. In the optional paid part A, the same line shows a **private** address.

### Step 8: See the service endpoint in the server's routes

Every network card has a list of **effective routes**: where traffic for each address range goes next.

```bash
export NIC=$(az vm show --resource-group "$RG" --name "$VM" --query "networkProfile.networkInterfaces[0].id" -o tsv)
az network nic show-effective-route-table --ids "$NIC" \
  --query "value[?nextHopType=='VirtualNetworkServiceEndpoint'] | [0:3].{To:addressPrefix[0], NextHop:nextHopType}" -o table
```

**You should see** a few Azure Storage address ranges with the next hop `VirtualNetworkServiceEndpoint`:

```text
To               NextHop
---------------  -----------------------------
20.150.0.0/17    VirtualNetworkServiceEndpoint
...
```

Traffic to those ranges skips the internet and goes straight to Storage.

## Optional paid part A: A private endpoint and a private DNS zone

Do this part only if you want to see a storage account with no public access at all. Skip it and nothing later in the course breaks: no other lab needs it.

| Cost | |
| --- | --- |
| Private endpoint | USD 0.01 an hour (a part of an hour counts as a full hour), plus USD 0.01 per GB in and USD 0.01 per GB out |
| Private DNS zone | USD 0.50 a month, worked out by the day: about USD 0.02 a day |
| This part, if you delete it within an hour | About USD 0.03 |

#### Paid step A1: Make a subnet for endpoints and a private DNS zone

The **private DNS zone** `privatelink.blob.core.windows.net` holds the private address of your storage account. **Linking** it to the network makes every server in the network use it.

```bash
az network vnet subnet create --resource-group "$RG" --vnet-name "$VNET" --name endpoints \
  --address-prefixes 10.150.2.0/24 -o none
az network private-dns zone create --resource-group "$RG" --name privatelink.blob.core.windows.net \
  --tags Project=azure-practicals Lab=15 -o none
az network private-dns link vnet create --resource-group "$RG" --zone-name privatelink.blob.core.windows.net \
  --name lab15-link --virtual-network "$VNET" --registration-enabled false -o none
echo "Zone and link ready"
```

**You should see:** `Zone and link ready`. The money clock starts now.

#### Paid step A2: Make the private endpoint

```bash
az network private-endpoint create --resource-group "$RG" --name practicals-lab15-pe --location "$LOCATION" \
  --vnet-name "$VNET" --subnet endpoints --private-connection-resource-id "$SA_ID" \
  --group-id blob --connection-name lab15-blob --tags Project=azure-practicals Lab=15 -o none
az network private-endpoint dns-zone-group create --resource-group "$RG" --endpoint-name practicals-lab15-pe \
  --name default --private-dns-zone privatelink.blob.core.windows.net --zone-name blob -o none
az network private-dns record-set a list --resource-group "$RG" --zone-name privatelink.blob.core.windows.net \
  --query "[].{Name:name, Address:aRecords[0].ipv4Address}" -o table
```

**You should see**, after one to two minutes, one record: your storage account's name with a private address such as `10.150.2.4`.

- `--group-id blob`: the endpoint is for the **blob** part of the account. Files, queues and tables each need their own.
- The **DNS zone group** writes and updates the record in the zone for you.

#### Paid step A3: Turn off public access and read the file again

```bash
az storage account update --resource-group "$RG" --name "$STORAGE" --public-network-access Disabled \
  --query publicNetworkAccess -o tsv
az vm run-command invoke --resource-group "$RG" --name "$VM" --command-id RunShellScript \
  --scripts @lab-files/lab15-read-blob.sh --query "value[0].message" -o tsv
```

**You should see** `Disabled`, then:

```text
10.150.2.4      practicals1a2b3c4d15.privatelink.blob.core.windows.net practicals1a2b3c4d15.blob.core.windows.net
Hello from lab 15
HTTP 200
```

The same name now finds a private address in your own network. The public door is closed for everyone, but the server still reads the file.

#### Paid step A4: Stop paying

```bash
az network private-endpoint delete --resource-group "$RG" --name practicals-lab15-pe
az network private-dns link vnet delete --resource-group "$RG" --zone-name privatelink.blob.core.windows.net \
  --name lab15-link --yes
az network private-dns zone delete --resource-group "$RG" --name privatelink.blob.core.windows.net --yes
az network private-endpoint list --resource-group "$RG" --query "length(@)" -o tsv
```

**You should see:** `0`. The storage account now has neither a public door nor a private one, which is fine: the clean-up deletes it.

## Optional paid part B: A NAT gateway for outbound internet

Default outbound access (step 2) is free, but Microsoft is retiring it for new networks, and its address can change. Real projects give a subnet a **NAT gateway**: one fixed public address that all servers in the subnet use to reach the internet. Nothing can reach in through it. Do this part only if you want to see it. No other lab needs it.

| Cost | |
| --- | --- |
| NAT gateway | USD 0.045 an hour, plus USD 0.045 per GB that goes through it |
| Its public IP address | USD 0.005 an hour |
| This part, if you delete it within an hour | About USD 0.05 |

#### Paid step B1: Make the NAT gateway and attach it

```bash
az network public-ip create --resource-group "$RG" --name practicals-lab15-nat-ip --location "$LOCATION" \
  --sku Standard --allocation-method Static --tags Project=azure-practicals Lab=15 -o none
az network nat gateway create --resource-group "$RG" --name practicals-lab15-nat --location "$LOCATION" \
  --public-ip-addresses practicals-lab15-nat-ip --idle-timeout 4 \
  --tags Project=azure-practicals Lab=15 -o none
az network vnet subnet update --resource-group "$RG" --vnet-name "$VNET" --name app \
  --nat-gateway practicals-lab15-nat --default-outbound-access false -o none
az network public-ip show --resource-group "$RG" --name practicals-lab15-nat-ip --query ipAddress -o tsv
```

**You should see** the NAT gateway's public address, such as `20.198.10.40`. The money clock starts now.

#### Paid step B2: See which address the server uses

```bash
az vm run-command invoke --resource-group "$RG" --name "$VM" --command-id RunShellScript \
  --scripts "curl -s --max-time 10 https://api.ipify.org; echo" --query "value[0].message" -o tsv
```

**You should see** the same address as in paid step B1. Every server in the subnet now leaves through it.

#### Paid step B3: Stop paying

```bash
az network vnet subnet update --resource-group "$RG" --vnet-name "$VNET" --name app \
  --remove natGateway -o none
az network nat gateway delete --resource-group "$RG" --name practicals-lab15-nat
az network public-ip delete --resource-group "$RG" --name practicals-lab15-nat-ip
az network nat gateway list --resource-group "$RG" --query "length(@)" -o tsv
```

**You should see:** `0`

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `AuthorizationPermissionMismatch` in step 3 | Your data role has not reached Storage yet | Wait two minutes and run the last three commands of step 3 again |
| Step 6 lists `hello.txt` | The firewall change has not reached Storage yet | Wait a minute and run step 6 again |
| `HTTP 403` in step 7 | The server's role or the firewall rule is missing or not ready | Run steps 4 and 5 again, wait two minutes, then step 7 |
| `KeyError: 'access_token'` in step 7 | The server has no managed identity | Run `az vm identity assign --resource-group "$RG" --name "$VM"`, then the last two commands of step 4 |
| `SkuNotAvailable` | The free size is sold out in Singapore right now | Wait an hour, or see lab 06's **If it goes wrong** |
| `Run command extension execution is in progress` | Another Run Command is still working | Wait two minutes and try again |
| Step 8 prints an empty table | The server is not running | Run `az vm start --resource-group "$RG" --name "$VM"` |
| Paid step A3 still shows a public address | The DNS record or link is missing | Run paid steps A1 and A2 again |
| `PrivateEndpointCannotBeCreatedInSubnetThatHasNetworkPoliciesEnabled` | Old network rules on the subnet | Use the `endpoints` subnet from paid step A1, as shown |

## Check

```bash
bash labs/15-private-networking/check.sh
```

**You should see:** `PASS: practicals1a2b3c4d15 denies everyone except the app subnet (service endpoint), and the server's identity can read it`

## Clean up

Deleting the group deletes the server, its disk, the storage account, the network, and anything from the optional paid parts.

```bash
bash labs/15-private-networking/cleanup.sh
```

**You should see:** `Deleted resource group practicals-lab15-rg`

## New words

- **Service endpoint:** lets a service's firewall recognise traffic from your subnet, and sends that traffic over Microsoft's network. The basic kind is free.
- **Standard service endpoint:** a paid kind of service endpoint with network identifiers and network security perimeter support.
- **Storage firewall:** the network rules of a storage account: default allow or deny, plus allowed subnets and addresses.
- **Instance Metadata Service (IMDS):** a private address inside every Azure server that answers questions about the server and hands out managed identity tokens.
- **Effective routes:** the final list of where a network card sends each address range.
- **Private Link:** the Azure feature behind private endpoints.
- **Private endpoint:** a network card in your subnet that is the private address of one service.
- **Private DNS zone:** a DNS zone that only linked networks can see. It turns a service's normal name into its private address.
- **NAT gateway:** gives a whole subnet one fixed public address for going out to the internet.

## What you learned

- Identity says **who** may use data. Network rules say **from where**. Strong designs use both.
- Service endpoints are free and simple, but the service keeps a public address. Private endpoints remove it, at a small hourly cost, and need private DNS.
- Managed identities and IMDS let code reach Azure services with no stored secrets.
- Outbound internet for private servers should come from a NAT gateway in real projects.

**Try it yourself:** add a second subnet `jobs` (`10.150.3.0/24`) to the network, without a service endpoint. Put nothing in it. Then run `az storage account network-rule list --resource-group "$RG" --account-name "$STORAGE" -o table` and explain why a server in `jobs` would be turned away.
