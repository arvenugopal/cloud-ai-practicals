# Lab 15: Private networking

## What you will build

Two separate networks, each with one small server that has **no public address**. You connect the two networks privately with **VPC Network Peering**, and you see **Private Google Access** let a private server reach Google services while a server without it cannot. You learn how **Private Service Connect** gives Google APIs an address inside your own network. The **Optional paid part** adds **Cloud NAT** and a real Private Service Connect endpoint.

## Before you start

- [ ] Labs 01 to 06 are done. Lab 05 (networks, firewall rules, Private Google Access) matters most.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 50 minutes | About USD 0.02, paid from the Free Trial credit: two `e2-micro` servers in Singapore at about USD 0.01 an hour each with their disks. Networks, subnets, firewall rules, peering and Private Google Access are free, and traffic inside one zone is free. The **Optional paid part** has its own cost line. |

## Steps

### Step 1: Set up the shell

```bash
export PROJECT_ID=$(gcloud config get project)
export REGION=asia-southeast1
export ZONE="${REGION}-b"
gcloud services enable compute.googleapis.com
echo "Project: $PROJECT_ID  Zone: $ZONE"
```

**You should see:** `Project: practicals-1225-a1b2c3  Zone: asia-southeast1-b`

### Step 2: Make two networks

Think of `practicals-vpc-a` as your app team's network and `practicals-vpc-b` as another team's network. Their address ranges must **not overlap**, or they can never be joined.

```bash
gcloud compute networks create practicals-vpc-a --subnet-mode=custom --description="gcp-practicals lab 15"
gcloud compute networks create practicals-vpc-b --subnet-mode=custom --description="gcp-practicals lab 15"
gcloud compute networks subnets create practicals-a-subnet --network=practicals-vpc-a \
  --region="$REGION" --range=10.70.1.0/24 --enable-private-ip-google-access
gcloud compute networks subnets create practicals-b-subnet --network=practicals-vpc-b \
  --region="$REGION" --range=10.80.1.0/24
```

**You should see** two `Created [.../networks/...]` lines and two `Created [.../subnetworks/...]` lines.

Only subnet A has **Private Google Access** (`--enable-private-ip-google-access`). You will see why that matters in step 9.

### Step 3: Open the firewalls

Each network lets in SSH from IAP, and `ping` (ICMP) from the other network's range.

```bash
gcloud compute firewall-rules create practicals-a-allow-iap --network=practicals-vpc-a \
  --direction=INGRESS --action=ALLOW --rules=tcp:22 --source-ranges=35.235.240.0/20
gcloud compute firewall-rules create practicals-a-allow-from-b --network=practicals-vpc-a \
  --direction=INGRESS --action=ALLOW --rules=icmp --source-ranges=10.80.1.0/24
gcloud compute firewall-rules create practicals-b-allow-iap --network=practicals-vpc-b \
  --direction=INGRESS --action=ALLOW --rules=tcp:22 --source-ranges=35.235.240.0/20
gcloud compute firewall-rules create practicals-b-allow-from-a --network=practicals-vpc-b \
  --direction=INGRESS --action=ALLOW --rules=icmp --source-ranges=10.70.1.0/24
```

**You should see** four tables, each ending in `False`.

### Step 4: Start one private server in each network

`--no-address` means no public address. `--private-network-ip` picks an easy private address, so you can remember it.

```bash
gcloud compute instances create practicals-vm-a --zone="$ZONE" --machine-type=e2-micro \
  --subnet=practicals-a-subnet --private-network-ip=10.70.1.10 --no-address \
  --image-family=debian-12 --image-project=debian-cloud \
  --boot-disk-type=pd-standard --boot-disk-size=10GB --shielded-secure-boot \
  --labels=course=gcp-practicals,lab=15
gcloud compute instances create practicals-vm-b --zone="$ZONE" --machine-type=e2-micro \
  --subnet=practicals-b-subnet --private-network-ip=10.80.1.10 --no-address \
  --image-family=debian-12 --image-project=debian-cloud \
  --boot-disk-type=pd-standard --boot-disk-size=10GB --shielded-secure-boot \
  --labels=course=gcp-practicals,lab=15
```

