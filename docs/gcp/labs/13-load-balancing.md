# Lab 13: Load balancing and autoscaling

## What you will build

A group of identical web servers spread over three zones in Singapore. The group replaces a broken server by itself (**autohealing**) and adds or removes servers as the load changes (**autoscaling**). In the Optional paid part you put a **global external Application Load Balancer** in front of it, so one public address sends visitors to healthy servers.

## Before you start

- [ ] Labs 01 to 06 are done. Lab 05 (networks, firewall rules) and lab 06 (servers, IAP) matter most.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | About USD 0.03 to 0.05, paid from the Free Trial credit. Each `e2-micro` server in Singapore costs about USD 0.01 an hour with its 10 GB standard disk, and the group runs 2 to 4 of them for under an hour. The network, firewall rules, health check, template and autoscaler are free. The **Optional paid part** (the load balancer) has its own cost line. |

The always-free `e2-micro` is free only in three US regions (lab 06). This lab stays in Singapore like the rest of the course, so it costs a few cents. Clean up the same day.

## Steps

### Step 1: Set up the shell

```bash
export PROJECT_ID=$(gcloud config get project)
export REGION=asia-southeast1
gcloud services enable compute.googleapis.com
echo "Project: $PROJECT_ID  Region: $REGION"
```

**You should see:** `Project: practicals-1225-a1b2c3  Region: asia-southeast1`

### Step 2: Make a network for this lab

Each lab from here on makes its own small network, so you can clean up one lab without breaking another.

```bash
gcloud compute networks create practicals-lb-vpc --subnet-mode=custom \
  --description="gcp-practicals lab 13"
gcloud compute networks subnets create practicals-lb-subnet --network=practicals-lb-vpc \
  --region="$REGION" --range=10.60.1.0/24 --enable-private-ip-google-access
```

**You should see:** `Created [.../networks/practicals-lb-vpc].` and then `Created [.../subnetworks/practicals-lb-subnet].`

### Step 3: Open the firewall for health checks and IAP

Google checks the health of your servers from two fixed address ranges, `35.191.0.0/16` and `130.211.0.0/22`. The load balancer in the Optional paid part uses the same ranges. A second rule lets you SSH in through IAP (lab 05, step 6).

```bash
gcloud compute firewall-rules create practicals-lb-allow-health --network=practicals-lb-vpc \
  --direction=INGRESS --action=ALLOW --rules=tcp:80 \
  --source-ranges=35.191.0.0/16,130.211.0.0/22 --target-tags=practicals-lb-web \
  --description="gcp-practicals lab 13: Google health checks and load balancer"
gcloud compute firewall-rules create practicals-lb-allow-iap --network=practicals-lb-vpc \
  --direction=INGRESS --action=ALLOW --rules=tcp:22 \
  --source-ranges=35.235.240.0/20 --target-tags=practicals-lb-web \
  --description="gcp-practicals lab 13: SSH only through IAP"
```

**You should see** two tables, one per rule, each ending in `False` (the rule is not disabled).

Notice what is **not** open: nobody on the internet can reach the servers directly. They get no public address at all.

### Step 4: Look at the startup script

Every server runs the same script when it starts. It writes a page with the server's name and zone, and serves it on port 80.

```bash
cat labs/13-load-balancing/vm/startup.sh
```

**You should see** a script that writes `index.html` and starts a small service called `practicals-web`.

### Step 5: Make an instance template

An **instance template** is a recipe for a server: machine type, disk, image, network and startup script. A group makes all its servers from one template, so they are all the same.

```bash
gcloud compute instance-templates create practicals-web-template \
  --machine-type=e2-micro --region="$REGION" \
  --network=practicals-lb-vpc --subnet=practicals-lb-subnet --no-address \
  --tags=practicals-lb-web \
  --image-family=debian-12 --image-project=debian-cloud \
  --boot-disk-type=pd-standard --boot-disk-size=10GB \
  --metadata-from-file=startup-script=labs/13-load-balancing/vm/startup.sh \
  --shielded-secure-boot \
  --labels=course=gcp-practicals,lab=13
```

**You should see:**

```text
Created [https://www.googleapis.com/compute/v1/projects/practicals-1225-a1b2c3/global/instanceTemplates/practicals-web-template].
NAME                     MACHINE_TYPE  PREEMPTIBLE  CREATION_TIMESTAMP
practicals-web-template  e2-micro                   2026-12-25T10:00:00.000-08:00
```

