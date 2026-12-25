# AWS practicals


Twenty-four small, step-by-step labs that take you from "I have never opened AWS" to building, watching and cleaning up real cloud resources. Labs 01 to 12 are the foundations. Labs 13 to 24 go on to the level of the AWS Certified Solutions Architect – Associate: load balancing and Auto Scaling, relational databases, private and connected networks, DNS and CloudFront, messaging and events, serverless APIs and workflows, Kubernetes on EKS, encryption, multi-account guardrails, backup and disaster recovery, and the Well-Architected review.

You do not need any cloud experience. Every lab tells you exactly what to type, what you should see, what to do when it goes wrong, and how to delete what you made.

## Who this is for

- You are new to cloud, or new to AWS.
- You can copy and paste commands. That is all.
- You want to do things, not watch videos.

## How each lab works

Every lab page has the same parts, in the same order:

1. **What you will build:** one sentence.
2. **Before you start:** a short tick list.
3. **Time and cost:** how long it takes and what it costs.
4. **Steps:** one action per step, with a command to copy and a **You should see** block.
5. **Optional paid part** (only in some labs): a step that costs more than the free tier or a few cents of credits, with its price and every step to do it. Skip it if you like.
6. **If it goes wrong:** the errors beginners really hit, and the fix.
7. **Check:** one command that proves it worked.
8. **Clean up:** delete what you made.
9. **New words** and **What you learned**.

Everything the labs make is named `practicals-...` and tagged `Project=aws-practicals` and `Lab=NN` wherever AWS allows tags. So every clean-up script can find what it made again, even in a new CloudShell session.

## The labs

Do them in order. Each one builds on the one before.

| Lab | What you do | Time | Cost | Optional paid part |
| --- | --- | --- | --- | --- |
| [01 Safe account](labs/01-safe-account.md) | Sign up, turn on MFA, set a USD 5 budget alert | 45 min | USD 0 | None |
| [02 Shell and CLI](labs/02-shell-and-cli.md) | Open CloudShell and run your first commands | 30 min | USD 0 | None |
| [03 Identity](labs/03-identity.md) | Stop using the root user, make safe users and groups | 45 min | USD 0 | None |
| [04 Storage](labs/04-storage.md) | Make a private S3 bucket with versions and a lifecycle rule | 40 min | USD 0 | None |
| [05 Networking](labs/05-networking.md) | Build a VPC with a public and a private subnet | 45 min | USD 0 | None (lab 15 builds a NAT gateway) |
| [06 Virtual machine](labs/06-virtual-machine.md) | Launch a small server and show a web page | 60 min | Free plan credits, about USD 0.02 an hour | None |
| [07 Database](labs/07-database.md) | Make a DynamoDB table, add and read items | 30 min | Free tier | None |
| [08 Serverless](labs/08-serverless.md) | Build a tiny web API with Lambda | 45 min | Free tier | None |
| [09 Containers](labs/09-containers.md) | Build a container image, make an ECR registry, a task definition and an ECS cluster | 45 min | USD 0 | Run it on ECS Fargate: about USD 0.02 an hour |
| [10 Infrastructure as code](labs/10-infrastructure-as-code.md) | Rebuild labs 04 to 06 with Terraform | 60 min | Free plan credits, under USD 1 | None |
| [11 Logs and alarms](labs/11-logs-and-alarms.md) | Read logs, make a dashboard and an alarm that emails you | 45 min | Free tier | None |
| [12 Clean-up and bill](labs/12-cleanup-and-bill.md) | Find anything still running and read your bill | 30 min | USD 0 | Cost Explorer from the shell: USD 0.01 a call |

### Advanced labs

Do labs 01 to 12 first. The advanced labs can then be done in any order, but each says which earlier labs it builds on. Each one makes its own network and names, so you can clean up one without breaking another, and **none of them needs an optional paid part of another lab**.

| Lab | What you do | Time | Cost | Optional paid part |
| --- | --- | --- | --- | --- |
| [13 Load balancing and Auto Scaling](labs/13-load-balancing-and-auto-scaling.md) | Launch template, Auto Scaling group over two AZs, target tracking, self-healing | 60 min | Free plan credits, about USD 0.05 an hour | Application Load Balancer with health checks: about USD 0.03 an hour |
| [14 Relational database](labs/14-relational-database.md) | RDS PostgreSQL `db.t4g.micro` in private subnets, password in Secrets Manager, SQL from CloudShell, a snapshot | 60 min | Free plan credits, about USD 0.03 an hour | Multi-AZ, a forced failover and a read replica: about USD 0.06 an hour |
| [15 Private networking](labs/15-private-networking.md) | Private subnet that reaches S3 through a free gateway endpoint, and nothing else | 50 min | USD 0 | Interface endpoint and NAT gateway: about USD 0.08 an hour |
| [16 Connecting networks](labs/16-connecting-networks.md) | Two VPCs joined by VPC peering, routes and firewalls, a message from one to the other | 50 min | USD 0 | Transit Gateway with two attachments: USD 0.14 an hour |
| [17 DNS and content delivery](labs/17-dns-and-content-delivery.md) | Route 53 private zone with record types and weighted routing, a health check, CloudFront with Origin Access Control on a private bucket | 60 min | Nearly USD 0 | None |
| [18 Messaging, events and streams](labs/18-messaging-events-and-streams.md) | SQS with a dead-letter queue, FIFO, SNS fan-out with a filter, an EventBridge rule | 50 min | USD 0 | Kinesis data stream: about USD 0.02 an hour |
| [19 Serverless API and workflows](labs/19-serverless-api-and-workflows.md) | HTTP API with Lambda, a Step Functions workflow with retry, choice and catch, EventBridge Scheduler | 60 min | USD 0 | None |
| [20 Kubernetes on EKS](labs/20-kubernetes-on-eks.md) | kind on your machine: Deployment, Service, self-healing, Horizontal Pod Autoscaler | 75 min | USD 0 | The same app on EKS with a public load balancer: about USD 0.19 an hour |
| [21 Encryption and secrets](labs/21-encryption-and-secrets.md) | KMS key with rotation and a key policy, S3 SSE-KMS, Secrets Manager, Parameter Store | 45 min | Under USD 0.25 | None |
| [22 Multi-account guardrails](labs/22-multi-account-guardrails.md) | A service control policy that keeps accounts in Singapore and in the organization, checked with Access Analyzer and the policy simulator | 40 min | USD 0 | A real organization with an OU: free, but moves a Free plan account to the Paid plan |
| [23 Shared files, backup and DR](labs/23-shared-files-backup-and-dr.md) | EFS shared by servers in two AZs, DynamoDB PITR and backups, AWS Backup plan and restore, DR strategies with RTO and RPO | 60 min | Free plan credits, about USD 0.04 an hour | None |
| [24 Well-Architected and cost review](labs/24-well-architected-and-cost-review.md) | Cost allocation tags, a project budget, a Well-Architected Tool review, ways to pay less, a capstone design | 90 min | USD 0 | None |

