# Lab 16: Hub and spoke

## What you will build

The network shape most companies use in Azure: one **hub** network for shared things (a firewall, a VPN to the office), and **spoke** networks for each app, joined to the hub by **peering**. You put a small server in each spoke and prove that spokes cannot talk to each other through the hub on their own. Then you add **route tables** that send spoke-to-spoke traffic to the hub. In the **Optional paid parts** you put an **Azure Firewall** in the hub so the traffic really flows (and is checked), and build a **VPN gateway**.

## Before you start

- [ ] Labs 01 to 06 and lab 15 are done.
- [ ] No other lab's server is running. This lab's two servers use both free 64 GB disks.
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 75 minutes | Free tier. Two `Standard_B2ats_v2` servers with 64 GB disks and no public address, covered by a new account's 12-month free amounts (each USD 0.0118 an hour and USD 10.21 a month for the disk without them). Virtual networks, peerings and route tables cost nothing to create. Traffic over a peering costs USD 0.01 per GB in each direction. The few pings in this lab are a few kilobytes: far less than one US cent. |
| **Optional paid part A** (Azure Firewall Basic) | USD 0.395 an hour, plus USD 0.065 per GB, plus two public IP addresses at USD 0.005 an hour each. Making it takes about 10 minutes and deleting it about 10. About USD 0.45 if done within an hour. |
| **Optional paid part B** (VPN gateway) | USD 0.21 an hour for a `VpnGw1AZ` gateway, plus USD 0.005 an hour for its public IP address. Making it takes 30 to 45 minutes and deleting it about 20. About USD 0.35 in total. |

## Why this matters

As a company moves more apps to Azure, it needs the same shared things for each: a firewall that checks traffic, a connection to the office, DNS, monitoring. Building them again in every app's network is costly and hard to control. **Hub and spoke** puts them once in the hub, and each app gets its own spoke. Two facts shape every hub-and-spoke design, and this lab proves both:

1. **Peering is not transitive.** Spoke 1 peers with the hub, and the hub peers with spoke 2, but spoke 1 cannot reach spoke 2 through the hub.
2. **Something in the hub must forward the traffic**, usually a firewall, and **route tables** in the spokes must send the traffic to it.

## Steps

### Step 1: Set up the shell

```bash
export LOCATION=southeastasia
export RG=practicals-lab16-rg
export HUB=practicals-lab16-hub
export SPOKE1=practicals-lab16-spoke1
export SPOKE2=practicals-lab16-spoke2
az group create --name "$RG" --location "$LOCATION" \
  --tags Project=azure-practicals Lab=16 --query properties.provisioningState -o tsv
```

**You should see:** `Succeeded`

### Step 2: Make the three networks

Each network has its own address range, and the ranges must not overlap, or they cannot be peered.

| Network | Range | Subnet |
| --- | --- | --- |
| Hub | `10.160.0.0/16` | `shared` `10.160.1.0/24` |
| Spoke 1 | `10.161.0.0/16` | `app` `10.161.1.0/24` |
| Spoke 2 | `10.162.0.0/16` | `app` `10.162.1.0/24` |

```bash
az network vnet create --resource-group "$RG" --name "$HUB" --location "$LOCATION" \
  --address-prefixes 10.160.0.0/16 --subnet-name shared --subnet-prefixes 10.160.1.0/24 \
  --tags Project=azure-practicals Lab=16 -o none
az network vnet create --resource-group "$RG" --name "$SPOKE1" --location "$LOCATION" \
  --address-prefixes 10.161.0.0/16 --subnet-name app --subnet-prefixes 10.161.1.0/24 \
  --tags Project=azure-practicals Lab=16 -o none
az network vnet create --resource-group "$RG" --name "$SPOKE2" --location "$LOCATION" \
  --address-prefixes 10.162.0.0/16 --subnet-name app --subnet-prefixes 10.162.1.0/24 \
  --tags Project=azure-practicals Lab=16 -o none
az network vnet list --resource-group "$RG" \
  --query "[].{Network:name, Range:addressSpace.addressPrefixes[0]}" -o table
```

**You should see** the three networks with their ranges.

### Step 3: Peer each spoke with the hub

A peering has two halves, one in each network. Both must exist before traffic flows.

