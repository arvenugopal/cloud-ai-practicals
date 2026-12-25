# Time and cost of every lab

Every lab runs free first. Anything that costs money is an **Optional paid part**, with its price and every step, so you choose. Prices were checked in December 2026; check the provider's pricing page before you run a paid part.

## [Lab 01: Safe account](aws/labs/01-safe-account.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0 |

## [Lab 02: Shell and CLI](aws/labs/02-shell-and-cli.md)

| Time | Cost |
| --- | --- |
| 30 minutes | USD 0. CloudShell is free. |

## [Lab 03: Identity](aws/labs/03-identity.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. IAM and IAM Identity Center are free. |

## [Lab 04: Storage](aws/labs/04-storage.md)

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0. A few small files are well inside the free credits. |

## [Lab 05: Networking](aws/labs/05-networking.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. VPCs, subnets, route tables, internet gateways and security groups are free. |

## [Lab 06: Virtual machine](aws/labs/06-virtual-machine.md)

| Time | Cost |
| --- | --- |
| 60 minutes | Free tier. A `t3.micro` server is covered by the Free plan credits. If you forget to delete it, it costs about USD 0.013 an hour, about USD 10 a month. |

## [Lab 07: Database](aws/labs/07-database.md)

| Time | Cost |
| --- | --- |
| 30 minutes | Free tier. DynamoDB's always-free tier includes 25 GB of storage and 25 read and 25 write capacity units. This table uses 5 of each. |

## [Lab 08: Serverless](aws/labs/08-serverless.md)

| Time | Cost |
| --- | --- |
| 45 minutes | Free tier. Lambda's always-free tier includes 1 million requests a month. |

