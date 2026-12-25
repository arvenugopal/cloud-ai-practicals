# Lab 06: Virtual machine

## What you will build

A small Linux server (a **virtual machine**) on Google's always-free `e2-micro` size, which installs a web server by itself and shows a web page you can open in your browser. You log in to it through Google's safe SSH path, without opening SSH to the internet.

## Before you start

- [ ] Labs 01 to 05 are done, and the lab 05 network `practicals-vpc` with its two firewall rules is still there. If you deleted it, run steps 1, 3, 5 and 6 of lab 05 again.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | About USD 0.01. One `e2-micro` server and up to 30 GB of standard disk are always free each month, but only in `us-west1`, `us-central1` and `us-east1`. That is why this lab uses `us-central1` (Iowa), not Singapore. The server's public address costs USD 0.005 an hour after the first free hour each month, taken from your trial credit. Left on for a whole month, the address would cost about USD 3.60. Delete it the same day. |

The free amounts change from time to time. Check **Compute Engine** on the [free features page](https://cloud.google.com/free/docs/free-cloud-features#compute) on the day you do this lab.

## Steps

### Step 1: Set up the shell

```bash
export PROJECT_ID=$(gcloud config get project)
export VM_REGION=us-central1
export VM_ZONE=us-central1-a
export VM=practicals-vm
mkdir -p lab-files
gcloud services enable compute.googleapis.com iap.googleapis.com
echo "Project: $PROJECT_ID  Zone: $VM_ZONE"
```

**You should see:** `Project: practicals-1225-a1b2c3  Zone: us-central1-a`

### Step 2: Look at the free size

```bash
gcloud compute machine-types describe e2-micro --zone="$VM_ZONE" \
  --format="table(name, guestCpus, memoryMb, description)"
```

**You should see:**

```text
NAME      GUEST_CPUS  MEMORY_MB  DESCRIPTION
e2-micro  2           1024       Efficient Instance, 2 vCPU (1/8 shared hyperthread), 1 GB RAM
```

Two shared CPUs and 1 GB of memory. Small, but enough for a web page.

### Step 3: Add a US subnet to your network

Your lab 05 network is **global**, so it can have a subnet in the US too. The server will live in this subnet, and the lab 05 firewall rules already cover it.

```bash
gcloud compute networks subnets create practicals-us --network=practicals-vpc \
  --region="$VM_REGION" --range=10.50.3.0/24 --enable-private-ip-google-access
```

**You should see:**

```text
NAME           REGION       NETWORK         RANGE         STACK_TYPE
practicals-us  us-central1  practicals-vpc  10.50.3.0/24  IPV4_ONLY
```

### Step 4: Write the start-up script

A **startup script** runs every time the server starts. This one installs the **nginx** web server and writes a page.

```bash
cat > lab-files/startup.sh <<'SCRIPT'
#!/bin/bash
apt-get update
apt-get install -y nginx
echo "<h1>Hello from my first Google Cloud server</h1>" > /var/www/html/index.html
systemctl enable --now nginx
SCRIPT
head -n 3 lab-files/startup.sh
```

**You should see** the first three lines of the script, starting with `#!/bin/bash`.

### Step 5: Start the server

```bash
gcloud compute instances create "$VM" --zone="$VM_ZONE" \
  --machine-type=e2-micro \
  --subnet=practicals-us --tags=practicals-web \
  --image-family=debian-12 --image-project=debian-cloud \
  --boot-disk-type=pd-standard --boot-disk-size=10GB \
  --metadata-from-file=startup-script=lab-files/startup.sh \
  --shielded-secure-boot \
  --labels=course=gcp-practicals,lab=06
```

**You should see**, after about 30 seconds:

```text
Created [https://www.googleapis.com/compute/v1/projects/practicals-1225-a1b2c3/zones/us-central1-a/instances/practicals-vm].
NAME           ZONE           MACHINE_TYPE  PREEMPTIBLE  INTERNAL_IP  EXTERNAL_IP    STATUS
practicals-vm  us-central1-a  e2-micro                   10.50.3.2    34.123.45.67   RUNNING
```

What the options mean:

- `--machine-type=e2-micro` in `us-central1-a`: the always-free size, in a free region.
- `--subnet=practicals-us`: the US subnet you made in step 3.
- `--tags=practicals-web`: the network tag. The lab 05 firewall rules open port 80, and SSH from IAP, only for servers with this tag.
- `--image-family=debian-12`: the starting disk is Debian Linux 12.
- `--boot-disk-type=pd-standard --boot-disk-size=10GB`: a standard disk, the type the free amount covers. The default type, `pd-balanced`, is not free.
- `--metadata-from-file=startup-script=...`: run your script at every start.
- `--shielded-secure-boot`: only start software signed by trusted makers.

### Step 6: Wait for the start-up script

The server is up in seconds, but installing nginx takes one or two minutes. The server's **serial port output** is its screen, and it shows when the script is done.

```bash
sleep 90
gcloud compute instances get-serial-port-output "$VM" --zone="$VM_ZONE" \
  | grep "startup-script exit status" || echo "Not finished yet. Wait a minute and run this block again."
```

**You should see** a line like this:

```text
Dec 25 03:40:12 practicals-vm google_metadata_script_runner[512]: startup-script exit status 0
```

`exit status 0` means the script worked.

### Step 7: Open the web page

```bash
export VM_IP=$(gcloud compute instances describe "$VM" --zone="$VM_ZONE" \
  --format="value(networkInterfaces[0].accessConfigs[0].natIP)")
echo "Open http://$VM_IP in your browser"
```

```bash
# real account only
curl -s "http://$VM_IP"
```

**You should see:** `<h1>Hello from my first Google Cloud server</h1>`

You can also paste `http://` and the address into your browser. Use `http`, not `https`.

### Step 8: Log in with SSH through IAP

Port 22 is open only to Google's IAP range (lab 05, step 6). `--tunnel-through-iap` sends your SSH through IAP, which checks who you are first.

```bash
gcloud compute ssh "$VM" --zone="$VM_ZONE" --tunnel-through-iap \
  --command="hostname && systemctl is-active nginx"
```

The first time, `gcloud` makes an SSH key for you. If it asks for a **passphrase**, press Enter twice (no passphrase) or type one you will remember.

**You should see:**

```text
practicals-vm
active
```

You can also log in from the browser: in the console, open **Compute Engine**, then **VM instances**, and click **SSH** next to `practicals-vm`.

### Step 9: Stop and start

A **stopped** server costs nothing for its CPU and memory. Its disk still costs a little (here it is inside the free amount).

```bash
gcloud compute instances stop "$VM" --zone="$VM_ZONE"
gcloud compute instances describe "$VM" --zone="$VM_ZONE" --format="value(status)"
gcloud compute instances start "$VM" --zone="$VM_ZONE"
gcloud compute instances describe "$VM" --zone="$VM_ZONE" \
  --format="value(status, networkInterfaces[0].accessConfigs[0].natIP)"
```

**You should see** `TERMINATED` (Google's word for stopped), then about 30 seconds later `RUNNING` and a public address. Look closely: the address is probably **different** from step 7. A normal (**ephemeral**) address is given back when the server stops. The Optional paid part shows how to keep one.

## Optional paid part: a static IP address

Do this only if you want to. Nothing later in the course depends on it.

**Cost:** a **static** external address costs USD 0.005 an hour while it is attached to a running or stopped server, and USD 0.01 an hour while it is reserved but not attached to anything. Release it in the clean-up, or it keeps costing USD 0.01 an hour (about USD 7 a month) after the server is gone. Prices are on the [network pricing page](https://cloud.google.com/vpc/network-pricing#ipaddress).

1. Keep the server's current address for good. This turns its ephemeral address into a static one, without changing it:

```bash
export VM_IP=$(gcloud compute instances describe "$VM" --zone="$VM_ZONE" \
  --format="value(networkInterfaces[0].accessConfigs[0].natIP)")
gcloud compute addresses create practicals-ip --region="$VM_REGION" --addresses="$VM_IP" \
  --description="gcp-practicals lab 06 optional paid part"
gcloud compute addresses list --filter="name=practicals-ip" --format="table(name, address, status)"
```

**You should see:**

```text
NAME           ADDRESS       STATUS
practicals-ip  34.123.45.67  IN_USE
```

2. Stop and start the server again (step 9). The address stays the same.

3. Release the address when you are done. The lab's clean-up script does this too.

```bash
gcloud compute addresses delete practicals-ip --region="$VM_REGION" --quiet
```

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `The resource 'projects/.../networks/practicals-vpc' was not found` | The lab 05 network is gone | Run steps 1, 3, 5 and 6 of lab 05, then step 3 of this lab |
| `ZONE_RESOURCE_POOL_EXHAUSTED` | `us-central1-a` has no free e2-micro servers right now | Set `export VM_ZONE=us-central1-b` (or `-c`, `-f`) and run step 5 again. Stay in `us-central1` |
| `Quota 'CPUS' exceeded` or `Quota 'IN_USE_ADDRESSES' exceeded` | Free Trial accounts may run only a few servers at once | Delete servers from other labs, then try again |
| `The resource '.../instances/practicals-vm' already exists` | You ran step 5 before | Fine. Go on with step 6 |
| `Not finished yet` in step 6 for more than five minutes | The script failed, or the server cannot reach the internet | Run the serial port command without `\| grep ...` and read the last lines |
| `curl` waits and then fails | The start-up script is still running, or the server has no `practicals-web` tag | Run step 6 first. Then run `gcloud compute instances describe "$VM" --zone="$VM_ZONE" --format="value(tags.items)"` |
| `Error while connecting [4003: 'failed to connect to backend']` | The IAP firewall rule is missing | Run lab 05 step 6 again |
| `Error while connecting [4033: 'not authorized']` | Your account may not use IAP here | Check you are signed in as the project Owner with `gcloud config get account` |

## Check

```bash
bash labs/06-virtual-machine/check.sh
```

**You should see:** `PASS: practicals-vm is a running e2-micro server in us-central1-a with the practicals-web tag`

On a real account, the check also fetches the web page.

## Clean up

This one matters. A forgotten server is the most common surprise bill. The script deletes the server (its disk goes with it), the static address if you made one, and the US subnet.

```bash
bash labs/06-virtual-machine/cleanup.sh
```

**You should see:** `Deleted server practicals-vm, its disk, any static address and the practicals-us subnet`

## New words

- **Virtual machine (VM):** one server that runs on Google's hardware. Google calls it an **instance**.
- **Compute Engine:** Google Cloud's service for virtual machines.
- **Machine type:** the size of a server, like `e2-micro` (2 shared CPUs, 1 GB memory).
- **Image:** the starting disk for a server, like Debian 12.
- **Persistent disk:** the server's disk. `pd-standard` is the cheapest type.
- **Startup script:** a script that runs every time a server starts.
- **Serial port output:** what the server prints to its screen, which you can read from outside.
- **Ephemeral address:** a public address that changes when the server stops.
- **Static address:** a public address you keep until you release it.
- **TERMINATED:** Google's word for a stopped server.

## What you learned

- How to start a server, give it a job at start-up, and reach it from the internet.
- How to log in through IAP, so SSH is never open to the whole internet.
- Free amounts depend on the size, the disk type and the region, so read them closely.

**Try it yourself:** change the page with SSH. Run `gcloud compute ssh "$VM" --zone="$VM_ZONE" --tunnel-through-iap --command="echo '<h1>Edited</h1>' | sudo tee /var/www/html/index.html"`, then refresh the page in your browser.
