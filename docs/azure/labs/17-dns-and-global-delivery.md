# Lab 17: DNS and global delivery

## What you will build

A **static website** (an HTML page and a "not found" page) served straight from a storage account over HTTPS, for free. You follow how **DNS** turns its name into an address, and learn how public and private DNS zones work in Azure. In the **Optional paid parts** you make a **private DNS zone** that gives servers in a network their own names, and put **Azure Front Door** in front of the website, so people everywhere get it from a nearby edge location.

## Before you start

- [ ] Labs 01 to 05 are done (storage, data roles, networks). Lab 15 helps for paid part A.
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | Free tier. A static website is plain blob storage: a new account's 12-month free amounts include 5 GB of hot blob storage and its reads and writes. Two small pages cost less than one US cent even without them. |
| **Optional paid part A** (private DNS zone) | USD 0.50 a month for the zone, worked out by the day (about USD 0.02 a day), plus USD 0.40 per million lookups. The small server is free tier. About USD 0.02 if deleted the same day. |
| **Optional paid part B** (Front Door) | Front Door Standard: USD 35 a month, billed by the hour (about USD 0.05 an hour), plus USD 0.0108 per 10,000 requests and data out from Asia at USD 0.115 per GB. About USD 0.10 if deleted within two hours. |

## Why this matters

People never type addresses like `20.150.84.36`. They type names, and **DNS** (the Domain Name System) turns names into addresses. Architects use DNS for much more than websites: private names for servers, private endpoints (lab 15), and sending users to the nearest or healthiest copy of an app. **Global delivery** services like **Azure Front Door** sit at hundreds of edge locations, keep copies (a **cache**) of your pages near your users, add HTTPS and a web application firewall, and fail over between regions.

## Steps

### Step 1: Set up the shell

```bash
export LOCATION=southeastasia
export RG=practicals-lab17-rg
export SUB_ID=$(az account show --query id -o tsv)
export SHORT=$(echo "$SUB_ID" | tr -d '-' | cut -c1-8)
export STORAGE="practicals${SHORT}17"
az group create --name "$RG" --location "$LOCATION" \
  --tags Project=azure-practicals Lab=17 -o none
echo "Storage account: $STORAGE"
```

**You should see:** `Storage account: practicals1a2b3c4d17`

### Step 2: Make a storage account and give yourself a data role

```bash
az storage account create --name "$STORAGE" --resource-group "$RG" --location "$LOCATION" \
  --sku Standard_LRS --kind StorageV2 --min-tls-version TLS1_2 --allow-blob-public-access false \
  --tags Project=azure-practicals Lab=17 -o none
export SA_ID=$(az storage account show --name "$STORAGE" --resource-group "$RG" --query id -o tsv)
az role assignment create --assignee "$(az ad signed-in-user show --query id -o tsv)" \
  --role "Storage Blob Data Contributor" --scope "$SA_ID" -o none
echo "Waiting two minutes for the role to take effect ..."
sleep 120
echo "Ready"
```

**You should see**, after two minutes: `Ready`

### Step 3: Turn on the static website and upload the pages

Turning on **static website** makes a special container named `$web`. Files in it are served to anyone, read-only, at the account's **web endpoint**. Everything else in the account stays private.

```bash
az storage blob service-properties update --account-name "$STORAGE" --auth-mode login \
  --static-website --index-document index.html --404-document 404.html -o none
az storage blob upload-batch --account-name "$STORAGE" --auth-mode login \
  --destination '$web' --source labs/17-dns-and-global-delivery/site --overwrite -o none
az storage blob list --account-name "$STORAGE" --auth-mode login --container-name '$web' \
  --query "[].{Page:name, Type:properties.contentSettings.contentType}" -o table
```

**You should see:**

```text
Page        Type
----------  ---------
404.html    text/html
index.html  text/html
```

`'$web'` is in single quotes so the shell does not treat `$web` as a variable.

### Step 4: Open the website

```bash
export WEB=$(az storage account show --name "$STORAGE" --resource-group "$RG" --query primaryEndpoints.web -o tsv)
echo "Your website: $WEB"
```

**You should see:** `Your website: https://practicals1a2b3c4d17.z23.web.core.windows.net/` (the `z23` part differs).