- `--allow-vnet-access`: the two networks may reach each other.
- `--allow-forwarded-traffic`: accept traffic that a device in the other network forwards (the firewall, later).

```bash
for spoke in "$SPOKE1" "$SPOKE2"; do
  az network vnet peering create --resource-group "$RG" --name "hub-to-${spoke##*-}" \
    --vnet-name "$HUB" --remote-vnet "$spoke" --allow-vnet-access --allow-forwarded-traffic -o none
  az network vnet peering create --resource-group "$RG" --name "${spoke##*-}-to-hub" \
    --vnet-name "$spoke" --remote-vnet "$HUB" --allow-vnet-access --allow-forwarded-traffic -o none
done
az network vnet peering list --resource-group "$RG" --vnet-name "$HUB" \
  --query "[].{Peering:name, State:peeringState, Sync:peeringSyncLevel}" -o table
```

**You should see:**

```text
Peering         State      Sync
--------------  ---------  ------------
hub-to-spoke1   Connected  FullyInSync
hub-to-spoke2   Connected  FullyInSync
```

`${spoke##*-}` keeps only the part after the last `-`, so the names are short: `spoke1`, `spoke2`.

### Step 4: Put a small server in each spoke

The servers get fixed private addresses, so they are easy to remember: `10.161.1.10` and `10.162.1.10`.

```bash
for n in 1 2; do
  az vm create --resource-group "$RG" --name "practicals-lab16-vm$n" --location "$LOCATION" \
    --image Canonical:ubuntu-24_04-lts:server:latest --size Standard_B2ats_v2 \
    --os-disk-size-gb 64 --storage-sku Premium_LRS \
    --admin-username azureuser --generate-ssh-keys \
    --vnet-name "practicals-lab16-spoke$n" --subnet app --private-ip-address "10.16$n.1.10" \
    --public-ip-address "" --nsg-rule NONE --tags Project=azure-practicals Lab=16 -o none
done
az vm list --resource-group "$RG" --show-details \
  --query "[].{Server:name, Address:privateIps, State:powerState}" -o table
```

**You should see**, after two to four minutes:

```text
Server               Address      State
-------------------  -----------  ----------
practicals-lab16-vm1  10.161.1.10  VM running
practicals-lab16-vm2  10.162.1.10  VM running
```

### Step 5: Prove spoke 1 cannot reach spoke 2

`ping` sends three small test packets and waits two seconds for each answer.

```bash
az vm run-command invoke --resource-group "$RG" --name practicals-lab16-vm1 --command-id RunShellScript \
  --scripts "ping -c 3 -W 2 10.162.1.10 | tail -n 2" --query "value[0].message" -o tsv
```

**You should see:**

```text
3 packets transmitted, 0 received, 100% packet loss, time 2050ms
```

Both spokes are peered with the hub, yet nothing gets through. Peering is not transitive.

### Step 6: Read server 1's effective routes

```bash
export NIC1=$(az vm show --resource-group "$RG" --name practicals-lab16-vm1 \
  --query "networkProfile.networkInterfaces[0].id" -o tsv)
az network nic show-effective-route-table --ids "$NIC1" \
  --query "value[?starts_with(addressPrefix[0], '10.')].{To:addressPrefix[0], NextHop:nextHopType, Via:nextHopIpAddress[0], Source:source}" -o table
```

**You should see:**

```text
To             NextHop         Via    Source
-------------  --------------  -----  -------
10.161.0.0/16  VnetLocal              Default
10.160.0.0/16  VNetPeering            Default
```

Server 1 knows its own network and the hub, and nothing about `10.162.0.0/16`. There may be other `10.` lines for Azure's own reserved ranges with the next hop `None`. That is normal.

### Step 7: Add route tables that send spoke traffic to the hub

A **route table** (user-defined routes) overrides Azure's own routes. These say: to reach the other spoke, send the traffic to `10.160.100.4`. That address will be the firewall in the hub: Azure always gives the first firewall the fourth address of its subnet, `10.160.100.0/26`.

