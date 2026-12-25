# Lab 05: Networking

## What you will build

Your own private network (a **VPC**) with two subnets in Singapore, firewall rules that let in only web traffic and Google's safe SSH path, and private access to Google services from servers that have no public address.

## Before you start

- [ ] Labs 01 to 04 are done.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. Networks, subnets, firewall rules, routes and Private Google Access are free. The **Optional paid part** (Cloud NAT) has its own cost line. |

## Steps

### Step 1: Set up the shell

```bash
export PROJECT_ID=$(gcloud config get project)
export REGION=asia-southeast1
gcloud services enable compute.googleapis.com
echo "Project: $PROJECT_ID  Region: $REGION"
```

**You should see:** `Project: practicals-1225-a1b2c3  Region: asia-southeast1`

### Step 2: Look at the default network

When you switched on Compute Engine, Google made a network called `default` for you, with a subnet in every region and some firewall rules already open.

```bash
gcloud compute networks list
gcloud compute firewall-rules list --filter="network:default" \
  --format="table(name, sourceRanges.list():label=SOURCE, allowed[].map().firewall_rule().list():label=ALLOW)"
```

**You should see:**

```text
NAME     SUBNET_MODE  BGP_ROUTING_MODE  IPV4_RANGE  GATEWAY_IPV4
default  AUTO         REGIONAL

NAME                    SOURCE         ALLOW
default-allow-icmp      0.0.0.0/0      icmp
default-allow-internal  10.128.0.0/9   tcp:0-65535,udp:0-65535,icmp
default-allow-rdp       0.0.0.0/0      tcp:3389
default-allow-ssh       0.0.0.0/0      tcp:22
```

`0.0.0.0/0` means "the whole internet". So the default network lets anyone in the world try to log in to any server on port 22 (SSH) and 3389 (RDP). That is handy for a quick test, and a bad idea for anything real. You will build your own network instead, open only what you need.

### Step 3: Make your own network

A **VPC (Virtual Private Cloud)** is your private network inside Google Cloud. In Google Cloud a VPC is **global**: one network can have subnets in many regions. **Custom mode** means it starts empty, and you add only the subnets you want.

```bash
gcloud compute networks create practicals-vpc --subnet-mode=custom \
  --description="gcp-practicals lab 05"
```

**You should see:**

```text
Created [https://www.googleapis.com/compute/v1/projects/practicals-1225-a1b2c3/global/networks/practicals-vpc].
NAME            SUBNET_MODE  BGP_ROUTING_MODE  IPV4_RANGE  GATEWAY_IPV4
practicals-vpc  CUSTOM       REGIONAL
```

### Step 4: Add two subnets

A **subnet** is a range of private addresses in one region. You make one for web servers and one for data, with ranges that do not overlap.

```bash
gcloud compute networks subnets create practicals-web --network=practicals-vpc \
  --region="$REGION" --range=10.50.1.0/24
gcloud compute networks subnets create practicals-data --network=practicals-vpc \
  --region="$REGION" --range=10.50.2.0/24
gcloud compute networks subnets list --network=practicals-vpc
```

**You should see:**

```text
NAME             REGION           NETWORK         RANGE         STACK_TYPE
practicals-web   asia-southeast1  practicals-vpc  10.50.1.0/24  IPV4_ONLY
practicals-data  asia-southeast1  practicals-vpc  10.50.2.0/24  IPV4_ONLY
```

`10.50.1.0/24` is a **CIDR range**: the addresses `10.50.1.0` to `10.50.1.255`. Google keeps four of them, so 252 are left for your servers.

### Step 5: Let web traffic in, only to web servers

A new VPC has two hidden rules: **deny all incoming** and **allow all outgoing**. You add a rule for each thing you want to let in.

This rule lets anyone reach port 80 (web), but only on servers that carry the **network tag** `practicals-web`. Servers without the tag stay closed.

```bash
gcloud compute firewall-rules create practicals-allow-http --network=practicals-vpc \
  --direction=INGRESS --action=ALLOW --rules=tcp:80 \
  --source-ranges=0.0.0.0/0 --target-tags=practicals-web \
  --description="gcp-practicals lab 05: web traffic to tagged servers"
```

**You should see:**

```text
Creating firewall...done.
NAME                   NETWORK         DIRECTION  PRIORITY  ALLOW   DENY  DISABLED
practicals-allow-http  practicals-vpc  INGRESS    1000      tcp:80        False
```

### Step 6: Let SSH in only from Google's IAP

**IAP (Identity-Aware Proxy)** is Google's safe path to your servers. When you SSH through IAP, Google checks who you are first, and then connects from the fixed range `35.235.240.0/20`. So you open port 22 to that range only, not to the whole internet.

```bash
gcloud compute firewall-rules create practicals-allow-iap-ssh --network=practicals-vpc \
  --direction=INGRESS --action=ALLOW --rules=tcp:22 \
  --source-ranges=35.235.240.0/20 --target-tags=practicals-web \
  --description="gcp-practicals lab 05: SSH only through IAP"
gcloud compute firewall-rules list --filter="network:practicals-vpc" \
  --format="table(name, sourceRanges.list():label=SOURCE, allowed[].map().firewall_rule().list():label=ALLOW, targetTags.list():label=TARGET_TAGS)"
```

**You should see:**

```text
NAME                      SOURCE           ALLOW   TARGET_TAGS
practicals-allow-http     0.0.0.0/0        tcp:80  practicals-web
practicals-allow-iap-ssh  35.235.240.0/20  tcp:22  practicals-web
```

### Step 7: Turn on Private Google Access

A server with no public address cannot reach the internet. With **Private Google Access** on its subnet, it can still reach Google services, like Cloud Storage, over Google's own network. This is the safe way to give private servers what they need.

