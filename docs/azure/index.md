# Azure practicals


Twenty-four step-by-step labs. Labs 01 to 12 take you from "I have never opened Azure" to building, watching and cleaning up real cloud resources. Labs 13 to 24 go on to the designs an Azure solutions architect works with every day (the level of the AZ-305 exam): load balancing, private networks, hub and spoke, messaging, Kubernetes, Key Vault, governance, disaster recovery and cost reviews.

You do not need any cloud experience. Every lab tells you exactly what to type, what you should see, what to do when it goes wrong, and how to delete what you made.

## Who this is for

- You are new to cloud, or new to Azure.
- You can copy and paste commands. That is all.
- You want to do things, not watch videos.

## How each lab works

Every lab page has the same parts, in the same order:

1. **What you will build:** one sentence.
2. **Before you start:** a short tick list.
3. **Time and cost:** how long it takes and what it costs.
4. **Steps:** one action per step, with a command to copy and a **You should see** block.
5. **Optional paid part** (some labs only): extra steps that cost a little money, with their own cost table. Do them only if you want to. See [Free parts and paid parts](#free-parts-and-paid-parts).
6. **If it goes wrong:** the errors beginners really hit, and the fix.
7. **Check:** one command that proves it worked.
8. **Clean up:** delete what you made.
9. **New words** and **What you learned**.

Every lab puts what it makes in its own resource group, `practicals-labNN-rg`, and tags it `Project=azure-practicals` and `Lab=NN`. So each clean-up script can find everything again, even in a new Cloud Shell session.

## The labs

Do labs 01 to 12 in order. Each one builds on the one before.

| Lab | What you do | Time | Cost | Optional paid part |
| --- | --- | --- | --- | --- |
| [01 Safe account](labs/01-safe-account.md) | Sign up, turn on MFA, make a resource group, set a USD 5 budget alert | 45 min | USD 0 | None |
| [02 Shell and CLI](labs/02-shell-and-cli.md) | Open Cloud Shell and run your first `az` commands | 30 min | USD 0 | None |
| [03 Identity](labs/03-identity.md) | Make a read-only user, prove it cannot change things, make a managed identity | 45 min | USD 0 | None |
| [04 Storage](labs/04-storage.md) | Make a private storage account with versions, a lifecycle rule and a 5-minute link | 40 min | USD 0 | None |
| [05 Networking](labs/05-networking.md) | Build a virtual network with two subnets and a firewall | 45 min | USD 0 | None |
| [06 Virtual machine](labs/06-virtual-machine.md) | Start a small Linux server and check its web page from inside | 60 min | Free tier | Open the page from the internet: USD 0.005 an hour for a public IP (about USD 0.01 if done in an hour) |
| [07 Database](labs/07-database.md) | Make a Cosmos DB database, add and read items | 45 min | Free tier | None |
| [08 Serverless](labs/08-serverless.md) | Build a tiny web API with Azure Functions | 45 min | Free tier | None |
| [09 Containers](labs/09-containers.md) | Read a container recipe and run a container on Container Apps | 60 min | USD 0 | Your own image in your own registry: USD 0.1666 a day (about USD 0.17 if deleted the same day) |
| [10 Infrastructure as code](labs/10-infrastructure-as-code.md) | Rebuild labs 04 to 06 with Terraform | 60 min | Free tier | Give the server a public IP: USD 0.005 an hour (about USD 0.01 if done in an hour) |
| [11 Logs and alarms](labs/11-logs-and-alarms.md) | Collect logs, ask them questions, make an alert that emails you | 45 min | USD 0 | None |
| [12 Clean-up and bill](labs/12-cleanup-and-bill.md) | Find anything still running and read your bill | 30 min | USD 0 | None |

### Advanced labs (AZ-305 level)

Do labs 01 to 12 first. After that, labs 13 to 24 can be done in any order: each one's **Before you start** names the earlier labs it needs. Most of them use servers, so do one at a time and run its clean-up before the next.

| Lab | What you do | Time | Cost | Optional paid part |
| --- | --- | --- | --- | --- |
| [13 Load balancing and scale sets](labs/13-load-balancing-and-scale-sets.md) | Two servers in two zones behind a load balancer with a health probe, and autoscale | 75 min | Free tier | A public load balancer: USD 0.005 an hour for its address (about USD 0.01) |
| [14 Managed SQL database](labs/14-managed-sql-database.md) | A free Azure SQL Database behind a firewall; zones, geo-replication, RTO and RPO | 60 min | USD 0 | A geo-replica in Hong Kong: two Basic databases, USD 0.322 a day (about USD 0.02 for an hour) |
| [15 Private networking](labs/15-private-networking.md) | Lock storage to one subnet with a service endpoint; read it with a managed identity | 60 min | Free tier | A: private endpoint and private DNS zone (about USD 0.03). B: NAT gateway, USD 0.05 an hour |
| [16 Hub and spoke](labs/16-hub-and-spoke.md) | Three peered networks, route tables, and why peering is not transitive | 75 min | Free tier | A: Azure Firewall Basic, USD 0.395 an hour (about USD 0.45). B: VPN gateway, USD 0.21 an hour (about USD 0.35) |
| [17 DNS and global delivery](labs/17-dns-and-global-delivery.md) | A static website, DNS records, public and private zones | 45 min | Free tier | A: private DNS zone (about USD 0.02 a day). B: Front Door Standard, about USD 0.05 an hour |
| [18 Messaging and events](labs/18-messaging-and-events.md) | Service Bus queue with dead-lettering, topic with a filter, Event Grid to a queue | 60 min | Free tier | Event Hubs Basic: USD 0.015 an hour (about USD 0.02) |
| [19 Serverless deep dive](labs/19-serverless-deep-dive.md) | Queue-triggered function, Durable Functions, a Logic App, a Container Apps job with a KEDA rule | 90 min | Free tier | None |
| [20 Kubernetes](labs/20-kubernetes.md) | kind on your laptop: Deployment, Service, self-healing, HPA | 75 min | USD 0 | The same app on AKS with one node: about USD 0.10 for an hour |
| [21 Key Vault and encryption](labs/21-key-vault-and-encryption.md) | Secrets and keys with RBAC, a server that reads one secret, a customer-managed key on storage | 60 min | Free tier | None |
| [22 Governance at scale](labs/22-governance-at-scale.md) | A management group, policies that refuse bad resources, a custom role, a lock | 60 min | USD 0 | None |
| [23 Backup and disaster recovery](labs/23-backup-and-disaster-recovery.md) | A backup vault, RA-GRS storage, RTO and RPO, DR patterns and Site Recovery | 60 min | Free tier | Back up and restore a file share: USD 3 a month for the protected account (a small part of it if stopped the same day) |
| [24 Well-Architected and cost review](labs/24-well-architected-and-cost-review.md) | Advisor, cost by service and by lab, reservations and savings plans, a design review and a capstone | 90 min | USD 0 | None |

**USD 0** means always free. **Free tier** means a new account's 12-month free amounts (or a free tier like Cosmos DB's) cover it; each lab's **Time and cost** box gives the price without them.

