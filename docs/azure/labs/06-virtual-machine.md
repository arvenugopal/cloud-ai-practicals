# Lab 06: Virtual machine

## What you will build

A small Linux server (a **virtual machine**) that runs a web server and shows a page. You look inside it with **Run Command**, so no SSH port is ever opened. The server has no public address, so it costs nothing on the free account. If you want to open the page from your own browser, the **Optional paid part** at the end adds a public address for about one US cent.

## Before you start

- [ ] Labs 01 to 03 are done. Lab 05 is not needed: step 4 makes a small network for this server.
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | Free tier. A new account's 12-month free amounts cover 750 hours a month of a `Standard_B2ats_v2` server and two 64 GB Premium SSD (P6) disks. Without the free amounts, in Southeast Asia the server costs USD 0.0118 an hour (about USD 8.60 a month) and its disk USD 10.21 a month. The main lab makes no public address, so nothing else costs money. Delete it the same day. |
| **Optional paid part** | USD 0.005 an hour for a public IP address (about USD 3.65 a month). No free amount covers it. Doing the part and deleting the address within an hour costs about one US cent. |

The free amounts change from time to time. Check the [free services page](https://azure.microsoft.com/en-us/pricing/free-services/) for **Virtual Machines** on the day you do this lab. Today it lists the `B2pts v2` and `B2ats v2` sizes.

## Steps

### Step 1: Set up the shell

```bash
export LOCATION=southeastasia
export RG=practicals-lab06-rg
export VM=practicals-vm
mkdir -p lab-files
az group create --name "$RG" --location "$LOCATION" \
  --tags Project=azure-practicals Lab=06 --query properties.provisioningState -o tsv
```

**You should see:** `Succeeded`

### Step 2: Check the free size is offered in Singapore

```bash
az vm list-skus --location "$LOCATION" --size Standard_B2ats_v2 --resource-type virtualMachines \
  --query "[].{Size:name, Restricted:length(restrictions)}" -o table
```

**You should see** `Standard_B2ats_v2` with `Restricted` set to `0`. If it says `1`, the size is sold out in Singapore right now. Try again later, or see **If it goes wrong**.

### Step 3: Write the start-up script

**Cloud-init** is a script that runs once, the first time the server starts. This one installs the **nginx** web server and writes a page.

```bash
cat > lab-files/cloud-init.yaml <<'YAML'
#cloud-config
package_update: true
packages:
  - nginx
write_files:
  - path: /var/www/html/index.html
    content: |
      <h1>Hello from my first Azure server</h1>
runcmd:
  - systemctl enable --now nginx
YAML
head -n 3 lab-files/cloud-init.yaml
```

**You should see** the first three lines of the script, starting with `#cloud-config`.

### Step 4: Make a network the server can download from

The server will have no public address, because a public address costs money. It still has to download the nginx web server when it starts. **Default outbound access** lets servers in a subnet reach out to the internet (for downloads), while nothing on the internet can reach in. It is free.

```bash
az network vnet create --resource-group "$RG" --name practicals-vm-vnet --location "$LOCATION" \
  --address-prefixes 10.60.0.0/16 --subnet-name web --subnet-prefixes 10.60.1.0/24 \
  --tags Project=azure-practicals Lab=06 -o none
az network vnet subnet update --resource-group "$RG" --vnet-name practicals-vm-vnet --name web \
  --default-outbound-access true --query "{Subnet:name, Range:addressPrefix, OutboundAccess:defaultOutboundAccess}" -o table
```

**You should see:**

```text
Subnet    Range          OutboundAccess
--------  -------------  ----------------
web       10.60.1.0/24   True
```

Real projects use a **NAT gateway** for this instead, which costs money. For one small lab server, default outbound access is enough.

### Step 5: Start the server

```bash
az vm create --resource-group "$RG" --name "$VM" --location "$LOCATION" \
  --image Canonical:ubuntu-24_04-lts:server:latest \
  --size Standard_B2ats_v2 \
  --os-disk-size-gb 64 --storage-sku Premium_LRS \
  --admin-username azureuser --generate-ssh-keys \
  --vnet-name practicals-vm-vnet --subnet web \
  --public-ip-address "" --nsg-rule NONE \
  --custom-data lab-files/cloud-init.yaml \
  --tags Project=azure-practicals Lab=06 \
  --query "{Server:id, State:powerState, PrivateIp:privateIpAddress}" -o table
```

**You should see**, after one to two minutes:

```text
Server                                                    State       PrivateIp
--------------------------------------------------------  ----------  -----------
/subscriptions/.../virtualMachines/practicals-vm          VM running  10.60.1.4
```

What the options mean:

- `--image ...ubuntu-24_04-lts...`: the starting disk is Ubuntu Linux 24.04.
- `--size Standard_B2ats_v2`: 2 small CPUs and 1 GB of memory, on the free list.
- `--os-disk-size-gb 64 --storage-sku Premium_LRS`: a 64 GB SSD disk, the size the free account covers.
- `--generate-ssh-keys`: Azure needs a login method for the server, so the CLI makes a key and keeps it in Cloud Shell. You will not use it.
- `--vnet-name ... --subnet web`: put the server in the network from step 4.
- `--public-ip-address ""`: no public address. This keeps the lab free, and nobody on the internet can reach the server.
- `--nsg-rule NONE`: the server's firewall starts with **nothing** open, not even SSH.

### Step 6: Open port 80 only

```bash
az vm open-port --resource-group "$RG" --name "$VM" --port 80 --priority 100 -o none
az network nsg rule list --resource-group "$RG" --nsg-name "${VM}NSG" \
  --query "[].{Name:name, Port:destinationPortRange, Access:access}" -o table
```

**You should see** one rule, for port `80`, with `Allow`. Today only other things in the same network can use this port. If you do the optional paid part, the same rule lets your browser in, and still nothing else.

### Step 7: Wait for the start-up script, then look inside

**Run Command** sends a script to the server through Azure itself. No SSH port, no key, no password, no public address.

```bash
az vm run-command invoke --resource-group "$RG" --name "$VM" --command-id RunShellScript \
  --scripts "cloud-init status --wait; systemctl is-active nginx; curl -s http://localhost" \
  --query "value[0].message" -o tsv
```

**You should see**, after up to three minutes:

```text
Enable succeeded:
[stdout]
status: done
active
<h1>Hello from my first Azure server</h1>

[stderr]
```

The last line is the web page. The server asked its own web server for it (`curl http://localhost`), so you know nginx works.

### Step 8: Stop, deallocate and start

**Stop** turns the server off, but Azure still keeps the hardware for you and still bills for it. **Deallocate** gives the hardware back, so the server costs nothing (the disk still costs a little once the free amounts are used up).

```bash
az vm deallocate --resource-group "$RG" --name "$VM"
az vm show --show-details --resource-group "$RG" --name "$VM" --query powerState -o tsv
az vm start --resource-group "$RG" --name "$VM"
az vm show --show-details --resource-group "$RG" --name "$VM" --query "[powerState, privateIps]" -o tsv
```

**You should see** `VM deallocated`, then about a minute later `VM running` and the **same** private address as before, `10.60.1.4`.

## Optional paid part: Open the page from the internet

Do this part only if you want to see the page in your own browser. Skip it and nothing later in the course breaks: no other lab needs it.

| Cost | |
| --- | --- |
| Public IP address (Standard, Southeast Asia) | USD 0.005 an hour, about USD 3.65 a month. No free amount covers it. |
| This part, if you delete the address within an hour | About USD 0.01 |

The free account's USD 200 credit pays for it while you have the credit. After that, it goes on your card.

### Paid step 1: Make a public address and give it to the server

A server's address belongs to its **network card** (NIC), in a part of the card called an **IP configuration**. These commands find the card and its IP configuration, make a public address, and attach the address.

```bash
export NIC_ID=$(az vm show --resource-group "$RG" --name "$VM" \
  --query "networkProfile.networkInterfaces[0].id" -o tsv)
export NIC=${NIC_ID##*/}
export IPCONFIG=$(az network nic show --resource-group "$RG" --name "$NIC" \
  --query "ipConfigurations[0].name" -o tsv)
echo "Network card: $NIC, IP configuration: $IPCONFIG"
az network public-ip create --resource-group "$RG" --name practicals-vm-ip \
  --location "$LOCATION" --sku Standard --allocation-method Static \
  --tags Project=azure-practicals Lab=06 -o none
az network nic ip-config update --resource-group "$RG" --nic-name "$NIC" --name "$IPCONFIG" \
  --public-ip-address practicals-vm-ip -o none
export PUBLIC_IP=$(az vm show --show-details --resource-group "$RG" --name "$VM" --query publicIps -o tsv)
echo "Open http://$PUBLIC_IP in your browser"
```

**You should see:** `Network card: practicals-vmVMNic, IP configuration: ipconfigpracticals-vm`, then `Open http://20.198.10.20 in your browser`, with your own address. The money clock starts now.

`${NIC_ID##*/}` is a Bash trick: it keeps only the part after the last `/`, which is the card's name.

### Paid step 2: Open the web page

```bash
# real account only
curl -s "http://$PUBLIC_IP"
```

**You should see:** `<h1>Hello from my first Azure server</h1>`

You can also paste `http://` and the address into your browser. Use `http`, not `https`.

### Paid step 3: Prove SSH is closed

```bash
# real account only
timeout 10 bash -c "echo > /dev/tcp/$PUBLIC_IP/22" && echo "port 22 is OPEN" || echo "port 22 is closed"
```

**You should see:** `port 22 is closed`. The firewall's default rules drop it, because only port 80 is allowed.

### Paid step 4: Stop paying for the address

If you run the clean-up next, it deletes the address with everything else, so you can skip this step. If you want to keep the server for a while, take the address off now. (If Cloud Shell restarted since paid step 1, run step 1 and paid step 1 again first.)

```bash
az network nic ip-config update --resource-group "$RG" --nic-name "$NIC" --name "$IPCONFIG" \
  --remove publicIpAddress -o none
az network public-ip delete --resource-group "$RG" --name practicals-vm-ip
az vm show --show-details --resource-group "$RG" --name "$VM" --query publicIps -o tsv
```

**You should see** an empty line: the server has no public address again.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `SkuNotAvailable` | This size is sold out in Singapore right now | Wait an hour and run step 5 again. `--size Standard_B2pts_v2` is also on the free list, but it is an Arm server, so also change the image to `Canonical:ubuntu-24_04-lts:server-arm64:latest` |
| `QuotaExceeded` or `Operation could not be completed as it results in exceeding approved ... Cores quota` | Free accounts may run only a few CPUs at once | Delete servers from other labs (lab 12 finds them) and run step 5 again |
| `Conflict ... VM practicals-vm already exists` | You ran step 5 before | Fine. Go on with step 6 |
| `Run command extension execution is in progress` | Another Run Command is still working | Wait two minutes and run step 7 again |
| Step 7 shows `status: error`, or `inactive` for nginx | The server could not download nginx | Check step 4 showed `True` under `OutboundAccess`. Run the clean-up, then the lab again from step 1 |
| `unrecognized arguments: --default-outbound-access` | Your Azure CLI is old | In Cloud Shell, close and reopen it. On a laptop, run `az upgrade` |
| `curl` in paid step 2 waits and then fails | Step 6 was skipped, or the address is not attached yet | Run step 6, then paid step 1 again |
| `Not in an allowed list of values` for the image | The image name has a typo | Copy step 5 again |

## Check

```bash
bash labs/06-virtual-machine/check.sh
```

**You should see:** `PASS: practicals-vm is a running Standard_B2ats_v2 server, its firewall allows only port 80, and it serves the page`

On a real account, the check also asks the server for its page with Run Command, so it works with or without the optional public address.

## Clean up

This one matters. A forgotten server is the most common surprise bill. Deleting the group deletes the server, its disk, its network card, its firewall, its network, and the public address if you made one.

```bash
bash labs/06-virtual-machine/cleanup.sh
```

**You should see:** `Deleted resource group practicals-lab06-rg`

## New words

- **Virtual machine (VM):** one server that runs on Azure's hardware.
- **Image:** the starting disk for a server, for example Ubuntu 24.04.
- **Size:** how big the server is, for example `Standard_B2ats_v2` (2 CPUs, 1 GB memory).
- **Cloud-init:** a script that runs the first time a Linux server starts.
- **Managed disk:** the server's disk. It is billed even while the server is deallocated.
- **Run Command:** sends a script to a server through Azure, with no SSH.
- **Default outbound access:** lets servers in a subnet reach out to the internet with no public address of their own. Nothing can reach in that way.
- **Public IP address:** an address the whole internet can reach. It costs money by the hour, even when the server is off.
- **Deallocate:** stop a server and give its hardware back, so its CPU and memory cost nothing. **Stop** alone keeps billing.

## What you learned

- How to start a server, give it a job at boot, and check its web page from inside. In the optional paid part, how to reach it from the internet.
- How to look inside a server without opening SSH, which is the safer default.
- Stopped servers still cost money. Deallocated servers cost much less. Deleted servers cost nothing.

**Try it yourself:** change the page with Run Command: `--scripts "echo '<h1>Edited</h1>' | sudo tee /var/www/html/index.html; curl -s http://localhost"`. The last line of the answer shows your new page.
