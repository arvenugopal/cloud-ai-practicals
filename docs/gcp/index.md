# Google Cloud practicals


Twenty-four small, step-by-step labs that take you from "I have never opened Google Cloud" to building, watching and cleaning up real cloud resources. Labs 01 to 12 are the foundations. Labs 13 to 24 go on to the level of the Google Cloud Professional Cloud Architect: load balancing, managed databases, private and hybrid networks, events, serverless, Kubernetes, encryption, guardrails, disaster recovery and cost.

You do not need any cloud experience. Every lab tells you exactly what to type, what you should see, what to do when it goes wrong, and how to delete what you made.

## Who this is for

- You are new to cloud, or new to Google Cloud.
- You can copy and paste commands. That is all.
- You want to do things, not watch videos.

## How each lab works

Every lab page has the same parts, in the same order:

1. **What you will build:** one sentence.
2. **Before you start:** a short tick list.
3. **Time and cost:** how long it takes and what it costs.
4. **Steps:** one action per step, with a command to copy and a **You should see** block.
5. **Optional paid part** (only in some labs): a step that costs money, with its price and every step to do it. Skip it if you like.
6. **If it goes wrong:** the errors beginners really hit, and the fix.
7. **Check:** one command that proves it worked.
8. **Clean up:** delete what you made.
9. **New words** and **What you learned**.

Everything the labs make is named `practicals-...`, and has the labels `course=gcp-practicals` and `lab=NN` wherever Google Cloud allows labels. So every clean-up script can find what it made again, even in a new Cloud Shell session.

## The labs

Do them in order. Each one builds on the one before.

| Lab | What you do | Time | Cost |
| --- | --- | --- | --- |
| [01 Safe account](labs/01-safe-account.md) | Start the Free Trial, turn on 2-Step Verification, make a project, set a USD 5 budget alert | 45 min | USD 0 |
| [02 Shell and CLI](labs/02-shell-and-cli.md) | Open Cloud Shell, set your project and region, switch on services, run your first `gcloud` commands | 30 min | USD 0 |
| [03 Identity](labs/03-identity.md) | Make a service account with one narrow role and prove it is stopped. Part A (optional, needs a second Google account): give a person read-only access | 45 min | USD 0 |
| [04 Storage](labs/04-storage.md) | Make a private bucket with versions and a lifecycle rule, and get an old version back | 40 min | Under USD 0.01 |
| [05 Networking](labs/05-networking.md) | Build your own network with two subnets, tight firewall rules and Private Google Access | 45 min | USD 0. **Optional paid part:** Cloud NAT |
| [06 Virtual machine](labs/06-virtual-machine.md) | Start an always-free `e2-micro` server that shows a web page, log in through IAP | 60 min | About USD 0.01. **Optional paid part:** static IP address |
| [07 Database](labs/07-database.md) | Make a Firestore database, add, read, query, change and delete records with Python | 45 min | Free tier |
| [08 Serverless](labs/08-serverless.md) | Run a Python function in Cloud Shell, then put it on the internet with Cloud Run functions | 45 min | Free tier. **Optional paid part:** no cold starts |
| [09 Containers](labs/09-containers.md) | Build a container image, store it in Artifact Registry, run it on Cloud Run, ship version 2 | 60 min | Free tier |
| [10 Infrastructure as code](labs/10-infrastructure-as-code.md) | Rebuild labs 04 to 06 with Terraform | 60 min | About USD 0.01 |
| [11 Logs and alarms](labs/11-logs-and-alarms.md) | Write and search logs, count errors, get an alert email, make a dashboard | 45 min | Free tier |
| [12 Clean-up and bill](labs/12-cleanup-and-bill.md) | Find anything still running, read your bill, shut the project down | 30 min | USD 0 |

### Advanced labs

Do labs 01 to 12 first. The advanced labs can then be done in any order, but each says which earlier labs it builds on. Every advanced lab makes its own network and names, so you can clean up one without breaking another.

