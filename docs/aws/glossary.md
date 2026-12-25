# Glossary

Every new word from the labs, in one place. The number in brackets is the lab where it first appears.

| Word | Meaning |
| --- | --- |
| Alarm (11) | Watches a metric and acts when it crosses a line, for example sends an email. |
| Alias record (17) | A Route 53 record that points to an AWS resource. Allowed at the top of a zone and free to query. |
| Alias, KMS (21) | A friendly name for a KMS key, such as `alias/practicals-key`. |
| Amazon States Language (19) | The JSON that describes a Step Functions state machine. |
| AMI (06) | Amazon Machine Image. The starting disk for a server. |
| API Gateway, HTTP API (19) | AWS's front door for APIs, and its simpler, cheaper kind of API. |
| Application Load Balancer (13) | Spreads web visits over healthy servers behind one address. |
| ARN (02) | Amazon Resource Name. The full, unique name of anything in AWS. |
| Attachment, Transit Gateway (16) | One VPC, VPN or link connected to a Transit Gateway. Paid per hour. |
| Auto Scaling group (13) | Keeps a number of servers running from a launch template, between a minimum and a maximum. |
| Availability zone (02) | One group of data centres inside a region. Singapore has three. |
| AWS Backup, backup plan, vault, recovery point (23) | One service for backups; when and how long; where copies are kept; one copy. |
| AWS Control Tower, landing zone (22) | A ready-made multi-account setup with guardrails. |
| AWS Organizations (22) | Groups AWS accounts, with one bill and organization-wide policies. |
| Backup selection (23) | Which resources a backup plan backs up, for example by tag. |
| Break-glass role (22) | An emergency role allowed outside the guardrails, used rarely and watched closely. |
| Bucket (04) | A top-level folder in S3. Its name is unique across all of AWS. |
| Bucket key (21) | A bucket-level data key that saves KMS calls for SSE-KMS. |
| Budget (01) | A spending limit that emails you. It does not stop spending by itself. |
| Cache hit, cache miss (17) | The edge had the file, or had to fetch it from the origin. |
| CDN, edge location (17) | A network of caches near users, and one of those places. |
| CIDR block (05) | An address range written like `10.20.0.0/16`. |
| CLI (02) | Command line interface. Typing commands instead of clicking. |
| CloudFront distribution (17) | Your CDN setup: origins, cache behaviours, price class. |
| CloudShell (01) | A free terminal in your browser, already signed in to your account. |
| CloudShell VPC environment (14) | A CloudShell tab that runs inside your VPC, for reaching private resources. |
| CloudWatch Logs (11) | Where AWS services and your apps send log lines. |
| Cluster, control plane, node (20) | A Kubernetes installation; its brain; a server that runs containers. |
| Cold start (08) | The short extra wait the first time a Lambda function runs after a quiet period. |
| Compute Optimizer (24) | Free recommendations to right-size servers, disks, functions and databases. |
| Container (09) | An app packed with everything it needs, so it runs the same everywhere. |
| Cost allocation tag (24) | A tag activated for billing, so costs can be grouped by it. |
| Cost Explorer (12) | AWS's tool to break your bill down by service and day. |
| Credits (12) | Free money AWS gives new accounts. It pays your bill first. |
| Customer managed key (21) | A KMS key you make, control and pay for. |
| Dashboard (11) | A page of graphs. |
| Data key, envelope encryption (21) | Encrypt data with a data key; protect the data key with the KMS key. |
| Data source (10) | Something Terraform reads but does not manage. |
| DB instance, DB subnet group (14) | One RDS database server; the subnets, in at least two AZs, where RDS may put it. |
| Dead-letter queue (18) | Where messages go after failing too many times. |
| Default VPC (06) | A ready-made VPC with public subnets in every region. |
| Deployment, Kubernetes (20) | Keeps a number of identical Pods running and rolls out new versions. |
| Desired capacity (13) | How many servers an Auto Scaling group runs right now. |
| DNS, hosted zone (17) | Names to addresses; the records for one domain in Route 53, public or private. |
| Dockerfile (09) | The recipe for building a container image. |
| DR strategies (23) | Backup and restore, pilot light, warm standby, multi-site: from cheapest to fastest. |
| DynamoDB (07) | AWS's managed key-value and document database. |
| EBS volume (12) | A server's disk. It can outlive the server and keep costing money. |
| EC2 (06) | Elastic Compute Cloud. AWS virtual servers. |
| ECR (09) | Elastic Container Registry. AWS's private store for container images. |
| ECS (09) | Elastic Container Service. Runs containers. |
| EFS (23) | Elastic File System. A managed, shared NFS file system that many servers mount at once. |
| EKS (20) | Elastic Kubernetes Service. Kubernetes on AWS, with the control plane run by AWS. |
| Elastic IP (12) | A fixed public address. It costs money while you hold it. |
| Encryption at rest (21) | Data stored in encrypted form, on disks, in buckets, in backups. |
| Endpoint policy (15) | A policy on a VPC endpoint that limits what can be done through it. |
| Endpoint, RDS (14) | The name apps connect to. It stays the same when the server behind it changes. |
| Event (08) | The input Lambda passes to your function. |
| EventBridge Scheduler (19) | Starts targets at a time, a rate or a cron expression. |
| EventBridge, event bus, rule, target (18) | A router for events; the channel they travel on; the pattern that picks events; where matching events go. |
| Execution role (08) | The role a Lambda function runs as. |
| Execution, Step Functions (19) | One run of a state machine. |
| Explicit deny (22) | A `Deny` statement. It beats every `Allow`. |
| Failover (14) | Switching from a failed database to its standby. |
| Fan-out (18) | One message copied to many queues. |
| Fargate (09) | ECS runs your container without you managing any server. |
| FIFO queue, message group ID (18) | A queue that keeps order within a group and drops duplicates; the key that keeps related messages in order. |
| Filter policy (18) | A rule on an SNS subscription that picks which messages it gets. |
| Function URL (08) | A built-in web address for one Lambda function. |
| Gateway endpoint (15) | A free VPC endpoint for S3 or DynamoDB, added as a route. |
| Global service (22) | A service not tied to one region, such as IAM, Route 53 or CloudFront. |
| Group (03) | A set of users that share the same policies. |
| Guardrail (22) | A rule, like an SCP, that keeps everyone inside safe limits. |
| Handler (08) | The function in your code that Lambda calls. |
| Health check (13, 17) | A regular test that something works: a server's page (load balancer) or an address (Route 53). |
| Horizontal Pod Autoscaler (20) | Changes the number of Pods by CPU or other metrics. |
| IAM (03) | Identity and Access Management. Decides who can do what. |
| IAM Access Analyzer (22) | Checks policies for errors and for access from outside your account. |
| IAM Identity Center (03) | Where you make human logins with MFA and short-lived access. |
| IAM Identity Center, permission set (22) | One login for people across accounts, and the access it gives in each. |
| IAM policy simulator (22) | Answers "would this be allowed?" without doing it. |
| Image (09) | The packed, read-only file a container starts from. |
| IMDSv2 (13) | The safer, token-based way for a server to read its own details. |
| Infrastructure as code (10) | Describing cloud resources in files and letting a tool build them. |
| Instance (06) | One virtual server. |
| Instance profile (06) | The box that carries a role into a server. |
| Instance type (06) | The size of a server, for example `t3.micro`. |
| Interface endpoint (15) | A private IP address in your subnet for an AWS service (AWS PrivateLink). Paid per hour. |
| Internet gateway (05) | The door between a VPC and the internet. |
| Invalidation (17) | Telling CloudFront to forget cached copies. |
| Item (07) | One record in a DynamoDB table. |
| JSON (02) | A text format with `{ }` and `" "` that computers read easily. |
| Key policy (21) | The policy on a KMS key itself. It is the first gate; IAM policies count only if it allows them. |
| Key rotation (21) | New key material on a schedule; old data still decrypts. |
| kind (20) | Runs a whole Kubernetes cluster inside Docker on your machine. |
| Kinesis data stream, shard, partition key (18) | An ordered, replayable stream; one lane of it; the value that picks the lane. |
| KMS (21) | Key Management Service. AWS's service for encryption keys. |
| kubeconfig (20) | The file that tells kubectl which cluster to talk to, and as whom. |
| kubectl (20) | The command-line tool for any Kubernetes cluster. |
| Kubernetes (20) | A system that runs and looks after containers on many servers, from YAML descriptions. |
| Label, selector (20) | A tag on a Pod; a rule that picks Pods by their tags. |
| Lambda (08) | AWS's serverless functions. |
| Launch template (13) | The recipe for a server: image, size, firewall, start-up script. |
| LCU (13) | Load balancer capacity unit, how AWS measures the work a load balancer does. |
| Least privilege (03) | Give each person or program only the rights it needs. |
| Lifecycle rule (04) | An instruction that moves or deletes files after a number of days. |
| Listener (13) | The port and protocol a load balancer accepts, and where it sends the traffic. |
| Log group, log stream (11) | A set of logs for one app, and the logs from one source inside it. |
| Loose coupling (18) | Parts of a system that talk through a queue, topic or bus instead of calling each other directly. |
| Managed node group (20) | EC2 servers that EKS starts, joins to the cluster and patches. |
| Management account, member account (22) | The account that runs an organization, and the accounts in it. |
| Manifest (20) | A YAML file that describes something you want in Kubernetes. |
| Metric, metric filter (11) | A number over time, and a rule that turns log lines into one. |
| metrics-server (20) | Collects CPU and memory use for `kubectl top` and the HPA. |
| MFA (01) | Multi-factor authentication. Password plus a code from your phone. |
| Milestone, Well-Architected (24) | A saved snapshot of a Well-Architected review. |
| Mount target (23) | An EFS file system's network address in one AZ. |
| Multi-AZ (14) | A standby database copy in another AZ that takes over automatically. |
| Namespace (20) | A folder for Kubernetes objects. Kubernetes' own parts live in `kube-system`. |
| NAT gateway (05) | Lets private servers reach out to the internet. Costs money every hour. |
| On-demand backup (23) | A backup you take yourself, kept until you delete it. |
| Organizational unit (22) | A folder of accounts in an organization. |
| Origin, Origin Access Control (17) | Where CloudFront gets the real file; CloudFront signing requests so a private bucket can allow only it. |
| Overlapping CIDR (16) | Two networks using the same addresses. They cannot be routed to each other. |
| Parameter Store, SecureString (21) | Stores settings; `SecureString` parameters are encrypted with KMS. |
| Partition key, sort key (07) | The two parts of a DynamoDB key. |
| Plan (10) | Terraform's preview of what it will add, change or destroy. |
| Pod (20) | One or more containers that run together. The smallest thing Kubernetes runs. |
| Point-in-time recovery (14, 23) | Restore to any second in a recent period. |
| Policy (03) | A JSON document that lists allowed or denied actions. |
| Pre-signed URL (04) | A link that works for one S3 file, for a short time. |
| Prefix list (15) | A named, managed list of address ranges, such as all of S3's in a region. |
| Private DNS (15) | Makes a service's normal name point to its interface endpoint inside the VPC. |
| Private hosted zone (17) | Route 53 records that only linked VPCs can see. |
| Probe, readiness and liveness (20) | Checks that decide whether a Pod gets traffic, and whether it is restarted. |
| Provider (10) | The Terraform plugin for one platform. |
| Query, scan (07) | Find DynamoDB items by key (fast), or read every item (slow). |
| Read replica (14) | A read-only database copy with its own endpoint, for more reading power. |
| Region (01) | A group of AWS data centres in one area. `ap-southeast-1` is Singapore. |
| Relational database, RDS (14) | Data in tables used with SQL; AWS's managed service for it. |
| Requests and limits (20) | The CPU and memory a container asks for, and may use at most. |
| Resource (10) | One thing Terraform manages. |
| Resource-based policy (19) | A policy on the thing being used, such as a function, that says who may use it. |
| Retention (11) | How long logs are kept before they are deleted. |
| Retry, Catch (19) | Try a failed step again; go somewhere else when it keeps failing. |
| Right-sizing (24) | Changing a resource to the smallest size that does the job. |
| Role (03) | Permissions that can be borrowed for a short time, with no password. |
| Root user (01) | The owner login of the account. Use it only for account tasks. |
| Route propagation (16) | A Transit Gateway route table learning each attachment's address range by itself. |
| Route table (05) | The directions that say where network traffic goes. |
| Routing policy (17) | How Route 53 picks an answer: simple, weighted, latency, failover, geolocation and more. |
| RPO, RTO (23) | How much data, in time, you may lose; how long you may be down. |
| S3 (04) | Simple Storage Service. AWS file storage. |
| Savings Plan, Reserved Instance (24) | A 1 or 3-year promise in exchange for a lower price. |
| Scaling policy, target tracking (13) | A rule that changes desired capacity; one that keeps a metric, like CPU, near a number. |
| Secrets Manager (14, 21) | Stores secrets with versions and rotation. |
| Security group (05) | A firewall around a server. |
| Serverless (08) | You give AWS code and it runs only when needed. |
| Service control policy (22) | An organization policy that sets the most any identity in an account may do. It never grants. |
| Service, Kubernetes (20) | A stable name and address for a set of Pods. |
| Session Manager (06) | Logs you in to a server through AWS, with no SSH port and no key. |
| Snapshot, RDS (14) | A copy of a database at one moment, kept until you delete it. |
| SNS (11) | Simple Notification Service. Sends messages to email, phones and apps. |
| Spot Instance (24) | Spare capacity at up to 90 % off that AWS can take back. |
| SQS queue, visibility timeout (18) | Holds messages until a worker takes and deletes them; how long a taken message stays hidden. |
| SSE-KMS (21) | S3 encryption with a KMS key. |
| Stage, route, integration (19) | A deployed version of an API; a method and path; what a route calls. |
| State (10) | Terraform's record of what it built. |
| State machine, Step Functions (19) | AWS's workflow service, and one workflow in it. |
| Subnet (05) | Part of a VPC, in one availability zone. |
| Target group (13) | The servers a load balancer sends traffic to, with its health check. |
| Task, task definition (09) | A running container on ECS, and its settings. |
| Terminate (06) | Delete a server for good. Stop only pauses it. |
| Terraform (10) | A popular infrastructure-as-code tool. |
| Throttling (19) | A limit on requests per second. Extra requests get `429`. |
| Transit Gateway (16) | A regional hub router that connects many VPCs, VPNs and Direct Connect links. |
| Transitive routing (16) | Reaching C through B. Peering does not allow it; a Transit Gateway does. |
| TTL (17) | How many seconds others may remember a DNS answer. |
| User data (06) | A script that runs the first time a server starts. |
| Versioning (04) | S3 keeps every old copy of a file. |
| VPC (05) | Virtual Private Cloud. Your own private network inside AWS. |
| VPC endpoint (15) | A private way from a VPC to an AWS service, without the internet. |
| VPC peering (16) | A private, one-to-one link between two VPCs. |
| Well-Architected Framework, pillars (24) | AWS's six-part checklist for good designs. |
| Well-Architected Tool, workload, lens (24) | The free review tool; the system you review; a set of questions. |
