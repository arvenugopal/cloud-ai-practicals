# Lab 05: Networking

## What you will build

Your own private network in AWS (a VPC) with two parts: a public subnet that can reach the internet, and a private subnet that cannot. Plus a firewall rule that lets web traffic in.

```text
                 Internet
                    |
             Internet gateway
                    |
  +------------- VPC 10.20.0.0/16 --------------+
  |                                             |
  |  Public subnet 10.20.1.0/24   Private subnet 10.20.2.0/24
  |  (route to internet)          (no route to internet)
  |                                             |
  +---------------------------------------------+
```

## Before you start

- [ ] Labs 01 to 03 are done.
- [ ] You are in CloudShell as your admin user, in `~/aws-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. VPCs, subnets, route tables, internet gateways and security groups are free. |

A **NAT gateway** (which lets a private subnet reach out to the internet) costs USD 0.059 an hour in Singapore, about USD 43 a month even when idle, so this lab explains it but does not build it. Lab 15 builds one in its **Optional paid part**, if you want to try it.

## Steps

### Step 1: Set up the shell

```bash
export AWS_REGION=ap-southeast-1
TAGS='{Key=Project,Value=aws-practicals},{Key=Lab,Value=05}'
echo "Ready"
```

**You should see:** `Ready`

### Step 2: Make the VPC

A VPC needs an address range. `10.20.0.0/16` means about 65,000 private addresses that start with `10.20.`.

```bash
VPC_ID=$(aws ec2 create-vpc --cidr-block 10.20.0.0/16 \
  --tag-specifications "ResourceType=vpc,Tags=[{Key=Name,Value=practicals-vpc},$TAGS]" \
  --query Vpc.VpcId --output text)
aws ec2 modify-vpc-attribute --vpc-id "$VPC_ID" --enable-dns-hostnames '{"Value":true}'
echo "VPC: $VPC_ID"
```

**You should see:** `VPC: vpc-0a1b2c3d4e5f67890`

### Step 3: Make two subnets

A subnet is a slice of the VPC in one availability zone. We put them in two different zones.

```bash
PUBLIC_SUBNET=$(aws ec2 create-subnet --vpc-id "$VPC_ID" --cidr-block 10.20.1.0/24 \
  --availability-zone ap-southeast-1a \
  --tag-specifications "ResourceType=subnet,Tags=[{Key=Name,Value=practicals-public},$TAGS]" \
  --query Subnet.SubnetId --output text)
PRIVATE_SUBNET=$(aws ec2 create-subnet --vpc-id "$VPC_ID" --cidr-block 10.20.2.0/24 \
  --availability-zone ap-southeast-1b \
  --tag-specifications "ResourceType=subnet,Tags=[{Key=Name,Value=practicals-private},$TAGS]" \
  --query Subnet.SubnetId --output text)
echo "Public: $PUBLIC_SUBNET  Private: $PRIVATE_SUBNET"
```

**You should see:** `Public: subnet-0aaa...  Private: subnet-0bbb...`

### Step 4: Connect the VPC to the internet

An **internet gateway** is the door between your VPC and the internet.

```bash
IGW_ID=$(aws ec2 create-internet-gateway \
  --tag-specifications "ResourceType=internet-gateway,Tags=[{Key=Name,Value=practicals-igw},$TAGS]" \
  --query InternetGateway.InternetGatewayId --output text)
aws ec2 attach-internet-gateway --internet-gateway-id "$IGW_ID" --vpc-id "$VPC_ID"
echo "Internet gateway: $IGW_ID"
```

**You should see:** `Internet gateway: igw-0c1d...`

### Step 5: Give only the public subnet a road to the internet

A **route table** is a list of directions. We make one that says "everything else (`0.0.0.0/0`) goes to the internet gateway", and attach it only to the public subnet.

```bash
PUBLIC_RT=$(aws ec2 create-route-table --vpc-id "$VPC_ID" \
  --tag-specifications "ResourceType=route-table,Tags=[{Key=Name,Value=practicals-public-rt},$TAGS]" \
  --query RouteTable.RouteTableId --output text)
aws ec2 create-route --route-table-id "$PUBLIC_RT" \
  --destination-cidr-block 0.0.0.0/0 --gateway-id "$IGW_ID" > /dev/null
