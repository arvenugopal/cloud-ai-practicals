# Lab 15: Private networking

## What you will build

A **private subnet** that has no way to the internet, but can still read your S3 bucket, through a free **S3 gateway endpoint**. In the **Optional paid part** you add an **interface endpoint** (a private door to another AWS service) and a **NAT gateway** (a one-way door to the internet), and see what each one opens.

```text
VPC 10.15.0.0/16
  public subnet 10.15.0.0/24  -- route 0.0.0.0/0 --> internet gateway
     (optional: NAT gateway)
  private subnet 10.15.1.0/24 -- route "S3 prefix list" --> S3 gateway endpoint --> your bucket
     (optional: 0.0.0.0/0 --> NAT gateway; interface endpoint for STS)
```

## Before you start

- [ ] Labs 01 to 05 are done. Lab 05 made public and private subnets and explained route tables.
- [ ] You are in CloudShell as your admin user, in `~/aws-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 50 minutes | USD 0. VPCs, subnets, route tables, internet gateways and **S3 gateway endpoints** are free. The bucket holds one tiny file. The CloudShell VPC environment is free. |
| **Optional paid part** (interface endpoint and NAT gateway) | About USD 0.08 an hour while both exist: the interface endpoint USD 0.013 an hour, the NAT gateway USD 0.059 an hour, and its public IPv4 address USD 0.005 an hour, in Singapore. Plus USD 0.01 (endpoint) and USD 0.059 (NAT) per GB of data, which is far less than one cent here. |

Prices are from the [VPC pricing page](https://aws.amazon.com/vpc/pricing/) and the [PrivateLink pricing page](https://aws.amazon.com/privatelink/pricing/), checked in December 2026.

## Why this matters

Servers that hold data should sit in **private subnets**. But they still need AWS services: S3 for files, Secrets Manager for passwords, and so on. Sending that traffic through a NAT gateway to the public internet costs money per GB and opens a path out. **VPC endpoints** keep the traffic inside AWS's network instead:

| | Gateway endpoint | Interface endpoint | NAT gateway |
| --- | --- | --- | --- |
| Reaches | S3 and DynamoDB only | Most AWS services | The whole internet (outbound only) |
| How | A route in your route table | A private IP address in your subnet | A route to it, and an internet gateway |
| Cost | Free | Per hour per AZ, and per GB | Per hour, and per GB |

## Steps

### Step 1: Set up the shell

```bash
export AWS_REGION=ap-southeast-1
TAGS='{Key=Project,Value=aws-practicals},{Key=Lab,Value=15}'
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
BUCKET="practicals-private-${ACCOUNT_ID}"
mkdir -p lab-files
echo "Bucket will be: $BUCKET"
```

**You should see:** `Bucket will be: practicals-private-123456789012`

### Step 2: Make the network

```bash
VPC_ID=$(aws ec2 create-vpc --cidr-block 10.15.0.0/16 \
  --tag-specifications "ResourceType=vpc,Tags=[$TAGS,{Key=Name,Value=practicals-lab15}]" \
  --query Vpc.VpcId --output text)
aws ec2 modify-vpc-attribute --vpc-id "$VPC_ID" --enable-dns-hostnames
PUBLIC_SUBNET=$(aws ec2 create-subnet --vpc-id "$VPC_ID" --cidr-block 10.15.0.0/24 --availability-zone ap-southeast-1a \
  --tag-specifications "ResourceType=subnet,Tags=[$TAGS,{Key=Name,Value=practicals-lab15-public}]" \
  --query Subnet.SubnetId --output text)
PRIVATE_SUBNET=$(aws ec2 create-subnet --vpc-id "$VPC_ID" --cidr-block 10.15.1.0/24 --availability-zone ap-southeast-1a \
  --tag-specifications "ResourceType=subnet,Tags=[$TAGS,{Key=Name,Value=practicals-lab15-private}]" \
  --query Subnet.SubnetId --output text)
IGW_ID=$(aws ec2 create-internet-gateway \
  --tag-specifications "ResourceType=internet-gateway,Tags=[$TAGS]" --query InternetGateway.InternetGatewayId --output text)
aws ec2 attach-internet-gateway --internet-gateway-id "$IGW_ID" --vpc-id "$VPC_ID"
PUBLIC_RT=$(aws ec2 create-route-table --vpc-id "$VPC_ID" \
  --tag-specifications "ResourceType=route-table,Tags=[$TAGS,{Key=Name,Value=practicals-lab15-public}]" \
  --query RouteTable.RouteTableId --output text)