`--no-address` means the servers get only a private address. A template cannot be changed later. To change a server's recipe, you make a new template and roll it out.

### Step 6: Make a health check

A **health check** asks each server for its page every 10 seconds. Three failures in a row mark the server **unhealthy**.

```bash
gcloud compute health-checks create http practicals-hc --port=80 --request-path=/ \
  --check-interval=10s --timeout=5s --healthy-threshold=2 --unhealthy-threshold=3 \
  --description="gcp-practicals lab 13"
```

**You should see:**

```text
Created [https://www.googleapis.com/compute/v1/projects/practicals-1225-a1b2c3/global/healthChecks/practicals-hc].
NAME           PROTOCOL
practicals-hc  HTTP
```

### Step 7: Make a regional managed instance group

A **managed instance group (MIG)** keeps a number of identical servers running from one template. A **regional** group spreads them over several zones, so losing one zone does not take your app down.

```bash
gcloud compute instance-groups managed create practicals-mig --region="$REGION" \
  --template=practicals-web-template --size=2 \
  --zones="${REGION}-a,${REGION}-b,${REGION}-c" \
  --health-check=practicals-hc --initial-delay=120
gcloud compute instance-groups set-named-ports practicals-mig --region="$REGION" \
  --named-ports=http:80
```

**You should see:**

```text
Created [https://www.googleapis.com/compute/v1/projects/practicals-1225-a1b2c3/regions/asia-southeast1/instanceGroupManagers/practicals-mig].
NAME            LOCATION         SCOPE   BASE_INSTANCE_NAME  SIZE  TARGET_SIZE  INSTANCE_TEMPLATE        AUTOSCALED
practicals-mig  asia-southeast1  region  practicals-mig      0     2            practicals-web-template  no
```

`--health-check` turns on **autohealing**: if a server fails its health check, the group deletes it and makes a new one. `--initial-delay=120` gives a new server two minutes to start before it is checked. The **named port** `http:80` tells a load balancer which port to use.

### Step 8: Watch the servers come up

```bash
gcloud compute instance-groups managed list-instances practicals-mig --region="$REGION"
```

**You should see**, after about two minutes:

```text
NAME                 ZONE               STATUS   HEALTH_STATE  ACTION  INSTANCE_TEMPLATE        VERSION_NAME  LAST_ERROR
practicals-mig-4k2p  asia-southeast1-a  RUNNING  HEALTHY       NONE    practicals-web-template
practicals-mig-9xqz  asia-southeast1-b  RUNNING  HEALTHY       NONE    practicals-web-template
```

The two servers are in **different zones**. If `HEALTH_STATE` is empty or `UNKNOWN`, wait a minute and run it again. Every server name starts with `practicals-mig-` and a random part.

### Step 9: Ask a server for its page

The servers have no public address, so you open the page from inside the server, through IAP:

```bash
export VM=$(gcloud compute instance-groups managed list-instances practicals-mig --region="$REGION" \
  --format="value(instance.basename())" --limit=1)
export VM_ZONE=$(gcloud compute instances list --filter="name=$VM" --format="value(zone.basename())")
gcloud compute ssh "$VM" --zone="$VM_ZONE" --tunnel-through-iap --command="curl -s localhost"
```

**You should see:**

```text
<h1>Hello from practicals-mig-4k2p</h1>
<p>Zone: asia-southeast1-a</p>
```

The first time, `gcloud` makes an SSH key for you. Press **Enter** at each question (no passphrase).

### Step 10: Turn on autoscaling

An **autoscaler** watches the average CPU use of the group, and adds servers when it is high and removes them when it is low. Here: keep between 2 and 4 servers, aiming for 50% CPU.

```bash
gcloud compute instance-groups managed set-autoscaling practicals-mig --region="$REGION" \
  --min-num-replicas=2 --max-num-replicas=4 \
  --target-cpu-utilization=0.5 --cool-down-period=90
```

**You should see** the autoscaler's settings in YAML (a short `Created [...]` or `Updated [...]` line instead is fine too), including:

```text
autoscalingPolicy:
  coolDownPeriodSec: 90
  cpuUtilization:
    utilizationTarget: 0.5
  maxNumReplicas: 4
  minNumReplicas: 2
  mode: 'ON'
```