```bash
# real account only
curl -s "$WEB" | grep "<h1>"
curl -s -o /dev/null -w "%{http_code}\n" "${WEB}no-such-page"
```

**You should see** `<h1>Hello from my Azure static website</h1>`, then `404`. Open the address in your browser too, and try a page that does not exist.

### Step 5: Follow the name to an address

`dig` asks DNS the same question your browser asks. `+noall +answer` shows only the answers.

```bash
# real account only
export WEB_HOST=$(echo "$WEB" | cut -d/ -f3)
dig +noall +answer "$WEB_HOST"
```

**You should see** a chain like this (names and numbers differ):

```text
practicals1a2b3c4d17.z23.web.core.windows.net. 60 IN CNAME web.sin21prdstr02a.store.core.windows.net.
web.sin21prdstr02a.store.core.windows.net. 60 IN A 20.150.84.38
```

Read it top to bottom: your name is a **CNAME** (an alias) for a storage cluster's name in Singapore (`sin`), and that name has an **A record** (an address). The number `60` is the **TTL**: how many seconds others may remember the answer.

Now see who answers for a whole domain, and what other records it has:

```bash
# real account only
dig +short NS microsoft.com
dig +short MX microsoft.com
```

**You should see** a few name servers (some ending in `azure-dns.com`, `azure-dns.net`, `azure-dns.org` or `azure-dns.info`: Microsoft hosts its own domain on Azure DNS), then its mail servers.

### Step 6: Learn public zones, private zones and Azure's own DNS

Nothing to type in this step.

| Record | What it holds | Example |
| --- | --- | --- |
| `A` / `AAAA` | An IPv4 / IPv6 address | `www` -> `20.198.10.30` |
| `CNAME` | Another name (an alias) | `www` -> `myapp.azurefd.net` |
| `MX` | The mail server for the domain | `@` -> `mail.example.com` |
| `TXT` | Any text, often proof you own the domain | `@` -> `"verify=abc123"` |
| `NS` | The name servers that answer for the zone | `@` -> `ns1-01.azure-dns.com` |

A **DNS zone** holds all the records for one domain. Azure DNS has two kinds:

- A **public zone** (`az network dns zone create`) answers anyone on the internet. You buy the domain from a **registrar** (Azure does not sell domains), make the zone, then tell the registrar to use the zone's four `NS` name servers. That step is called **delegation**. A public zone costs USD 0.50 a month, so this lab does not make one.
- A **private zone** (`az network private-dns zone create`) answers only the virtual networks you **link** to it. You saw one in lab 15 (`privatelink.blob.core.windows.net`). Optional paid part A makes another.

Every virtual network also gets **Azure-provided DNS** for free, at the special address `168.63.129.16`. It answers public names, and the names of servers in the same network, but you cannot add your own records.

**DNS for global apps:** **Traffic Manager** answers DNS questions with the address of the best copy of your app (nearest, healthiest or by weight). **Front Door** goes further: it is a reverse proxy at the edge, so it also caches, ends HTTPS and filters attacks.

## Optional paid part A: A private DNS zone with automatic names

Do this part only if you want to see servers register their own names. Skip it and nothing later in the course breaks: no other lab needs it.

| Cost | |
| --- | --- |
| Private DNS zone | USD 0.50 a month, worked out by the day: about USD 0.02 a day |
| DNS lookups | USD 0.40 per million. This part makes a handful |
| Small server (`Standard_B2ats_v2`, 64 GB disk) | Free tier on a new account (USD 0.0118 an hour without it) |
| This part, if you delete it the same day | About USD 0.02 |

#### Paid step A1: Make a network, a private zone and a link with auto-registration

`--registration-enabled true` makes Azure add an `A` record for every server in the linked network, and remove it when the server goes.

```bash
az network vnet create --resource-group "$RG" --name practicals-lab17-vnet --location "$LOCATION" \
  --address-prefixes 10.170.0.0/16 --subnet-name app --subnet-prefixes 10.170.1.0/24 \
  --tags Project=azure-practicals Lab=17 -o none
az network private-dns zone create --resource-group "$RG" --name practicals.internal \
  --tags Project=azure-practicals Lab=17 -o none
az network private-dns link vnet create --resource-group "$RG" --zone-name practicals.internal \
  --name lab17-link --virtual-network practicals-lab17-vnet --registration-enabled true -o none
echo "Zone practicals.internal is linked"
```