**You should see**, for each server:

```text
NAME             ZONE               MACHINE_TYPE  PREEMPTIBLE  INTERNAL_IP  EXTERNAL_IP  STATUS
practicals-vm-a  asia-southeast1-b  e2-micro                   10.70.1.10                RUNNING
```

`EXTERNAL_IP` is empty. Wait one minute for the servers to start.

### Step 5: Try to reach B from A (it fails)

```bash
gcloud compute ssh practicals-vm-a --zone="$ZONE" --tunnel-through-iap \
  --command="ping -c 3 -W 2 10.80.1.10 || echo 'No answer: the networks are not joined'"
```

**You should see** `100% packet loss` and `No answer: the networks are not joined`. Two VPCs are completely separate until you join them. The first time, `gcloud` makes an SSH key: press **Enter** at each question.

### Step 6: Join the networks with VPC Network Peering

**VPC Network Peering** joins two VPCs so their private addresses can reach each other, over Google's network, with no gateway and no public address. A peering is made from **both** sides. It is `ACTIVE` only when both sides exist.

```bash
gcloud compute networks peerings create practicals-a-to-b --network=practicals-vpc-a \
  --peer-network=practicals-vpc-b
gcloud compute networks peerings create practicals-b-to-a --network=practicals-vpc-b \
  --peer-network=practicals-vpc-a
gcloud compute networks peerings list --network=practicals-vpc-a
```

**You should see:**

```text
NAME               NETWORK           PEER_PROJECT            PEER_NETWORK      STACK_TYPE  PEER_MTU  IMPORT_CUSTOM_ROUTES  EXPORT_CUSTOM_ROUTES  STATE   STATE_DETAILS
practicals-a-to-b  practicals-vpc-a  practicals-1225-a1b2c3  practicals-vpc-b  IPV4_ONLY             False                 False                 ACTIVE  [2026-12-25T02:10:00.000-08:00]: Connected.
```

### Step 7: See the routes each side learned

Peering shares the **subnet routes** of each network with the other.

```bash
gcloud compute networks peerings list-routes practicals-a-to-b --network=practicals-vpc-a \
  --region="$REGION" --direction=INCOMING
```

**You should see** `10.80.1.0/24` with `accepted` as its status: network A now knows how to reach B's subnet.

### Step 8: Reach B from A again (it works)

```bash
gcloud compute ssh practicals-vm-a --zone="$ZONE" --tunnel-through-iap \
  --command="ping -c 3 -W 2 10.80.1.10"
```

**You should see** three replies like `64 bytes from 10.80.1.10: icmp_seq=1 ttl=64 time=0.9 ms` and `0% packet loss`.

Two rules to remember about peering:

- **Not transitive.** If A peers with B and B peers with C, A still cannot reach C. Each pair needs its own peering. (Lab 16 shows Shared VPC and VPN, other ways to connect.)
- **No overlap.** Address ranges in peered networks must not overlap.

### Step 9: See Private Google Access at work

Both servers have no public address. Only subnet A has Private Google Access. Ask each server to reach a Google API:

```bash
gcloud compute ssh practicals-vm-a --zone="$ZONE" --tunnel-through-iap \
  --command="curl -s -m 10 -o /dev/null -w 'A got HTTP %{http_code}\n' https://www.googleapis.com/discovery/v1/apis || echo 'A: no route'"
gcloud compute ssh practicals-vm-b --zone="$ZONE" --tunnel-through-iap \
  --command="curl -s -m 10 -o /dev/null -w 'B got HTTP %{http_code}\n' https://www.googleapis.com/discovery/v1/apis || echo 'B: no route'"
```

**You should see:**