```bash
az network route-table create --resource-group "$RG" --name practicals-lab16-spoke1-rt \
  --location "$LOCATION" --tags Project=azure-practicals Lab=16 -o none
az network route-table route create --resource-group "$RG" --route-table-name practicals-lab16-spoke1-rt \
  --name to-spoke2 --address-prefix 10.162.0.0/16 --next-hop-type VirtualAppliance \
  --next-hop-ip-address 10.160.100.4 -o none
az network vnet subnet update --resource-group "$RG" --vnet-name "$SPOKE1" --name app \
  --route-table practicals-lab16-spoke1-rt -o none
az network route-table create --resource-group "$RG" --name practicals-lab16-spoke2-rt \
  --location "$LOCATION" --tags Project=azure-practicals Lab=16 -o none
az network route-table route create --resource-group "$RG" --route-table-name practicals-lab16-spoke2-rt \
  --name to-spoke1 --address-prefix 10.161.0.0/16 --next-hop-type VirtualAppliance \
  --next-hop-ip-address 10.160.100.4 -o none
az network vnet subnet update --resource-group "$RG" --vnet-name "$SPOKE2" --name app \
  --route-table practicals-lab16-spoke2-rt -o none
az network nic show-effective-route-table --ids "$NIC1" \
  --query "value[?source=='User'].{To:addressPrefix[0], NextHop:nextHopType, Via:nextHopIpAddress[0], Source:source}" -o table
```

**You should see:**

```text
To             NextHop           Via           Source
-------------  ----------------  ------------  --------
10.162.0.0/16  VirtualAppliance  10.160.100.4  User
```

Server 1 now sends spoke 2 traffic to the hub. Nothing is at `10.160.100.4` yet, so a ping still fails. That is the job of optional paid part A.

### Step 8: Learn what else lives in the hub

Nothing to type in this step. These are the shared services a hub usually holds, and what they cost in Southeast Asia:

| Service | What it does | Price (Southeast Asia) |
| --- | --- | --- |
| **Azure Firewall** Basic / Standard / Premium | Checks and logs traffic between spokes, and to and from the internet | USD 0.395 / 1.25 / 1.75 an hour, plus traffic |
| **VPN Gateway** (`VpnGw1AZ` and up) | Encrypted tunnel to an office (site-to-site) or to laptops (point-to-site) over the internet | From USD 0.21 an hour |
| **ExpressRoute** gateway and circuit | A private line to an office, not over the internet | Gateway plus a monthly circuit fee; check the pricing page |
| **Azure Bastion** | Browser sign-in to servers without public addresses | From about USD 0.19 an hour; check the pricing page |
| **Private DNS zones** (lab 15) | Private names for the whole company, linked to every spoke | USD 0.50 a zone a month |

**Gateway transit** lets spokes use the hub's VPN gateway: you set `allowGatewayTransit` on the hub's side of the peering and `useRemoteGateways` on the spoke's side (optional paid part B). For very large networks, Microsoft also offers **Virtual WAN**, a hub that Azure builds and runs for you.

## Optional paid part A: Azure Firewall in the hub

Do this part only if you want to see spoke-to-spoke traffic flow through a firewall. Skip it and nothing later in the course breaks: no other lab needs it.

| Cost | |
| --- | --- |
| Azure Firewall, Basic tier | USD 0.395 an hour, plus USD 0.065 per GB it processes |
| Two public IP addresses (Standard) | USD 0.005 an hour each. Even the Basic tier needs them, for Azure to manage it |
| This part, if you delete it within an hour | About USD 0.45 |

The firewall is made from an **ARM template**, `labs/16-hub-and-spoke/templates/firewall.json`: one file that describes the firewall, its two addresses and its **firewall policy** (the rules). The Azure CLI in Cloud Shell has no built-in command for Azure Firewall, and a template is how most teams build it anyway.

#### Paid step A1: Read the policy and make the firewall's subnets

```bash
grep -n -A 6 '"ruleType": "NetworkRule"' labs/16-hub-and-spoke/templates/firewall.json
az network vnet subnet create --resource-group "$RG" --vnet-name "$HUB" --name AzureFirewallSubnet \
  --address-prefixes 10.160.100.0/26 -o none
az network vnet subnet create --resource-group "$RG" --vnet-name "$HUB" --name AzureFirewallManagementSubnet \
  --address-prefixes 10.160.101.0/26 -o none
az network vnet subnet list --resource-group "$RG" --vnet-name "$HUB" --query "[].name" -o tsv
```