## Free parts and paid parts

The whole course works without spending money on a new Azure free account. Every step outside an **Optional paid part** is covered by Azure's always-free amounts or by a new account's 12-month free amounts.

A few steps cost a little money even on a new free account, because no free amount covers them. Those steps are in a section called **Optional paid part** at the end of the lab's steps. Each one has:

- its own cost table, with Microsoft's price for Southeast Asia (Singapore), checked in December 2026;
- the complete steps, so you can do it if you choose;
- a way to stop paying straight away.

Labs 13 to 24 lean more on the 12-month free amounts (servers, disks, the load balancer, Service Bus). After your first 12 months, their main steps cost a few US cents an hour; each lab's **Time and cost** box gives the price without the free amounts.

You choose. If you skip every optional paid part, every later lab still works, because no lab needs anything an optional part made. If you do one, the free USD 200 credit pays for it while you have the credit, and your card after that.

## The three money rules

1. **Lab 01 first.** It sets a budget alert, so Azure emails you before you spend money.
2. **Always clean up.** Every lab ends with a clean-up step. Do it the same day.
3. **Stay in one region.** Azure asks for a region every time you make something. These labs always use `southeastasia` (Singapore). Things you make in another region are easy to forget and keep costing money.

A new Azure free account gets a USD 200 credit to use in the first 30 days, plus free monthly amounts of some popular services for 12 months. After 30 days you must move to pay-as-you-go to keep going. Check the current offer on the [Azure free account page](https://azure.microsoft.com/en-us/pricing/purchase-options/azure-account) when you sign up, because Microsoft changes it from time to time.

## Where to type the commands

Use **Azure Cloud Shell**, the terminal inside the Azure portal. It already has the Azure CLI, Git, Python and Terraform, so you do not install anything for most labs. Lab 02 shows you how to open it, and also how to install the CLI on your own laptop if you prefer.

Some steps start with one of these lines:

```text
# real account only
# needs docker
# needs func
# needs sqlcmd
# needs kind
```

`# real account only` means the step only makes sense on a real Azure account, for example opening the web page of a server you just made, or calling a service with a Python script (such steps may also install a Python library first). `# needs docker` steps are for a laptop with Docker, because Cloud Shell cannot run containers. `# needs func` steps need Azure Functions Core Tools. `# needs sqlcmd` steps need the `sqlcmd` tool, which Cloud Shell has. `# needs kind` steps are for lab 20, on a laptop with Docker and kind. See [Testing](#testing) for what is checked automatically.

## Clean up everything at once

Each lab has its own clean-up script. The **clean-up kit** at the top of the repo finds and deletes everything all the labs made, in one go. Use it when you finish the course, when you get a budget alert, or when you are not sure what is still running.

### Step 1: See what is there (deletes nothing)

```bash
cd ~/azure-practicals
make cleanup-plan
```

`make cleanup-plan` runs `bash cleanup-all.sh`, which is a **dry run**: it only looks. If `make` is missing, run `bash cleanup-all.sh` instead.

**You should see** every resource group named `practicals-*` or tagged `Project=azure-practicals`, each thing inside it with a rough monthly cost, then any tagged things in other groups, the lab 03 reader user, lab 22's items above resource groups (custom role, management group, policy assignments, locks), the lab 01 budget, any deleted key vaults Azure still keeps (lab 21), and at the end:

```text
Nothing was deleted. To delete all of the above, run: make nuke   (or: bash cleanup-all.sh --yes)
```

### Step 2: Delete it all

```bash
# real account only
make nuke
```

`make nuke` runs `bash cleanup-all.sh --yes`. It shows the same list, then:

1. asks you to **type your subscription ID** (it is shown at the top of the list). If you type anything else, it stops and deletes nothing;
2. removes locks (lab 22) and empties backup vaults (lab 23), because Azure will not delete a locked group or a vault that holds backups; then deletes the resource groups (all at once, in the background), any tagged things in other groups, the lab 03 reader user, and lab 22's custom role, policy assignments and management group (your subscription moves back to the Tenant Root Group); then waits until the groups are gone. This can take 5 to 25 minutes (a VPN gateway from lab 16 is the slowest);
3. asks you separately about the lab 01 budget. Keep it (press Enter) if you go on to the AI practicals. Type `yes` to delete it;
4. runs lab 12's leftover finder.

**You should see**, at the end: `PASS: nothing from the practicals is left.` If you see `LEFT:` lines instead, wait a few minutes and run `make nuke` again. If something is still listed after that, read [STUCK.md](stuck.md), part 6.

## When you are stuck

1. Read the **If it goes wrong** part of the lab.
2. Read [STUCK.md](stuck.md). It has the fixes for the most common problems (sign-in, permissions, region, lost variables, billing).
3. Check the words you do not know in [GLOSSARY.md](glossary.md).

## Testing

There is no free simulator for most Azure services, so the tests check what can be checked without an account. On every change, `tests/run_labs.py` (see `.github/workflows/ci.yml`):

- runs `bash -n` on every command block and every script, and `shellcheck` on every script, including `cleanup-all.sh`;
- runs every lab's command blocks, in order, in one shell where `az` is a small function that sends each command line to the **real Azure CLI with no login**. The CLI reads the whole command line before it asks for a login, so a wrong command name, a wrong or missing argument, or a value that is not allowed makes the test fail. The function then prints a stand-in value so the next steps can run. The same is done for every `check.sh`, `cleanup.sh` and `find-leftovers.sh`, and for the clean-up kit: its dry run, its delete run with the right subscription ID typed in, and its delete run with a wrong ID, which must stop with `Nothing was deleted`;
- runs `terraform init`, `validate` and `fmt -check` on the `terraform/` folder, compiles the lab Python files, calls the lab 08 and lab 19 functions directly, builds and runs the lab 09 container where Docker works, and checks every link between pages;
- parses every JSON file under `labs/` (the ARM templates for the firewall, Front Door and the Logic App, the policy, role and cost-query files), and checks that the lab 20 Kubernetes manifests parse and fit together (labels, selectors, the autoscaler's target). Where kind and Docker work (in GitHub Actions), the manifests are also sent to a throw-away kind cluster with `kubectl apply --dry-run=server`.

What this does **not** prove: that Azure accepts the values (names, sizes, quotas), that the ARM templates deploy, that resources really come up, or that the **You should see** output matches exactly. Every step is **not yet run on a live account** until someone tries the labs on a real Azure subscription. Steps marked `# real account only` are only syntax-checked.

To run the tests yourself:

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install azure-cli azure-functions azure-functions-durable
az extension add --name resource-graph --yes
az extension add --name log-analytics --yes
python3 tests/run_labs.py
```

## What comes next

After these labs you are ready for the AI practicals, which build agents on top of what you learn here.