```text
A got HTTP 200
B got HTTP 000
B: no route
```

Server A reaches Google APIs over Google's network. Server B cannot reach anything outside its private networks: not Google, not the internet. That is safe, but it also means B cannot download updates. Cloud NAT, in the Optional paid part, fixes that.

### Step 10: Know what Private Service Connect is

Private Google Access sends traffic to Google's **public** API addresses, over Google's own network. Sometimes a company wants Google APIs at a **private address inside its own network**, for example so a firewall or an on-premises network (lab 16) can reach them by a fixed internal address.

**Private Service Connect (PSC) for Google APIs** does that: you pick one internal address, like `10.99.0.5`, and make an **endpoint** there. Calls to that address reach Google APIs. PSC can also connect you privately to services other companies publish. A PSC endpoint for Google APIs costs USD 0.01 an hour, so it is in the Optional paid part.

| | Private Google Access | Private Service Connect for Google APIs |
| --- | --- | --- |
| What you turn on | A switch on a subnet | An endpoint (an internal address) in a VPC |
| Address of the API | Google's public addresses | Your own internal address |
| Cost | Free | USD 0.01 an hour per endpoint |

## Optional paid part: Cloud NAT and a Private Service Connect endpoint

Do this only if you want to. Nothing later in the course depends on it.