**Optional paid parts.** The core of every lab is free, or costs a few cents that the Free plan credits pay. Anything more is in a section called **Optional paid part**, with its own cost table (real Singapore prices from AWS's pricing pages, checked in December 2026) and every step to do it, so you can do it if you choose. The course makes complete sense if you skip every optional part, and the clean-up scripts delete them too.

## The three money rules

1. **Lab 01 first.** It sets a budget alert, so AWS emails you before you spend money.
2. **Always clean up.** Every lab ends with a clean-up step. Do it the same day. The [clean-up kit](#the-clean-up-kit) deletes everything at once.
3. **Stay in one region.** These labs use `ap-southeast-1` (Singapore). Things you make in another region are easy to forget and keep costing money.

A new AWS account on the Free plan gets USD 100 in credits at once, and up to USD 200 over 6 months. Check the current offer on the [AWS Free Tier page](https://aws.amazon.com/free/) when you sign up, because AWS changes it from time to time.

## The clean-up kit

At the top of the repo:

| Command | What it does |
| --- | --- |
| `make cleanup-plan` (or `bash cleanup-all.sh`) | **Dry run.** Lists everything any lab made in `ap-southeast-1`, found by the `Project=aws-practicals` tag and the `practicals-` name, with a rough hourly or monthly cost for each. Deletes nothing. |
| `make nuke` (or `bash cleanup-all.sh --yes`) | Asks you to type your 12-digit AWS account ID, then runs every lab's `cleanup.sh` from lab 24 back to lab 01, then runs lab 12's `find-leftovers.sh` and prints `PASS` or what is left. It takes 20 to 40 minutes if databases, CloudFront or EKS are still there. |
| `make find-leftovers` | Only the final check. |

The kit keeps your account and the lab 01 budget. Lab 12, step 5 shows how to delete the budget and close the account when you are finished with AWS.

## Where to type the commands

Use **AWS CloudShell**, the terminal inside the AWS console. It already has the AWS CLI and Docker, so you do not install anything for most labs. Lab 02 shows you how to open it, and also how to install the CLI on your own laptop if you prefer.

Some steps start with one of these lines:

```text
# real account only
# needs docker
```

`# real account only` means the step only works on a real AWS account, for example opening the web page of a server you just made, or a service the simulator does not have. `# needs docker` marks steps that need Docker (lab 09, and lab 20's kind cluster). Everything else in these labs is also tested automatically on a simulator (see [Testing](#testing)).

## When you are stuck

1. Read the **If it goes wrong** part of the lab.
2. Read [STUCK.md](stuck.md). It has the fixes for the most common problems (login, permissions, region, billing).
3. Check the words you do not know in [GLOSSARY.md](glossary.md).

## Testing

Every command block in every lab is run automatically on [moto](https://github.com/getmoto/moto), a free AWS simulator, by `tests/run_labs.py`, on every change (see `.github/workflows/ci.yml`). After each lab it runs the lab's `check.sh` and `cleanup.sh`. At the end it makes a few things again and tests the clean-up kit three ways: the dry run, `--yes` with a wrong account ID (must delete nothing), and `--yes` with the right one (must end with `PASS`).

- Steps marked `# needs docker` run where Docker is available, which includes the CI. There, lab 09 builds and runs its image, and lab 20 runs its whole free path on a real kind cluster. If the CI cannot download the images (for example `429 Too Many Requests` from `public.ecr.aws`), it retries, then skips the Docker steps with a visible warning instead of failing.
- Steps marked `# real account only` are skipped, and are **not yet run on a live account** until someone tries them on a real AWS account. The simulator also does not prove that the **You should see** output matches exactly.
- `shellcheck` checks every script, `terraform fmt` the lab 10 files, and `tests/check_links.py` every link between pages.

To run the tests yourself:

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install "moto[server]" awscli
python3 tests/run_labs.py          # or: make test
python3 tests/run_labs.py 13 kit   # only lab 13 and the clean-up kit
```

## What comes next

After these labs you are ready for the AI practicals, which build agents on top of what you learn here.