aws ec2 create-route --route-table-id "$PUBLIC_RT" --destination-cidr-block 0.0.0.0/0 --gateway-id "$IGW_ID" > /dev/null
aws ec2 associate-route-table --route-table-id "$PUBLIC_RT" --subnet-id "$PUBLIC_SUBNET" > /dev/null
PRIVATE_RT=$(aws ec2 create-route-table --vpc-id "$VPC_ID" \
  --tag-specifications "ResourceType=route-table,Tags=[$TAGS,{Key=Name,Value=practicals-lab15-private}]" \
  --query RouteTable.RouteTableId --output text)
aws ec2 associate-route-table --route-table-id "$PRIVATE_RT" --subnet-id "$PRIVATE_SUBNET" > /dev/null
echo "VPC: $VPC_ID  public: $PUBLIC_SUBNET  private: $PRIVATE_SUBNET"
```

**You should see:** `VPC: vpc-0abc...  public: subnet-0aaa...  private: subnet-0bbb...`

Look at the private route table. It has only one route, `local`: traffic can move inside the VPC and nowhere else.

```bash
aws ec2 describe-route-tables --route-table-ids "$PRIVATE_RT" \
  --query "RouteTables[0].Routes[].[DestinationCidrBlock,GatewayId]" --output text
```

**You should see:** `10.15.0.0/16  local`

### Step 3: Make a bucket with one file

```bash
aws s3api create-bucket --bucket "$BUCKET" --create-bucket-configuration LocationConstraint="$AWS_REGION" > /dev/null
aws s3api put-public-access-block --bucket "$BUCKET" --public-access-block-configuration \
  BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aws s3api put-bucket-tagging --bucket "$BUCKET" \
  --tagging 'TagSet=[{Key=Project,Value=aws-practicals},{Key=Lab,Value=15}]'
echo "Reached privately, without the internet" > lab-files/private.txt
aws s3 cp lab-files/private.txt "s3://$BUCKET/private.txt"
```

**You should see:** `upload: lab-files/private.txt to s3://practicals-private-123456789012/private.txt`

### Step 4: Add the S3 gateway endpoint

A **gateway endpoint** adds a route to the private route table: "traffic for S3 in Singapore goes to the endpoint". The **endpoint policy** says which buckets may be used through it. This one allows only your lab bucket, so a server in the subnet cannot copy data to anyone else's bucket.

```bash
cat > lab-files/endpoint-policy.json <<JSON
{
  "Version": "2012-10-17",
  "Statement": [{
    "Sid": "OnlyThePracticalsBucket",
    "Effect": "Allow",
    "Principal": "*",
    "Action": ["s3:GetObject", "s3:ListBucket", "s3:PutObject"],
    "Resource": ["arn:aws:s3:::${BUCKET}", "arn:aws:s3:::${BUCKET}/*"]
  }]
}
JSON
S3_ENDPOINT=$(aws ec2 create-vpc-endpoint --vpc-id "$VPC_ID" --vpc-endpoint-type Gateway \
  --service-name "com.amazonaws.${AWS_REGION}.s3" --route-table-ids "$PRIVATE_RT" \
  --policy-document file://lab-files/endpoint-policy.json \
  --tag-specifications "ResourceType=vpc-endpoint,Tags=[$TAGS,{Key=Name,Value=practicals-lab15-s3}]" \
  --query VpcEndpoint.VpcEndpointId --output text)
echo "Endpoint: $S3_ENDPOINT"
aws ec2 describe-route-tables --route-table-ids "$PRIVATE_RT" \
  --query "RouteTables[0].Routes[].[DestinationCidrBlock || DestinationPrefixListId, GatewayId]" --output text
```

**You should see:**

```text
Endpoint: vpce-0abc...
10.15.0.0/16    local
pl-6fa54006     vpce-0abc...
```

`pl-...` is a **prefix list**: AWS's own list of S3's address ranges in Singapore, kept up to date for you.

### Step 5: Prove it from inside the private subnet

Make a firewall for a CloudShell VPC environment. It allows no incoming traffic, and outgoing traffic (the default):

```bash
SHELL_SG=$(aws ec2 create-security-group --group-name practicals-lab15-shell \
  --description "CloudShell in the practicals private subnet" --vpc-id "$VPC_ID" \
  --tag-specifications "ResourceType=security-group,Tags=[$TAGS]" --query GroupId --output text)
echo "Firewall: $SHELL_SG"
```

