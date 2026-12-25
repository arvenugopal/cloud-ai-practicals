# Lab 16: Hybrid and shared networks

## What you will build

Two networks: a **hub** for your cloud apps, and a pretend **on-premises** network (standing in for a company's own data centre). You protect both with one **network firewall policy**, a set of firewall rules you write once and attach to many networks. You learn how **Shared VPC** lets one central team run the network for many projects. The **Optional paid part** joins the two networks with **HA VPN** and **BGP**, the same way a real data centre connects to Google Cloud.

## Before you start

- [ ] Labs 01 to 05 and lab 15 are done.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 40 minutes (plus 40 for the Optional paid part) | USD 0. Networks, subnets and firewall policies with rules on addresses, protocols and ports (the **Cloud NGFW Essentials** tier) are free. Shared VPC itself is free. The **Optional paid part** (HA VPN) has its own cost line. |

## Steps

### Step 1: Set up the shell

```bash
export PROJECT_ID=$(gcloud config get project)
export REGION=asia-southeast1
gcloud services enable compute.googleapis.com
echo "Project: $PROJECT_ID  Region: $REGION"
```

**You should see:** `Project: practicals-1225-a1b2c3  Region: asia-southeast1`

### Step 2: Make the hub and the pretend data centre

```bash
gcloud compute networks create practicals-hub-vpc --subnet-mode=custom \
  --description="gcp-practicals lab 16: cloud hub"
gcloud compute networks subnets create practicals-hub-subnet --network=practicals-hub-vpc \
  --region="$REGION" --range=10.110.1.0/24
gcloud compute networks create practicals-onprem-vpc --subnet-mode=custom \
  --description="gcp-practicals lab 16: pretend on-premises data centre"
gcloud compute networks subnets create practicals-onprem-subnet --network=practicals-onprem-vpc \
  --region="$REGION" --range=10.120.1.0/24
```

**You should see** two networks and two subnets created.

A real data centre is not a VPC, of course. Using a second VPC lets you practise everything about the connection without owning any hardware.

### Step 3: Make a network firewall policy

In lab 05 you wrote **VPC firewall rules**, which belong to one network. A **network firewall policy** is a separate, named set of rules that you **attach** to one or more networks. Change the policy once, and every network that uses it changes.

```bash
gcloud compute network-firewall-policies create practicals-policy --global \
  --description="gcp-practicals lab 16: shared rules for hub and on-premises"
```

**You should see:** `Created [.../firewallPolicies/practicals-policy].`

### Step 4: Add rules to the policy

Each rule has a **priority**: the lowest number is checked first, and the first rule that matches wins.

```bash
gcloud compute network-firewall-policies rules create 1000 \
  --firewall-policy=practicals-policy --global-firewall-policy \
  --direction=INGRESS --action=allow --layer4-configs=tcp:22 \
  --src-ip-ranges=35.235.240.0/20 --description="SSH only through IAP"
gcloud compute network-firewall-policies rules create 1100 \
  --firewall-policy=practicals-policy --global-firewall-policy \
  --direction=INGRESS --action=allow --layer4-configs=icmp \
  --src-ip-ranges=10.110.1.0/24,10.120.1.0/24 --description="ping between hub and on-premises"
gcloud compute network-firewall-policies rules create 2000 \
  --firewall-policy=practicals-policy --global-firewall-policy \
  --direction=INGRESS --action=deny --layer4-configs=tcp:3389 \
  --src-ip-ranges=0.0.0.0/0 --description="never allow RDP from anywhere"
gcloud compute network-firewall-policies describe practicals-policy --global \
  --flatten="rules[]" --format="table(rules.priority, rules.direction, rules.action, rules.description)"
```

**You should see** your three rules (1000, 1100, 2000), plus four rules with very large priority numbers that Google adds to every policy. Those let other rules (and the network's own firewall rules) decide.

### Step 5: Attach the policy to both networks

```bash
gcloud compute network-firewall-policies associations create \
  --firewall-policy=practicals-policy --global-firewall-policy \
  --network=practicals-hub-vpc --name=practicals-hub-assoc
gcloud compute network-firewall-policies associations create \
  --firewall-policy=practicals-policy --global-firewall-policy \
  --network=practicals-onprem-vpc --name=practicals-onprem-assoc
```

**You should see** two `Associating firewall policy` lines, each ending in `done`.

### Step 6: See what really applies to a network

A network can be covered by **hierarchical firewall policies** (set on the organisation or a folder), its own **VPC firewall rules**, and **network firewall policies**. Google shows you the result in one place:

```bash
gcloud compute networks get-effective-firewalls practicals-hub-vpc
```

**You should see** your three policy rules (1000, 1100 and 2000) from `practicals-policy`, and no VPC firewall rules, because you made none for this network.

The order Google checks them in: hierarchical policies first (organisation, then folders), then, by default, the network's VPC firewall rules, then the network firewall policy. A rule that says `goto_next` passes the decision to the next level. If nothing matches, incoming traffic is **denied**.

### Step 7: Know what Shared VPC is

In a company, many teams have their own projects, but one **network team** should own the network: the address plan, the firewall policies, the VPN to the data centre. **Shared VPC** does that:

- One **host project** owns the VPC, its subnets, firewall rules, routes and VPN.
- Many **service projects** are attached to the host. Their servers, GKE clusters and Cloud Run services use the host's subnets.
- The network team gives each app team the **Compute Network User** role (`roles/compute.networkUser`) on only the subnets that team may use.

So app teams build their own things, but cannot change the network. Shared VPC is free. It needs an **organisation**, because the host and service projects must be in the same organisation, and only an organisation admin can make a project a host. A personal Free Trial account has no organisation, so the next step is optional.

### Step 8 (optional, needs an organisation): Make a Shared VPC

Skip this step unless your project is in an organisation and you have the **Shared VPC Admin** role there (lab 22 shows how a free organisation is made). You also need a second project to be the service project. Nothing later depends on this step.

Set the second project's ID first. Change the value to your own:

```bash
export SERVICE_PROJECT_ID="practicals-service-123456"
```

Then make this project the host, attach the service project, and let its team use only the hub subnet:

```bash
gcloud compute shared-vpc enable "$PROJECT_ID"
gcloud compute shared-vpc associated-projects add "$SERVICE_PROJECT_ID" --host-project="$PROJECT_ID"
gcloud compute networks subnets add-iam-policy-binding practicals-hub-subnet --region="$REGION" \
  --member="user:$(gcloud config get account)" --role="roles/compute.networkUser" --format=none
gcloud compute shared-vpc get-host-project "$SERVICE_PROJECT_ID"
```

**You should see** `kind: compute#project` and `name: practicals-1225-a1b2c3`: the service project now uses this project's network. Here you gave the Network User role to yourself, as an example. In a company you give it to the app team's group. The clean-up script detaches the service project again. Without an organisation, the first command fails with a permission or organisation error: that is expected.

## Optional paid part: HA VPN between the two networks

Do this only if you want to. Nothing later in the course depends on it.

**Cost:** each HA VPN tunnel in Singapore costs USD 0.055 an hour, and this part makes **four** tunnels (two on each side, because the "data centre" is also in Google Cloud), so USD 0.22 an hour. The VPN gateways' public addresses and Cloud Routers are free, and the few test packets cost far less than a cent. One hour costs about USD 0.22. Delete it the same day: left running it costs about USD 160 a month. Prices are on the [Cloud VPN pricing page](https://cloud.google.com/vpn/pricing) and the [SKU list](https://cloud.google.com/skus/?currency=USD&filter=C69F-D227-1A35).

**HA VPN** is an encrypted connection (IPsec) over the internet between a VPC and another network. "HA" means each gateway has two interfaces, so you build two tunnels: if one fails, traffic moves to the other, for a 99.99% uptime promise. **Cloud Router** speaks **BGP** over the tunnels: each side tells the other which address ranges it has, so routes appear and disappear by themselves.

1. Make an HA VPN gateway and a Cloud Router in each network. Each router has its own **ASN**, a number that names it in BGP.

```bash
gcloud compute vpn-gateways create practicals-hub-gw --network=practicals-hub-vpc --region="$REGION"
gcloud compute vpn-gateways create practicals-onprem-gw --network=practicals-onprem-vpc --region="$REGION"
gcloud compute routers create practicals-hub-router --network=practicals-hub-vpc \
  --region="$REGION" --asn=65001
gcloud compute routers create practicals-onprem-router --network=practicals-onprem-vpc \
  --region="$REGION" --asn=65002
```

**You should see** two gateways (each with two public addresses, `INTERFACE0` and `INTERFACE1`) and two routers.

2. Make the four tunnels. Both sides must use the same **shared secret**, a long random password for the tunnel. `openssl` makes one for you, and it stays in this shell only.

```bash
export VPN_SECRET=$(openssl rand -base64 24)
for i in 0 1; do
  gcloud compute vpn-tunnels create "practicals-hub-tunnel$i" --region="$REGION" \
    --vpn-gateway=practicals-hub-gw --interface="$i" --peer-gcp-gateway=practicals-onprem-gw \
    --router=practicals-hub-router --ike-version=2 --shared-secret="$VPN_SECRET"
  gcloud compute vpn-tunnels create "practicals-onprem-tunnel$i" --region="$REGION" \
    --vpn-gateway=practicals-onprem-gw --interface="$i" --peer-gcp-gateway=practicals-hub-gw \
    --router=practicals-onprem-router --ike-version=2 --shared-secret="$VPN_SECRET"
done
```

**You should see** four `Created [.../vpnTunnels/...]` lines.

3. Give each tunnel a BGP session. Each pair of routers talks over tiny **link-local** addresses (`169.254.x.x`) inside the tunnel:

```bash
for i in 0 1; do
  gcloud compute routers add-interface practicals-hub-router --region="$REGION" \
    --interface-name="practicals-hub-if$i" --vpn-tunnel="practicals-hub-tunnel$i" \
    --ip-address="169.254.$i.1" --mask-length=30
  gcloud compute routers add-bgp-peer practicals-hub-router --region="$REGION" \
    --peer-name="practicals-hub-peer$i" --interface="practicals-hub-if$i" \
    --peer-ip-address="169.254.$i.2" --peer-asn=65002
  gcloud compute routers add-interface practicals-onprem-router --region="$REGION" \
    --interface-name="practicals-onprem-if$i" --vpn-tunnel="practicals-onprem-tunnel$i" \
    --ip-address="169.254.$i.2" --mask-length=30
  gcloud compute routers add-bgp-peer practicals-onprem-router --region="$REGION" \
    --peer-name="practicals-onprem-peer$i" --interface="practicals-onprem-if$i" \
    --peer-ip-address="169.254.$i.1" --peer-asn=65001
done
```

**You should see** `Updated [.../routers/...]` eight times.

4. Wait two minutes, then check the tunnels and what the hub router learned:

```bash
gcloud compute vpn-tunnels list --filter="name~^practicals-" --format="table(name, status, detailedStatus)"
gcloud compute routers get-status practicals-hub-router --region="$REGION" \
  --format="table(result.bgpPeerStatus[].name, result.bgpPeerStatus[].status, result.bestRoutes[].destRange)"
```

**You should see** all four tunnels `ESTABLISHED` with `Tunnel is up and running.`, both BGP peers `UP`, and the route `10.120.1.0/24`: the hub learned the data centre's range by itself, through BGP. If a tunnel says `FIRST_HANDSHAKE` or `WAITING_FOR_FULL_CONFIG`, wait two more minutes.

5. Delete the VPN when you are done. The lab's clean-up script does this too:

```bash
for i in 0 1; do
  gcloud compute vpn-tunnels delete "practicals-hub-tunnel$i" "practicals-onprem-tunnel$i" --region="$REGION" --quiet
done
gcloud compute routers delete practicals-hub-router practicals-onprem-router --region="$REGION" --quiet
gcloud compute vpn-gateways delete practicals-hub-gw practicals-onprem-gw --region="$REGION" --quiet
```

**You should see** `Deleted [...]` for four tunnels, two routers and two gateways.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `The resource '.../firewallPolicies/practicals-policy' already exists` | You ran step 3 before | Fine. Go on with step 4 |
| `A rule with priority 1000 already exists` | You ran step 4 before | Fine. Go on with step 5 |
| `An association with that name already exists` or `... is already associated` | You ran step 5 before | Fine. Go on with step 6 |
| A permission or organisation error in step 8, like `Required 'compute.organizations.enableXpnHost' permission` | Your project is not in an organisation, or you are not Shared VPC Admin | Expected without an organisation. Skip step 8 |
| A tunnel stays `NO_INCOMING_PACKETS` or `AUTHORIZATION_ERROR` | The two sides do not have the same secret | Delete the four tunnels (part 5, first command) and run part 2 again in one shell |
| BGP peer `DOWN` | The link-local addresses or ASNs do not match | Compare part 3 with the table: hub `169.254.0.1` talks to `169.254.0.2`, ASN 65001 with 65002 |
| `Quota 'VPN_TUNNELS' exceeded` | New accounts have a small tunnel quota | Make only `practicals-hub-tunnel0` and `practicals-onprem-tunnel0` (use `for i in 0`) |
| `The firewall policy ... is associated with ...` during clean-up | The policy is still attached | The clean-up removes the attachments first. Run it again |

## Check

```bash
bash labs/16-hybrid-networking/check.sh
```

**You should see:** `PASS: practicals-policy has rules 1000, 1100 and 2000 and is attached to practicals-hub-vpc and practicals-onprem-vpc`

## Clean up

The script deletes the VPN (if you made it), detaches a Shared VPC service project (if you attached one), removes the policy from the networks and deletes it, and deletes the subnets and networks.

```bash
bash labs/16-hybrid-networking/cleanup.sh
```

**You should see:** `Deleted the lab 16 VPN, firewall policy and networks`

## New words

- **Hybrid network:** cloud networks connected to a company's own data centre.
- **Network firewall policy:** a named set of firewall rules that you attach to one or more networks.
- **Hierarchical firewall policy:** a firewall policy on an organisation or folder. It applies to every project below.
- **Priority:** the order rules are checked in. The lowest number is checked first.
- **Effective firewall:** every rule that really applies to a network, from all levels.
- **Cloud NGFW Essentials:** the free tier of Google's firewall: rules on addresses, protocols and ports.
- **Shared VPC:** one host project's VPC used by many service projects.
- **Host project and service project:** the project that owns a Shared VPC, and the projects that use it.
- **HA VPN:** two encrypted IPsec tunnels per gateway, for a 99.99% uptime promise.
- **Shared secret:** the password both ends of a VPN tunnel use.
- **BGP:** the protocol routers use to tell each other which address ranges they can reach.
- **ASN:** the number that names a router in BGP.

## What you learned

- One firewall policy can protect many networks, and `get-effective-firewalls` shows what really applies.
- Shared VPC splits the work: a network team owns the network, app teams use it.
- HA VPN plus Cloud Router and BGP connect a data centre, and routes are learned by themselves.

**Try it yourself:** add a rule to the policy that blocks outgoing traffic to one address, then look at the effective firewall again: `gcloud compute network-firewall-policies rules create 3000 --firewall-policy=practicals-policy --global-firewall-policy --direction=EGRESS --action=deny --layer4-configs=all --dest-ip-ranges=192.0.2.0/24` and `gcloud compute networks get-effective-firewalls practicals-onprem-vpc`. The clean-up deletes it with the policy.