```bash
gcloud compute networks subnets update practicals-data --region="$REGION" \
  --enable-private-ip-google-access
gcloud compute networks subnets describe practicals-data --region="$REGION" \
  --format="value(privateIpGoogleAccess)"
```

**You should see:** `Updating subnetwork...done.` and then `True`.

### Step 8: Look at the routes

**Routes** tell traffic where to go. Google made them for you: one per subnet, and one default route to the internet.

```bash
gcloud compute routes list --filter="network:practicals-vpc" \
  --format="table(name, destRange, nextHopGateway.basename(), nextHopNetwork.basename())"
```

**You should see** three routes: `10.50.1.0/24` and `10.50.2.0/24` to the network itself, and `0.0.0.0/0` to `default-internet-gateway`.

### Step 9: Know what Cloud NAT is (and what it costs)

A server with **no public address** can reach Google services through Private Google Access (step 7), but not the rest of the internet, for example to download updates. **Cloud NAT** fixes that: the server can go **out** to the internet, while nobody can come **in**.

Cloud NAT is not free. The core of this lab does not build it. If you want to try it, the **Optional paid part** below shows every step, and the clean-up deletes it.

## Optional paid part: Cloud NAT

Do this only if you want to. Nothing later in the course depends on it.

**Cost:** Cloud NAT charges about USD 0.0014 an hour for each server that uses it, USD 0.005 an hour for each public address it uses, and USD 0.045 for each GiB of data it handles. With no server using it, as in this lab, it costs almost nothing. Delete it the same day. Prices are on the [network pricing page](https://cloud.google.com/vpc/network-pricing#nat-pricing).

1. Make a **Cloud Router** (free). Cloud NAT lives on a router:

```bash
gcloud compute routers create practicals-router --network=practicals-vpc --region="$REGION" \
  --description="gcp-practicals lab 05 optional paid part"
```

**You should see:** `Creating router [practicals-router]...done.`

2. Add the NAT to the router, for every subnet in Singapore:

```bash
gcloud compute routers nats create practicals-nat --router=practicals-router --region="$REGION" \
  --auto-allocate-nat-external-ips --nat-all-subnet-ip-ranges
gcloud compute routers nats describe practicals-nat --router=practicals-router --region="$REGION" \
  --format="yaml(name, natIpAllocateOption, sourceSubnetworkIpRangesToNat)"
```

**You should see:**

```text
Creating NAT [practicals-nat] in router [practicals-router]...done.
name: practicals-nat
natIpAllocateOption: AUTO_ONLY
sourceSubnetworkIpRangesToNat: ALL_SUBNETWORKS_ALL_IP_RANGES
```

Any server in these subnets with no public address can now download updates from the internet.

3. Delete the NAT and the router when you are done. The lab's clean-up script does this too.

```bash
gcloud compute routers nats delete practicals-nat --router=practicals-router --region="$REGION" --quiet
gcloud compute routers delete practicals-router --region="$REGION" --quiet
```

**You should see:** `Deleted [...practicals-router].`

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `The resource 'projects/.../global/networks/practicals-vpc' already exists` | You ran step 3 before | Fine. Go on with step 4 |
| `Invalid IPCIDRRange: ... conflicts with existing subnetwork` | The range is already used by another subnet in this network | Use the ranges exactly as written, or run the clean-up and start again |
| `The resource 'projects/.../networks/practicals-vpc' was not found` | Step 3 did not finish, or the network was deleted | Run step 3 again |
| `Invalid value for field 'resource.sourceRanges[0]'` | The range was mistyped | Copy the block again |
| `API [compute.googleapis.com] not enabled` | Step 1 did not finish | Run step 1 again and wait a minute |
| `The network resource ... is already being used by ...` during clean-up | A server or another resource still uses the network | Run `bash labs/06-virtual-machine/cleanup.sh`, then this clean-up again |

## Check

```bash
bash labs/05-networking/check.sh
```

**You should see:** `PASS: practicals-vpc has 2 Singapore subnets, private Google access on practicals-data, and 2 firewall rules`

## Clean up

Networks, subnets and firewall rules are free, and **lab 06 uses this network**. If you go on to lab 06 today, you can leave it and run this clean-up after lab 06. The script deletes the Cloud NAT and router (if you made them) first, runs lab 06's clean-up if a lab 06 server still uses the network, and then deletes the firewall rules, the subnets and the network.

```bash
bash labs/05-networking/cleanup.sh
```

**You should see:** `Deleted network practicals-vpc, its subnets and firewall rules`

## New words

- **VPC (Virtual Private Cloud):** your private network inside Google Cloud. It is global.
- **Custom mode:** a VPC that starts with no subnets. You add only the ones you want.
- **Subnet:** a range of private addresses in one region.
- **CIDR range:** a way to write a block of addresses, like `10.50.1.0/24`.
- **Firewall rule:** allows or denies traffic to servers in a network.
- **Network tag:** a word on a server, like `practicals-web`, that firewall rules can target.
- **IAP (Identity-Aware Proxy):** Google's path to your servers that checks who you are first.
- **Private Google Access:** lets servers with no public address reach Google services.
- **Route:** tells traffic where to go next.
- **Cloud NAT:** lets servers with no public address go out to the internet, never in.

## What you learned

- The default network is open to the world on SSH and RDP. Your own network starts closed.
- Firewall rules with network tags open a port only on the servers that need it.
- Private servers can still reach Google services through Private Google Access, for free.

**Try it yourself:** make a third subnet, `practicals-test`, with the range `10.50.9.0/24`, then delete it again with `gcloud compute networks subnets delete practicals-test --region="$REGION"`.