**You should see:** `Firewall: sg-0123...`

Now open CloudShell **inside the private subnet** (free):

1. In CloudShell, click **Actions** (or the **+** next to the tab), then **Create VPC environment**.
2. **Name:** `practicals-lab15`. **VPC:** `practicals-lab15`. **Subnet:** `practicals-lab15-private`. **Security group:** `practicals-lab15-shell`.
3. Click **Create**. A new tab opens, inside the private subnet.

In the **new tab**, run (put your own account ID in the bucket name):

```bash
# real account only
export AWS_REGION=ap-southeast-1 AWS_MAX_ATTEMPTS=1
aws s3 cp s3://practicals-private-123456789012/private.txt -
curl -s --max-time 5 https://aws.amazon.com > /dev/null && echo "internet: yes" || echo "internet: no"
aws sts get-caller-identity --cli-connect-timeout 5 || echo "STS: no way to reach it"
```

**You should see:**

```text
Reached privately, without the internet
internet: no
Connect timeout on endpoint URL: "https://sts.ap-southeast-1.amazonaws.com/"
STS: no way to reach it
```

The file came through the gateway endpoint. The internet and other AWS services are out of reach: the subnet has no route to them. Keep the tab open if you do the optional part; otherwise delete the environment (**Actions**, **Delete**).

## Optional paid part: Interface endpoint and NAT gateway

Do this part only if you want to see the two paid doors. Skip it and nothing later in the course breaks: no other lab needs it.

| Cost (Singapore, `ap-southeast-1`) | |
| --- | --- |
| Interface endpoint, one AZ | USD 0.013 an hour, plus USD 0.01 per GB |
| NAT gateway | USD 0.059 an hour, plus USD 0.059 per GB |
| Public IPv4 address of the NAT gateway | USD 0.005 an hour |
| **This part, if you delete it within an hour** | **About USD 0.08**, taken from your Free plan credits |

#### Paid step 1: An interface endpoint for STS

An **interface endpoint** puts a private address for an AWS service in your subnet. With **private DNS**, the normal name `sts.ap-southeast-1.amazonaws.com` points to that address inside the VPC, so programs need no change.

```bash
ENDPOINT_SG=$(aws ec2 create-security-group --group-name practicals-lab15-endpoints \
  --description "HTTPS to interface endpoints from the practicals VPC" --vpc-id "$VPC_ID" \
  --tag-specifications "ResourceType=security-group,Tags=[$TAGS]" --query GroupId --output text)
aws ec2 authorize-security-group-ingress --group-id "$ENDPOINT_SG" --protocol tcp --port 443 \
  --cidr 10.15.0.0/16 > /dev/null
STS_ENDPOINT=$(aws ec2 create-vpc-endpoint --vpc-id "$VPC_ID" --vpc-endpoint-type Interface \
  --service-name "com.amazonaws.${AWS_REGION}.sts" --subnet-ids "$PRIVATE_SUBNET" \
  --security-group-ids "$ENDPOINT_SG" --private-dns-enabled \
  --tag-specifications "ResourceType=vpc-endpoint,Tags=[$TAGS,{Key=Name,Value=practicals-lab15-sts}]" \
  --query VpcEndpoint.VpcEndpointId --output text)
echo "Interface endpoint: $STS_ENDPOINT. It takes about two minutes to become available."
```

**You should see:** `Interface endpoint: vpce-0def.... It takes about two minutes to become available.`

After two minutes, in the **VPC tab**:

```bash
# real account only
aws sts get-caller-identity --cli-connect-timeout 5 --query Account --output text
curl -s --max-time 5 https://aws.amazon.com > /dev/null && echo "internet: yes" || echo "internet: no"
```

**You should see** your account ID, then `internet: no`. The endpoint opened STS, and only STS.

#### Paid step 2: A NAT gateway

A **NAT gateway** sits in the **public** subnet. Servers in the private subnet send internet traffic to it, and it sends the traffic out with its own public address. Nobody on the internet can start a connection back in.