| Lab | What you do | Time | Cost |
| --- | --- | --- | --- |
| [13 Load balancing and autoscaling](labs/13-load-balancing.md) | Instance template, regional managed instance group over three zones, health check, autohealing and autoscaling | 60 min | About USD 0.03 to 0.05. **Optional paid part:** global external Application Load Balancer |
| [14 Managed SQL database](labs/14-managed-sql.md) | PostgreSQL in a container: tables, transactions, backup and restore. What Cloud SQL adds | 45 min | USD 0. **Optional paid part:** Cloud SQL for PostgreSQL with private IP, backups, PITR and HA |
| [15 Private networking](labs/15-private-networking.md) | Two private networks joined by VPC peering, Private Google Access on and off, Private Service Connect explained | 50 min | About USD 0.02. **Optional paid part:** Cloud NAT and a Private Service Connect endpoint |
| [16 Hybrid and shared networks](labs/16-hybrid-networking.md) | A network firewall policy on two networks, effective firewalls, Shared VPC (needs an organisation, optional) | 40 min | USD 0. **Optional paid part:** HA VPN with BGP |
| [17 DNS and CDN](labs/17-dns-and-cdn.md) | A private DNS zone with records, tested from a private server. Public zones explained | 40 min | About USD 0.01. **Optional paid part:** Cloud CDN on a bucket behind a load balancer |
| [18 Messaging and events](labs/18-messaging-and-events.md) | Pub/Sub topic, pull, dead-letter and push subscriptions, Eventarc from Cloud Storage to Cloud Run | 60 min | Free tier |
| [19 Serverless deep dive](labs/19-serverless-deep-dive.md) | Cloud Run revisions, tags, canary and rollback, a Cloud Run job, a function, Workflows and Cloud Scheduler | 75 min | Free tier |
| [20 Kubernetes](labs/20-kubernetes.md) | kind in Cloud Shell: Deployment, Service, rolling update, rollback, Horizontal Pod Autoscaler | 60 min | USD 0. **Optional paid part:** GKE Autopilot with a public address and a Gateway |
| [21 Encryption and secrets](labs/21-encryption-and-secrets.md) | Cloud KMS key, CMEK on a bucket, disable and rotate, Secret Manager versions and access | 45 min | Under USD 0.01 |
| [22 Organisation guardrails](labs/22-organisation-guardrails.md) | Resource hierarchy, organisation policies, an IAM condition with a name prefix and an end time. Folders and a location policy (needs an organisation, optional) | 40 min | USD 0 |
| [23 Backup and disaster recovery](labs/23-backup-and-dr.md) | Snapshot schedule and restore in another zone, dual-region bucket with versions, Firestore PITR, export and backups, RTO, RPO and DR patterns | 50 min | About USD 0.01 |
| [24 Architecture review and cost](labs/24-architecture-and-cost.md) | BigQuery dry run and query, Well-Architected Framework review, recommendations, budgets, committed use explained, capstone design | 90 min | USD 0 |

**Optional paid parts.** The core of every lab is always free, or costs a few cents that the Free Trial credit pays. Anything that costs more is in a section called **Optional paid part**, with its own cost line (real prices for the region it uses) and the full steps, so you can do it if you choose. The course makes complete sense if you skip every optional part, and the clean-up scripts delete them too.

## The three money rules

