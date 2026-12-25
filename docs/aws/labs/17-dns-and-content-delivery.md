# Lab 17: DNS and content delivery

## What you will build

Two things every internet-facing system uses:

1. A **private DNS zone** in Route 53, `practicals.internal`, that only your VPC can see, with the common record types and a weighted record, plus a **health check**.
2. A **CloudFront distribution** that serves a page from a **private** S3 bucket to the whole world, fast and over HTTPS, using **Origin Access Control** so nobody can go round CloudFront to the bucket.

```text
visitor --HTTPS--> CloudFront edge (near the visitor, caches) --signed request (OAC)--> private S3 bucket
                                                                 direct visit to the bucket --> 403 AccessDenied

VPC practicals-lab17 --asks--> Route 53 private zone practicals.internal (db, www, api, TXT, MX)
```

## Before you start

- [ ] Labs 01 to 05 are done. Lab 04 made private buckets.
- [ ] You are in CloudShell as your admin user, in `~/aws-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes (CloudFront takes 5 to 15 minutes to deploy and to delete) | Nearly USD 0. A hosted zone costs USD 0.50 a month, but Route 53 does not charge for a zone you delete within 12 hours of making it. The first 50 health checks of AWS endpoints are free. CloudFront's always-free tier includes 1 TB of data out and 10 million requests a month. The bucket holds one small file. |

Prices are from the [Route 53 pricing page](https://aws.amazon.com/route53/pricing/) and the [CloudFront pricing page](https://aws.amazon.com/cloudfront/pricing/), checked in December 2026. This lab has no optional paid part.

## Why this matters

**DNS** turns names into addresses. Route 53 does it for public names (your website) and, with **private hosted zones**, for names only your VPCs can see (your database). Its **routing policies** (weighted, latency, failover, geolocation) and **health checks** let DNS send people away from broken or far-away servers.

A **CDN** (content delivery network) keeps copies of your files in hundreds of **edge locations** close to your users. CloudFront in front of S3 is the standard answer for "serve a static website or files worldwide, fast, cheaply and securely".

## Steps

### Step 1: Set up the shell

```bash
export AWS_REGION=ap-southeast-1
TAGS='{Key=Project,Value=aws-practicals},{Key=Lab,Value=17}'
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
BUCKET="practicals-cdn-${ACCOUNT_ID}"
mkdir -p lab-files
echo "Bucket will be: $BUCKET"
```

**You should see:** `Bucket will be: practicals-cdn-123456789012`

### Step 2: Make a VPC that can use private DNS

Private hosted zones need two VPC settings on: DNS support (on by default) and DNS hostnames.

```bash
VPC_ID=$(aws ec2 create-vpc --cidr-block 10.17.0.0/16 \
  --tag-specifications "ResourceType=vpc,Tags=[$TAGS,{Key=Name,Value=practicals-lab17}]" \
  --query Vpc.VpcId --output text)
aws ec2 modify-vpc-attribute --vpc-id "$VPC_ID" --enable-dns-hostnames
SUBNET_ID=$(aws ec2 create-subnet --vpc-id "$VPC_ID" --cidr-block 10.17.1.0/24 --availability-zone ap-southeast-1a \
  --tag-specifications "ResourceType=subnet,Tags=[$TAGS,{Key=Name,Value=practicals-lab17}]" \
  --query Subnet.SubnetId --output text)
echo "VPC: $VPC_ID  Subnet: $SUBNET_ID"
```

**You should see:** `VPC: vpc-0abc...  Subnet: subnet-0abc...`

### Step 3: Make a private hosted zone

```bash
ZONE_ID=$(aws route53 create-hosted-zone --name practicals.internal \
  --caller-reference "practicals-lab17-$(date +%s)" \
  --vpc "VPCRegion=$AWS_REGION,VPCId=$VPC_ID" \
  --hosted-zone-config "Comment=practicals lab 17,PrivateZone=true" \
  --query HostedZone.Id --output text)
