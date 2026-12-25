# Lab 16: Connecting networks

## What you will build

Two VPCs that talk to each other privately through a free **VPC peering** connection, with the routes and firewall rules that make it work. In the **Optional paid part** you replace the peering with a **Transit Gateway**, the hub that connects many VPCs.

```text
VPC A 10.16.0.0/16  <---- peering pcx-... ---->  VPC B 10.26.0.0/16
   route 10.26.0.0/16 -> pcx                        route 10.16.0.0/16 -> pcx

Optional:   VPC A ---\                    /--- VPC B
                      +-- Transit Gateway --+
                                          \--- (more VPCs, VPN, Direct Connect)
```

## Before you start

- [ ] Labs 01 to 05 are done. Lab 05 explained route tables and security groups.
- [ ] You are in CloudShell as your admin user, in `~/aws-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 50 minutes | USD 0. VPCs, subnets, route tables, security groups and VPC peering connections are free. Data sent over a peering connection costs USD 0.01 per GB in each direction between AZs; this lab sends a few KB. CloudShell VPC environments are free. |
| **Optional paid part** (Transit Gateway) | USD 0.07 an hour for each VPC attachment in Singapore, so USD 0.14 an hour for two, plus USD 0.02 per GB of data. |

Prices are from the [VPC pricing page](https://aws.amazon.com/vpc/pricing/) and the [Transit Gateway pricing page](https://aws.amazon.com/transit-gateway/pricing/), checked in December 2026.

## Why this matters

Companies rarely have one VPC. Each team, app or environment (dev, test, prod) often gets its own, and some of them must talk. You have three main tools:

| | VPC peering | Transit Gateway | PrivateLink (lab 15) |
| --- | --- | --- | --- |
| Shape | One-to-one link | Hub and spoke | One service, offered to many |
| Transitive (A to C through B)? | **No** | Yes, through the hub | Not a network link |
| Overlapping address ranges | Not allowed | Not allowed between routed VPCs | Allowed |
| Cost | Free per hour; data per GB | Per attachment hour and per GB | Per endpoint hour and per GB |
| Good for | A few VPCs | Many VPCs, VPN, Direct Connect | Sharing one app privately |

With peering, five VPCs that all talk need 10 links and 20 routes. With a Transit Gateway they need 5 attachments.

## Steps

### Step 1: Set up the shell

```bash
export AWS_REGION=ap-southeast-1
TAGS='{Key=Project,Value=aws-practicals},{Key=Lab,Value=16}'
echo "Region: $AWS_REGION"
```

**You should see:** `Region: ap-southeast-1`

### Step 2: Make two VPCs

Their address ranges must not overlap, or they could never be connected.

```bash
make_vpc() { # $1 = a or b, $2 = second number of the range
  local vpc subnet rt
  vpc=$(aws ec2 create-vpc --cidr-block "10.$2.0.0/16" \
    --tag-specifications "ResourceType=vpc,Tags=[$TAGS,{Key=Name,Value=practicals-lab16-$1}]" \
    --query Vpc.VpcId --output text)
  subnet=$(aws ec2 create-subnet --vpc-id "$vpc" --cidr-block "10.$2.1.0/24" --availability-zone ap-southeast-1a \
    --tag-specifications "ResourceType=subnet,Tags=[$TAGS,{Key=Name,Value=practicals-lab16-$1}]" \
    --query Subnet.SubnetId --output text)
  rt=$(aws ec2 create-route-table --vpc-id "$vpc" \
    --tag-specifications "ResourceType=route-table,Tags=[$TAGS,{Key=Name,Value=practicals-lab16-$1}]" \
    --query RouteTable.RouteTableId --output text)
  aws ec2 associate-route-table --route-table-id "$rt" --subnet-id "$subnet" > /dev/null
  echo "$vpc $subnet $rt"
}
read -r VPC_A SUBNET_A RT_A <<< "$(make_vpc a 16)"
read -r VPC_B SUBNET_B RT_B <<< "$(make_vpc b 26)"
echo "A: $VPC_A $SUBNET_A $RT_A"
echo "B: $VPC_B $SUBNET_B $RT_B"
```

**You should see** two lines, each with a VPC, a subnet and a route table ID: `A: vpc-0aaa... subnet-0aaa... rtb-0aaa...`

### Step 3: Ask for a peering connection, and accept it

Peering is a request and an answer, because the other VPC can belong to another team, another account, or another region.

```bash
PCX_ID=$(aws ec2 create-vpc-peering-connection --vpc-id "$VPC_A" --peer-vpc-id "$VPC_B" \
  --tag-specifications "ResourceType=vpc-peering-connection,Tags=[$TAGS,{Key=Name,Value=practicals-lab16-a-b}]" \
  --query VpcPeeringConnection.VpcPeeringConnectionId --output text)