**You should see:** `Zone practicals.internal is linked`. The money clock starts now.

#### Paid step A2: Make a server and an alias

```bash
az vm create --resource-group "$RG" --name practicals-lab17-vm --location "$LOCATION" \
  --image Canonical:ubuntu-24_04-lts:server:latest --size Standard_B2ats_v2 \
  --os-disk-size-gb 64 --storage-sku Premium_LRS --admin-username azureuser --generate-ssh-keys \
  --vnet-name practicals-lab17-vnet --subnet app --public-ip-address "" --nsg-rule NONE \
  --tags Project=azure-practicals Lab=17 -o none
az network private-dns record-set cname set-record --resource-group "$RG" --zone-name practicals.internal \
  --record-set-name app --cname practicals-lab17-vm.practicals.internal -o none
az network private-dns record-set list --resource-group "$RG" --zone-name practicals.internal \
  --query "[?type!='Microsoft.Network/privateDnsZones/SOA'].{Name:name, Type:type, Auto:isAutoRegistered}" -o table
```

**You should see**, after two minutes, the server's own `A` record with `Auto` `True`, and your `CNAME` record `app` with `Auto` `False`.

#### Paid step A3: Look the names up from the server

```bash
az vm run-command invoke --resource-group "$RG" --name practicals-lab17-vm --command-id RunShellScript \
  --scripts "getent hosts practicals-lab17-vm.practicals.internal; getent hosts app.practicals.internal" \
  --query "value[0].message" -o tsv
```

**You should see** the server's private address, `10.170.1.4`, twice: once for its own name and once for the alias `app`. From your Cloud Shell the same names find nothing: the zone is private to the linked network.

#### Paid step A4: Stop paying

```bash
az vm delete --resource-group "$RG" --name practicals-lab17-vm --yes
az network private-dns link vnet delete --resource-group "$RG" --zone-name practicals.internal \
  --name lab17-link --yes
az network private-dns zone delete --resource-group "$RG" --name practicals.internal --yes
az network private-dns zone list --resource-group "$RG" --query "length(@)" -o tsv
```

**You should see:** `0`. The server's disk and network card are deleted by the clean-up.

## Optional paid part B: Azure Front Door in front of the website

Do this part only if you want to see global delivery. Skip it and nothing later in the course breaks: no other lab needs it.

| Cost | |
| --- | --- |
| Front Door Standard base fee | USD 35 a month, billed for each hour or part of an hour the profile exists: about USD 0.05 an hour |
| Requests (Asia) | USD 0.0108 per 10,000 |
| Data from the edge to users in Asia | USD 0.115 per GB |
| This part, if you delete it within two hours | About USD 0.10 |

The Azure CLI in Cloud Shell has no built-in Front Door commands, so this part uses an **ARM template**, `labs/17-dns-and-global-delivery/templates/front-door.json`. It makes five things: the **profile**, an **endpoint** (your Front Door address), an **origin group** with a health probe, the **origin** (your static website), and a **route** that sends every path (`/*`) to the origin over HTTPS and turns on caching and compression.

#### Paid step B1: Deploy Front Door

```bash
az provider register --namespace Microsoft.Cdn --wait
export WEB_HOST=$(echo "$WEB" | cut -d/ -f3)
export FD_HOST=$(az deployment group create --resource-group "$RG" --name lab17-front-door \
  --template-file labs/17-dns-and-global-delivery/templates/front-door.json \
  --parameters originHostName="$WEB_HOST" \
  --query "properties.outputs.endpointHostName.value" -o tsv)
echo "Front Door address: https://$FD_HOST/"
```

**You should see**, after two to five minutes: `Front Door address: https://practicals-lab17-a1b2c3d4e5f6g7h8.z01.azurefd.net/`. The money clock starts now.

#### Paid step B2: Open the site through Front Door

A new Front Door takes 5 to 15 minutes to reach every edge location. Until then you may see a `404` page from Front Door itself.

