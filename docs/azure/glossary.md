# Glossary

Every new word from the labs, in one place. The number in brackets is the lab where it first appears.

| Word | Meaning |
| --- | --- |
| Action group (11) | Who to tell, and how, when an alert fires. |
| Active geo-replication (14) | A readable copy of the database in another region, kept up to date. |
| Activity (19) | One step of real work in an orchestration. |
| Activity log (11) | A free record of every change to your resources. |
| AKS (Azure Kubernetes Service) (20) | Kubernetes on Azure, with the control plane run by Microsoft. |
| Application Gateway (13) | Azure's web-level load balancer, which can route by path and end HTTPS. |
| Application Insights (08) | Watches an app and records every call, error and timing. |
| ARM template (16) | A JSON file that describes Azure resources, for **Azure Resource Manager** to build. |
| Assignable scopes (22) | Where a custom role may be assigned. |
| Asynchronous replication (23) | Copying data to a second place shortly after, without waiting for it. |
| Auto-registration (17) | Azure adds and removes records for servers in a linked network. |
| Autoscale (13) | Changes the number of servers by rules, for example on CPU. |
| Availability zone (13) | A separate building (or group of buildings) in a region, with its own power, cooling and network. |
| Azure Advisor (24) | Free recommendations for your resources, by pillar. |
| Azure CLI (02) | The `az` command. Every Azure task you can click in the portal has an `az` command too. |
| Azure Firewall (16) | Azure's managed firewall service. |
| Azure Front Door (17) | A global entry point that caches, ends HTTPS, filters attacks and sends users to a healthy origin. |
| Azure Functions (08) | Azure's serverless service. |
| Azure Hybrid Benefit (24) | A discount for using your own Windows Server or SQL Server licences in Azure. |
| Azure landing zone (22) | A ready-made, governed set-up of management groups, policies and networks for a company. |
| Azure Policy (22) | Checks resources against rules when they are made or changed, and on a schedule. |
| Azure Resource Graph (12) | Searches every resource in every region of your subscriptions at once, with KQL. |
| Azure Site Recovery (ASR) (23) | Copies servers to another region and fails them over there. |
| Azure SQL Database (14) | Microsoft SQL Server as a managed service. |
| Azure Well-Architected Framework (24) | Microsoft's guidance for good cloud design, in five pillars. |
| Azure-provided DNS (17) | The free DNS at `168.63.129.16` in every virtual network. |
| Backend pool (13) | The servers a load balancer sends traffic to. |
| Backup (23) | A separate copy of data from a point in time, to restore after damage or deletion. |
| Backup and restore, pilot light, warm standby, active-active (23) | disaster-recovery patterns, from cheapest and slowest to dearest and fastest. |
| Backup policy (23) | When backups run, and how long they are kept. |
| Binding (19) | A ready-made connection to a service, declared on a function, so the code does not need its own storage or queue code. |
| Blob (04) | One file in a container. |
| Budget (01) | A spending limit that sends you an email. It does not stop spending by itself. |
| Cache (17) | A stored copy kept near users, so pages load faster. |
| Callback URL (19) | The secret address that starts a Logic App's Request trigger. |
| Capstone (24) | A final project that uses everything you learned. |
| CIDR block (05) | An address range written like `10.40.0.0/16`. |
| CLI (command line interface) (02) | Typing commands instead of clicking. |
| Cloud Shell (01) | A terminal in your browser, already signed in to your account. |
| Cloud-init (06) | A script that runs the first time a Linux server starts. |
| Cluster (20) | A Kubernetes control plane and its nodes. |
| Cluster autoscaler (20) | Changes the number of nodes when pods do not fit. |
| CNAME (17) | A record that says "this name is another name". |
| Cold start (08) | The short extra wait the first time a function runs after a quiet period. |
| Complete / abandon (18) | Tell Service Bus a message is done (delete it) / give it back to try again. |
| Compliance (22) | Whether existing resources follow the assigned policies. |
| Connector (19) | A ready-made Logic Apps action for a service, like Outlook or SQL. |
| Consumption plan (Logic Apps) (19) | Pay per action run, with 4,000 built-in actions free each month. |
| Container Apps (09) | Runs containers for you, with no servers or cluster to look after. |
| Container Apps job (19) | A container that runs to the end, started by hand, on a schedule, or by events. |
| Container, app (09) | An app packed with everything it needs, so it runs the same everywhere. |
| Container, Cosmos DB (07) | Where items live, like a table. |
| Container, storage (04) | A folder inside a storage account. |
| Control plane (20) | The brain of a cluster: it stores what you asked for and makes it happen. |
| Cosmos DB (07) | Azure's managed database for JSON documents. |
| Cost analysis (12) | The Cost Management page that splits your bill by service, group or resource. |
| Cost Management (12) | Azure's tool to see, break down and limit your spending. |
| Cost Management query (24) | A question to your bill, grouped by service, group, tag or time. |
| Credit (12) | Free money Azure gives new accounts. It pays your bill first. |
| Custom role (22) | Your own role, with exactly the actions you list. |
| Customer-managed key (CMK) (21) | You hold the encryption key, in your Key Vault. |
| Data role (04) | A role, like **Storage Blob Data Contributor**, that lets you read and write the files themselves. |
| Data source (10) | Something Terraform reads but does not manage, like your subscription ID. |
| Dead-letter queue (18) | Where messages go when they cannot be handled or expire, so they are not lost. |
| Deallocate (06) | Stop a server and give its hardware back, so its CPU and memory cost nothing. **Stop** alone keeps billing. |
| Decoupling (18) | Parts of a system that do not need each other to be up at the same time. |
| Default rules (05) | Rules every NSG has. The last one denies everything not allowed above it. |
| Delegation (17) | Telling the registrar which name servers answer for your domain. |
| Delivery count (18) | How many times a message has been handed out. |
| Deployment (20) | Keeps a number of identical pods running and rolls out new versions. |
| Diagnostic setting (11) | Tells a resource where to send its logs and metrics. |
| Directory (tenant) (03) | Your own copy of Entra ID. Its domain ends in `.onmicrosoft.com`. |
| Disaster recovery (DR) (23) | The plan and tools to run again after a region-wide disaster. |
| DNS (Domain Name System) (17) | Turns names into addresses. |
| DNS zone (17) | All the records for one domain. |
| Dockerfile (09) | The recipe for building an image. |
| Durable Functions (19) | An extension of Azure Functions for long, multi-step processes with saved state. |
| Edge location (17) | One of hundreds of Microsoft sites close to users. |
| Effect (22) | What a policy does: `deny`, `audit`, `modify`, `append`, `deployIfNotExists`. |
| Effective routes (15) | The final list of where a network card sends each address range. |
| Encryption at rest (21) | Stored data is encrypted on disk. |
| Endpoint and key (07) | The database's address and its password. |
| Environment (09) | The shared space where container apps run. |
| Event (18) | A short note that something happened. Many handlers may react to it. |
| Event Grid (18) | Pushes events from Azure services (and your own) to handlers. |
| Event Hubs (18) | Takes in and keeps huge streams of events for many readers. |
| Event subscription (18) | Which events go to which handler. |
| Execution (19) | One run of a Container Apps job. |
| Failover (14) | Making the copy the new primary. |
| Failover group (14) | Geo-replication with fixed names, so apps follow the primary after a switch. |
| Filter (rule) (18) | Decides which messages a subscription keeps. |
| Firewall policy (16) | The rules for an Azure Firewall, kept as their own resource. |
| Flex Consumption plan (08) | Pay only while your code runs, with a monthly free amount. |
| Flexible orchestration (13) | The newer kind of scale set, where each server is a normal VM. |
| Forwarded traffic (16) | Traffic that a device (like a firewall) passes on for others. |
| Free offer (SQL) (14) | 100,000 vCore-seconds, 32 GB of data and 32 GB of backups a month for each of up to 10 databases. |
| Function app (08) | The container for one or more functions, with one web address. |
| Gateway transit (16) | Spokes using the hub's gateway through peering. |
| GB-second (08) | One second of run time with 1 GB of memory. The unit Functions bills in. |
| Governance (22) | The rules and controls that keep cloud use safe, legal and affordable. |
| Hardware security module (HSM) (21) | Tamper-proof hardware that keeps keys. Key Vault Premium and Managed HSM use them. |
| Health probe (13) | A regular check the load balancer makes on each server. Servers that fail it get no traffic. |
| Horizontal Pod Autoscaler (HPA) (20) | Changes the number of pods by CPU or other metrics. |
| HTTP trigger (08) | A function that runs when someone calls its web address. |
| Hub and spoke (16) | A network design with one shared hub network and one spoke network per app. |
| Image, container (09) | The packed, read-only file a container starts from. |
| Image, server (06) | The starting disk for a server, for example Ubuntu 24.04. |
| Infrastructure as code (IaC) (10) | Describing cloud resources in files, and letting a tool build them. |
| Ingress (09) | The way traffic gets in to an app from outside. |
| Inheritance (22) | Rules set at a higher scope flow down to lower ones. |
| Initiative (22) | A named set of policy definitions, assigned together. |
| Instance ID (19) | The name of one run of an orchestration. |
| Instance Metadata Service (IMDS) (15) | A private address inside every Azure server that answers questions about the server and hands out managed identity tokens. |
| Internal load balancer (13) | A load balancer with a private front door, for traffic inside the network. |
| Item (07) | One record, written as JSON. |
| JSON (02) | A text format with `{ }` and `" "` that computers read easily. |
| KEDA (19) | The open-source engine that starts and scales containers from event sources like queues. |
| Key (cryptographic) (21) | A value used to encrypt, decrypt, sign or wrap. In Key Vault you use it, but cannot read it. |
| Key Vault (21) | Azure's safe for secrets, keys and certificates. |
| Key wrapping (21) | Encrypting one key with another. Storage wraps its data key with your CMK. |
| kind (20) | Runs a whole Kubernetes cluster inside Docker on your laptop. |
| KQL (Kusto Query Language) (11) | The language for asking questions of logs. Read it left to right, step by step. |
| kubectl (20) | The command-line tool for any Kubernetes cluster. |
| Kubernetes (20) | A system that runs and looks after containers on many servers, from YAML descriptions. |
| Label and selector (20) | A tag on a pod / a rule that picks pods by their tags. |
| Last sync time (23) | Everything written before it is safe in the second region. |
| Least privilege (03) | Give each person or program only the rights it needs. |
| Leftover (12) | A resource you forgot. It keeps costing money. |
| Lifecycle rule (04) | An instruction that moves or deletes files after a number of days. |
| Load balancer (13) | Shares incoming traffic between several servers. |
| Load-balancing rule (13) | Which port on the front door goes to which port on the servers. |
| Log Analytics workspace (11) | Where logs are stored and searched. |
| Logic App (19) | A workflow made of a trigger and actions, built in a designer or JSON. |
| Logical server (14) | A name, sign-in and firewall that holds SQL databases. Not a machine. |
| LRS (locally redundant storage) (04) | Three copies of your data in one data centre. |
| LRS, ZRS, GRS, RA-GRS, GZRS (23) | Storage redundancy options: local, zone, geo, read-access geo, and geo-zone (lab 23, step 7). |
| Managed disk (06) | The server's disk. It is billed even while the server is deallocated. |
| Managed identity (03) | A login for a program, looked after by Azure, with no password. |
| Management group (22) | A container for subscriptions. Rules set on it apply to everything below. |
| Manifest (20) | A YAML file that describes something you want in Kubernetes. |
| Message (18) | A piece of data one part of a system sends to another, to be handled once. |
| Metric (11) | A number over time, like calls per minute. |
| Metric alert (11) | Watches a metric and fires when it crosses a line. |
| metrics-server (20) | Collects CPU and memory use for `kubectl top` and the HPA. |
| MFA (multi-factor authentication) (01) | Signing in needs your password and a code or tap on your phone. |
| Microsoft account (01) | The login you use for Azure, Outlook and other Microsoft services. |
| Microsoft Entra ID (03) | Azure's list of users, groups and program logins. It used to be called Azure Active Directory. |
| Millicore (`m`) (20) | A thousandth of a CPU. |
| NAT gateway (15) | Gives a whole subnet one fixed public address for going out to the internet. |
| Network security group (NSG) (05) | A list of firewall rules on a subnet or a server's network card. |
| Network virtual appliance (NVA) (16) | A device in the network that forwards traffic, like a firewall. Routes to it use the next hop type `VirtualAppliance`. |
| NetworkWatcherRG (12) | A group Azure makes by itself when you make a network. It is free. |
| Next hop (16) | Where traffic goes next on its way. |
| Node (20) | A server in the cluster that runs containers. |
| Node resource group (20) | The group where AKS keeps the cluster's servers, disks and load balancer. |
| Orchestration / orchestrator (19) | The process / the function that decides which steps run, in which order. |
| Origin (17) | Where Front Door gets the real content, here the static website. |
| Output binding (19) | A binding the function writes to, like a blob or a queue. |
| Paired region (23) | The region Azure pairs with yours for geo-redundancy. Southeast Asia's is East Asia (Hong Kong). |
| Partition (18) | One lane of an event stream. |
| Partition key (07) | A field that decides where an item is stored. Give it when you read for the cheapest reads. |
| Pillar (24) | One of reliability, security, cost optimization, operational excellence and performance efficiency. |
| Plan (10) | The preview of what Terraform will add, change or destroy. |
| Platform-managed key (21) | Microsoft holds the encryption key. The default. |
| Pod (20) | One or more containers that run together. The smallest thing Kubernetes runs. |
| Point read (07) | Reading one item by its `id` and partition key. |
| Point-in-time restore (14) | Make a copy of a database as it was at an earlier minute. |
| Poison queue (19) | Where a queue-triggered function's messages go after five failed tries. |
| Policy definition / assignment (22) | The rule / the rule applied to a scope, with parameters. |
| Priority (05) | The order rules are checked in. Lower numbers first. |
| Private DNS zone (15) | A DNS zone that only linked networks can see. It turns a service's normal name into its private address. |
| Private endpoint (15) | A network card in your subnet that is the private address of one service. |
| Private Link (15) | The Azure feature behind private endpoints. |
| Protected item / protected instance (23) | Something a vault backs up. Backup is priced per protected instance. |
| Provider (10) | The Terraform plugin for one platform, here `azurerm` for Azure. |
| Public DNS zone / private DNS zone (17) | A zone the whole internet can ask / a zone only linked networks can ask. |
| Public IP address (05) | An address the internet can reach. Without one, a resource is private. |
| Public network access (14) | Whether the server takes connections from outside private networks at all. |
| Purge protection (21) | Deleted things cannot be erased for good until the retention days end. |
| Queue (18) | Messages wait in order until one receiver takes each one. |
| RBAC (role-based access control) (03) | Decides what each user or program may do, and where. |
| RBAC for Key Vault (21) | Using Azure roles, like Key Vault Secrets User, to control access to what is inside a vault. |
| Readiness and liveness probes (20) | Checks that decide whether a pod gets traffic / gets restarted. |
| Record (17) | One line in a zone, like an `A`, `CNAME` or `MX` record. |
| Recovery plan / test failover (23) | The order of a failover / a practice failover with no effect on production. |
| Recovery point (23) | One backup you can restore from. |
| Recovery Services vault (23) | Azure's store for backups of servers, file shares and databases. |
| Region (01) | A group of Azure data centres in one area. `southeastasia` is Singapore. |
| Registrar (17) | A company that sells domain names. |
| Registry (09) | A store for images. **Azure Container Registry (ACR)** is your private one. |
| Remote build (08) | Azure installs your Python libraries for you during the deploy. |
| Replica (09) | One running copy of the app. |
| Requests and limits (20) | The CPU and memory a container asks for / may use at most. |
| Reservation (24) | A 1- or 3-year commitment to a size in a region, for a large discount. |
| Resource (10) | One thing Terraform manages, like a storage account. |
| Resource group (01) | A folder for resources. Deleting the group deletes everything in it. |
| Resource ID (02) | The full, unique name of anything in Azure. It starts with `/subscriptions/`. |
| Resource lock (22) | `CanNotDelete` or `ReadOnly`, which even owners must remove before acting. |
| Resource logs (11) | A line for every call a resource handles. |
| Retail prices API (24) | Microsoft's public list of every Azure price. |
| Retention (11) | How long logs are kept before they are deleted. |
| Revision (09) | One version of a container app's settings and image. |
| Right-sizing (24) | Changing resources to the size they really need. |
| Role (03) | A named list of allowed actions, like **Reader**, **Contributor** or **Owner**. |
| Role assignment (03) | "this person gets this role at this scope". |
| Route table (user-defined routes, UDR) (16) | Your own routes for a subnet. They win over Azure's default routes. |
| RTO and RPO (14) | How long you may be down, and how much data (in time) you may lose. |
| RU (request unit) (07) | The cost of one database action. Reading one small item by key costs about 1 RU. |
| Run Command (06) | Sends a script to a server through Azure, with no SSH. |
| SAS link (shared access signature) (04) | A link that works for one file, for a short time. |
| Savings plan (24) | A 1- or 3-year commitment to spend an amount per hour on compute, for a discount that follows your usage. |
| Scale out / scale in (13) | Add servers / remove servers. |
| Scale rule (19) | Tells KEDA which event source to watch and how much work one copy can take. |
| Scope (03) | Where a role applies: a subscription, a resource group or one resource. |
| Secret (21) | A value you store and read back, like a password or connection string. |
| Server firewall rule (14) | An address range allowed to reach the server. |
| Serverless (08) | You give Azure code, and it runs only when it is needed. You do not manage servers. |
| Serverless (SQL) (14) | Compute that grows and shrinks with load, and pauses when idle. |
| Service (20) | A stable name and address for a set of pods. |
| Service Bus namespace (18) | Your own Service Bus, holding queues and topics. |
| Service endpoint (15) | Lets a service's firewall recognise traffic from your subnet, and sends that traffic over Microsoft's network. The basic kind is free. |
| Size (06) | How big the server is, for example `Standard_B2ats_v2` (2 CPUs, 1 GB memory). |
| Soft delete (21) | Deleted things are kept for a while and can be recovered. |
| Soft delete (backup) (23) | Deleted backups are kept 14 more days. |
| Spot (24) | Spare capacity at a discount, which Azure can take back at any time. |
| Standard service endpoint (15) | A paid kind of service endpoint with network identifiers and network security perimeter support. |
| State (10) | Terraform's record of what it built. |
| Static website (17) | Plain files (HTML, CSS, images) served straight from storage, with no server code. |
| Storage account (04) | Azure's file storage. It holds containers, and its name is unique across all of Azure. |
| Storage firewall (15) | The network rules of a storage account: default allow or deny, plus allowed subnets and addresses. |
| Subnet (05) | A smaller range inside a virtual network. |
| Subscription (01) | The Azure account that gets the bill. Everything you make belongs to one. |
| System topic (18) | The Event Grid topic an Azure service publishes its events to. |
| Tag, image version (09) | The version name after the `:`, like `hello:v1`. |
| Tag, label (02) | A name and value you stick on a resource, like `Project=azure-practicals`, so you can find it later. |
| Tenant Root Group (22) | The top management group of a directory. |
| Terraform (10) | A popular IaC tool that works with Azure, AWS, Google Cloud and more. |
| Throughput (RU/s) (07) | How many request units per second you have paid for. |
| Throughput unit (18) | The unit of capacity (and price) of an Event Hubs namespace. |
| Time to live (TTL) (18) | How long a message may wait before it expires. |
| Topic and subscription (18) | A topic gives a copy of each message to every subscription. |
| Trade-off (24) | Getting more of one thing by accepting less of another. |
| Traffic Manager (17) | A DNS-based service that answers with the best copy of an app. |
| Transitive (16) | Passed on. Peering is not transitive: A to B and B to C does not give A to C. |
| Trigger (19) | What starts a function or workflow: an HTTP call, a queue message, a timer. |
| TSV (02) | Plain text with tabs between values. Best for saving into a variable. |
| TTL (time to live) (17) | How many seconds others may remember a DNS answer. |
| User-assigned managed identity (21) | A managed identity you make on its own and give to one or more resources. |
| vCore (14) | One virtual CPU. SQL Database prices compute in vCores. |
| Version (21) | Each change to a secret or key makes a new version. The newest is the current one. |
| Versioning (04) | Azure keeps every old copy of a file. |
| Virtual machine (VM) (06) | One server that runs on Azure's hardware. |
| Virtual machine scale set (13) | A group of identical servers that Azure makes and removes for you. |
| Virtual network (VNet) (05) | Your own private network inside Azure. |
| Virtual network peering (16) | Joins two virtual networks so they can reach each other over Microsoft's network. |
| VPN gateway (16) | An encrypted tunnel between an Azure network and an office or a laptop. |
| Workbook (11) | A page of charts and tables built from queries. |
| Zone redundancy (14) | Copies of the database in three availability zones. |
| Zone-redundant (13) | Spread over several zones, so it keeps working if one fails. |
