# Lab 13: Load balancing and scale sets

## What you will build

A **virtual machine scale set**: two identical Linux web servers in two different **availability zones** of Singapore, behind a **Standard Load Balancer** that checks their health every few seconds. An **autoscale** rule adds a server when they get busy and removes one when they are quiet. In the **Optional paid part** you give the load balancer a public address and watch it share your requests between the two servers.

## Before you start

- [ ] Labs 01 to 06 are done (you have made a server and used Run Command).
- [ ] Lab 06's server is deleted. The free account covers only two 64 GB disks, and this lab uses both.
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 75 minutes | Free tier. A new account's 12-month free amounts cover 750 hours a month of `Standard_B2ats_v2` servers, two 64 GB Premium SSD (P6) disks, and 750 hours of a Standard Load Balancer with up to five rules and 15 GB of traffic. Two servers for one hour use 2 of the 750 hours. Without the free amounts, in Southeast Asia each server costs USD 0.0118 an hour, each disk USD 10.21 a month, and the load balancer USD 0.025 an hour plus USD 0.005 per GB. Autoscale itself is free. |
| **Optional paid part** | USD 0.005 an hour for a public IP address (about USD 3.65 a month). No free amount covers it. Doing the part and deleting the address within an hour costs about one US cent. |

Check the [free services page](https://azure.microsoft.com/en-us/pricing/free-services/) on the day you do this lab. Today it lists **Virtual Machines** (`B2ats v2`) and **Load Balancer** (750 hours, Standard).

## Why this matters

One server is one thing that can break. Architects plan for failure: run at least two copies of the app, put them in different **availability zones** (separate buildings with their own power and cooling), and put a **load balancer** in front that sends traffic only to the copies that answer its **health probe**. A **scale set** keeps the copies identical and lets **autoscale** add or remove copies as the load changes, so you pay for what you need.

## Steps

### Step 1: Set up the shell

```bash
export LOCATION=southeastasia
export RG=practicals-lab13-rg
export VNET=practicals-lab13-vnet
export LB=practicals-lab13-lb
export VMSS=practicals-lab13-vmss
mkdir -p lab-files
az group create --name "$RG" --location "$LOCATION" \
  --tags Project=azure-practicals Lab=13 --query properties.provisioningState -o tsv
```

**You should see:** `Succeeded`

### Step 2: Check the free size and its zones

```bash
az vm list-skus --location "$LOCATION" --size Standard_B2ats_v2 --resource-type virtualMachines \
  --query "[].{Size:name, Zones:join(',', locationInfo[0].zones), Restricted:length(restrictions)}" -o table
```

**You should see:**

```text
Size               Zones    Restricted
-----------------  -------  ------------
Standard_B2ats_v2  1,2,3    0
```

Singapore has three zones, and this size is offered in all of them. The order of the numbers can differ. If `Restricted` is `1`, see **If it goes wrong**.

### Step 3: Make the network and its firewall

The servers get no public address. The **network security group** (NSG) sits on the whole subnet. Its default rules already let in traffic from inside the network and the load balancer's health probe, and block the internet.

```bash
az network nsg create --resource-group "$RG" --name practicals-lab13-nsg --location "$LOCATION" \
  --tags Project=azure-practicals Lab=13 -o none
az network vnet create --resource-group "$RG" --name "$VNET" --location "$LOCATION" \
  --address-prefixes 10.130.0.0/16 --subnet-name web --subnet-prefixes 10.130.1.0/24 \
  --network-security-group practicals-lab13-nsg \
  --tags Project=azure-practicals Lab=13 -o none
az network vnet subnet show --resource-group "$RG" --vnet-name "$VNET" --name web \
  --query "{Subnet:name, Range:addressPrefix, Firewall:networkSecurityGroup.id}" -o yaml
```

**You should see** the subnet `web`, the range `10.130.1.0/24`, and a firewall ID ending in `practicals-lab13-nsg`.

### Step 4: Write the start-up script

Every server in a scale set starts from the same recipe. This **cloud-init** script makes a tiny web server with Python, which is already on Ubuntu, so the servers need to download nothing. Each page shows the server's own name, so you can tell them apart.

```bash
cat > lab-files/lab13-cloud-init.yaml <<'YAML'
#cloud-config
write_files:
  - path: /etc/systemd/system/practicals-web.service
    content: |
      [Unit]
      Description=Lab 13 web page
      After=network-online.target
      [Service]
      ExecStart=/usr/bin/python3 -m http.server 80 --directory /srv/web
      Restart=always
      [Install]
      WantedBy=multi-user.target
runcmd:
  - mkdir -p /srv/web
  - echo "<h1>Hello from $(hostname)</h1>" > /srv/web/index.html
  - systemctl daemon-reload
  - systemctl enable --now practicals-web
YAML
head -n 3 lab-files/lab13-cloud-init.yaml
```

**You should see** the first three lines of the script, starting with `#cloud-config`.

`Restart=always` tells Linux to start the web server again if it ever stops.

### Step 5: Make the load balancer

This is an **internal** load balancer: its front door is a private address, `10.130.1.100`, that only things inside the network can reach. Three parts make it work:

- the **backend pool**: the list of servers that get traffic;
- the **health probe**: every 15 seconds it asks each server for `/`. A server that does not answer is taken out of the pool;
- the **rule**: traffic to port 80 on the front door goes to port 80 on a healthy server.

```bash
az network lb create --resource-group "$RG" --name "$LB" --location "$LOCATION" --sku Standard \
  --vnet-name "$VNET" --subnet web --private-ip-address 10.130.1.100 \
  --frontend-ip-name front --backend-pool-name web-pool \
  --tags Project=azure-practicals Lab=13 -o none
az network lb probe create --resource-group "$RG" --lb-name "$LB" --name http-probe \
  --protocol Http --port 80 --path / -o none
az network lb rule create --resource-group "$RG" --lb-name "$LB" --name http \
  --protocol Tcp --frontend-port 80 --backend-port 80 \
  --frontend-ip-name front --backend-pool-name web-pool --probe-name http-probe -o none
az network lb show --resource-group "$RG" --name "$LB" \
  --query "{Sku:sku.name, FrontDoor:frontendIPConfigurations[0].privateIPAddress, Probes:length(probes), Rules:length(loadBalancingRules)}" -o table
```

**You should see:**

```text
Sku       FrontDoor     Probes    Rules
--------  ------------  --------  -------
Standard  10.130.1.100  1         1
```

### Step 6: Make the scale set

```bash
az vmss create --resource-group "$RG" --name "$VMSS" --location "$LOCATION" \
  --orchestration-mode Flexible --platform-fault-domain-count 1 --zones 1 2 3 \
  --image Canonical:ubuntu-24_04-lts:server:latest --vm-sku Standard_B2ats_v2 --instance-count 2 \
  --os-disk-size-gb 64 --storage-sku Premium_LRS \
  --admin-username azureuser --generate-ssh-keys \
  --vnet-name "$VNET" --subnet web --public-ip-address "" \
  --lb "$LB" --backend-pool-name web-pool \
  --custom-data lab-files/lab13-cloud-init.yaml \
  --tags Project=azure-practicals Lab=13 -o none
az vmss list-instances --resource-group "$RG" --name "$VMSS" \
  --query "[].{Server:name, Zone:zones[0], State:provisioningState}" -o table
```

**You should see**, after two to four minutes, two servers in two different zones:

```text
Server                          Zone    State
------------------------------  ------  ---------
practicals-lab13-vmss_1a2b3c4d  1       Succeeded
practicals-lab13-vmss_5e6f7a8b  2       Succeeded
```

What the new options mean:

- `--orchestration-mode Flexible`: the newer kind of scale set. Each server is a normal VM you can see and manage, and Azure spreads them for you.
- `--zones 1 2 3`: Azure may put servers in any of the three zones, and spreads them out. If one building has a problem, the other server keeps working.
- `--platform-fault-domain-count 1`: with zones, the zones already keep the servers apart, so one fault domain inside each zone is enough.
- `--instance-count 2`: start with two servers.
- `--lb ... --backend-pool-name web-pool`: put every server the scale set makes into the load balancer's pool, now and later.
- `--public-ip-address ""`: no public address for any server.

### Step 7: Look inside each server

```bash
for vm in $(az vmss list-instances --resource-group "$RG" --name "$VMSS" --query "[].name" -o tsv); do
  echo "== $vm"
  az vm run-command invoke --resource-group "$RG" --name "$vm" --command-id RunShellScript \
    --scripts "cloud-init status --wait > /dev/null; curl -s http://localhost" \
    --query "value[0].message" -o tsv
done
```

**You should see**, after a minute or two, each server's own page, with its own name:

```text
== practicals-lab13-vmss_1a2b3c4d
Enable succeeded:
[stdout]
<h1>Hello from practicaK3X9Q2</h1>
...
```

The name after `Hello from` is the server's computer name. Yours are different.

### Step 8: Ask the load balancer which servers are healthy

The load balancer keeps a number called **health probe status** (`DipAvailability`) for every server in its pool: 100 means every probe got an answer, 0 means none did.

```bash
export LB_ID=$(az network lb show --resource-group "$RG" --name "$LB" --query id -o tsv)
az monitor metrics list --resource "$LB_ID" --metric DipAvailability \
  --interval PT1M --aggregation Average --filter "BackendIPAddress eq '*'" \
  --query "value[0].timeseries[].{Server:metadatavalues[0].value, Healthy:max(data[?average!=null].average)}" -o table
```

**You should see** two private addresses, each with `100`:

```text
Server       Healthy
-----------  ---------
10.130.1.4   100.0
10.130.1.5   100.0
```

Metrics arrive a few minutes late. If the list is empty, wait three minutes and run it again.

### Step 9: Call the load balancer from inside the network

Only things inside the network can reach the private front door. Here, the first server calls it six times. `--max-time 2` gives up after two seconds.

```bash
export FIRST=$(az vmss list-instances --resource-group "$RG" --name "$VMSS" --query "[0].name" -o tsv)
az vm run-command invoke --resource-group "$RG" --name "$FIRST" --command-id RunShellScript \
  --scripts "for i in 1 2 3 4 5 6; do curl -s --max-time 2 http://10.130.1.100 || echo 'timed out'; done" \
  --query "value[0].message" -o tsv
```

**You should see** a mix of two kinds of line:

```text
<h1>Hello from practicaP7M2W4</h1>
timed out
<h1>Hello from practicaP7M2W4</h1>
timed out
...
```

This is a real rule of internal load balancers, not a fault. When the load balancer sends a server's own call back to the **same** server, the reply does not match and the call fails. Calls sent to the **other** server work. Real clients are never in the pool themselves, so they always get an answer. The optional paid part shows that from outside.

### Step 10: Turn on autoscale

**Autoscale** watches the servers' average CPU and changes the number of servers between a minimum and a maximum. These rules say: add one server when CPU is above 70 % for 5 minutes, remove one when it is below 25 % for 10 minutes, and keep between one and two servers.

```bash
az monitor autoscale create --resource-group "$RG" --name practicals-lab13-autoscale \
  --resource "$VMSS" --resource-type Microsoft.Compute/virtualMachineScaleSets \
  --min-count 1 --max-count 2 --count 2 --tags Project=azure-practicals Lab=13 -o none
az monitor autoscale rule create --resource-group "$RG" --autoscale-name practicals-lab13-autoscale \
  --condition "Percentage CPU > 70 avg 5m" --scale out 1 -o none
az monitor autoscale rule create --resource-group "$RG" --autoscale-name practicals-lab13-autoscale \
  --condition "Percentage CPU < 25 avg 10m" --scale in 1 -o none
az monitor autoscale show --resource-group "$RG" --name practicals-lab13-autoscale \
  --query "{Min:profiles[0].capacity.minimum, Max:profiles[0].capacity.maximum, Rules:length(profiles[0].rules)}" -o table
```

**You should see:**

```text
Min    Max    Rules
-----  -----  -------
1      2      2
```

The maximum is 2 so that the lab stays inside the free amounts (two disks). A real app might use a minimum of 2 and a maximum of 10.

### Step 11: Watch it scale in, then out

The servers are idle, so after about 10 to 15 minutes autoscale removes one. Check the count:

```bash
az vmss list-instances --resource-group "$RG" --name "$VMSS" --query "length(@)" -o tsv
```

**You should see** `2` at first, and `1` after 10 to 15 minutes. Run it again every few minutes.

When you see `1`, make the last server busy for 15 minutes. `yes > /dev/null` keeps one CPU at 100 %, and there are two CPUs:

```bash
export LAST=$(az vmss list-instances --resource-group "$RG" --name "$VMSS" --query "[0].name" -o tsv)
az vm run-command invoke --resource-group "$RG" --name "$LAST" --command-id RunShellScript \
  --scripts "nohup timeout 900 sh -c 'yes > /dev/null & yes > /dev/null & wait' > /dev/null 2>&1 &" \
  --query "value[0].code" -o tsv
```

**You should see** `ProvisioningState/succeeded`. About 6 to 10 minutes later, the first command shows `2` again: autoscale added a server, and the load balancer starts sending it traffic once its health probe answers.

The **activity log** records every scaling decision:

```bash
az monitor activity-log list --resource-group "$RG" --offset 2h \
  --query "[?contains(operationName.value, 'Autoscale')].{Time:eventTimestamp, What:operationName.localizedValue}" -o table
```

**You should see** lines such as `Autoscale scale down` and `Autoscale scale up`.

## Load Balancer or Application Gateway?

Azure has two main regional load balancers. Architects pick by what the traffic looks like:

| | Load Balancer (this lab) | Application Gateway |
| --- | --- | --- |
| Works at | Network level (TCP and UDP) | Web level (HTTP and HTTPS) |
| Can route by | Address and port | Web address path and host name, like `/images/*` |
| Ends HTTPS (holds the certificate) | No | Yes |
| Web application firewall | No | Yes, with the WAF tier |
| Price in Southeast Asia | Free tier, then USD 0.025 an hour for up to 5 rules | Standard v2: USD 0.26 an hour plus USD 0.008 per capacity unit an hour (about USD 190 a month) |

For a worldwide app, **Front Door** sits in front of either (lab 17). This lab does not build an Application Gateway, because no free amount covers it and it costs about USD 6 a day.

## Optional paid part: Open the app to the internet

Do this part only if you want to see the load balancer share requests from the internet. Skip it and nothing later in the course breaks: no other lab needs it.

| Cost | |
| --- | --- |
| Public IP address (Standard, Southeast Asia) | USD 0.005 an hour, about USD 3.65 a month. No free amount covers it. |
| Second load balancer | Free tier (it shares the 750 free hours), then USD 0.025 an hour |
| This part, if you delete everything within an hour | About USD 0.01 |

A load balancer is either internal or public, and a scale set joins its load balancer when it is made. So this part makes a public load balancer and makes the scale set again behind it.

#### Paid step 1: Remove autoscale and the scale set

```bash
az monitor autoscale delete --resource-group "$RG" --name practicals-lab13-autoscale
az vmss delete --resource-group "$RG" --name "$VMSS"
az vmss list --resource-group "$RG" --query "length(@)" -o tsv
```

**You should see**, after two or three minutes, `0`.

#### Paid step 2: Make a public load balancer

```bash
az network public-ip create --resource-group "$RG" --name practicals-lab13-ip --location "$LOCATION" \
  --sku Standard --allocation-method Static --zone 1 2 3 --tags Project=azure-practicals Lab=13 -o none
az network lb create --resource-group "$RG" --name practicals-lab13-publb --location "$LOCATION" \
  --sku Standard --public-ip-address practicals-lab13-ip \
  --frontend-ip-name front --backend-pool-name web-pool \
  --tags Project=azure-practicals Lab=13 -o none
az network lb probe create --resource-group "$RG" --lb-name practicals-lab13-publb --name http-probe \
  --protocol Http --port 80 --path / -o none
az network lb rule create --resource-group "$RG" --lb-name practicals-lab13-publb --name http \
  --protocol Tcp --frontend-port 80 --backend-port 80 \
  --frontend-ip-name front --backend-pool-name web-pool --probe-name http-probe -o none
az network nsg rule create --resource-group "$RG" --nsg-name practicals-lab13-nsg --name allow-web \
  --priority 100 --direction Inbound --access Allow --protocol Tcp \
  --source-address-prefixes Internet --destination-port-ranges 80 -o none
export PUBLIC_IP=$(az network public-ip show --resource-group "$RG" --name practicals-lab13-ip \
  --query ipAddress -o tsv)
echo "Public address: $PUBLIC_IP"
```

**You should see:** `Public address: 20.198.10.30`, with your own address. The money clock starts now.

- `--zone 1 2 3`: the address is **zone-redundant**: it keeps working if one zone fails.
- The NSG rule `allow-web` lets the internet reach port 80, and nothing else. A Standard load balancer's public address is closed until an NSG rule opens it.

#### Paid step 3: Make the scale set again, behind the public load balancer

```bash
az vmss create --resource-group "$RG" --name "$VMSS" --location "$LOCATION" \
  --orchestration-mode Flexible --platform-fault-domain-count 1 --zones 1 2 3 \
  --image Canonical:ubuntu-24_04-lts:server:latest --vm-sku Standard_B2ats_v2 --instance-count 2 \
  --os-disk-size-gb 64 --storage-sku Premium_LRS \
  --admin-username azureuser --generate-ssh-keys \
  --vnet-name "$VNET" --subnet web --public-ip-address "" \
  --lb practicals-lab13-publb --backend-pool-name web-pool \
  --custom-data lab-files/lab13-cloud-init.yaml \
  --tags Project=azure-practicals Lab=13 -o none
az vmss list-instances --resource-group "$RG" --name "$VMSS" --query "[].name" -o tsv
```

**You should see**, after two to four minutes, two new server names.

#### Paid step 4: Call it from the internet

Wait two minutes for the start-up script and the health probe, then:

```bash
# real account only
for i in 1 2 3 4 5 6 7 8; do curl -s --max-time 5 "http://$PUBLIC_IP"; done
```

**You should see** both server names, mixed:

```text
<h1>Hello from practicaT5H8C1</h1>
<h1>Hello from practicaB2N6R9</h1>
<h1>Hello from practicaT5H8C1</h1>
...
```

Each new connection can go to either healthy server. This time no call fails, because your Cloud Shell is not in the pool. Open `http://` and the address in your browser too.

#### Paid step 5: Stop paying

Run the clean-up now. It deletes the address with everything else.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `SkuNotAvailable` or `Restricted` is `1` in step 2 | The size is sold out in some zones right now | Use only the zones step 2 lists, for example `--zones 1 2`, or wait an hour |
| `QuotaExceeded` or `exceeding approved ... Cores quota` | Free accounts may run only a few CPUs at once | Delete servers from other labs (lab 12 finds them) and run step 6 again |
| `The resource ... is already in use` or `already exists` for the scale set | You ran step 6 before | Fine. Go on with step 7 |
| Step 7 shows no `<h1>` line | The start-up script has not finished | Wait two minutes and run step 7 again |
| Step 8 prints an empty table | Metrics arrive a few minutes late | Wait three minutes and run step 8 again |
| Step 8 shows `0` for a server | The probe gets no answer from it | Run step 7. If that server shows no page, delete it with `az vm delete --resource-group "$RG" --name <server> --yes`. The scale set does not replace it by itself unless autoscale needs it |
| Every line in step 9 says `timed out` | The load balancer sent every call back to the same server, or the probes are failing | Run step 9 again. If it keeps failing, run step 8 |
| Step 11 still shows `2` after 20 minutes | Autoscale checks every few minutes and needs 10 quiet minutes | Wait. Check step 10 shows `Rules` `2` |
| Paid step 4 waits and fails | The NSG rule or the health probe is not ready | Wait two minutes. Check paid step 2 made the rule `allow-web` |

## Check

```bash
bash labs/13-load-balancing-and-scale-sets/check.sh
```

**You should see:** `PASS: practicals-lab13-vmss has 2 server(s) in zones 1 2, behind a Standard load balancer with a health probe`. The number and the zones can differ, for example after autoscale.

## Clean up

Deleting the group deletes the servers, their disks, the load balancers, autoscale, the network and the public address if you made one.

```bash
bash labs/13-load-balancing-and-scale-sets/cleanup.sh
```

**You should see:** `Deleted resource group practicals-lab13-rg`

## New words

- **Availability zone:** a separate building (or group of buildings) in a region, with its own power, cooling and network.
- **Zone-redundant:** spread over several zones, so it keeps working if one fails.
- **Virtual machine scale set:** a group of identical servers that Azure makes and removes for you.
- **Flexible orchestration:** the newer kind of scale set, where each server is a normal VM.
- **Load balancer:** shares incoming traffic between several servers.
- **Internal load balancer:** a load balancer with a private front door, for traffic inside the network.
- **Backend pool:** the servers a load balancer sends traffic to.
- **Health probe:** a regular check the load balancer makes on each server. Servers that fail it get no traffic.
- **Load-balancing rule:** which port on the front door goes to which port on the servers.
- **Autoscale:** changes the number of servers by rules, for example on CPU.
- **Scale out / scale in:** add servers / remove servers.
- **Application Gateway:** Azure's web-level load balancer, which can route by path and end HTTPS.

## What you learned

- High availability means at least two copies, in different zones, behind a load balancer with a health probe.
- A scale set keeps copies identical, and autoscale changes how many there are, within limits you set.
- Internal load balancers serve clients inside the network. A server in the pool cannot reliably call its own load balancer.
- Pick Load Balancer for any TCP or UDP traffic, and Application Gateway when you need web-level routing or a web application firewall.

**Try it yourself:** change the scale-out rule to watch memory instead of CPU. Run `az monitor metrics list-definitions --resource "$(az vmss show --resource-group "$RG" --name "$VMSS" --query id -o tsv)" --query "[].name.value" -o tsv` to see which metrics you can use, then make a rule with `--condition "Available Memory Bytes < 200000000 avg 5m"`.