```bash
# real account only
curl -s "https://$FD_HOST/" | grep "<h1>"
curl -s -o /dev/null -D - "https://$FD_HOST/" | grep -i -E "^x-cache|^x-azure-ref"
curl -s -o /dev/null -D - "https://$FD_HOST/" | grep -i "^x-cache"
dig +noall +answer "$FD_HOST"
```

**You should see:**

- your page's `<h1>` line;
- `x-cache: TCP_MISS` the first time (the edge fetched the page from Singapore) and an `x-azure-ref` request ID;
- `x-cache: TCP_HIT` the second time (the edge answered from its cache);
- a chain of `CNAME` records ending at an edge address near Cloud Shell.

#### Paid step B3: Stop paying

```bash
az resource delete --resource-group "$RG" --name practicals-lab17-fd --resource-type Microsoft.Cdn/profiles
az resource list --resource-group "$RG" --resource-type Microsoft.Cdn/profiles --query "length(@)" -o tsv
```

**You should see**, after a few minutes: `0`

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `AuthorizationPermissionMismatch` in step 3 | Your data role has not reached Storage yet | Wait two minutes and run step 3 again |
| `The account ... is already in use` or `already taken` | Someone else has this storage name | Add a letter to `STORAGE` in step 1, for example `practicals${SHORT}x17` |
| Step 4 shows `The requested content does not exist` | The pages are not in `$web`, or the index name is wrong | Run step 3 again. Check the quotes around `'$web'` |
| `dig: command not found` | You are not in Cloud Shell | Use `nslookup` and the same name instead |
| Paid step A2 shows no record with `Auto` `True` | The link has no auto-registration, or the server is still starting | Wait two minutes. Check paid step A1 used `--registration-enabled true` |
| `MissingSubscriptionRegistration` for `Microsoft.Cdn` | The provider is not registered yet | Run the first line of paid step B1 and wait for it |
| Front Door shows its own `404` page | Front Door is still reaching the edge | Wait 10 minutes and try again |
| Front Door shows `Our services aren't available right now` | It cannot reach the origin | Check `echo "$WEB_HOST"` shows the `z23.web.core.windows.net` name with no `https://` and no `/` |

## Check

```bash
bash labs/17-dns-and-global-delivery/check.sh
```

**You should see:** `PASS: practicals1a2b3c4d17 serves a static website with index.html and 404.html`

## Clean up

Deleting the group deletes the storage account and the website, and anything from the optional paid parts (the zone, the server, Front Door).

```bash
bash labs/17-dns-and-global-delivery/cleanup.sh
```

**You should see:** `Deleted resource group practicals-lab17-rg`

## New words

- **DNS (Domain Name System):** turns names into addresses.
- **DNS zone:** all the records for one domain.
- **Record:** one line in a zone, like an `A`, `CNAME` or `MX` record.
- **CNAME:** a record that says "this name is another name".
- **TTL (time to live):** how many seconds others may remember a DNS answer.
- **Registrar:** a company that sells domain names.
- **Delegation:** telling the registrar which name servers answer for your domain.
- **Public DNS zone / private DNS zone:** a zone the whole internet can ask / a zone only linked networks can ask.
- **Auto-registration:** Azure adds and removes records for servers in a linked network.
- **Azure-provided DNS:** the free DNS at `168.63.129.16` in every virtual network.
- **Static website:** plain files (HTML, CSS, images) served straight from storage, with no server code.
- **Edge location:** one of hundreds of Microsoft sites close to users.
- **Cache:** a stored copy kept near users, so pages load faster.
- **Azure Front Door:** a global entry point that caches, ends HTTPS, filters attacks and sends users to a healthy origin.
- **Origin:** where Front Door gets the real content, here the static website.
- **Traffic Manager:** a DNS-based service that answers with the best copy of an app.

## What you learned

- DNS names often point at other names before they reach an address. `dig` shows the whole chain.
- Public zones serve the internet after delegation. Private zones serve only linked networks, and are how private endpoints work.
- A storage account can host a whole static website for almost nothing.
- Front Door adds a worldwide edge, caching and HTTPS in front of any origin, and is the usual front door for global apps.

**Try it yourself:** change `labs/17-dns-and-global-delivery/site/index.html` (add a line), upload it again with step 3, and open the website. If you did paid part B, open the Front Door address too: does it show the old page for a while? That is the cache. Look up "purge" for Front Door on Microsoft Learn.