aws ec2 associate-route-table --route-table-id "$PUBLIC_RT" --subnet-id "$PUBLIC_SUBNET" > /dev/null
aws ec2 modify-subnet-attribute --subnet-id "$PUBLIC_SUBNET" --map-public-ip-on-launch
aws ec2 describe-route-tables --route-table-ids "$PUBLIC_RT" \
  --query "RouteTables[0].Routes[].[DestinationCidrBlock,GatewayId]" --output table
```

**You should see:**

```text
-----------------------------------------
|          DescribeRouteTables          |
+--------------+------------------------+
|  10.20.0.0/16|  local                 |
|  0.0.0.0/0   |  igw-0c1d...           |
+--------------+------------------------+
```

The `local` line means machines inside the VPC can always talk to each other. The private subnet uses the VPC's main route table, which has only the `local` line, so it has no road to the internet.

### Step 6: Make a firewall rule

A **security group** is a firewall around each server. By default it blocks everything coming in. We allow web traffic on port 80.

```bash
SG_ID=$(aws ec2 create-security-group --group-name practicals-web \
  --description "Allow web traffic for practicals" --vpc-id "$VPC_ID" \
  --tag-specifications "ResourceType=security-group,Tags=[{Key=Name,Value=practicals-web},$TAGS]" \
  --query GroupId --output text)
aws ec2 authorize-security-group-ingress --group-id "$SG_ID" \
  --protocol tcp --port 80 --cidr 0.0.0.0/0 > /dev/null
aws ec2 describe-security-groups --group-ids "$SG_ID" \
  --query "SecurityGroups[0].IpPermissions[].[IpProtocol,FromPort,IpRanges[0].CidrIp]" --output table
```

**You should see:**

```text
---------------------------------
|    DescribeSecurityGroups     |
+-------+------+----------------+
|  tcp  |  80  |  0.0.0.0/0     |
+-------+------+----------------+
```

Notice there is no rule for port 22 (SSH). In lab 06 you reach your server without opening it.

### Step 7: Look at what you built

```bash
aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VPC_ID" \
  --query "Subnets[].{Name:Tags[?Key=='Name']|[0].Value,Zone:AvailabilityZone,Range:CidrBlock,PublicIP:MapPublicIpOnLaunch}" \
  --output table
```

**You should see** two rows: `practicals-public` with `PublicIP` set to `True`, and `practicals-private` with `False`. Compare it with the picture at the top of this page.

You can also open **VPC** in the console and click **Your VPCs**, then **Resource map**, to see the same thing as a drawing.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `VpcLimitExceeded` | You already have 5 VPCs in this region | Delete old practice VPCs, or run `cleanup.sh` from earlier tries |
| `InvalidVpcID.NotFound` or an empty `$VPC_ID` | You opened a new shell and the variables are gone | Run `bash labs/05-networking/cleanup.sh`, then start again from step 1 |
| `InvalidSubnet.Conflict` | A subnet with this range exists in the VPC | You ran step 3 twice. Carry on with step 4 |
| `InvalidGroup.Duplicate` | The security group exists | Carry on, or run clean-up and start again |
| `Resource.AlreadyAssociated` | The gateway is already attached | Carry on with step 5 |

## Check

```bash
bash labs/05-networking/check.sh
```

**You should see:** `PASS: VPC with a public and a private subnet, internet gateway and web firewall rule`

## Clean up

Things must be deleted in the right order (the firewall and routes before the subnets, the subnets before the VPC). The script does that for you, using the `Lab=05` tag.

```bash
bash labs/05-networking/cleanup.sh
```

**You should see:** `Deleted the lab 05 VPC and everything in it`

## New words

- **VPC (Virtual Private Cloud):** your own private network inside AWS.
- **CIDR block:** an address range written like `10.20.0.0/16`. A smaller number after the `/` means more addresses.
- **Subnet:** part of a VPC, in one availability zone.
- **Internet gateway:** the door between a VPC and the internet.
- **Route table:** the directions that say where traffic goes.
- **Security group:** a firewall around a server. It allows only what you list.
- **NAT gateway:** lets private servers reach out to the internet without being reachable. It costs money every hour.

## What you learned

- A subnet is "public" only because its route table points to an internet gateway.
- Security groups block everything coming in until you allow it.
- Tags let a script find and delete exactly what one lab made.

**Try it yourself:** add a rule to the security group that allows port 443 (HTTPS), then remove it again with `revoke-security-group-ingress`.