ZONE_ID=${ZONE_ID##*/}
aws route53 change-tags-for-resource --resource-type hostedzone --resource-id "$ZONE_ID" \
  --add-tags Key=Project,Value=aws-practicals Key=Lab,Value=17
echo "Zone: $ZONE_ID"
```

**You should see:** `Zone: Z0123456789ABCDEFGHIJ`

`${ZONE_ID##*/}` cuts `/hostedzone/` off the front of the ID.

### Step 4: Add records

```bash
cat > lab-files/records.json <<'JSON'
{
  "Comment": "practicals lab 17 records",
  "Changes": [
    {"Action": "UPSERT", "ResourceRecordSet": {"Name": "db.practicals.internal", "Type": "A", "TTL": 60,
      "ResourceRecords": [{"Value": "10.17.1.10"}]}},
    {"Action": "UPSERT", "ResourceRecordSet": {"Name": "www.practicals.internal", "Type": "CNAME", "TTL": 60,
      "ResourceRecords": [{"Value": "db.practicals.internal"}]}},
    {"Action": "UPSERT", "ResourceRecordSet": {"Name": "practicals.internal", "Type": "TXT", "TTL": 300,
      "ResourceRecords": [{"Value": "\"owner=aws-practicals\""}]}},
    {"Action": "UPSERT", "ResourceRecordSet": {"Name": "practicals.internal", "Type": "MX", "TTL": 300,
      "ResourceRecords": [{"Value": "10 mail.practicals.internal"}]}},
    {"Action": "UPSERT", "ResourceRecordSet": {"Name": "api.practicals.internal", "Type": "A", "TTL": 30,
      "SetIdentifier": "blue", "Weight": 90, "ResourceRecords": [{"Value": "10.17.1.20"}]}},
    {"Action": "UPSERT", "ResourceRecordSet": {"Name": "api.practicals.internal", "Type": "A", "TTL": 30,
      "SetIdentifier": "green", "Weight": 10, "ResourceRecords": [{"Value": "10.17.1.30"}]}}
  ]
}
JSON
aws route53 change-resource-record-sets --hosted-zone-id "$ZONE_ID" --change-batch file://lab-files/records.json \
  --query "ChangeInfo.Status" --output text
aws route53 list-resource-record-sets --hosted-zone-id "$ZONE_ID" \
  --query "ResourceRecordSets[].[Name,Type,TTL,SetIdentifier,Weight]" --output table
```

**You should see** `PENDING` (or `INSYNC`), then a table with `NS` and `SOA` (made by Route 53), your `A`, `CNAME`, `TXT` and `MX` records, and two `api` records with weights `90` and `10`.

| Type | Means |
| --- | --- |
| `A` | Name to an IPv4 address (`AAAA` is IPv6) |
| `CNAME` | Name to another name. Not allowed at the top of a zone |
| `TXT` | Free text, often used to prove you own a domain |
| `MX` | Where to deliver email for the domain |
| `NS`, `SOA` | Which servers answer for the zone, and its settings |
| Alias (Route 53 only) | Like CNAME, but to an AWS resource (load balancer, CloudFront, S3 website), allowed at the top of a zone, and free to query |

The two `api` records use **weighted routing**: about 90 % of answers give the blue address and 10 % the green one. That is how teams send a little traffic to a new version first.

### Step 5: Ask the zone from inside the VPC

The zone answers only inside `practicals-lab17`. Open a CloudShell VPC environment there (free): **Actions**, **Create VPC environment**, **Name** `practicals-lab17`, **VPC** `practicals-lab17`, **Subnet** `practicals-lab17`, **Security group** `default`, **Create**. In the new tab:

```bash
# real account only
getent hosts db.practicals.internal www.practicals.internal
for i in $(seq 1 10); do getent hosts api.practicals.internal; done | sort | uniq -c
```

**You should see** `10.17.1.10  db.practicals.internal` twice (the CNAME leads to the same address), then about 9 answers of `10.17.1.20` and 1 of `10.17.1.30`. Close the tab and delete the environment (**Actions**, **Delete**). From the normal CloudShell tab, the same names do not exist.

### Step 6: Make a private bucket with a page

```bash
aws s3api create-bucket --bucket "$BUCKET" --create-bucket-configuration LocationConstraint="$AWS_REGION" > /dev/null
aws s3api put-public-access-block --bucket "$BUCKET" --public-access-block-configuration \
  BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aws s3api put-bucket-tagging --bucket "$BUCKET" \
  --tagging 'TagSet=[{Key=Project,Value=aws-practicals},{Key=Lab,Value=17}]'
echo "<h1>Hello from CloudFront, version 1</h1>" > lab-files/index.html
aws s3 cp lab-files/index.html "s3://$BUCKET/index.html" --content-type text/html
```

**You should see:** `upload: lab-files/index.html to s3://practicals-cdn-123456789012/index.html`

### Step 7: Make the Origin Access Control

**Origin Access Control** (OAC) makes CloudFront sign every request it sends to the bucket, so the bucket can say "only CloudFront, only this distribution".

```bash
OAC_ID=$(aws cloudfront create-origin-access-control --origin-access-control-config \
  "Name=practicals-oac,Description=practicals lab 17,SigningProtocol=sigv4,SigningBehavior=always,OriginAccessControlOriginType=s3" \
  --query OriginAccessControl.Id --output text)
echo "OAC: $OAC_ID"
```

**You should see:** `OAC: E1ABCDEF234567`

### Step 8: Make the distribution

```bash
cat > lab-files/distribution.json <<JSON
{
  "DistributionConfig": {
    "CallerReference": "practicals-lab17-$(date +%s)",
    "Comment": "practicals lab 17",
    "Enabled": true,
    "DefaultRootObject": "index.html",
    "PriceClass": "PriceClass_200",
    "Origins": {"Quantity": 1, "Items": [{
      "Id": "practicals-s3",
      "DomainName": "${BUCKET}.s3.${AWS_REGION}.amazonaws.com",
      "OriginAccessControlId": "${OAC_ID}",
      "S3OriginConfig": {"OriginAccessIdentity": ""}
    }]},
    "DefaultCacheBehavior": {
      "TargetOriginId": "practicals-s3",
      "ViewerProtocolPolicy": "redirect-to-https",
      "CachePolicyId": "658327ea-f89d-4fab-a63d-7e88639e58f6",
      "Compress": true
    }
  },
  "Tags": {"Items": [{"Key": "Project", "Value": "aws-practicals"}, {"Key": "Lab", "Value": "17"}]}
}
JSON
read -r DIST_ID DIST_DOMAIN DIST_ARN <<< "$(aws cloudfront create-distribution-with-tags \
  --distribution-config-with-tags file://lab-files/distribution.json \
  --query "Distribution.[Id,DomainName,ARN]" --output text)"
echo "Distribution $DIST_ID at https://$DIST_DOMAIN"
```

**You should see:** `Distribution E2ABCDEF345678 at https://d1a2b3c4d5e6f7.cloudfront.net`

- `PriceClass_200`: use edge locations in most of the world, including Asia, but not the most expensive ones.
- `redirect-to-https`: a visit on `http://` is sent to `https://`.
- `658327ea-...`: the ID of AWS's managed cache policy **CachingOptimized**.

### Step 9: Let only this distribution read the bucket

```bash
cat > lab-files/bucket-policy.json <<JSON
{
  "Version": "2012-10-17",
  "Statement": [{
    "Sid": "AllowCloudFrontOAC",
    "Effect": "Allow",
    "Principal": {"Service": "cloudfront.amazonaws.com"},
    "Action": "s3:GetObject",
    "Resource": "arn:aws:s3:::${BUCKET}/*",
    "Condition": {"StringEquals": {"AWS:SourceArn": "${DIST_ARN}"}}
  }]
}
JSON
aws s3api put-bucket-policy --bucket "$BUCKET" --policy file://lab-files/bucket-policy.json
echo "Waiting for CloudFront to deploy, 5 to 15 minutes..."
aws cloudfront wait distribution-deployed --id "$DIST_ID"
echo "Deployed"
```

**You should see:** `Deployed`. The bucket's **Block Public Access** stays on: this policy is not public, because it names one AWS service and one distribution.

### Step 10: Visit it, and try to go round it

```bash
# real account only
curl -s "https://$DIST_DOMAIN"; echo
curl -sI "https://$DIST_DOMAIN" | grep -i '^x-cache'
curl -sI "https://$DIST_DOMAIN" | grep -i '^x-cache'
curl -s -o /dev/null -w "Straight to the bucket: HTTP %{http_code}\n" "https://${BUCKET}.s3.${AWS_REGION}.amazonaws.com/index.html"
```

**You should see:**

```text
<h1>Hello from CloudFront, version 1</h1>
x-cache: Miss from cloudfront
x-cache: Hit from cloudfront
Straight to the bucket: HTTP 403
```

The first visit fetched the page from S3 (**Miss**); the next one came from the edge's cache (**Hit**). The bucket itself refuses everyone else.

### Step 11: Change the page and clear the cache

CloudFront keeps a cached copy for up to a day with this cache policy. An **invalidation** tells every edge to fetch it again. The first 1,000 paths a month are free.

```bash
echo "<h1>Hello from CloudFront, version 2</h1>" > lab-files/index.html
aws s3 cp lab-files/index.html "s3://$BUCKET/index.html" --content-type text/html
aws cloudfront create-invalidation --distribution-id "$DIST_ID" --paths "/index.html" "/" \
  --query "Invalidation.Status" --output text
```

**You should see** the upload line, then `InProgress`. A minute later, `curl -s "https://$DIST_DOMAIN"` shows version 2.

### Step 12: Make a health check

A Route 53 **health check** calls an address from many places in the world every 30 seconds. **Failover** routing uses it to answer with a backup address when the main one fails.

```bash
HC_ID=$(aws route53 create-health-check --caller-reference "practicals-lab17-$(date +%s)" \
  --health-check-config "Type=HTTPS,FullyQualifiedDomainName=$DIST_DOMAIN,Port=443,ResourcePath=/index.html,RequestInterval=30,FailureThreshold=3" \
  --query HealthCheck.Id --output text)
aws route53 change-tags-for-resource --resource-type healthcheck --resource-id "$HC_ID" \
  --add-tags Key=Project,Value=aws-practicals Key=Lab,Value=17 Key=Name,Value=practicals-lab17
echo "Health check: $HC_ID"
```

**You should see:** `Health check: 0a1b2c3d-...`

```bash
# real account only
sleep 60
aws route53 get-health-check-status --health-check-id "$HC_ID" \
  --query "HealthCheckObservations[0:3].[Region,StatusReport.Status]" --output text
```

**You should see** three checker regions with `Success: HTTP Status Code 200, OK`.

In a public zone, a **failover** record pair would be: `PRIMARY` with this health check, and `SECONDARY` pointing to a "sorry" page. Route 53 answers with the secondary only while the primary's health check fails.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `ConflictingDomainExists` | A private zone with this name is already linked to this VPC | Run the clean-up and start again |
| `InvalidChangeBatch` ... `CNAME Resource Record Sets are not allowed at the zone apex` | A CNAME on `practicals.internal` itself | Use `A` or an alias at the top of a zone |
| `getent` prints nothing in the VPC tab | DNS hostnames are off, or the tab is in another VPC | Check step 2 ran; the environment must use `practicals-lab17` |
| `curl` shows `AccessDenied` from CloudFront | The bucket policy is missing, or names another distribution | Run step 9 again |
| `curl` still shows version 1 after step 11 | The invalidation is still running | Wait a minute and try again |
| `DistributionNotDisabled` while cleaning up | A distribution must be disabled, and deployed, before it can be deleted | The clean-up script does this; run it again |
| `Waiter DistributionDeployed failed: Max attempts exceeded` | CloudFront took longer than usual | Run the `wait` line again |

## Check

```bash
bash labs/17-dns-and-content-delivery/check.sh
```

**You should see:** `PASS: private zone practicals.internal has its records, and CloudFront serves practicals-cdn-123456789012 through Origin Access Control`

## Clean up

CloudFront must be disabled, then deployed again, before it can be deleted. The script does this, and takes 10 to 20 minutes.

```bash
bash labs/17-dns-and-content-delivery/cleanup.sh
```

**You should see:** `Deleted the lab 17 distribution, OAC, bucket, health check, hosted zone and VPC`

## New words

- **DNS:** the internet's phone book: names to addresses.
- **Hosted zone:** the records for one domain in Route 53. **Public** zones answer the internet; **private** zones answer only linked VPCs.
- **Record types:** `A`, `AAAA`, `CNAME`, `TXT`, `MX`, `NS`, `SOA`, and Route 53's **alias** record.
- **TTL:** how many seconds others may remember an answer.
- **Routing policy:** how Route 53 picks an answer: simple, weighted, latency, failover, geolocation, geoproximity, multivalue.
- **Health check:** Route 53 calling an address regularly to see whether it works.
- **CDN and edge location:** a network of caches near users, and one of those places.
- **CloudFront distribution:** your CDN setup: origins, cache behaviours, price class.
- **Origin:** where CloudFront gets the real file, here the S3 bucket.
- **Origin Access Control (OAC):** CloudFront signs requests so a private bucket can allow only it.
- **Cache hit and miss:** the edge had the file, or had to fetch it from the origin.
- **Invalidation:** telling CloudFront to forget cached copies.

## What you learned

- Private hosted zones give your VPCs their own names; weighted and failover routing use DNS to steer traffic.
- CloudFront with OAC serves a private bucket worldwide over HTTPS, and the bucket refuses direct visits.
- Caches make things fast and cheap; invalidations, or versioned file names, make changes show.

**Try it yourself:** upload `style-v1.css` and give the page a link to it. Then change the style, upload it as `style-v2.css`, change the link in `index.html`, and invalidate only `/index.html`. New file names never need an invalidation; this is the usual way to ship website files. (The CachingOptimized policy ignores `?v=2` at the end of an address, so a query string would not work here.)