## [Lab 09: Containers](aws/labs/09-containers.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. Building and running the image in CloudShell is free. An empty ECR registry, a task definition, an ECS cluster, a role and a log group cost nothing. |
| **Optional paid part** (Fargate) | About USD 0.02 an hour while the task runs, plus under USD 0.01 a month for the image in ECR. Details and every step are in [Optional paid part](aws/labs/09-containers.md#optional-paid-part-run-it-on-fargate). |

## [Lab 10: Infrastructure as code](aws/labs/10-infrastructure-as-code.md)

| Time | Cost |
| --- | --- |
| 60 minutes | Under USD 1. Only the `t3.micro` server costs anything, and it is covered by the Free plan credits. Destroy everything the same day. |

## [Lab 11: Logs and alarms](aws/labs/11-logs-and-alarms.md)

| Time | Cost |
| --- | --- |
| 45 minutes | Free tier. CloudWatch's free tier includes 5 GB of logs, 10 custom metrics, 10 alarms and 3 dashboards. SNS email is free for the first 1,000 emails. |

## [Lab 12: Clean-up and bill](aws/labs/12-cleanup-and-bill.md)

| Time | Cost |
| --- | --- |
| 30 minutes | USD 0. |
| **Optional paid part** (Cost Explorer from the shell) | USD 0.01 for one call. |

## [Lab 13: Load balancing and Auto Scaling](aws/labs/13-load-balancing-and-auto-scaling.md)

| Time | Cost |
| --- | --- |
| 60 minutes | About USD 0.05 an hour while two servers run, taken from your Free plan credits: each `t3.micro` costs USD 0.0132 an hour and its public IPv4 address USD 0.005 an hour, in Singapore. The launch template, the Auto Scaling group and the scaling policy are free. Delete everything the same day. |
| **Optional paid part** (load balancer) | About USD 0.03 an hour more: USD 0.0252 an hour for the load balancer, plus USD 0.008 for each load balancer capacity unit (LCU) hour. A few test visits use far less than one LCU. |

## [Lab 14: Relational database](aws/labs/14-relational-database.md)

| Time | Cost |
| --- | --- |
| 60 minutes (the database takes about 10 minutes to start) | About USD 0.03 an hour, taken from your Free plan credits: the `db.t4g.micro` database costs USD 0.025 an hour single-AZ in Singapore, its 20 GB gp3 disk USD 0.138 per GB a month (about USD 0.004 an hour), and its Secrets Manager password USD 0.40 a month (under USD 0.001 an hour). A snapshot up to the size of the disk is free. Accounts that joined the Free Tier before 15 July 2025 get 750 free hours a month of this size instead. Delete it the same day. |
| **Optional paid part** (Multi-AZ and read replica) | About USD 0.06 an hour more while both run. |

## [Lab 15: Private networking](aws/labs/15-private-networking.md)

| Time | Cost |
| --- | --- |
| 50 minutes | USD 0. VPCs, subnets, route tables, internet gateways and **S3 gateway endpoints** are free. The bucket holds one tiny file. The CloudShell VPC environment is free. |
| **Optional paid part** (interface endpoint and NAT gateway) | About USD 0.08 an hour while both exist: the interface endpoint USD 0.013 an hour, the NAT gateway USD 0.059 an hour, and its public IPv4 address USD 0.005 an hour, in Singapore. Plus USD 0.01 (endpoint) and USD 0.059 (NAT) per GB of data, which is far less than one cent here. |

## [Lab 16: Connecting networks](aws/labs/16-connecting-networks.md)

| Time | Cost |
| --- | --- |
| 50 minutes | USD 0. VPCs, subnets, route tables, security groups and VPC peering connections are free. Data sent over a peering connection costs USD 0.01 per GB in each direction between AZs; this lab sends a few KB. CloudShell VPC environments are free. |
| **Optional paid part** (Transit Gateway) | USD 0.07 an hour for each VPC attachment in Singapore, so USD 0.14 an hour for two, plus USD 0.02 per GB of data. |

## [Lab 17: DNS and content delivery](aws/labs/17-dns-and-content-delivery.md)

| Time | Cost |
| --- | --- |
| 60 minutes (CloudFront takes 5 to 15 minutes to deploy and to delete) | Nearly USD 0. A hosted zone costs USD 0.50 a month, but Route 53 does not charge for a zone you delete within 12 hours of making it. The first 50 health checks of AWS endpoints are free. CloudFront's always-free tier includes 1 TB of data out and 10 million requests a month. The bucket holds one small file. |

## [Lab 18: Messaging, events and streams](aws/labs/18-messaging-events-and-streams.md)

| Time | Cost |
| --- | --- |
| 50 minutes | USD 0. Always free every month: 1 million SQS requests, 1 million SNS publishes (and 1 million deliveries to SQS), and EventBridge events from AWS services. Custom events cost USD 1 per million; this lab sends a handful. Queues, topics and rules cost nothing while idle. |
| **Optional paid part** (Kinesis Data Streams) | One provisioned shard: USD 0.0184 an hour in Singapore, plus USD 0.0195 per million records put. About USD 0.02 if you delete it within an hour. |

## [Lab 19: Serverless API and workflows](aws/labs/19-serverless-api-and-workflows.md)

| Time | Cost |
| --- | --- |
| 60 minutes | USD 0. Always free every month: 1 million Lambda requests, 4,000 Step Functions state transitions and 14 million EventBridge Scheduler invocations. HTTP APIs cost USD 1.25 per million requests in Singapore; this lab makes about 20, far less than one cent. Nothing costs money while idle. |

## [Lab 20: Kubernetes on EKS](aws/labs/20-kubernetes-on-eks.md)

| Time | Cost |
| --- | --- |
| 75 minutes | USD 0. kind runs on your own machine. Nothing is made in AWS. |
| **Optional paid part** (EKS) | About USD 0.19 an hour in Singapore: EKS control plane USD 0.10 an hour, one `t3.medium` node USD 0.0528 an hour, its public IPv4 address USD 0.005 an hour, its 20 GB gp3 disk about USD 0.003 an hour, and the load balancer for the public Service USD 0.028 an hour. Making the cluster takes about 20 minutes. Delete it the same day. |

## [Lab 21: Encryption and secrets](aws/labs/21-encryption-and-secrets.md)

| Time | Cost |
| --- | --- |
| 45 minutes | Under USD 0.25. The key costs USD 1 a month, counted by the hour, until it is deleted; the clean-up schedules it for deletion after 7 days, the shortest wait AWS allows. The first 20,000 KMS requests a month are free. A secret costs USD 0.40 a month, counted by the hour, and new secrets get a 30-day free trial. Standard Parameter Store parameters are free. |

## [Lab 22: Multi-account guardrails](aws/labs/22-multi-account-guardrails.md)

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0. IAM Access Analyzer's policy checks and the IAM policy simulator are free. |
| **Optional part** (a real organization) | USD 0: AWS Organizations, OUs and SCPs are free. But **creating or joining an organization moves an account on the Free plan to the Paid plan** at once, and that cannot be undone. Your credits still apply, but AWS no longer stops usage for you when they run out. Read [Choosing a plan](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html) first. |

## [Lab 23: Shared files, backup and disaster recovery](aws/labs/23-shared-files-backup-and-dr.md)

| Time | Cost |
| --- | --- |
| 60 minutes | About USD 0.04 an hour while the two servers run, taken from your Free plan credits (each `t3.micro` USD 0.0132 an hour plus USD 0.005 for its public IPv4 address). EFS Standard storage costs USD 0.36 per GB a month and the file here is a few bytes. DynamoDB backups cost USD 0.114 per GB a month, PITR USD 0.228 per GB a month and restores USD 0.171 per GB: for this tiny table, far less than one cent. |

## [Lab 24: Well-Architected and cost review](aws/labs/24-well-architected-and-cost-review.md)

| Time | Cost |
| --- | --- |
| 90 minutes (half of it is the design exercise, on paper) | USD 0. Cost allocation tags, budgets without actions, the Well-Architected Tool and Compute Optimizer's standard recommendations are free. The S3 bucket holds nothing. |

## [Lab 01: Safe account](gcp/labs/01-safe-account.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. Projects, budgets and Cloud Shell are free. |

## [Lab 02: Shell and CLI](gcp/labs/02-shell-and-cli.md)

| Time | Cost |
| --- | --- |
| 30 minutes | USD 0. Cloud Shell is free, and switching on a service costs nothing. |

## [Lab 03: Identity](gcp/labs/03-identity.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. IAM and service accounts are free. |

## [Lab 04: Storage](gcp/labs/04-storage.md)

| Time | Cost |
| --- | --- |
| 40 minutes | Less than USD 0.01. A few small files for one day cost a tiny fraction of a cent. The always-free Cloud Storage amount covers only US regions, so this small use comes from your trial credit. |

## [Lab 05: Networking](gcp/labs/05-networking.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. Networks, subnets, firewall rules, routes and Private Google Access are free. The **Optional paid part** (Cloud NAT) has its own cost line. |

## [Lab 06: Virtual machine](gcp/labs/06-virtual-machine.md)

| Time | Cost |
| --- | --- |
| 60 minutes | About USD 0.01. One `e2-micro` server and up to 30 GB of standard disk are always free each month, but only in `us-west1`, `us-central1` and `us-east1`. That is why this lab uses `us-central1` (Iowa), not Singapore. The server's public address costs USD 0.005 an hour after the first free hour each month, taken from your trial credit. Left on for a whole month, the address would cost about USD 3.60. Delete it the same day. |

## [Lab 07: Database](gcp/labs/07-database.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. Firestore is always free up to 1 GiB stored, 50,000 reads, 20,000 writes and 20,000 deletes a day per project. This lab uses about 20 of each. |

## [Lab 08: Serverless](gcp/labs/08-serverless.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. Cloud Run is always free up to 2 million requests, 180,000 vCPU-seconds and 360,000 GB-seconds a month. Building uses Cloud Build (2,500 free build-minutes a month) and stores the result in Artifact Registry (0.5 GB free). This lab uses a tiny part of each. The **Optional paid part** has its own cost line. |

## [Lab 09: Containers](gcp/labs/09-containers.md)

| Time | Cost |
| --- | --- |
| 60 minutes | USD 0. The image is about 25 MB, inside the 0.5 GB of Artifact Registry storage that is always free. Two builds use about two of the 2,500 free Cloud Build minutes a month, and Cloud Run is always free up to 2 million requests a month. |

## [Lab 10: Infrastructure as code](gcp/labs/10-infrastructure-as-code.md)

| Time | Cost |
| --- | --- |
| 60 minutes | About USD 0.01, the same as lab 06: the `e2-micro` server and its standard disk are always free in `us-central1`, and its public address costs USD 0.005 an hour after the first free hour each month. The network is free, and the bucket holds no files. Destroy everything the same day. |

## [Lab 11: Logs and alarms](gcp/labs/11-logs-and-alarms.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. The first 50 GiB of logs a month are always free, and this lab writes a few kilobytes. Log-based metrics, email notifications and dashboards are free at this size. Google has said it will start charging for alert policies no sooner than 1 September 2027 (USD 0.35 a month for each metric in a policy), so delete the policy in the clean-up. |

## [Lab 12: Clean-up and bill](gcp/labs/12-cleanup-and-bill.md)

| Time | Cost |
| --- | --- |
| 30 minutes | USD 0. Cloud Asset Inventory searches, Billing reports and deleting things are free. |

## [Lab 13: Load balancing and autoscaling](gcp/labs/13-load-balancing.md)

| Time | Cost |
| --- | --- |
| 60 minutes | About USD 0.03 to 0.05, paid from the Free Trial credit. Each `e2-micro` server in Singapore costs about USD 0.01 an hour with its 10 GB standard disk, and the group runs 2 to 4 of them for under an hour. The network, firewall rules, health check, template and autoscaler are free. The **Optional paid part** (the load balancer) has its own cost line. |

## [Lab 14: Managed SQL database](gcp/labs/14-managed-sql.md)

| Time | Cost |
| --- | --- |
| 45 minutes (plus 30 for the Optional paid part) | USD 0. PostgreSQL runs in a container in Cloud Shell. The **Optional paid part** (Cloud SQL) has its own cost line. |

## [Lab 15: Private networking](gcp/labs/15-private-networking.md)

| Time | Cost |
| --- | --- |
| 50 minutes | About USD 0.02, paid from the Free Trial credit: two `e2-micro` servers in Singapore at about USD 0.01 an hour each with their disks. Networks, subnets, firewall rules, peering and Private Google Access are free, and traffic inside one zone is free. The **Optional paid part** has its own cost line. |

## [Lab 16: Hybrid and shared networks](gcp/labs/16-hybrid-networking.md)

| Time | Cost |
| --- | --- |
| 40 minutes (plus 40 for the Optional paid part) | USD 0. Networks, subnets and firewall policies with rules on addresses, protocols and ports (the **Cloud NGFW Essentials** tier) are free. Shared VPC itself is free. The **Optional paid part** (HA VPN) has its own cost line. |

## [Lab 17: DNS and CDN](gcp/labs/17-dns-and-cdn.md)

| Time | Cost |
| --- | --- |
| 40 minutes | About USD 0.01. A DNS zone costs USD 0.20 a month, counted by the hour (USD 0.000274 an hour), and DNS questions cost USD 0.40 per million. The test server is an `e2-micro` in Singapore at about USD 0.01 an hour. Cloud DNS has no free tier, but this is paid from the Free Trial credit. The **Optional paid part** (Cloud CDN) has its own cost line. |

## [Lab 18: Messaging and events](gcp/labs/18-messaging-and-events.md)

| Time | Cost |
| --- | --- |
| 60 minutes | USD 0. Pub/Sub's first 10 GiB of messages a month are free. Eventarc does not charge for events from Google sources like Cloud Storage, and its first 50,000 chargeable events a month are free. Cloud Run, Cloud Build and Artifact Registry stay inside their free tiers, as in lab 08. |

## [Lab 19: Serverless deep dive](gcp/labs/19-serverless-deep-dive.md)

| Time | Cost |
| --- | --- |
| 75 minutes | USD 0. Cloud Run, Cloud Build and Artifact Registry stay inside their free tiers, as in labs 08 and 09. Workflows' first 5,000 steps a month are free (this lab uses about 20). Cloud Scheduler's first 3 jobs per billing account are free. |

## [Lab 20: Kubernetes](gcp/labs/20-kubernetes.md)

| Time | Cost |
| --- | --- |
| 60 minutes (plus 45 for the Optional paid part) | USD 0. kind runs a whole Kubernetes cluster inside Docker in Cloud Shell. The **Optional paid part** (GKE Autopilot) has its own cost line. |

## [Lab 21: Encryption and secrets](gcp/labs/21-encryption-and-secrets.md)

| Time | Cost |
| --- | --- |
| 45 minutes | Under USD 0.01. A software key version costs USD 0.06 a month, counted for the time it is active (a few hours cost a fraction of a cent), and the clean-up destroys it. The few encrypt and decrypt calls cost far less than a cent. Secret Manager's first 6 secret versions and 10,000 reads a month are free. |

## [Lab 22: Organisation guardrails](gcp/labs/22-organisation-guardrails.md)

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0. IAM, IAM conditions, organisation policies and folders are free. Two empty buckets with one tiny file cost far less than a cent. Cloud Identity Free, used for an organisation in the optional part, is free. |

## [Lab 23: Backup and disaster recovery](gcp/labs/23-backup-and-dr.md)

| Time | Cost |
| --- | --- |
| 50 minutes | About USD 0.01. Two 10 GB standard disks in Singapore cost USD 0.044 per GB a month (about USD 0.0012 an hour together). Snapshots cost USD 0.061 per GB a month of data stored, and empty disks hold almost no data. Dual-region storage in Singapore costs USD 0.022 per GB a month, and these files are a few bytes. A second Firestore database with a few documents costs far less than a cent. |

## [Lab 24: Architecture review and cost](gcp/labs/24-architecture-and-cost.md)

| Time | Cost |
| --- | --- |
| 90 minutes (half of it writing) | USD 0. BigQuery's first 1 TiB of queries and 10 GiB of storage a month are free, and this lab's query reads well under 1 GiB. Recommendations, budgets and the pricing calculator are free. This lab buys nothing. |

## [Lab 01: Safe account](azure/labs/01-safe-account.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0 |

## [Lab 02: Shell and CLI](azure/labs/02-shell-and-cli.md)

| Time | Cost |
| --- | --- |
| 30 minutes | USD 0. Cloud Shell with no storage account is free. |

## [Lab 03: Identity](azure/labs/03-identity.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. Users, roles and managed identities are free. |

## [Lab 04: Storage](azure/labs/04-storage.md)

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0. A storage account has no monthly fee. You pay only for what you store, and a few small files cost less than one cent. The free account also covers 5 GB of this kind of storage for 12 months. |

## [Lab 05: Networking](azure/labs/05-networking.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. Virtual networks, subnets and network security groups are free. |

## [Lab 06: Virtual machine](azure/labs/06-virtual-machine.md)

| Time | Cost |
| --- | --- |
| 60 minutes | Free tier. A new account's 12-month free amounts cover 750 hours a month of a `Standard_B2ats_v2` server and two 64 GB Premium SSD (P6) disks. Without the free amounts, in Southeast Asia the server costs USD 0.0118 an hour (about USD 8.60 a month) and its disk USD 10.21 a month. The main lab makes no public address, so nothing else costs money. Delete it the same day. |
| **Optional paid part** | USD 0.005 an hour for a public IP address (about USD 3.65 a month). No free amount covers it. Doing the part and deleting the address within an hour costs about one US cent. |

## [Lab 07: Database](azure/labs/07-database.md)

| Time | Cost |
| --- | --- |
| 45 minutes | Free tier. Cosmos DB's free tier gives the first 1000 RU/s of speed and 25 GB of storage free, for the life of the account. This lab uses 400 RU/s and a few kilobytes. Only one free-tier account is allowed per subscription. Without the free tier, 400 RU/s costs about USD 0.03 to 0.04 an hour. |

## [Lab 08: Serverless](azure/labs/08-serverless.md)

| Time | Cost |
| --- | --- |
| 45 minutes | Free tier. The **Flex Consumption** plan gives every subscription 250,000 calls and 100,000 GB-seconds of run time free each month. The storage account and the logs cost less than one cent for this lab. Log Analytics gives the first 5 GB of logs each month free. |

## [Lab 09: Containers](azure/labs/09-containers.md)

| Time | Cost |
| --- | --- |
| 60 minutes | USD 0. Container Apps gives every subscription 180,000 vCPU-seconds, 360,000 GiB-seconds and 2 million requests free each month, always. This app scales to zero when nobody calls it. |
| **Optional paid part** | USD 0.1666 a day for a Basic registry in Southeast Asia (about USD 5 a month). Building images in Azure is free for the first 6,000 seconds a month, then USD 0.0001 a second. Doing the part and deleting the registry the same day costs about USD 0.17. |

## [Lab 10: Infrastructure as code](azure/labs/10-infrastructure-as-code.md)

| Time | Cost |
| --- | --- |
| 60 minutes | Free tier. Only the server and its disk could cost anything, and a new account's 12-month free amounts cover them (lab 06). Without the free amounts, the server costs USD 0.0118 an hour in Southeast Asia. Destroy everything the same day. |
| **Optional paid part** | USD 0.005 an hour for a public IP address (about USD 3.65 a month). No free amount covers it. Doing the part and destroying it within an hour costs about one US cent. |

## [Lab 11: Logs and alarms](azure/labs/11-logs-and-alarms.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. Log Analytics gives the first 5 GB of logs each month free (after that, USD 2.99 per GB in Southeast Asia), and this lab sends a few kilobytes. Metric alerts are free for the first 10 watched metrics (time series) a month, and this lab watches one; after 10, each costs USD 0.10 a month. Alert emails (up to 1,000 a month) are free. |

## [Lab 12: Clean-up and bill](azure/labs/12-cleanup-and-bill.md)

| Time | Cost |
| --- | --- |
| 30 minutes | USD 0. Resource Graph and Cost Management are free. |

## [Lab 13: Load balancing and scale sets](azure/labs/13-load-balancing-and-scale-sets.md)

| Time | Cost |
| --- | --- |
| 75 minutes | Free tier. A new account's 12-month free amounts cover 750 hours a month of `Standard_B2ats_v2` servers, two 64 GB Premium SSD (P6) disks, and 750 hours of a Standard Load Balancer with up to five rules and 15 GB of traffic. Two servers for one hour use 2 of the 750 hours. Without the free amounts, in Southeast Asia each server costs USD 0.0118 an hour, each disk USD 10.21 a month, and the load balancer USD 0.025 an hour plus USD 0.005 per GB. Autoscale itself is free. |
| **Optional paid part** | USD 0.005 an hour for a public IP address (about USD 3.65 a month). No free amount covers it. Doing the part and deleting the address within an hour costs about one US cent. |

## [Lab 14: Managed SQL database](azure/labs/14-managed-sql-database.md)

| Time | Cost |
| --- | --- |
| 60 minutes | USD 0. The SQL Database **free offer** gives each database 100,000 vCore-seconds of compute, 32 GB of data and 32 GB of backups every month, for the life of the subscription (not only 12 months). You can have up to 10 such databases in a subscription. When the free amount runs out, this lab's database pauses until next month instead of billing you. The server itself costs nothing. |
| **Optional paid part** | USD 0.161 a day for each Basic database (about USD 4.90 a month). The part uses two: one in Singapore, one in Hong Kong, so USD 0.322 a day. Doing the part and deleting both within an hour costs about USD 0.02. |

## [Lab 15: Private networking](azure/labs/15-private-networking.md)

| Time | Cost |
| --- | --- |
| 60 minutes | Free tier. The server is a `Standard_B2ats_v2` with a 64 GB disk and no public address, covered by a new account's 12-month free amounts (USD 0.0118 an hour and USD 10.21 a month for the disk without them). Service endpoints (the basic kind) are free. The storage account holds one tiny file: less than one US cent. |
| **Optional paid part A** (private endpoint) | Private endpoint: USD 0.01 an hour (a part of an hour counts as a full hour), plus USD 0.01 per GB that goes through it. Private DNS zone: USD 0.50 a month, worked out by the day (about USD 0.02 a day). Doing it and deleting it within an hour costs about USD 0.03. |
| **Optional paid part B** (NAT gateway) | NAT gateway: USD 0.045 an hour plus USD 0.045 per GB. Its public IP address: USD 0.005 an hour. About USD 0.05 if deleted within an hour. |

## [Lab 16: Hub and spoke](azure/labs/16-hub-and-spoke.md)

| Time | Cost |
| --- | --- |
| 75 minutes | Free tier. Two `Standard_B2ats_v2` servers with 64 GB disks and no public address, covered by a new account's 12-month free amounts (each USD 0.0118 an hour and USD 10.21 a month for the disk without them). Virtual networks, peerings and route tables cost nothing to create. Traffic over a peering costs USD 0.01 per GB in each direction. The few pings in this lab are a few kilobytes: far less than one US cent. |
| **Optional paid part A** (Azure Firewall Basic) | USD 0.395 an hour, plus USD 0.065 per GB, plus two public IP addresses at USD 0.005 an hour each. Making it takes about 10 minutes and deleting it about 10. About USD 0.45 if done within an hour. |
| **Optional paid part B** (VPN gateway) | USD 0.21 an hour for a `VpnGw1AZ` gateway, plus USD 0.005 an hour for its public IP address. Making it takes 30 to 45 minutes and deleting it about 20. About USD 0.35 in total. |

## [Lab 17: DNS and global delivery](azure/labs/17-dns-and-global-delivery.md)

| Time | Cost |
| --- | --- |
| 45 minutes | Free tier. A static website is plain blob storage: a new account's 12-month free amounts include 5 GB of hot blob storage and its reads and writes. Two small pages cost less than one US cent even without them. |
| **Optional paid part A** (private DNS zone) | USD 0.50 a month for the zone, worked out by the day (about USD 0.02 a day), plus USD 0.40 per million lookups. The small server is free tier. About USD 0.02 if deleted the same day. |
| **Optional paid part B** (Front Door) | Front Door Standard: USD 35 a month, billed by the hour (about USD 0.05 an hour), plus USD 0.0108 per 10,000 requests and data out from Asia at USD 0.115 per GB. About USD 0.10 if deleted within two hours. |

## [Lab 18: Messaging and events](azure/labs/18-messaging-and-events.md)

| Time | Cost |
| --- | --- |
| 60 minutes | Free tier. A new account's 12-month free amounts include 750 hours and 13 million operations of a Service Bus **Standard** namespace. Event Grid gives 100,000 operations a month free, always. The storage account holds a few tiny files and messages: less than one US cent. Without the free amounts, a Standard namespace costs USD 10 a month (USD 0.0134 an hour) plus USD 0.80 per million operations after the first 13 million. |
| **Optional paid part** (Event Hubs) | Basic tier: USD 0.015 an hour for one throughput unit, plus USD 0.028 per million events. About USD 0.02 if deleted within an hour. |

## [Lab 19: Serverless deep dive](azure/labs/19-serverless-deep-dive.md)

| Time | Cost |
| --- | --- |
| 90 minutes | Free tier. Functions **Flex Consumption** gives 250,000 calls and 100,000 GB-seconds a month free, always. Logic Apps **Consumption** gives 4,000 built-in actions a month free, always. Container Apps gives 180,000 vCPU-seconds, 360,000 GiB-seconds and 2 million requests a month free, always. The storage account holds a few small files and queue messages: less than one US cent. Log Analytics gives the first 5 GB of logs a month free. |

## [Lab 20: Kubernetes](azure/labs/20-kubernetes.md)

| Time | Cost |
| --- | --- |
| 75 minutes | USD 0. kind runs on your own laptop. Nothing is made in Azure. |
| **Optional paid part** (AKS) | Control plane on the **Free** tier: USD 0. One `Standard_B2als_v2` node (2 CPUs, 4 GB): USD 0.0472 an hour. Its 64 GB Premium SSD disk: USD 10.21 a month (about USD 0.014 an hour). Two public IP addresses (one for the cluster's outbound traffic, one for your app): USD 0.005 an hour each. The cluster's Standard load balancer: covered by the free account's 750 hours, else USD 0.025 an hour. About USD 0.10 if you delete it within an hour. |

## [Lab 21: Key Vault and encryption](azure/labs/21-key-vault-and-encryption.md)

| Time | Cost |
| --- | --- |
| 60 minutes | Free tier. A new account's 12-month free amounts include 10,000 Key Vault operations a month (Standard tier, RSA 2048-bit keys and secrets); without them, operations cost USD 0.03 per 10,000, so this lab's few dozen cost far less than one cent. Software-protected keys have no monthly charge. The server (`Standard_B2ats_v2`, 64 GB disk, no public address) is free tier (USD 0.0118 an hour and USD 10.21 a month for the disk without it). The storage account and identity cost nothing. |

## [Lab 22: Governance at scale](azure/labs/22-governance-at-scale.md)

| Time | Cost |
| --- | --- |
| 60 minutes | USD 0. Management groups, Azure Policy (for Azure resources), custom roles and locks are free. The only resources this lab makes are user-assigned managed identities, which are free too. |

## [Lab 23: Backup and disaster recovery](azure/labs/23-backup-and-disaster-recovery.md)

| Time | Cost |
| --- | --- |
| 60 minutes | Free tier. An empty Recovery Services vault costs nothing: you pay only for what it protects. The RA-GRS storage account holds one tiny file: less than one US cent. Backup policies and settings are free. |
| **Optional paid part** (Azure Files backup) | USD 3 a month for the protected storage account (Microsoft charges 60 % of USD 5 for an account under 250 GB), plus the snapshots, which are tiny here. If you stop protection the same day, you pay a small part of that; in the worst case one month, USD 3. |

## [Lab 24: Well-Architected and cost review](azure/labs/24-well-architected-and-cost-review.md)

| Time | Cost |
| --- | --- |
| 90 minutes (45 for the steps, 45 for the capstone) | USD 0. Advisor, Cost Management, budgets and the retail price list are free. The lab makes one empty resource group with a budget. |

## [Lab S0: Set up your machine](ai/shared/S0-setup.md)

| Time | Cost |
| --- | --- |
| 20 minutes | USD 0. Nothing runs in the cloud. |

## [Lab S1: The agent loop](ai/shared/S1-agent-loop.md)

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0. The fake model runs on your machine. The optional Ollama step is also free. |

## [Lab S2: Tools over MCP, and a second agent over A2A](ai/shared/S2-mcp-and-a2a.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. Both servers run on your machine and only listen on 127.0.0.1. |

## [Lab S3: Evals, tracing and guards](ai/shared/S3-evals-tracing-guards.md)

| Time | Cost |
| --- | --- |
| 60 minutes | USD 0. The prices in step 9 are made up, to show the maths. Nothing is billed. |

## [Lab G01: Model calls with the Google Gen AI SDK](ai/gcp/G01-model-calls.md)

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0. Everything runs on your machine. **Optional paid part:** Gemini in Singapore, under USD 0.01 for this lab. |

## [Lab G02: Your first ADK agent](ai/gcp/G02-first-adk-agent.md)

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0. **Optional paid part:** the agent and its 23 test cases on Gemini, under USD 0.05. |

## [Lab G03: MCP and A2A in ADK](ai/gcp/G03-mcp-and-a2a.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. **Optional paid part:** the same agent on Gemini, under USD 0.01. |

## [Lab G04: Many agents, one team](ai/gcp/G04-multi-agent.md)

| Time | Cost |
| --- | --- |
| 50 minutes | USD 0. **Optional paid part:** the supervisor on Gemini, under USD 0.01. |

## [Lab G05: Sessions, state and memory](ai/gcp/G05-sessions-memory.md)

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0. **Optional paid part:** Sessions and Memory Bank, under USD 0.05 if you delete them the same day. |

## [Lab G06: Knowledge with citations (RAG)](ai/gcp/G06-knowledge.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. **Optional paid part:** embeddings and BigQuery, under USD 0.01. RAG Engine can cost from about USD 0.09 an hour while its database runs: read the warning there. |

## [Lab G07: Safety guards and Model Armor](ai/gcp/G07-safety.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. **Optional paid part:** Model Armor is free for the first 2 million tokens a month; this lab uses about 2,000. |

## [Lab G08: Human approval and data protection](ai/gcp/G08-approval-data-protection.md)

| Time | Cost |
| --- | --- |
| 50 minutes | USD 0. **Optional paid part:** Pub/Sub and Sensitive Data Protection, both inside their free tiers: USD 0. |

## [Lab G09: Agent identity, a registry and a gateway](ai/gcp/G09-identity-gateway.md)

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0. **Optional paid part:** an identity with no running code, and a gateway with a handful of requests: under USD 0.01. |

## [Lab G10: Evals, a regression gate, and traces](ai/gcp/G10-evals-tracing.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. **Optional paid part:** Cloud Trace inside its free 2.5 million spans; the evaluation service and Gemini, under USD 0.05. |

## [Lab G11: Deploy, count the cost, and tear down](ai/gcp/G11-deploy-cost.md)

| Time | Cost |
| --- | --- |
| 60 minutes | USD 0. **Optional paid part:** a budget (free), Cloud Run and Cloud Build inside their free tiers, Agent Runtime inside its free tier, Gemini under USD 0.05. Under USD 0.10 if you tear down the same day. |

## [Lab A01: Model calls with the Bedrock Converse API](ai/aws/A01-model-calls.md)

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0 for the steps. The optional paid part costs less than USD 0.01. |

## [Lab A02: Your first Strands agent](ai/aws/A02-first-strands-agent.md)

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0 for the steps. The optional paid part costs less than USD 0.01. |

## [Lab A03: MCP and A2A with Strands, and AgentCore Gateway](ai/aws/A03-mcp-and-a2a.md)

| Time | Cost |
| --- | --- |
| 45 minutes, plus 30 minutes for the paid part | USD 0 for the steps. The optional paid part costs less than USD 0.01 if you clean up the same day. |

## [Lab A04: Multi-agent patterns in Strands](ai/aws/A04-multi-agent.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0 for the steps. The optional paid part costs less than USD 0.02. |

## [Lab A05: Short-term and long-term memory](ai/aws/A05-memory.md)

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0 for the steps. The optional paid part costs less than USD 0.01 if you delete the memory the same day. |

## [Lab A06: Knowledge from runbooks, with citations](ai/aws/A06-knowledge.md)

| Time | Cost |
| --- | --- |
| 45 minutes, plus 40 minutes for the paid part | USD 0 for the steps. The optional paid part costs less than USD 0.05 if you delete it the same day. |

## [Lab A07: Safety guards, local and Bedrock Guardrails](ai/aws/A07-safety.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0 for the steps. The optional paid part costs less than USD 0.05. |

## [Lab A08: Human approval with Step Functions, and personal data protection](ai/aws/A08-approval-and-data-protection.md)

| Time | Cost |
| --- | --- |
| 50 minutes | USD 0 for the steps. The optional paid part costs less than USD 0.01. |

## [Lab A09: Identity and policy with Cedar](ai/aws/A09-identity-and-policy.md)

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0 for the steps. The optional paid part costs less than USD 0.01, plus the A03 gateway if you made it again. |

## [Lab A10: Observability and a regression gate](ai/aws/A10-observability-and-evals.md)

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0 for the steps. The optional paid parts cost less than USD 0.05. |

## [Lab A11: Deploy to AgentCore Runtime, and keep the bill at zero](ai/aws/A11-deploy-and-cost.md)

| Time | Cost |
| --- | --- |
| 45 minutes, plus 40 minutes for the paid part | USD 0 for the steps. The optional paid part costs less than USD 0.05 if you destroy it the same day. |

## [Lab Z01: Model calls through the Responses API](ai/azure/Z01-model-calls.md)

| Time | Cost |
| --- | --- |
| 30 minutes free part, 20 minutes paid part | USD 0 on the fake model or Ollama. The paid part costs less than USD 0.01 in model tokens (gpt-4.1-mini, Global Standard, Southeast Asia: USD 0.40 per 1 million input tokens, USD 1.60 per 1 million output tokens). The Foundry resource itself has no hourly charge. |

## [Lab Z02: Your first agent in Microsoft Agent Framework](ai/azure/Z02-first-agent.md)

| Time | Cost |
| --- | --- |
| 30 minutes free part, 10 minutes paid part | USD 0 on the fake model or Ollama. The paid part costs less than USD 0.01 in gpt-4.1-mini tokens. The retail price list shows no separate meter for prompt agents: you pay for the model tokens. |

## [Lab Z03: MCP tools and A2A in Agent Framework](ai/azure/Z03-mcp-and-a2a.md)

| Time | Cost |
| --- | --- |
| 40 minutes free part, 60 minutes paid part (API Management takes 30 to 45 minutes to create) | USD 0 for the free part. The paid part costs about USD 0.30 if you delete it within 2 hours: API Management Developer about USD 0.066 an hour, Container Registry Basic about USD 0.17 a day, Container Apps per second while a replica runs. |

## [Lab Z04: Multi-agent workflows](ai/azure/Z04-multi-agent-workflows.md)

| Time | Cost |
| --- | --- |
| 40 minutes free part, 10 minutes paid part | USD 0 on the fake model or Ollama. The paid part makes about 12 model calls: less than USD 0.01 with gpt-4.1-mini. |

## [Lab Z05: Memory](ai/azure/Z05-memory.md)

| Time | Cost |
| --- | --- |
| 30 minutes free part, 20 minutes paid part | USD 0 for the free part. Paid part: Cosmos DB serverless costs USD 0.285 per million request units and USD 0.25 per GB a month in Southeast Asia. This lab uses a few hundred request units and a few KB: less than USD 0.01. |

## [Lab Z06: Knowledge with agentic retrieval and citations](ai/azure/Z06-knowledge.md)

| Time | Cost |
| --- | --- |
| 40 minutes free part, 25 minutes paid part | USD 0 for the free part. The paid part uses the Azure AI Search **Free** tier (USD 0, one per subscription). If your region's Free tier cannot hold a knowledge base, Basic costs USD 0.101 an hour in Southeast Asia; delete it the same hour. |

## [Lab Z07: Safety guards and Foundry guardrails](ai/azure/Z07-safety.md)

| Time | Cost |
| --- | --- |
| 45 minutes free part, 20 minutes paid part | USD 0 for the free part. Paid part: 40 short gpt-4.1-mini calls, less than USD 0.01. The guardrail has no separate meter in the Southeast Asia price list. |

## [Lab Z08: Approval that waits for a person, and data protection](ai/azure/Z08-approval-and-data-protection.md)

| Time | Cost |
| --- | --- |
| 40 minutes free part, 40 minutes paid part | USD 0 for the free part. Paid part: Functions Flex Consumption is USD 0 when idle and this lab stays inside its free monthly execution grant; the storage account costs a few cents; Azure Language F0 is USD 0 (Standard is USD 1 per 1,000 text records). Under USD 0.10 in total. |

## [Lab Z09: Identity for agents, and least privilege](ai/azure/Z09-identity.md)

| Time | Cost |
| --- | --- |
| 30 minutes free part, 25 minutes paid part | USD 0. Managed identities and role assignments cost nothing. The paid part's prompt agent uses a few hundred gpt-4.1-mini tokens at most. |

## [Lab Z10: Tracing and a regression gate](ai/azure/Z10-tracing-and-evals.md)

| Time | Cost |
| --- | --- |
| 30 minutes free part, 30 minutes paid part | USD 0 for the free part. Paid part: Log Analytics ingestion is free for the first 5 GB a month, then USD 2.99 per GB in Southeast Asia (this lab sends well under 1 MB); about 10 gpt-4.1-mini calls for the agent and the judge, less than USD 0.01. |

## [Lab Z11: Deploy the agent and know what it costs](ai/azure/Z11-deploy-and-cost.md)

| Time | Cost |
| --- | --- |
| 45 minutes free part, 60 minutes paid part | USD 0 for the free part. Paid part: under USD 0.30 if you delete it the same day. Container Registry Basic is USD 0.1666 a day; Container Apps stays inside its free monthly grant; the hosted agent costs about USD 0.074 an hour per session while it runs (0.5 vCPU and 1 GiB); model tokens are less than USD 0.01. |