aws ec2 describe-vpc-peering-connections --vpc-peering-connection-ids "$PCX_ID" \
  --query "VpcPeeringConnections[0].Status.Code" --output text
aws ec2 accept-vpc-peering-connection --vpc-peering-connection-id "$PCX_ID" \
  --query "VpcPeeringConnection.Status.Code" --output text
```

**You should see:** `pending-acceptance`, then `active` (or `provisioning`, which becomes `active` within seconds).

### Step 4: Add the routes, both ways

A peering connection alone carries nothing. Each side needs a route that sends the other side's range into it.

```bash
aws ec2 create-route --route-table-id "$RT_A" --destination-cidr-block 10.26.0.0/16 \
  --vpc-peering-connection-id "$PCX_ID" > /dev/null
aws ec2 create-route --route-table-id "$RT_B" --destination-cidr-block 10.16.0.0/16 \
  --vpc-peering-connection-id "$PCX_ID" > /dev/null
for rt in "$RT_A" "$RT_B"; do
  aws ec2 describe-route-tables --route-table-ids "$rt" \
    --query "RouteTables[0].Routes[].[DestinationCidrBlock, VpcPeeringConnectionId || GatewayId]" --output text
done
```

**You should see:**

```text
10.16.0.0/16    local
10.26.0.0/16    pcx-0abc...
10.26.0.0/16    local
10.16.0.0/16    pcx-0abc...
```

### Step 5: Let traffic in through the firewalls

Routes decide where traffic **can** go; security groups decide what is **let in**. Each VPC gets a firewall that allows port 8080 from the other VPC's range only.

```bash
SG_A=$(aws ec2 create-security-group --group-name practicals-lab16-a --description "Lab 16 VPC A" --vpc-id "$VPC_A" \
  --tag-specifications "ResourceType=security-group,Tags=[$TAGS]" --query GroupId --output text)
SG_B=$(aws ec2 create-security-group --group-name practicals-lab16-b --description "Lab 16 VPC B" --vpc-id "$VPC_B" \
  --tag-specifications "ResourceType=security-group,Tags=[$TAGS]" --query GroupId --output text)
