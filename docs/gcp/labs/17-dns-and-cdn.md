# Lab 17: DNS and CDN

## What you will build

A **private DNS zone**, `practicals.internal`, that only servers in your network can see, with names for a database and a web server. You check it from a server inside the network. You learn how a **public zone** puts a real domain on the internet. The **Optional paid part** serves a web page from a Cloud Storage bucket through a load balancer with **Cloud CDN**, and shows the cache at work.

## Before you start

- [ ] Labs 01 to 06 are done. Lab 13 (load balancer) helps for the Optional paid part.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 40 minutes | About USD 0.01. A DNS zone costs USD 0.20 a month, counted by the hour (USD 0.000274 an hour), and DNS questions cost USD 0.40 per million. The test server is an `e2-micro` in Singapore at about USD 0.01 an hour. Cloud DNS has no free tier, but this is paid from the Free Trial credit. The **Optional paid part** (Cloud CDN) has its own cost line. |

## Steps

### Step 1: Set up the shell

```bash
export PROJECT_ID=$(gcloud config get project)
export REGION=asia-southeast1
export ZONE="${REGION}-b"
mkdir -p lab-files
gcloud services enable compute.googleapis.com dns.googleapis.com
echo "Project: $PROJECT_ID  Zone: $ZONE"
```

**You should see:** `Project: practicals-1225-a1b2c3  Zone: asia-southeast1-b`

### Step 2: Make a network for this lab

```bash
gcloud compute networks create practicals-dns-vpc --subnet-mode=custom \
  --description="gcp-practicals lab 17"
gcloud compute networks subnets create practicals-dns-subnet --network=practicals-dns-vpc \
  --region="$REGION" --range=10.90.1.0/24
gcloud compute firewall-rules create practicals-dns-allow-iap --network=practicals-dns-vpc \
  --direction=INGRESS --action=ALLOW --rules=tcp:22 --source-ranges=35.235.240.0/20
```

**You should see** the network, the subnet and the firewall rule created.

### Step 3: Make a private zone

**DNS** turns names into addresses, like a phone book. A **zone** is one part of the phone book, like everything under `practicals.internal`. A **private zone** answers only servers in the networks you list. Nobody on the internet can see it.

```bash
gcloud dns managed-zones create practicals-private --dns-name="practicals.internal." \
  --visibility=private --networks=practicals-dns-vpc \
  --description="gcp-practicals lab 17 private zone" \
  --labels=course=gcp-practicals,lab=17
```

**You should see:** `Created [https://dns.googleapis.com/dns/v1/projects/practicals-1225-a1b2c3/managedZones/practicals-private].`

The name ends with a dot (`practicals.internal.`). In DNS, the final dot means "this is the full name".

### Step 4: Add records

A **record** is one line in the phone book. An **A record** gives a name an IPv4 address. A **CNAME record** says "this name is another name for that one". The **TTL** says how many seconds others may remember the answer.

```bash
gcloud dns record-sets create db.practicals.internal. --zone=practicals-private \
  --type=A --ttl=300 --rrdatas=10.90.1.50
gcloud dns record-sets create web.practicals.internal. --zone=practicals-private \
  --type=A --ttl=300 --rrdatas=10.90.1.60,10.90.1.61
gcloud dns record-sets create www.practicals.internal. --zone=practicals-private \
  --type=CNAME --ttl=300 --rrdatas=web.practicals.internal.
gcloud dns record-sets list --zone=practicals-private
```

**You should see:**

```text
NAME                       TYPE   TTL    DATA
practicals.internal.       NS     21600  ns-gcp-private.googledomains.com.
practicals.internal.       SOA    21600  ns-gcp-private.googledomains.com. cloud-dns-hostmaster.google.com. 1 21600 3600 259200 300
db.practicals.internal.    A      300    10.90.1.50
web.practicals.internal.   A      300    10.90.1.60,10.90.1.61
www.practicals.internal.   CNAME  300    web.practicals.internal.
```

Google made the `NS` and `SOA` records for you: they say which servers answer for the zone. `web` has two addresses: the answer lists both, a simple way to share load.

### Step 5: Ask the zone from inside the network

Start a small private server in the network, and ask it to look up the names:

```bash
gcloud compute instances create practicals-dns-vm --zone="$ZONE" --machine-type=e2-micro \
  --subnet=practicals-dns-subnet --no-address \
  --image-family=debian-12 --image-project=debian-cloud \
  --boot-disk-type=pd-standard --boot-disk-size=10GB --shielded-secure-boot \
  --labels=course=gcp-practicals,lab=17
```

**You should see** the server `RUNNING` with no `EXTERNAL_IP`. Wait one minute, then:

```bash
gcloud compute ssh practicals-dns-vm --zone="$ZONE" --tunnel-through-iap \
  --command="getent hosts db.practicals.internal; getent ahostsv4 www.practicals.internal | sort -u"
```

**You should see:**