### Step 11: Make the servers busy

This starts two busy loops on every server for 10 minutes. `systemd-run` keeps them running after SSH closes.

```bash
for name in $(gcloud compute instance-groups managed list-instances practicals-mig \
    --region="$REGION" --format="value(instance.basename())"); do
  zone=$(gcloud compute instances list --filter="name=$name" --format="value(zone.basename())")
  gcloud compute ssh "$name" --zone="$zone" --tunnel-through-iap --command="\
    sudo systemd-run --unit=practicals-busy-1 timeout 600 sh -c 'while :; do :; done'; \
    sudo systemd-run --unit=practicals-busy-2 timeout 600 sh -c 'while :; do :; done'"
done
```

**You should see** `Running as unit: practicals-busy-1.service` and `Running as unit: practicals-busy-2.service` for each server.

### Step 12: Watch the group grow

Wait three to five minutes, then run:

```bash
gcloud compute instance-groups managed describe practicals-mig --region="$REGION" \
  --format="value(targetSize)"
gcloud compute instance-groups managed list-instances practicals-mig --region="$REGION"
```

**You should see** a target size of `3` or `4`, and new servers in the list, often in the third zone. The new servers are not busy, so the average drops. About 10 minutes after the loops end, the autoscaler removes the extra servers again, but never goes below 2.

### Step 13: Break a server and watch autohealing

Stop the web page on one server. Its health check fails, and the group replaces it.

```bash
gcloud compute ssh "$VM" --zone="$VM_ZONE" --tunnel-through-iap \
  --command="sudo systemctl stop practicals-web"
```

Wait about one minute, then:

```bash
gcloud compute instance-groups managed list-instances practicals-mig --region="$REGION"
```

**You should see** your server first with `HEALTH_STATE` `UNHEALTHY`, then with the action `RECREATING`, and two minutes later as `RUNNING` and `HEALTHY` again, with the same name. It is a new server built from the template, so its page works again.

## Optional paid part: a global external Application Load Balancer

Do this only if you want to. Nothing later in the course depends on it.