aws ec2 authorize-security-group-ingress --group-id "$SG_A" --protocol tcp --port 8080 --cidr 10.26.0.0/16 > /dev/null
aws ec2 authorize-security-group-ingress --group-id "$SG_B" --protocol tcp --port 8080 --cidr 10.16.0.0/16 > /dev/null
echo "Firewalls: $SG_A (A)  $SG_B (B)"
```

**You should see:** `Firewalls: sg-0aaa... (A)  sg-0bbb... (B)`

### Step 6: Send a message from A to B

You need something running in each VPC. CloudShell can start inside a VPC, for free, twice:

1. In CloudShell, click **Actions**, then **Create VPC environment**. **Name:** `practicals-lab16-b`. **VPC:** `practicals-lab16-b`. **Subnet:** `practicals-lab16-b`. **Security group:** `practicals-lab16-b`. Click **Create**.
2. Do it again with `a` instead of `b` everywhere: **Name** `practicals-lab16-a`, and the `practicals-lab16-a` VPC, subnet and security group.

In the **`practicals-lab16-b` tab**, start a tiny web server and note its address:

```bash
# real account only
hostname -I
echo "Hello from VPC B" > index.html
python3 -m http.server 8080
```

**You should see** an address like `10.26.1.57`, then `Serving HTTP on 0.0.0.0 port 8080`.

In the **`practicals-lab16-a` tab**, call it (use the address you just saw):

```bash
# real account only
curl -s --max-time 5 http://10.26.1.57:8080
```

**You should see:** `Hello from VPC B`. The request went from 10.16.1.x to 10.26.1.57 over the peering connection, without the internet. In tab B, a `GET /` line appears.

Peering is **not transitive**: if VPC B were also peered with a VPC C, VPC A still could not reach C through B. Each pair needs its own peering and routes. Leave both tabs open if you do the optional part; otherwise press `Ctrl+C` in tab B and delete both environments (**Actions**, **Delete**).

## Optional paid part: Use a Transit Gateway instead

Do this part only if you want to see a Transit Gateway. Skip it and nothing later in the course breaks: no other lab needs it.

| Cost (Singapore, `ap-southeast-1`) | |
| --- | --- |
| Transit Gateway VPC attachment | USD 0.07 an hour each; this part makes two |
| Data processed by the Transit Gateway | USD 0.02 per GB |
| **This part, if you delete it within an hour** | **About USD 0.14**, taken from your Free plan credits |

A **Transit Gateway** is a regional router. Each VPC **attaches** to it once, and the Transit Gateway's own **route table** learns every attached VPC's range (**propagation**). New VPCs join the hub instead of peering with everyone.

#### Paid step 1: Make the Transit Gateway

```bash
TGW_ID=$(aws ec2 create-transit-gateway --description "practicals lab 16 hub" \
  --options AmazonSideAsn=64512,DefaultRouteTableAssociation=enable,DefaultRouteTablePropagation=enable \
  --tag-specifications "ResourceType=transit-gateway,Tags=[$TAGS,{Key=Name,Value=practicals-lab16-tgw}]" \
  --query TransitGateway.TransitGatewayId --output text)
echo "Waiting for $TGW_ID, two to five minutes..."
for _ in $(seq 1 60); do
  state=$(aws ec2 describe-transit-gateways --transit-gateway-ids "$TGW_ID" \
    --query "TransitGateways[0].State" --output text)
  [[ "$state" == available ]] && break
  sleep 10
done
echo "Transit Gateway: $state"
```

**You should see:** `Transit Gateway: available`

#### Paid step 2: Attach both VPCs

The money clock for this part starts with the attachments.

```bash
attach() { # $1 = VPC, $2 = subnet, $3 = a or b
  aws ec2 create-transit-gateway-vpc-attachment --transit-gateway-id "$TGW_ID" --vpc-id "$1" --subnet-ids "$2" \
    --tag-specifications "ResourceType=transit-gateway-attachment,Tags=[$TAGS,{Key=Name,Value=practicals-lab16-$3}]" \
    --query TransitGatewayVpcAttachment.TransitGatewayAttachmentId --output text
}
ATTACH_A=$(attach "$VPC_A" "$SUBNET_A" a)
ATTACH_B=$(attach "$VPC_B" "$SUBNET_B" b)
for _ in $(seq 1 60); do
  states=$(aws ec2 describe-transit-gateway-vpc-attachments --transit-gateway-attachment-ids "$ATTACH_A" "$ATTACH_B" \
    --query "TransitGatewayVpcAttachments[].State" --output text)
  [[ "$states" == $'available\tavailable' ]] && break
  sleep 10
done
echo "Attachments: $states"
```

**You should see**, after one to three minutes: `Attachments: available  available`

#### Paid step 3: Move the routes from the peering to the Transit Gateway

```bash
aws ec2 replace-route --route-table-id "$RT_A" --destination-cidr-block 10.26.0.0/16 --transit-gateway-id "$TGW_ID"
aws ec2 replace-route --route-table-id "$RT_B" --destination-cidr-block 10.16.0.0/16 --transit-gateway-id "$TGW_ID"
aws ec2 describe-route-tables --route-table-ids "$RT_A" \
  --query "RouteTables[0].Routes[].[DestinationCidrBlock, TransitGatewayId || GatewayId]" --output text
```

**You should see:** `10.16.0.0/16  local` and `10.26.0.0/16  tgw-0abc...`

Look at what the Transit Gateway learned by itself:

```bash
# real account only
TGW_RT=$(aws ec2 describe-transit-gateways --transit-gateway-ids "$TGW_ID" \
  --query "TransitGateways[0].Options.AssociationDefaultRouteTableId" --output text)