**Cost:** Cloud NAT costs USD 0.0014 an hour for each server that uses it, USD 0.005 an hour for each public address it uses, and USD 0.045 per GiB of data it handles ([Cloud NAT pricing](https://cloud.google.com/nat/pricing)). The Private Service Connect endpoint costs USD 0.01 an hour, with no data charge for Google APIs ([network pricing](https://cloud.google.com/vpc/network-pricing#psc-forwarding-rules)). One hour of both costs about USD 0.02. Delete them the same day.

1. Give network B a Cloud Router and Cloud NAT, so server B can go **out** to the internet:

```bash
gcloud compute routers create practicals-router-15 --network=practicals-vpc-b --region="$REGION"
gcloud compute routers nats create practicals-nat-15 --router=practicals-router-15 \
  --region="$REGION" --auto-allocate-nat-external-ips --nat-all-subnet-ip-ranges
```

**You should see:** `Creating router [practicals-router-15]...done.` and `Creating NAT [practicals-nat-15] in router [practicals-router-15]...done.`

2. Wait one minute, then try server B again, against Google and against a normal web site:

```bash
gcloud compute ssh practicals-vm-b --zone="$ZONE" --tunnel-through-iap \
  --command="curl -s -m 10 -o /dev/null -w 'Google: HTTP %{http_code}\n' https://www.googleapis.com/discovery/v1/apis; curl -s -m 10 -o /dev/null -w 'Debian: HTTP %{http_code}\n' https://deb.debian.org/"
```

**You should see** `Google: HTTP 200` and `Debian: HTTP 200`. Nobody on the internet can start a connection **to** server B: NAT only lets B go out.

3. Make a Private Service Connect endpoint in network A at `10.99.0.5`. The endpoint's name may only have lowercase letters and numbers (no `-`), at most 20 characters.

```bash
gcloud services enable servicedirectory.googleapis.com dns.googleapis.com
gcloud compute addresses create practicals-psc-ip --global --purpose=PRIVATE_SERVICE_CONNECT \
  --addresses=10.99.0.5 --network=practicals-vpc-a
gcloud compute forwarding-rules create practicalspsc --global --network=practicals-vpc-a \
  --address=practicals-psc-ip --target-google-apis-bundle=all-apis
```

**You should see:** `Created [.../addresses/practicals-psc-ip].` and `Created [.../forwardingRules/practicalspsc].`

4. Call a Google API through the endpoint. `--resolve` makes `curl` send `www.googleapis.com` to `10.99.0.5`, so you know the traffic goes through your endpoint:

```bash
gcloud compute ssh practicals-vm-a --zone="$ZONE" --tunnel-through-iap \
  --command="curl -s -m 10 -o /dev/null -w 'Through 10.99.0.5: HTTP %{http_code}\n' --resolve www.googleapis.com:443:10.99.0.5 https://www.googleapis.com/discovery/v1/apis"
```

**You should see:** `Through 10.99.0.5: HTTP 200`. If you see `000`, wait two minutes for the endpoint to be ready and try again.

5. Delete both when you are done. The lab's clean-up script does this too.

```bash
gcloud compute forwarding-rules delete practicalspsc --global --quiet
gcloud compute addresses delete practicals-psc-ip --global --quiet
gcloud compute routers nats delete practicals-nat-15 --router=practicals-router-15 --region="$REGION" --quiet
gcloud compute routers delete practicals-router-15 --region="$REGION" --quiet
```

**You should see** four `Deleted [...]` lines.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Invalid IPCIDRRange: ... conflicts with existing subnetwork` | Another subnet in that network uses the range | Use the ranges exactly as written, or run the clean-up and start again |
| `IP address 10.70.1.10 is already in use` or `... is reserved` | A server already uses that address | Run the clean-up, then start again from step 2 |
| Peering `STATE` is `INACTIVE` | Only one side of the peering exists | Run both commands of step 6 |
| `An IP range in the peer network overlaps with an IP range in the local network` | The two networks share addresses | Peered networks must not overlap. Use the ranges as written |
| `ping` still fails in step 8 | The ICMP firewall rule is missing on B | Run step 3 again. Peering joins the networks, but each side's firewall still decides what gets in |
| `failed to connect to backend` or `4033: 'not authorized'` when you SSH | The IAP rule is missing, or the server is still starting | Check step 3, wait a minute, try again |
| `A got HTTP 000` in step 9 | Private Google Access is off on subnet A | Run `gcloud compute networks subnets update practicals-a-subnet --region="$REGION" --enable-private-ip-google-access` |
| `Invalid value for field 'resource.name': 'practicals-psc'` | A PSC endpoint name cannot contain `-` | Use `practicalspsc` exactly as written |

## Check

```bash
bash labs/15-private-networking/check.sh
```

**You should see:** `PASS: practicals-vpc-a and practicals-vpc-b are peered (ACTIVE both ways), Private Google Access is on for subnet A only, and both servers have no public address`

## Clean up

The script deletes the Private Service Connect endpoint and Cloud NAT (if you made them), the servers, the peerings, the firewall rules, the subnets and both networks.

```bash
bash labs/15-private-networking/cleanup.sh
```

**You should see:** `Deleted the lab 15 servers, peerings and networks`

## New words

- **VPC Network Peering:** joins two VPCs so their private addresses can reach each other.
- **Peering route:** a subnet route that one network learns from its peer.
- **Not transitive:** A-B and B-C peerings do not connect A to C.
- **Overlapping ranges:** two networks using the same addresses. They cannot be peered.
- **Private server:** a server with no public address. It can only be reached from inside.
- **Private Service Connect (PSC):** an endpoint at your own internal address that reaches Google APIs or another company's service.
- **Endpoint:** the internal address (a forwarding rule) that PSC traffic goes to.
- **Cloud Router:** Google's router for your VPC. Cloud NAT and VPN (lab 16) use it.

## What you learned

- Separate VPCs cannot talk until you join them, and peering must be made from both sides.
- Peering is private, fast and free inside a zone, but not transitive, and ranges must not overlap.
- Private servers reach Google APIs with Private Google Access (free) or a PSC endpoint (an internal address), and the internet only through Cloud NAT.

**Try it yourself:** turn on Private Google Access for subnet B with `gcloud compute networks subnets update practicals-b-subnet --region="$REGION" --enable-private-ip-google-access`, then run the second command of step 9 again. B now gets `HTTP 200` from Google, but still cannot reach `https://deb.debian.org/`.
