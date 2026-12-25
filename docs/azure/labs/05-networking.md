# Lab 05: Networking

## What you will build

Your own private network in Azure (a **virtual network**) with two subnets: a `web` subnet that lets in web traffic on port 80 only, and a `data` subnet that the internet cannot reach at all.

## Before you start

- [ ] Labs 01 and 02 are done.
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. Virtual networks, subnets and network security groups are free. |

## Why this matters

Everything you run in Azure that has a network card (servers, databases, containers) lives in a virtual network. The network decides who can talk to what. Getting this right is most of cloud security.

Here is what you will build:

```text
practicals-vnet  10.40.0.0/16   (65,536 addresses)
 |
 +-- web   10.40.1.0/24  (256 addresses)  <- firewall: allow port 80 from the internet
 |
 +-- data  10.40.2.0/24  (256 addresses)  <- no way in from the internet, no way out
```

## Steps

### Step 1: Set up the shell

```bash
export LOCATION=southeastasia
export RG=practicals-lab05-rg
az group create --name "$RG" --location "$LOCATION" \
  --tags Project=azure-practicals Lab=05 --query properties.provisioningState -o tsv
```

**You should see:** `Succeeded`

### Step 2: Make the virtual network with the web subnet

```bash
az network vnet create --resource-group "$RG" --name practicals-vnet --location "$LOCATION" \
  --address-prefixes 10.40.0.0/16 \
  --subnet-name web --subnet-prefixes 10.40.1.0/24 \
  --tags Project=azure-practicals Lab=05 \
  --query "newVNet.{Name:name, Range:addressSpace.addressPrefixes[0]}" -o table
```

**You should see:**

```text
Name             Range
---------------  ------------
practicals-vnet  10.40.0.0/16
```

`10.40.0.0/16` is a **CIDR block**. The `/16` means the first two numbers (`10.40`) are fixed, and the last two can be anything. That is 65,536 addresses, all private: nobody on the internet can send to them directly.

### Step 3: Add the data subnet

This subnet is for things that should never be on the internet, like a database. `--default-outbound-access false` also stops anything in it from reaching out to the internet by itself.

```bash
az network vnet subnet create --resource-group "$RG" --vnet-name practicals-vnet \
  --name data --address-prefixes 10.40.2.0/24 --default-outbound-access false \
  --query "{Name:name, Range:addressPrefix}" -o table
```

**You should see:**

```text
Name    Range
------  ------------
data    10.40.2.0/24
```

### Step 4: Make a firewall that allows port 80 only

A **network security group (NSG)** is a list of firewall rules. Each rule has a **priority**: lower numbers are checked first.

```bash
az network nsg create --resource-group "$RG" --name practicals-web-nsg --location "$LOCATION" \
  --tags Project=azure-practicals Lab=05 -o none
az network nsg rule create --resource-group "$RG" --nsg-name practicals-web-nsg \
  --name allow-http --priority 100 --direction Inbound --access Allow --protocol Tcp \
  --source-address-prefixes Internet --source-port-ranges '*' \
  --destination-address-prefixes '*' --destination-port-ranges 80 \
  --query "{Name:name, Priority:priority, Port:destinationPortRange, Access:access}" -o table
```

**You should see:**

```text
Name        Priority    Port    Access
----------  ----------  ------  --------
allow-http  100         80      Allow
```

### Step 5: Put the firewall on the web subnet

```bash
az network vnet subnet update --resource-group "$RG" --vnet-name practicals-vnet --name web \
  --network-security-group practicals-web-nsg -o none
az network vnet subnet list --resource-group "$RG" --vnet-name practicals-vnet \
  --query "[].{Subnet:name, Range:addressPrefix, Firewall:networkSecurityGroup.id}" -o table
```

**You should see** two subnets. The `web` row ends with `.../networkSecurityGroups/practicals-web-nsg`. The `data` row has an empty `Firewall` column.

### Step 6: Read every rule, including the hidden ones

Every NSG also has **default rules** with high priority numbers (so they are checked last).

```bash
az network nsg rule list --resource-group "$RG" --nsg-name practicals-web-nsg --include-default \
  --query "[?direction=='Inbound'].{Name:name, Priority:priority, From:sourceAddressPrefix, Port:destinationPortRange, Access:access}" \
  -o table
```

**You should see:**

```text
Name                           Priority    From               Port    Access
-----------------------------  ----------  -----------------  ------  --------
allow-http                     100         Internet           80      Allow
AllowVnetInBound               65000       VirtualNetwork     *       Allow
AllowAzureLoadBalancerInBound  65001       AzureLoadBalancer  *       Allow
DenyAllInBound                 65500       *                  *       Deny
```

Read it from the top: web traffic from the internet is allowed, traffic from inside your own network is allowed, and **everything else is denied**. So port 22 (SSH) and port 3389 (remote desktop) are closed, because no rule opens them.

### Step 7: See why the data subnet is private

In Azure, a subnet is not "public" or "private" by a switch. Something in a subnet can be reached from the internet only if it has a **public IP address** and a firewall rule lets the traffic in. The `data` subnet will never get public addresses, and Step 3 turned off its way out too.

```bash
az network vnet subnet show --resource-group "$RG" --vnet-name practicals-vnet --name data \
  --query "{Subnet:name, DefaultOutbound:defaultOutboundAccess}" -o table
```

**You should see** `DefaultOutbound` set to `False`.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `NetcfgInvalidSubnet` or `Subnet ... is not valid in virtual network` | The subnet range is not inside `10.40.0.0/16` | Copy the step again. Subnets must start with `10.40.` |
| `InUseSubnetCannotBeUpdated` or `SecurityRuleConflict` | You ran a step twice with a different value | Run `bash labs/05-networking/cleanup.sh`, then start again from step 1 |
| `(SecurityRuleParameterContainsUnsupportedValue)` | A `*` lost its quotes when you pasted | Paste the whole block again. Keep the quotes in `'*'` |
| `unrecognized arguments: --default-outbound-access false` | Your Azure CLI is old (only on a laptop) | Run `az upgrade`, or use Cloud Shell |
| A new group `NetworkWatcherRG` appears | Azure makes it by itself when you make your first network in a region | That is normal and free. Leave it |

## Check

```bash
bash labs/05-networking/check.sh
```

**You should see:** `PASS: practicals-vnet is 10.40.0.0/16 with 2 subnets, and web allows port 80 only`

## Clean up

```bash
bash labs/05-networking/cleanup.sh
```

**You should see:** `Deleted resource group practicals-lab05-rg`

## New words

- **Virtual network (VNet):** your own private network inside Azure.
- **CIDR block:** an address range written like `10.40.0.0/16`.
- **Subnet:** a smaller range inside a virtual network.
- **Network security group (NSG):** a list of firewall rules on a subnet or a server's network card.
- **Priority:** the order rules are checked in. Lower numbers first.
- **Default rules:** rules every NSG has. The last one denies everything not allowed above it.
- **Public IP address:** an address the internet can reach. Without one, a resource is private.

## What you learned

- How to split a network into subnets with different jobs.
- An NSG denies everything by default. You open only what you need.
- Being reachable from the internet needs both a public address and a rule that allows it.

**Try it yourself:** add a rule to `practicals-web-nsg` with priority `110` that allows port `443` (HTTPS) from the internet. Then run step 6 again and find it in the list.