**Cost:** a global forwarding rule costs USD 0.025 an hour (up to five rules cost the same), and each GiB that passes through the load balancer in Singapore costs USD 0.009 inbound and USD 0.009 outbound. A few test pages are far below one GiB, so one hour costs about USD 0.03. Delete it the same day: left running it costs about USD 18 a month. Prices are on the [network pricing page](https://cloud.google.com/vpc/network-pricing#lb) and the [SKU list](https://cloud.google.com/skus/?currency=USD&filter=Global%20External%20Application%20Load%20Balancer%20Singapore).

A **global external Application Load Balancer** gives you one public address that works from everywhere. Google's front ends near each visitor take the request and send it to a healthy server in your group. It is made of five parts, built from the back to the front.

1. A **backend service**: the group, its health check and how to share the load.

```bash
gcloud compute backend-services create practicals-backend --global \
  --load-balancing-scheme=EXTERNAL_MANAGED --protocol=HTTP --port-name=http \
  --health-checks=practicals-hc
gcloud compute backend-services add-backend practicals-backend --global \
  --instance-group=practicals-mig --instance-group-region="$REGION" \
  --balancing-mode=UTILIZATION --max-utilization=0.8
```

**You should see:** `Created [.../backendServices/practicals-backend].` and `Updated [.../backendServices/practicals-backend].`

2. A **URL map** (which backend gets which web address; here, all of them go to one backend), a **target HTTP proxy** (the part that reads the request), and a **forwarding rule** (the public address and port):

```bash
gcloud compute url-maps create practicals-urlmap --default-service=practicals-backend
gcloud compute target-http-proxies create practicals-http-proxy --url-map=practicals-urlmap
gcloud compute forwarding-rules create practicals-http-rule --global \
  --load-balancing-scheme=EXTERNAL_MANAGED --target-http-proxy=practicals-http-proxy --ports=80
export LB_IP=$(gcloud compute forwarding-rules describe practicals-http-rule --global \
  --format="value(IPAddress)")
echo "Load balancer address: http://$LB_IP"
```

**You should see:** `Load balancer address: http://34.111.22.33` (your own address).

3. Wait three to five minutes for Google to set it up everywhere, then call it a few times:

```bash
# real account only
for i in 1 2 3 4 5 6; do curl -s "http://$LB_IP" | grep "<h1>"; sleep 1; done
```

**You should see** answers from different servers:

```text
<h1>Hello from practicals-mig-4k2p</h1>
<h1>Hello from practicals-mig-9xqz</h1>
<h1>Hello from practicals-mig-4k2p</h1>
...
```

If you see `404` or `502` at first, wait two more minutes and try again.

4. See what the load balancer thinks of each server:

```bash
gcloud compute backend-services get-health practicals-backend --global \
  --format="table(status.healthStatus[].instance.basename(), status.healthStatus[].healthState)"
```

**You should see** every server as `HEALTHY`.

5. Delete the load balancer when you are done. The lab's clean-up script does this too.

```bash
gcloud compute forwarding-rules delete practicals-http-rule --global --quiet
gcloud compute target-http-proxies delete practicals-http-proxy --quiet
gcloud compute url-maps delete practicals-urlmap --quiet
gcloud compute backend-services delete practicals-backend --global --quiet
```

**You should see** four `Deleted [...]` lines.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `HEALTH` stays `UNHEALTHY` and servers keep being recreated | The health check cannot reach port 80 | Check step 3: the rule `practicals-lb-allow-health` must allow `tcp:80` from both ranges to the tag `practicals-lb-web`. Then wait two minutes |
| `Quota 'CPUS' exceeded` or `Quota 'IN_USE_ADDRESSES' exceeded` | New Free Trial accounts have small quotas | Lower `--max-num-replicas` to 3. The servers have no public address, so addresses are only a problem in the Optional paid part |
| `ZONE_RESOURCE_POOL_EXHAUSTED` | One zone is out of `e2-micro` servers right now | The regional group tries the other zones by itself. Wait a few minutes |
| `Could not fetch resource: The resource '.../instanceTemplates/practicals-web-template' already exists` | You ran step 5 before | Fine. Go on with step 6. To change the template, run the clean-up first |
| `failed to connect to backend` or `Error while connecting [4033: 'not authorized']` when you SSH | The IAP firewall rule is missing, or the server is still starting | Check step 3, wait a minute, and try again |
| The target size stays at 2 in step 12 | The servers are not busy enough yet, or the loops ended | Wait two more minutes. Run step 11 again if more than 10 minutes have passed |
| `The resource '.../networks/practicals-lb-vpc' is already being used by ...` during clean-up | Something still uses the network | Run the clean-up again. It deletes the group before the network |

## Check

```bash
bash labs/13-load-balancing/check.sh
```

**You should see:** `PASS: practicals-mig runs 2 or more healthy servers in 2 or more zones, with autoscaling (2 to 4) and autohealing`

## Clean up

The script deletes the load balancer (if you made it), the group and its servers, the template, the health check, the firewall rules, the subnet and the network.

```bash
bash labs/13-load-balancing/cleanup.sh
```

**You should see:** `Deleted the lab 13 group, template, health check, load balancer and network`

## New words

- **Instance template:** a recipe for a server. A group makes all its servers from one template.
- **Managed instance group (MIG):** a group of identical servers that Google keeps running for you.
- **Regional MIG:** a group whose servers are spread over several zones of one region.
- **Health check:** a regular question to each server ("are you OK?"), with rules for healthy and unhealthy.
- **Autohealing:** the group replaces a server that fails its health check.
- **Autoscaling:** the group adds or removes servers to keep a target, like 50% CPU.
- **Named port:** a name for a port on a group, like `http:80`, that a load balancer uses.
- **Load balancer:** one address in front of many servers, sending each request to a healthy one.
- **Backend service:** the load balancer's list of groups, with a health check and a way to share load.
- **URL map:** the load balancer's rules for which backend gets which web address.
- **Forwarding rule:** the public address and port of a load balancer.

## What you learned

- Identical servers come from a template, never from hand-made changes.
- A regional group survives the loss of one zone, replaces broken servers, and grows and shrinks with load.
- A global load balancer gives one address for servers in any region, and only sends traffic to healthy servers.

**Try it yourself:** change the autoscaler to keep between 2 and 3 servers. Run `gcloud compute instance-groups managed set-autoscaling practicals-mig --region="$REGION" --min-num-replicas=2 --max-num-replicas=3 --target-cpu-utilization=0.5`, then `gcloud compute instance-groups managed describe practicals-mig --region="$REGION" --format="yaml(autoscaler)"`.