1. **Lab 01 first.** It sets a budget alert, so Google emails you before you spend money.
2. **Always clean up.** Every lab ends with a clean-up step. Do it the same day. The [clean-up kit](#the-clean-up-kit) deletes everything at once.
3. **Stay in one region.** These labs use `asia-southeast1` (Singapore). Lab 06 and lab 10 use `us-central1` (Iowa) for the server only, because the always-free `e2-micro` server is free only in three US regions. Lab 23's dual-region bucket adds Taiwan, and lab 24's BigQuery dataset is in `US`, next to the public data it reads.

A new Google Cloud account gets the **Free Trial**: USD 300 of credit to spend in 90 days, plus 20+ always-free products up to monthly limits. A Free Trial account does not charge your card: when the 90 days pass or the credit runs out, Google stops your resources unless you upgrade. Check the current offer on the [free features page](https://cloud.google.com/free/docs/free-cloud-features) when you sign up, because Google changes it from time to time.

## The clean-up kit

At the top of the repo:

| Command | What it does |
| --- | --- |
| `make cleanup-plan` (or `bash cleanup-all.sh`) | **Dry run.** Lists everything any lab made, found by the `course=gcp-practicals` label and the `practicals-` name, with a rough hourly or monthly cost for each. Deletes nothing. |
| `make nuke` (or `bash cleanup-all.sh --yes`) | Asks you to type your project ID, then runs every lab's `cleanup.sh` from the last lab back to lab 01, then runs lab 12's `find-leftovers.sh` and prints `PASS` or what is left. |
| `make find-leftovers` | Only the final check. |

The kit keeps your project and the lab 01 budget. The cleanest clean-up of all is to shut down the whole project: lab 12, step 6 shows how.

## Where to type the commands

Use **Cloud Shell**, the terminal inside the Google Cloud console. It already has `gcloud`, Git, Python, Docker and Terraform, and it keeps your home folder between sessions, so you do not install anything. Lab 02 shows you how to open it, and also how to install the CLI on your own laptop if you prefer.

Some steps start with one of these lines:

```text
# real account only
# needs docker
# needs kind
```

`# real account only` means the step only makes sense on a real Google Cloud account, for example opening the web page of a server you just made. `# needs docker` marks steps that need Docker (labs 09, 14 and 20). Cloud Shell has it. `# needs kind` marks lab 20's steps on a local Kubernetes cluster, which lab 20 shows how to make. See [Testing](#testing) for what is checked automatically.

## When you are stuck

1. Read the **If it goes wrong** part of the lab.
2. Read [STUCK.md](stuck.md). It has the fixes for the most common problems (sign-in, project, permissions, services, region, lost variables, billing).
3. Check the words you do not know in [GLOSSARY.md](glossary.md).

## Testing

There is no free simulator for most Google Cloud services, so the tests check what can be checked without an account. On every change, `tests/run_labs.py` (see `.github/workflows/ci.yml`):

- runs `bash -n` on every command block and every script, and `shellcheck` on every script;
- runs every lab's command blocks, in order, in one shell where `gcloud` is a small function that sends each command line to the **real gcloud CLI with no login and no network**. `bq` (lab 24) is checked the same way, and `kubectl` (lab 20) runs for real against a kind cluster where Docker and kind work (as in CI), and is argument-checked with no cluster everywhere else. `gcloud` reads the whole command line before it needs a login, and stops with exit code 2 when the command line itself is wrong: an unknown command, an unknown flag, or a value that is not allowed. That fails the test. The function then prints a stand-in value so the next steps can run. The same is done for every `check.sh`, `cleanup.sh`, `find-leftovers.sh` and `cleanup-all.sh` (dry run and `--yes`). `gcloud beta` lines are checked where the beta component is installed;
- runs `terraform init`, `validate` and `fmt -check` on the `terraform/` folder, compiles every Python file, runs the lab 07 program against a small in-memory stand-in for Firestore, calls the lab 08, 18 and 19 functions directly and through `functions-framework` with `curl`, builds and runs the lab 09 container and the lab 14 PostgreSQL container where Docker works, runs lab 20's free path on a real kind cluster where kind works, checks every YAML and JSON file (Kubernetes manifests, the workflow, the policy files), and checks every link between pages.

What this does **not** prove: that Google Cloud accepts the values (names, sizes, quotas), that resources really come up, or that the **You should see** output matches exactly. Prices were read from Google's pricing pages and SKU list in December 2026; they change, so each cost line links to its source. Every step is **not yet run on a live account** until someone tries the labs on a real Google Cloud project. Steps marked `# real account only` are only syntax-checked.

To run the tests yourself (you need the [gcloud CLI](https://cloud.google.com/sdk/docs/install), Terraform 1.5 or newer, and shellcheck; `kubectl`, Docker and kind are used when they are there):

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install functions-framework google-cloud-firestore pyyaml
python3 tests/run_labs.py
```

The tests never sign in: they use an empty gcloud profile and block the network for `gcloud`.

## What comes next

After these labs you are ready for the AI practicals, which build agents on top of what you learn here.