aws ec2 search-transit-gateway-routes --transit-gateway-route-table-id "$TGW_RT" \
  --filters Name=state,Values=active --query "Routes[].[DestinationCidrBlock,Type,State]" --output text
```

**You should see** `10.16.0.0/16  propagated  active` and `10.26.0.0/16  propagated  active`.

Run the `curl` from step 6 in tab A again. **You should see** `Hello from VPC B` again, now through the hub.

#### Paid step 4: Stop paying

```bash
aws ec2 replace-route --route-table-id "$RT_A" --destination-cidr-block 10.26.0.0/16 --vpc-peering-connection-id "$PCX_ID"
aws ec2 replace-route --route-table-id "$RT_B" --destination-cidr-block 10.16.0.0/16 --vpc-peering-connection-id "$PCX_ID"
aws ec2 delete-transit-gateway-vpc-attachment --transit-gateway-attachment-id "$ATTACH_A" > /dev/null
aws ec2 delete-transit-gateway-vpc-attachment --transit-gateway-attachment-id "$ATTACH_B" > /dev/null
echo "Deleting the attachments, one to three minutes..."
for _ in $(seq 1 60); do
  left=$(aws ec2 describe-transit-gateway-vpc-attachments --transit-gateway-attachment-ids "$ATTACH_A" "$ATTACH_B" \
    --query "TransitGatewayVpcAttachments[?State!='deleted'].State" --output text)
  [[ -z "$left" ]] && break
  sleep 10
done
aws ec2 delete-transit-gateway --transit-gateway-id "$TGW_ID" --query "TransitGateway.State" --output text
```

**You should see:** `Deleting the attachments, one to three minutes...`, then `deleting`. The routes point at the free peering again. Delete the two CloudShell VPC environments (**Actions**, **Delete**).

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `InvalidVpcPeeringConnectionID.NotFound` | The ID is empty because the shell was restarted | Run the clean-up, then start again from step 1 |
| `RouteAlreadyExists` | You added the route before | Carry on |
| `curl` waits, then prints nothing | A route or a firewall rule is missing on one side | Check step 4 shows a `pcx-` route in **both** tables, and step 5 ran. Each VPC environment must use its own VPC's security group |
| `You can only create 2 VPC environments` | CloudShell allows two | Delete an old one (lab 14 or 15): **Actions**, **Delete** |
| `IncorrectState` ... `transit gateway` ... `is in invalid state` | The Transit Gateway is not `available` yet | Wait a minute and run the command again |
| `DependencyViolation` when deleting a VPC | An attachment or VPC environment still uses it | Delete the CloudShell VPC environments, wait two minutes, run the clean-up again |

## Check

```bash
bash labs/16-connecting-networks/check.sh
```

**You should see:** `PASS: practicals-lab16-a and practicals-lab16-b are peered, with routes both ways`

## Clean up

```bash
bash labs/16-connecting-networks/cleanup.sh
```

**You should see:** `Deleted the lab 16 Transit Gateway, peering connection and VPCs`

## New words

- **VPC peering:** a private, one-to-one link between two VPCs.
- **Peering request and acceptance:** one side asks, the other side (maybe another account) accepts.
- **Transitive routing:** reaching C through B. Peering does not allow it; a Transit Gateway does.
- **Transit Gateway:** a regional hub router that connects many VPCs, VPNs and Direct Connect links.
- **Attachment:** one VPC (or VPN, or link) connected to a Transit Gateway. Paid per hour.
- **Route propagation:** a Transit Gateway route table learning each attachment's address range by itself.
- **Overlapping CIDR:** two networks using the same addresses. They cannot be routed to each other.
- **Site-to-Site VPN and Direct Connect:** an encrypted tunnel over the internet, and a private line, from an office or data centre to AWS. Both usually end on a Transit Gateway.

## What you learned

- Connecting networks takes three things: a link (peering or Transit Gateway), routes on both sides, and firewall rules that let the traffic in.
- Peering is free per hour but one-to-one and not transitive; a Transit Gateway costs per attachment but scales to many networks.
- Plan address ranges so they never overlap, before you build.

**Try it yourself:** make a third VPC `10.36.0.0/16` and peer it with VPC B only. Add a route in A to `10.36.0.0/16` through the A-B peering and check that `curl` from A to a server in C still fails. That is non-transitive routing.