```bash
EIP_ALLOC=$(aws ec2 allocate-address --domain vpc \
  --tag-specifications "ResourceType=elastic-ip,Tags=[$TAGS]" --query AllocationId --output text)
NAT_ID=$(aws ec2 create-nat-gateway --subnet-id "$PUBLIC_SUBNET" --allocation-id "$EIP_ALLOC" \
  --tag-specifications "ResourceType=natgateway,Tags=[$TAGS,{Key=Name,Value=practicals-lab15-nat}]" \
  --query NatGateway.NatGatewayId --output text)
echo "Waiting for the NAT gateway, about two minutes..."
aws ec2 wait nat-gateway-available --nat-gateway-ids "$NAT_ID"
aws ec2 create-route --route-table-id "$PRIVATE_RT" --destination-cidr-block 0.0.0.0/0 \
  --nat-gateway-id "$NAT_ID" > /dev/null
echo "NAT gateway $NAT_ID is the private subnet's way out"
```

**You should see:** `NAT gateway nat-0abc... is the private subnet's way out`

In the **VPC tab**:

```bash
# real account only
curl -s --max-time 5 https://aws.amazon.com > /dev/null && echo "internet: yes" || echo "internet: no"
curl -s --max-time 5 https://checkip.amazonaws.com
```

**You should see** `internet: yes`, then the NAT gateway's public address. Every private server shares that one address on the way out.

#### Paid step 3: Stop paying

```bash
aws ec2 delete-route --route-table-id "$PRIVATE_RT" --destination-cidr-block 0.0.0.0/0
aws ec2 delete-nat-gateway --nat-gateway-id "$NAT_ID" > /dev/null
aws ec2 delete-vpc-endpoints --vpc-endpoint-ids "$STS_ENDPOINT" > /dev/null
echo "Deleting the NAT gateway, about a minute..."
aws ec2 wait nat-gateway-deleted --nat-gateway-ids "$NAT_ID"
aws ec2 release-address --allocation-id "$EIP_ALLOC"
echo "NAT gateway, address and interface endpoint deleted"
```

**You should see:** `NAT gateway, address and interface endpoint deleted`. Delete the CloudShell VPC environment too: **Actions**, **Delete**.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `BucketAlreadyOwnedByYou` | You made the bucket before | Carry on with the next command |
| In the VPC tab, `aws s3 cp` waits, then `Connect timeout on endpoint URL: "https://practicals-private-...s3.ap-southeast-1.amazonaws.com/..."` | The private route table has no S3 route | Check step 4. The environment must use the subnet `practicals-lab15-private` |
| In the VPC tab, `An error occurred (AccessDenied) when calling the GetObject operation` | The endpoint policy does not allow this bucket | Check the bucket name in the command has **your** account ID |
| `You can only create 2 VPC environments` | CloudShell allows two VPC environments | Delete an old one: **Actions**, **Delete** |
| STS still times out after paid step 1 | The endpoint is not `available` yet, or private DNS is off | Wait two minutes. Check `--enable-dns-hostnames` ran in step 2 |
| `DependencyViolation` when deleting the subnet or VPC | An endpoint or NAT gateway still uses it | Wait two minutes and run the clean-up again |

## Check

```bash
bash labs/15-private-networking/check.sh
```

**You should see:** `PASS: the private subnet has no internet route, and reaches practicals-private-123456789012 through the S3 gateway endpoint`

## Clean up

```bash
bash labs/15-private-networking/cleanup.sh
```

**You should see:** `Deleted the lab 15 endpoints, NAT gateway, bucket and VPC`

## New words

- **Private subnet:** a subnet whose route table has no route to an internet gateway.
- **VPC endpoint:** a private way from a VPC to an AWS service, without the internet.
- **Gateway endpoint:** a free endpoint for S3 or DynamoDB, added as a route.
- **Interface endpoint (AWS PrivateLink):** a private IP address in your subnet for an AWS service. Paid per hour.
- **Endpoint policy:** a policy on an endpoint that limits what can be done through it.
- **Prefix list:** a named, managed list of address ranges, such as all of S3's in a region.
- **Private DNS:** makes a service's normal name point to the interface endpoint inside the VPC.
- **NAT gateway:** lets private servers start connections to the internet, never the other way round. Paid per hour and per GB.

## What you learned

- A private subnet is private because of its route table, nothing else.
- Use the free gateway endpoint for S3 and DynamoDB; use interface endpoints for other services; use a NAT gateway only when servers need the internet itself.
- Endpoint policies limit what leaves your network, even through AWS's own paths.

**Try it yourself:** add a DynamoDB gateway endpoint to the same route table (`--service-name com.amazonaws.ap-southeast-1.dynamodb`) and read lab 07's table from the VPC tab with `aws dynamodb scan`.