**You should see** the one rule (allow ping and TCP between `10.161.0.0/16` and `10.162.0.0/16`), then the subnets `shared`, `AzureFirewallSubnet` and `AzureFirewallManagementSubnet`. The firewall needs subnets with exactly these names.

#### Paid step A2: Deploy the firewall

```bash
az deployment group create --resource-group "$RG" --name lab16-firewall \
  --template-file labs/16-hub-and-spoke/templates/firewall.json \
  --parameters hubVnetName="$HUB" \
  --query "properties.outputs.firewallPrivateIp.value" -o tsv
```

**You should see**, after 8 to 15 minutes: `10.160.100.4`. The money clock started when the firewall began to deploy.

#### Paid step A3: Ping across the hub

```bash
az vm run-command invoke --resource-group "$RG" --name practicals-lab16-vm1 --command-id RunShellScript \
  --scripts "ping -c 3 -W 2 10.162.1.10 | tail -n 2" --query "value[0].message" -o tsv
```

**You should see:** `3 packets transmitted, 3 received, 0% packet loss`. The packets went spoke 1, hub firewall, spoke 2, and back the same way. Every packet was checked against the policy.

#### Paid step A4: Stop paying

```bash
az resource delete --resource-group "$RG" --name practicals-lab16-fw \
  --resource-type Microsoft.Network/azureFirewalls
az resource delete --resource-group "$RG" --name practicals-lab16-fw-policy \
  --resource-type Microsoft.Network/firewallPolicies
az network public-ip delete --resource-group "$RG" --name practicals-lab16-fw-ip
az network public-ip delete --resource-group "$RG" --name practicals-lab16-fw-mgmt-ip
az resource list --resource-group "$RG" --resource-type Microsoft.Network/azureFirewalls --query "length(@)" -o tsv
```

**You should see**, after about 10 minutes: `0`

## Optional paid part B: A VPN gateway in the hub

Do this part only if you want to see how the hub connects to an office. It makes the gateway and turns on gateway transit, but does not connect a real office (you would need a VPN device there). No other lab needs it.

| Cost | |
| --- | --- |
| VPN gateway `VpnGw1AZ` | USD 0.21 an hour. The free account lists 750 hours of `VpnGw1`, but new gateways must now be the zone kind (`AZ`), so assume you pay |
| Its public IP address (Standard) | USD 0.005 an hour |
| This part (about 45 minutes to make, 20 to delete) | About USD 0.35 |

#### Paid step B1: Make the gateway subnet and the gateway

The gateway needs a subnet named exactly `GatewaySubnet`. `--no-wait` returns at once, because the gateway takes 30 to 45 minutes.

```bash
az network vnet subnet create --resource-group "$RG" --vnet-name "$HUB" --name GatewaySubnet \
  --address-prefixes 10.160.200.0/27 -o none
az network public-ip create --resource-group "$RG" --name practicals-lab16-vpn-ip --location "$LOCATION" \
  --sku Standard --allocation-method Static --zone 1 2 3 --tags Project=azure-practicals Lab=16 -o none
az network vnet-gateway create --resource-group "$RG" --name practicals-lab16-vpn --location "$LOCATION" \
  --vnet "$HUB" --public-ip-addresses practicals-lab16-vpn-ip \
  --gateway-type Vpn --vpn-type RouteBased --sku VpnGw1AZ \
  --tags Project=azure-practicals Lab=16 --no-wait
echo "Gateway is being made. Check again in 30 minutes."
```

**You should see:** `Gateway is being made. Check again in 30 minutes.` The money clock starts now.

#### Paid step B2: Wait for it, then turn on gateway transit

```bash
az network vnet-gateway wait --resource-group "$RG" --name practicals-lab16-vpn --created --timeout 3600
az network vnet peering update --resource-group "$RG" --vnet-name "$HUB" --name hub-to-spoke1 \
  --set allowGatewayTransit=true -o none
az network vnet peering update --resource-group "$RG" --vnet-name "$SPOKE1" --name spoke1-to-hub \
  --set useRemoteGateways=true -o none
az network vnet-gateway show --resource-group "$RG" --name practicals-lab16-vpn \
  --query "{Gateway:name, Sku:sku.name, State:provisioningState}" -o table
```

**You should see**, when the gateway is ready:

```text
Gateway               Sku       State
--------------------  --------  ---------
practicals-lab16-vpn  VpnGw1AZ  Succeeded
```

Spoke 1 now uses the hub's gateway: if an office were connected, its routes would appear in server 1's effective routes (step 6) with the source `VirtualNetworkGateway`.

#### Paid step B3: Stop paying

```bash
az network vnet peering update --resource-group "$RG" --vnet-name "$SPOKE1" --name spoke1-to-hub \
  --set useRemoteGateways=false -o none
az network vnet-gateway delete --resource-group "$RG" --name practicals-lab16-vpn
az network public-ip delete --resource-group "$RG" --name practicals-lab16-vpn-ip
echo "Gateway deleted"
```

**You should see**, after 15 to 20 minutes: `Gateway deleted`

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `peeringState` is `Initiated` | Only one half of a peering exists | Run step 3 again |
| `Address space ... overlaps` | Two networks use the same range | Use the ranges in step 2 exactly |
| `SkuNotAvailable` or `QuotaExceeded` | The free size is sold out, or too many CPUs are in use | Delete servers from other labs (lab 12 finds them), or wait an hour |
| `The requested private IP address 10.16x.1.10 is already in use` | Step 4 ran before | Fine. Go on with step 5 |
| Step 5 shows `0% packet loss` | Something already forwards traffic, for example a firewall from an earlier try | Check `az resource list --resource-group "$RG" -o table` |
| Step 6 prints an empty table | The server is not running | Run `az vm start --resource-group "$RG" --name practicals-lab16-vm1` |
| `AzureFirewallSubnet ... must be /26` or a subnet is missing in paid step A2 | The firewall subnets are wrong or missing | Run paid step A1 again |
| Paid step A3 still shows `100% packet loss` | The firewall is not at `10.160.100.4`, or a route table is missing | Check the address from paid step A2, and step 7's output |
| `UseRemoteGatewaysNotAllowed` or `RemoteVnetHasNoGateways` | The gateway is not ready yet | Wait for paid step B2's first command to finish |
| `InUseSubnetCannotBeDeleted` or the gateway delete fails | The spoke still uses the gateway | Run the first command of paid step B3, then delete again |

## Check

```bash
bash labs/16-hub-and-spoke/check.sh
```

**You should see:** `PASS: both spokes are peered with the hub (Connected), and each spoke sends the other spoke's traffic to 10.160.100.4`

## Clean up

Deleting the group deletes the servers, disks, networks, peerings, route tables, and the firewall or gateway if you made them. A VPN gateway can make the delete take 20 minutes or more.

```bash
bash labs/16-hub-and-spoke/cleanup.sh
```

**You should see:** `Deleted resource group practicals-lab16-rg`

## New words

- **Hub and spoke:** a network design with one shared hub network and one spoke network per app.
- **Virtual network peering:** joins two virtual networks so they can reach each other over Microsoft's network.
- **Transitive:** passed on. Peering is not transitive: A to B and B to C does not give A to C.
- **Forwarded traffic:** traffic that a device (like a firewall) passes on for others.
- **Route table (user-defined routes, UDR):** your own routes for a subnet. They win over Azure's default routes.
- **Next hop:** where traffic goes next on its way.
- **Network virtual appliance (NVA):** a device in the network that forwards traffic, like a firewall. Routes to it use the next hop type `VirtualAppliance`.
- **Azure Firewall:** Azure's managed firewall service.
- **Firewall policy:** the rules for an Azure Firewall, kept as their own resource.
- **ARM template:** a JSON file that describes Azure resources, for **Azure Resource Manager** to build.
- **VPN gateway:** an encrypted tunnel between an Azure network and an office or a laptop.
- **Gateway transit:** spokes using the hub's gateway through peering.

## What you learned

- Hub and spoke shares expensive services across apps and keeps each app in its own network.
- Peering is not transitive. Spoke-to-spoke traffic needs a route table in each spoke and a forwarding device in the hub.
- Effective routes tell you where a server's traffic really goes. Read them before you guess.
- Firewalls and gateways are the costly parts of a network, so plan them once, in the hub.

**Try it yourself:** add a third spoke, `10.163.0.0/16`, peered with the hub (step 3 shows how). Which route tables would you need to change so that all three spokes can reach each other through the firewall?