```text
10.90.1.50      db.practicals.internal
10.90.1.60      STREAM web.practicals.internal
10.90.1.61      STREAM web.practicals.internal
...
```

The server asks Google's DNS at `169.254.169.254`, which knows your private zone because the server is in `practicals-dns-vpc`. Ask the same from Cloud Shell, which is outside your network:

```bash
getent hosts db.practicals.internal || echo "Not found: Cloud Shell is not in practicals-dns-vpc"
```

**You should see:** `Not found: Cloud Shell is not in practicals-dns-vpc`

### Step 6: Change a record

Point `db` at a new address, as you would after moving a database:

```bash
gcloud dns record-sets update db.practicals.internal. --zone=practicals-private \
  --type=A --ttl=60 --rrdatas=10.90.1.51
gcloud dns record-sets describe db.practicals.internal. --zone=practicals-private --type=A
```

**You should see** `10.90.1.51` with a TTL of `60`. Apps that use the name `db.practicals.internal` follow the move by themselves. A short TTL before a move means old answers are forgotten fast.

### Step 7: Know what a public zone is

A **public zone** answers everyone on the internet. You need a domain you own, bought from a **domain registrar**. Then:

1. Make the zone in Cloud DNS. With your own domain it looks like this:

```text
gcloud dns managed-zones create my-public-zone --dns-name="example.com." --visibility=public \
  --dnssec-state=on --description="my web site"
```

2. Cloud DNS gives the zone four **name servers**, like `ns-cloud-a1.googledomains.com.`. At your registrar, you replace the domain's name servers with these four. From then on, Cloud DNS answers for your domain.
3. Add records, like an `A` record for `www` pointing at a load balancer's address (lab 13).

**DNSSEC** signs your answers, so nobody can fake them. This lab does not make a public zone, because you would need your own domain. Each public zone costs the same as a private one.

## Optional paid part: Cloud CDN on a Cloud Storage bucket

Do this only if you want to. Nothing later in the course depends on it.

**Cost:** the load balancer's global forwarding rule costs USD 0.025 an hour. Cloud CDN charges USD 0.0075 per 10,000 cache lookups, USD 0.09 per GiB served from the cache to Asia Pacific, and USD 0.02 per GiB to fill the cache inside Asia Pacific. A cache miss also counts as load balancer data (USD 0.009 per GiB in Singapore). A few test pages are far below one GiB, so one hour costs about USD 0.03. Delete it the same day: left running, the forwarding rule alone costs about USD 18 a month. Prices are on the [Cloud CDN pricing page](https://cloud.google.com/cdn/pricing) and the [network pricing page](https://cloud.google.com/vpc/network-pricing#lb).

A **CDN (content delivery network)** keeps copies of your files in Google's edge locations, close to your visitors. The first visitor's request goes all the way to your bucket (a **cache miss**). The next visitors get the copy from the edge (a **cache hit**): faster for them, and less work for your bucket.

1. Make a bucket with one page. The page must be **public**, because the whole world will read it through the CDN. Never put private files in this bucket.

```bash
export CDN_BUCKET="practicals-cdn-$PROJECT_ID"
gcloud storage buckets create "gs://$CDN_BUCKET" --location="$REGION" --uniform-bucket-level-access
gcloud storage buckets update "gs://$CDN_BUCKET" --update-labels=course=gcp-practicals,lab=17
echo "<h1>Hello from Cloud CDN</h1>" > lab-files/cdn-index.html
gcloud storage cp lab-files/cdn-index.html "gs://$CDN_BUCKET/index.html" \
  --cache-control="public, max-age=3600"
gcloud storage buckets add-iam-policy-binding "gs://$CDN_BUCKET" \
  --member=allUsers --role=roles/storage.objectViewer --format=none
```

**You should see:** `Creating gs://practicals-cdn-.../...`, `Copying file://lab-files/cdn-index.html ...` and `Updated IAM policy for bucket [...]`. `max-age=3600` tells caches they may keep the page for an hour.

2. Put a load balancer with Cloud CDN in front of the bucket. A **backend bucket** is the bucket as a load balancer backend, and `--enable-cdn` switches the CDN on.

```bash
gcloud compute backend-buckets create practicals-cdn-backend --gcs-bucket-name="$CDN_BUCKET" \
  --enable-cdn --cache-mode=CACHE_ALL_STATIC --default-ttl=3600 \
  --load-balancing-scheme=EXTERNAL_MANAGED
gcloud compute url-maps create practicals-cdn-map --default-backend-bucket=practicals-cdn-backend
gcloud compute target-http-proxies create practicals-cdn-proxy --url-map=practicals-cdn-map
gcloud compute forwarding-rules create practicals-cdn-rule --global \
  --load-balancing-scheme=EXTERNAL_MANAGED --target-http-proxy=practicals-cdn-proxy --ports=80
export CDN_IP=$(gcloud compute forwarding-rules describe practicals-cdn-rule --global \
  --format="value(IPAddress)")
echo "Open http://$CDN_IP/index.html"
```

