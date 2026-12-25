# Glossary

Every new word from the labs, in one place. The number in brackets is the lab where it first appears.

| Word | Meaning |
| --- | --- |
| 2-Step Verification (01) | Signing in needs your password and your phone. |
| Ack deadline (18) | How long a reader has to ack before the message is delivered again. |
| Acknowledge (ack) (18) | Telling Pub/Sub "done, delete it". A **nack** gives the message back. |
| Active Assist and Recommender (24) | Google's suggestions for saving money and tightening security, from your real use. |
| Alert policy (11) | A rule that watches a metric and notifies a channel. |
| Always free (Free Tier) (01) | Small monthly amounts of some products that stay free, trial or not. |
| API (service) (01) | One Google Cloud product, like the budget service. Most start switched off in a new project. |
| Apply (10) | Carry out a plan. |
| Artifact Registry (09) | Google Cloud's store for images and other build results. |
| ASN (16) | The number that names a router in BGP. |
| Autohealing (13) | The group replaces a server that fails its health check. |
| Autopilot (20) | GKE mode where Google runs the nodes and you pay per Pod. |
| Autoscaling (13) | The group adds or removes servers to keep a target, like 50% CPU. |
| Backend bucket (17) | A Cloud Storage bucket used as a load balancer backend. |
| Backend service (13) | The load balancer's list of groups, with a health check and a way to share load. |
| Backup and restore, pilot light, warm standby, active-active (23) | The four DR patterns, from cheapest to fastest. |
| Backup schedule (23) | Daily or weekly automatic backups of a Firestore database. |
| Base image (08) | The operating system and language a container starts from, like `python313`. |
| BGP (16) | The protocol routers use to tell each other which address ranges they can reach. |
| BigQuery (24) | Google's data warehouse for SQL questions on very large tables. |
| Billing account (01) | How Google Cloud is paid. Projects are linked to it. |
| Billing reports (12) | The console page that splits your costs by service, SKU, project and day. |
| Blue/green deployment (19) | Run the new version beside the old one, test it, then switch. |
| Bucket (04) | A top-level folder with a name unique across all of Google Cloud. |
| Budget (01) | A spending limit that sends you an email. It does not stop spending by itself. |
| Cache hit and cache miss (17) | Served from the copy, or fetched from your backend. |
| Canary release (19) | Give a new version a small share of real traffic first. |
| Capstone (24) | A final project that brings everything together. |
| CDN (content delivery network) (17) | Copies of your files at edge locations near your visitors. |
| CEL (Common Expression Language) (22) | The small language IAM conditions are written in. |
| CIDR range (05) | A way to write a block of addresses, like `10.50.1.0/24`. |
| Clean-up kit (12) | `cleanup-all.sh` and `make cleanup-plan` / `make nuke`: list or delete everything the labs made. |
| CLI (command line interface) (02) | Typing commands instead of clicking. |
| Client library (07) | A package that lets a program talk to a Google Cloud service. |
| Cloud Asset Inventory (12) | Searches every resource in a project, of every kind, in every region. |
| Cloud Build (09) | Builds your code into an image on Google's machines. |
| Cloud Identity Free (22) | Google's free sign-in service for a company domain. It gives you an organisation. |
| Cloud KMS (Key Management Service) (21) | Google's service that keeps your encryption keys and uses them for you. |
| Cloud Logging (11) | Collects log entries from Google Cloud and from your programs. |
| Cloud Monitoring (11) | Collects numbers (metrics) over time, and makes charts and alerts. |
| Cloud NAT (05) | Lets servers with no public address go out to the internet, never in. |
| Cloud NGFW Essentials (16) | The free tier of Google's firewall: rules on addresses, protocols and ports. |
| Cloud Router (15) | Google's router for your VPC. Cloud NAT and VPN (lab 16) use it. |
| Cloud Run (08) | Google Cloud's service that runs containers when they are called. |
| Cloud Run functions (08) | A Cloud Run service made from one function, built for you. |
| Cloud Run job (19) | A container that runs to the end and stops. |
| Cloud Scheduler (19) | A managed `cron` that calls an address on a schedule. |
| Cloud Shell (01) | A terminal in your browser, already signed in, with `gcloud` installed. |
| Cloud SQL (14) | Google's managed PostgreSQL, MySQL and SQL Server. |
| Cloud Storage (04) | Google Cloud's file storage. Files are called **objects** and live in **buckets**. |
| Cluster and node (20) | A cluster is the whole system, a node is one machine in it. |
| ClusterIP and LoadBalancer (20) | A Service reachable inside the cluster only, or from the internet. |
| CMEK (customer-managed encryption key) (21) | A Google service encrypts your data with your own KMS key. |
| Cold start (08) | The short wait when the first copy of a service has to start. |
| Collection (07) | A group of documents. |
| Columnar storage (24) | Each column stored apart, so a query reads only the columns it names. |
| Committed use discount (CUD) (24) | A lower price for a promise of 1 or 3 years of use. It cannot be cancelled. |
| Compute Engine (06) | Google Cloud's service for virtual machines. |
| Constraint (14) | A rule the database enforces, like `quantity > 0`. |
| Container (09) | An app packed with everything it needs, so it runs the same everywhere. |
| Context (20) | Which cluster `kubectl` talks to. |
| Credits (12) | Free Trial money. It pays your bill first. |
| Cron schedule (19) | Five fields, like `0 9 * * *`: minute, hour, day of month, month, day of week. |
| Crypto-shredding (21) | Making data unreadable by destroying its key. |
| Custom mode (05) | A VPC that starts with no subnets. You add only the ones you want. |
| Dashboard (11) | A page of charts. |
| Dataset (24) | A folder of BigQuery tables, in one location. |
| Dead-letter topic (18) | Where messages go after too many failed deliveries. |
| Decoupled (18) | Sender and receiver do not depend on each other being up or fast. |
| Deployment (20) | Keeps a number of identical Pods running, and updates them. |
| Destroy (10) | Delete everything in the state. |
| Disable and destroy (21) | Switch a key version off for now, or delete it for good. |
| Disaster recovery (DR) plan (23) | How you bring the whole app back after a disaster, and how fast. |
| DNS (17) | The internet's phone book: it turns names into addresses. |
| DNSSEC (17) | Signed DNS answers that cannot be faked. |
| Dockerfile (09) | The recipe for building an image. |
| Document (07) | One record, with fields and an ID. |
| Dry run (12) | A run that only shows what would happen, and changes nothing. |
| Dual-region bucket (23) | A bucket that keeps every file in two regions. |
| Edition and tier (14) | The Cloud SQL product level (Enterprise or Enterprise Plus) and machine size (like `db-f1-micro`). |
| Effective firewall (16) | Every rule that really applies to a network, from all levels. |
| Enable an API (02) | Switch on one Google Cloud service in your project. |
| Encryption (21) | Turning data into unreadable ciphertext that only the right key can turn back. |
| Endpoint (15) | The internal address (a forwarding rule) that PSC traffic goes to. |
| Ephemeral address (06) | A public address that changes when the server stops. |
| Event (18) | A record that something happened, like "a file was written". |
| Eventarc (18) | Sends events from Google Cloud services to your Cloud Run services. |
| Export (23) | A copy of a whole database written to files in Cloud Storage. |
| Failover (14) | Switching from the main copy to the standby. |
| Field (07) | One named value in a document, like `year: 1958`. |
| `--filter` (02) | Keeps only the rows you want. |
| Firestore (07) | Google Cloud's managed NoSQL document database. |
| Firewall rule (05) | Allows or denies traffic to servers in a network. |
| Folder (22) | A group of projects (or folders), like a department or environment. |
| `--format` (02) | Chooses how an answer looks: `json`, `table(...)` or `value(...)`. |
| Forwarding rule (13) | The public address and port of a load balancer. |
| Free Trial (01) | 90 days and USD 300 of credit for new Google Cloud users. |
| Functions Framework (08) | A library that turns a function into a small web server, on your machine and in the cloud. |
| Gateway API (20) | The newer Kubernetes way to describe load balancers. |
| gcloud (02) | The Google Cloud CLI. Most things you can click in the console have a `gcloud` command too. |
| Generation (04) | The number that names one version of a file. |
| GKE (20) | Google Kubernetes Engine, Google's managed Kubernetes. |
| `gs://` (04) | The start of a Cloud Storage address, like `https://` for web pages. |
| HA VPN (16) | Two encrypted IPsec tunnels per gateway, for a 99.99% uptime promise. |
| Health check (13) | A regular question to each server ("are you OK?"), with rules for healthy and unhealthy. |
| Hierarchical firewall policy (16) | A firewall policy on an organisation or folder. It applies to every project below. |
| High availability (HA) (14) | A standby copy in a second zone that takes over if the first zone fails. |
| Horizontal Pod Autoscaler (HPA) (20) | Adds or removes Pods to keep a target, like 50% CPU. |
| Host project and service project (16) | The project that owns a Shared VPC, and the projects that use it. |
| Hybrid network (16) | Cloud networks connected to a company's own data centre. |
| IAM condition (22) | An "only if" on a role, like a time limit or a name prefix. |
| IAM (Identity and Access Management) (03) | Decides who may do what, where. |
| IAM policy (03) | All the role bindings on a project or resource. |
| IAP (Identity-Aware Proxy) (05) | Google's path to your servers that checks who you are first. |
| Identity token (19) | A short-lived signed proof of who you are, used to call private services. |
| Image, container (09) | The packed app, ready to run. A container is a running copy of an image. |
| Image, server (06) | The starting disk for a server, like Debian 12. |
| Impersonation (03) | Running a command as a service account, to act with its rights. |
| Import and export (14) | Loading a SQL or CSV file from Cloud Storage into Cloud SQL, or writing one out. |
| Incident (11) | One firing of an alert, open until the condition is false again. |
| Index (07) | A sorted list that makes queries fast. Firestore makes one for every single field by itself. |
| Infrastructure as code (IaC) (10) | Describing cloud resources in files, and letting a tool build them. |
| Inheritance (22) | Roles and policies set higher up apply to everything below. |
| Instance, Cloud Run (08) | One running copy of a Cloud Run service. |
| Instance, Compute Engine (06) | Google's word for a virtual machine. |
| Instance template (13) | A recipe for a server. A group makes all its servers from one template. |
| Invalidation (17) | Telling the CDN to forget a cached file. |
| Key ring (21) | A folder of keys in one location. It is never deleted. |
| Key version (21) | One version of a key. The **primary** version encrypts new data. |
| kind (20) | Runs a small Kubernetes cluster inside Docker, for learning and testing. |
| kubectl (20) | The Kubernetes command line. |
| Kubernetes (20) | An open-source system that runs containers on a group of machines and keeps them as you described. |
| Label (01) | A `key=value` tag, like `course=gcp-practicals`, that helps you find things later. |
| Label and selector (20) | A tag on a Pod, and a rule that picks Pods by their tags. |
| Least privilege (03) | Give each identity only the rights it needs, nothing more. |
| Leftover (12) | A resource you forgot. It keeps costing money. |
| Lifecycle rule (04) | An instruction that deletes or moves files after a condition is met. |
| Live and noncurrent (04) | The newest version is live. Older versions are noncurrent. |
| Load balancer (13) | One address in front of many servers, sending each request to a healthy one. |
| Log entry (11) | One line in a log, with a time, a severity and a message. |
| Log-based metric (11) | A metric that counts matching log entries. |
| Logical backup (`pg_dump`) (14) | The database written out as SQL commands. |
| Logs Explorer (11) | The console page to search logs. |
| Machine type (06) | The size of a server, like `e2-micro` (2 shared CPUs, 1 GB memory). |
| Managed instance group (MIG) (13) | A group of identical servers that Google keeps running for you. |
| Manifest (20) | A YAML file that describes what you want. |
| Maximum bytes billed (24) | A limit that makes BigQuery refuse a query that would cost more. |
| Metric (11) | A number measured over time, like errors per minute. |
| metrics-server (20) | Collects CPU and memory use for the HPA. |
| Named port (13) | A name for a port on a group, like `http:80`, that a load balancer uses. |
| Network firewall policy (16) | A named set of firewall rules that you attach to one or more networks. |
| Network tag (05) | A word on a server, like `practicals-web`, that firewall rules can target. |
| NoSQL (07) | A database without fixed tables and columns. |
| Not transitive (15) | A-B and B-C peerings do not connect A to C. |
| Notification channel (11) | Where an alert is sent, like an email address. |
| On-demand pricing (24) | Paying for the bytes each query reads. |
| Optional paid part (05) | A section of a lab with a step that costs money. Every lab makes sense without it. |
| Organisation (22) | The top of the tree, tied to a company's domain. |
| Organisation policy (22) | A guardrail on what may be made, whoever asks. |
| Overlapping ranges (15) | Two networks using the same addresses. They cannot be peered. |
| Peering route (15) | A subnet route that one network learns from its peer. |
| Permission (03) | One action, like `storage.buckets.create`. |
| Persistent disk (06) | The server's disk. `pd-standard` is the cheapest type. |
| Pillar (24) | One area of the framework, like reliability or cost. |
| Plan (10) | A preview of what Terraform will add, change or destroy. |
| Pod (20) | One running copy of your app: one or more containers that run together. |
| Point-in-time recovery (PITR) (14) | Get a database back as it was at any second in a recent window. |
| PostgreSQL (14) | A popular open-source SQL database. |
| Pricing calculator (24) | Google's page for estimating a design's monthly cost. |
| Primary key (14) | The column that names each row uniquely, like `id`. |
| Principal (03) | Who is asking: a user, a group or a service account. |
| Priority (16) | The order rules are checked in. The lowest number is checked first. |
| Private Google Access (05) | Lets servers with no public address reach Google services. |
| Private server (15) | A server with no public address. It can only be reached from inside. |
| Private Service Connect (PSC) (15) | An endpoint at your own internal address that reaches Google APIs or another company's service. |
| Private services access (14) | A private address range in your VPC for Google-managed services like Cloud SQL. |
| Private zone (17) | A zone only your listed networks can see. |
| Project (01) | A box for everything you make. Billing, permissions and clean-up work per project. |
| Project ID (01) | The project's unique name, like `practicals-1225-a1b2c3`. It can never be reused. |
| Project number (02) | A second, numeric name Google gives every project. |
| Provider (10) | The plugin that lets Terraform talk to one cloud. |
| Public access prevention (04) | A switch that stops a bucket from ever becoming public. |
| Public dataset (24) | A BigQuery dataset that Google shares with everyone. |
| Public zone (17) | A zone everyone on the internet can see. It needs a domain you own. |
| Pub/Sub (18) | Google's messaging service. Publishers send to topics, subscribers read from subscriptions. |
| Pull subscription (18) | Messages wait until a program asks for them. |
| Push subscription (18) | Pub/Sub calls your web address with each message. |
| Query (07) | A search, like "every book from 1990 or later". |
| Record (17) | One entry in a zone. **A** gives an IPv4 address, **CNAME** another name, **NS** and **SOA** say who answers for the zone. |
| Region (02) | A place with Google data centres, like `asia-southeast1` (Singapore). |
| Regional MIG (13) | A group whose servers are spread over several zones of one region. |
| Registrar (17) | The company you buy a domain from. |
| Repository (09) | A folder in Artifact Registry. |
| Resource block (10) | One thing Terraform builds, like `google_storage_bucket`. |
| Resource hierarchy (22) | Organisation, then folders, then projects, then resources. |
| Resource requests (20) | How much CPU and memory a Pod asks for. |
| Revision (08) | One deployed version of a Cloud Run service. |
| Role (03) | A named list of permissions, like `roles/viewer`. |
| Role binding (03) | "this principal has this role here". |
| Rollback (19) | Send traffic back to the old revision. |
| Rolling update and rollback (20) | Replace Pods a few at a time, or go back to the version before. |
| Rotation (21) | Making a new primary version on a schedule. |
| Route (05) | Tells traffic where to go next. |
| RPO (recovery point objective) (23) | How much data, in time, you can afford to lose. |
| RTO (recovery time objective) (23) | How long you can afford to be down. |
| Secret (21) | A password, API key or similar value that must stay private. |
| Secret Manager (21) | Google's store for secrets, with versions and IAM. |
| Secret version (21) | One value of a secret. `latest` is the newest enabled one. |
| Secure-by-default policies (22) | Guardrails Google switches on in new organisations. |
| Serial port output (06) | What the server prints to its screen, which you can read from outside. |
| Serverless (08) | You give the cloud your code, and it runs it when called. No server to look after. |
| Service (20) | One stable name and address in front of a group of Pods. |
| Service account (03) | An identity for a program. It has an email address but no password. |
| Service Account Token Creator (03) | The role that allows impersonation of one service account. |
| Service agent (18) | A Google-run service account that a Google service uses in your project. |
| Severity (11) | How serious an entry is: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`. |
| Shared secret (16) | The password both ends of a VPN tunnel use. |
| Shared VPC (16) | One host project's VPC used by many service projects. |
| Shut down a project (12) | Delete the project and everything in it. You can undo it for 30 days. |
| SKU (12) | One priced item on the bill, like one hour of an external IP address. |
| Snapshot (23) | A backup of a disk at one moment, stored outside its zone. |
| Snapshot schedule (23) | A rule that takes snapshots on a timetable and deletes old ones. |
| Soft delete (04) | Deleted files are kept for 7 days in case you need them back. |
| Source deploy (08) | Deploying from code. Google builds the container for you with **Cloud Build**. |
| Spot VM (24) | A cheap server that Google may stop at any time. |
| SQL database (14) | A database of tables with fixed columns. You ask it questions in the SQL language. |
| Startup script (06) | A script that runs every time a server starts. |
| State (10) | Terraform's record of what it built. |
| Static address (06) | A public address you keep until you release it. |
| Structured log (11) | A log entry whose message is JSON with named fields. |
| Subnet (05) | A range of private addresses in one region. |
| Subscription (18) | One reader's copy of every message on a topic. |
| Sustained use discount (24) | An automatic discount for some machine types that run most of the month. |
| Table, row, column (14) | A table is a list of rows (records). Every row has the same columns (fields). |
| Tag (09) | A version label on an image, like `:1` or `:2`. |
| Task (19) | One running copy of a job. A job can run many tasks at once. |
| TERMINATED (06) | Google's word for a stopped server. |
| Terraform (10) | A popular IaC tool that works with Google Cloud, AWS, Azure and many more. |
| Topic (18) | A named channel that messages are sent to. |
| Traffic splitting (19) | Sharing requests between revisions by percent. |
| Transaction (14) | A group of changes that all happen, or none do. |
| Trigger (18) | An Eventarc rule: which events, and where to send them. |
| TTL (time to live) (17) | How many seconds an answer may be remembered. |
| Turbo replication (23) | Faster copying between the two regions of a dual-region bucket, for a fee. |
| Uniform bucket-level access (04) | Permissions come only from IAM on the bucket, never per file. |
| URL map (13) | The load balancer's rules for which backend gets which web address. |
| Variable (10) | A setting you can change without editing the code. |
| Versioning (04) | Cloud Storage keeps old copies of a file when you change or delete it. |
| Virtual environment (venv) (07) | A private folder of Python libraries for one project. |
| Virtual machine (VM) (06) | One server that runs on Google's hardware. Google calls it an **instance**. |
| VPC Network Peering (15) | Joins two VPCs so their private addresses can reach each other. |
| VPC (Virtual Private Cloud) (05) | Your private network inside Google Cloud. It is global. |
| Well-Architected Framework (24) | Google's checklist for good cloud designs, in six pillars. |
| Workflows (19) | Runs steps written in YAML, calling services in order. |
| Zone (02) | One data centre inside a region, like `asia-southeast1-b`. |