**You should see:** `Open http://34.110.20.30/index.html` (your own address).

3. Wait three to five minutes, then ask for the page twice and look at the headers:

```bash
# real account only
curl -s -D - -o /dev/null "http://$CDN_IP/index.html" | grep -iE "^(HTTP|age|cache-control)"
sleep 2
curl -s -D - -o /dev/null "http://$CDN_IP/index.html" | grep -iE "^(HTTP|age|cache-control)"
```

**You should see** `HTTP/1.1 200 OK` both times. The second answer also has an `age:` header, like `age: 2`: the page came from the cache, and it is 2 seconds old there. If you see `404` or `502`, wait two more minutes.

4. Change the page. The cache still has the old one until it expires, so tell the CDN to forget it (**invalidate** it):

```bash
echo "<h1>Hello again from Cloud CDN</h1>" > lab-files/cdn-index.html
gcloud storage cp lab-files/cdn-index.html "gs://$CDN_BUCKET/index.html" \
  --cache-control="public, max-age=3600"
gcloud compute url-maps invalidate-cdn-cache practicals-cdn-map --path="/index.html" --async
```

**You should see** `Invalidation pending for [...]`. A minute later, the page shows the new text.

5. Delete it when you are done. The lab's clean-up script does this too:

```bash
gcloud compute forwarding-rules delete practicals-cdn-rule --global --quiet
gcloud compute target-http-proxies delete practicals-cdn-proxy --quiet
gcloud compute url-maps delete practicals-cdn-map --quiet
gcloud compute backend-buckets delete practicals-cdn-backend --quiet
gcloud storage rm --recursive "gs://$CDN_BUCKET"
```

**You should see** four `Deleted [...]` lines and `Removing gs://practicals-cdn-.../`.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `The resource 'projects/.../managedZones/practicals-private' already exists` | You ran step 3 before | Fine. Go on with step 4 |
| `The resource record set 'entity.change.additions[0]' already exists` | You ran step 4 before | Fine, or use `record-sets update` as in step 6 |
| `Invalid value for 'entity.managedZone.dnsName'` | The name is missing its final dot | Write `practicals.internal.` with the dot at the end |
| `getent` prints nothing on the server | The zone is not visible to the server's network, or a typo | Run `gcloud dns managed-zones describe practicals-private --format="value(privateVisibilityConfig.networks[].networkUrl)"`. It must name `practicals-dns-vpc` |
| `AccessDeniedException: 403` in the CDN test | The bucket is not public | Run the last command of part 1 again |
| `One or more users named in the policy do not belong to a permitted customer` or `public access prevention` | An organisation policy forbids public buckets | You cannot do the Optional paid part in this project. Skip it |
| No `age:` header | The page was not cached (yet) | Check that `Cache-Control` says `public, max-age=3600`, then ask three more times |

## Check

```bash
bash labs/17-dns-and-cdn/check.sh
```

**You should see:** `PASS: private zone practicals.internal is visible to practicals-dns-vpc and has records for db, web and www`

## Clean up

The script deletes the CDN, load balancer and bucket (if you made them), the test server, the records and the zone, and the network.

```bash
bash labs/17-dns-and-cdn/cleanup.sh
```

**You should see:** `Deleted the lab 17 zone, records, server, CDN and network`

## New words

- **DNS:** the internet's phone book: it turns names into addresses.
- **Zone:** one part of DNS, like everything under `practicals.internal`.
- **Private zone:** a zone only your listed networks can see.
- **Public zone:** a zone everyone on the internet can see. It needs a domain you own.
- **Record:** one entry in a zone. **A** gives an IPv4 address, **CNAME** another name, **NS** and **SOA** say who answers for the zone.
- **TTL (time to live):** how many seconds an answer may be remembered.
- **Registrar:** the company you buy a domain from.
- **DNSSEC:** signed DNS answers that cannot be faked.
- **CDN (content delivery network):** copies of your files at edge locations near your visitors.
- **Cache hit and cache miss:** served from the copy, or fetched from your backend.
- **Backend bucket:** a Cloud Storage bucket used as a load balancer backend.
- **Invalidation:** telling the CDN to forget a cached file.

## What you learned

- Private zones give your servers easy names, invisible to the internet.
- Changing a record moves every app that uses the name, and a short TTL makes moves fast.
- Cloud CDN puts a cache in front of a load balancer, and `Cache-Control` decides what is kept and for how long.

**Try it yourself:** add a name for a cache server and look it up from the server: `gcloud dns record-sets create cache.practicals.internal. --zone=practicals-private --type=A --ttl=300 --rrdatas=10.90.1.70`, then `gcloud compute ssh practicals-dns-vm --zone="$ZONE" --tunnel-through-iap --command="getent hosts cache.practicals.internal"`. The clean-up deletes it with the zone.
