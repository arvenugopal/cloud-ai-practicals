# Lab 24: Well-Architected and cost review

## What you will build

Nothing big, on purpose. This last lab is about judging designs, the core of an architect's job:

- you read **Azure Advisor**'s recommendations and ask **Cost Management** what the course cost, by service and by lab tag;
- you compare **pay-as-you-go**, **reservations** and **savings plans** with Microsoft's own price list;
- you set a **budget** on a resource group;
- you review this course's own design against the five pillars of the **Azure Well-Architected Framework**;
- you design a small system yourself (the **capstone**), using everything from labs 01 to 23.

## Before you start

- [ ] Labs 01 to 12 are done. Labs 13 to 23 help a lot for the capstone.
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 90 minutes (45 for the steps, 45 for the capstone) | USD 0. Advisor, Cost Management, budgets and the retail price list are free. The lab makes one empty resource group with a budget. |

This lab has no optional paid part.

## Why this matters

Anyone can make resources. An architect makes **trade-offs**: more reliability costs more, tighter security can slow teams down, the cheapest option may not scale. The **Azure Well-Architected Framework** gives five questions to ask of every design:

| Pillar | The question |
| --- | --- |
| **Reliability** | Does it keep working, and recover, when parts fail? |
| **Security** | Are data and access protected, and can we see attacks? |
| **Cost optimization** | Do we pay only for the value we get? |
| **Operational excellence** | Can a small team deploy, watch and fix it safely? |
| **Performance efficiency** | Does it meet demand, and grow with it, without waste? |

## Steps

### Step 1: Set up the shell

```bash
export LOCATION=southeastasia
export RG=practicals-lab24-rg
export SUB_ID=$(az account show --query id -o tsv)
export MY_EMAIL="you@example.com"   # change this to your email
mkdir -p lab-files
az group create --name "$RG" --location "$LOCATION" \
  --tags Project=azure-practicals Lab=24 -o none
echo "Subscription: $SUB_ID  Email: $MY_EMAIL"
```

**You should see** your subscription ID and your email. If it still says `you@example.com`, edit the line and run the block again.

### Step 2: Read Azure Advisor's recommendations

**Azure Advisor** looks at your resources every day and suggests improvements in categories that match the pillars. The CLI shows four of them (Cost, Security, HighAvailability for reliability, Performance); the portal also shows **Operational excellence**.

```bash
for category in Cost Security HighAvailability Performance; do
  echo "== $category"
  az advisor recommendation list --category "$category" \
    --query "[].{Impact:impact, Problem:shortDescription.problem, Resource:impactedValue}" -o table
done
```

**You should see** four headings. Under some of them, recommendations such as `Enable MFA for accounts with owner permissions on your subscription` or `Right-size or shut down underutilized virtual machines`. Empty lists are normal if you cleaned up after every lab: Advisor has little to look at.

For each one, ask: is the advice right for this resource? Advisor does not know your RTO, budget or plans; you do.

### Step 3: Ask Cost Management what the course cost

The **Cost Management query API** answers questions about your bill. `az rest` sends it the question in a JSON file. Read the two questions first:

```bash
cat labs/24-well-architected-and-cost-review/cost-by-service.json
az rest --method post \
  --url "https://management.azure.com/subscriptions/$SUB_ID/providers/Microsoft.CostManagement/query?api-version=2023-11-01" \
  --body @labs/24-well-architected-and-cost-review/cost-by-service.json \
  --query "properties.{Columns:columns[].name, Rows:rows}" -o json
```

**You should see** the column names (`Cost`, `ServiceName`, `Currency`) and one row per service you used this month, most expensive first, for example `[0.0123, "Virtual Network", "USD"]`. With the free amounts and clean-ups, most rows are `0` or a few cents. Costs appear 8 to 24 hours after use.

Now the same question, grouped by the `Lab` tag that every lab put on its resources:

```bash
az rest --method post \
  --url "https://management.azure.com/subscriptions/$SUB_ID/providers/Microsoft.CostManagement/query?api-version=2023-11-01" \
  --body @labs/24-well-architected-and-cost-review/cost-by-lab.json \
  --query "properties.rows" -o json
```

**You should see** rows like `[0.0105, "lab", "13", "USD"]`: the cost of each lab this month. This is why every lab tagged its resources: tags turn a bill into answers. Rows with an empty tag are costs not tagged by a lab.

The same views are in the portal: **Cost Management**, **Cost analysis**, then **Group by** service, resource group or tag.

### Step 4: Put a budget on one resource group

Budgets can watch a subscription (lab 01) or a single resource group, so each team or project gets its own alert. This one emails you if the group's cost passes USD 1.

```bash
START=$(date -u +%Y-%m-01)
END=$(date -u -d "$START +1 year" +%Y-%m-%d)
cat > lab-files/lab24-budget.json <<JSON
{
  "properties": {
    "category": "Cost",
    "amount": 1,
    "timeGrain": "Monthly",
    "timePeriod": {"startDate": "${START}T00:00:00Z", "endDate": "${END}T00:00:00Z"},
    "notifications": {
      "actual-100-percent": {
        "enabled": true, "operator": "GreaterThan", "threshold": 100,
        "thresholdType": "Actual", "contactEmails": ["$MY_EMAIL"]
      }
    }
  }
}
JSON
az rest --method put \
  --url "https://management.azure.com/subscriptions/$SUB_ID/resourceGroups/$RG/providers/Microsoft.Consumption/budgets/practicals-lab24-budget?api-version=2023-05-01" \
  --body @lab-files/lab24-budget.json --query "properties.amount" -o tsv
```

**You should see:** `1.0` (or `1`)

### Step 5: Compare pay-as-you-go, reservations and savings plans

Microsoft publishes every price in a public **retail prices API** that needs no sign-in. This asks for the prices of the `Standard_B2als_v2` server size (2 CPUs, 4 GB) in Southeast Asia, including the savings plan prices:

```bash
# real account only
curl -s "https://prices.azure.com/api/retail/prices?api-version=2023-01-01-preview&\$filter=armRegionName%20eq%20'southeastasia'%20and%20armSkuName%20eq%20'Standard_B2als_v2'%20and%20serviceName%20eq%20'Virtual%20Machines'" \
  > lab-files/lab24-prices.json
python3 - lab-files/lab24-prices.json <<'PY'
import json, sys
items = json.load(open(sys.argv[1]))["Items"]
for i in items:
    if i["productName"].endswith("Windows") or "Spot" in i["meterName"] or "Low Priority" in i["meterName"]:
        continue
    if i["type"] == "Consumption":
        print(f"Pay as you go:      USD {i['retailPrice']:.4f} an hour")
        for plan in i.get("savingsPlan") or []:
            print(f"Savings plan {plan['term']:>7}: USD {plan['retailPrice']:.4f} an hour")
    elif i["type"] == "Reservation":
        hours = 8760 * (3 if i["reservationTerm"] == "3 Years" else 1)
        print(f"Reservation {i['reservationTerm']:>8}: USD {i['retailPrice']:.0f} up front = USD {i['retailPrice'] / hours:.4f} an hour")
PY
```

**You should see** (prices from December 2026; yours may differ):

```text
Pay as you go:      USD 0.0472 an hour
Savings plan  1 Year: USD 0.0321 an hour
Savings plan 3 Years: USD 0.0208 an hour
Reservation   1 Year: USD 244 up front = USD 0.0279 an hour
Reservation  3 Years: USD 459 up front = USD 0.0175 an hour
```

The order of the lines can differ. What they mean, for one server running all the time:

| Option | You promise | Saving here | Flexibility |
| --- | --- | --- | --- |
| **Pay as you go** | Nothing | 0 % | Stop any time |
| **Savings plan** (1 or 3 years) | To spend a fixed amount **per hour** on compute, any size, any region | 32 % / 56 % | High: the discount follows your usage across VM sizes, regions, App Service, Functions Premium and more |
| **Reservation** (1 or 3 years) | To pay for **this size in this region** | 41 % / 63 % | Lower: one size family and region (you can exchange or, within limits, cancel) |
| **Spot** | Nothing; Azure can take the server back at any time | Varies, often large | Only for work that can stop |

Rules of thumb: first right-size and switch off what you do not need (Advisor), then cover the steady base load with reservations or a savings plan, and let the peaks run on pay-as-you-go. Never reserve for a lab or a test: you pay for the whole term even if you delete the server. The **Azure Hybrid Benefit** gives a further discount if you bring your own Windows Server or SQL Server licences.

### Step 6: Review this course against the five pillars

Nothing to type. This is how a design review sounds. Read each row, and add one point of your own to each pillar.

| Pillar | What the course did well | What a real system would add |
| --- | --- | --- |
| Reliability | Zones and a load balancer with health probes (13), geo-replication (14), backups and RA-GRS (23), queues with dead-lettering (18) | Two regions for the app itself; test failovers; health-based routing with Front Door (17) |
| Security | MFA (01), least-privilege roles (03, 22), no public addresses on servers (06), Run Command instead of SSH, managed identities (15, 21), private networking (15), Key Vault (21) | Microsoft Defender for Cloud; Entra-only sign-in to SQL; a web application firewall; Bastion; logs sent to a SIEM |
| Cost optimization | Budget alerts (01, 24), free tiers, scale to zero (08, 09, 19), autoscale (13, 20), tags on every resource, clean-up kit and leftover finder (12) | Reservations or savings plans for steady load; right-sizing reviews each month; cost owners per team |
| Operational excellence | One group per lab, everything as commands, infrastructure as code (10), ARM templates (16, 17, 19), automated tests in CI, logs and alerts (11) | One-click deployment pipelines per environment; Bicep or Terraform for everything; runbooks for incidents |
| Performance efficiency | Autoscale (13, 20), serverless (08, 19), caching at the edge (17), event-driven design (18) | Load tests before launch; performance targets per page; a CDN for all static content |

For a structured review of your own workloads, Microsoft offers a free online **Well-Architected Review** assessment on Microsoft Learn.

### Step 7: Design the capstone

Copy the template and fill it in. It describes a small online bookshop in Singapore with real requirements (RTO, RPO, data residency, budget).

```bash
cp labs/24-well-architected-and-cost-review/capstone-template.md lab-files/lab24-capstone.md
grep -c TODO lab-files/lab24-capstone.md
```

**You should see** a number of `TODO`s, about 40. Open the file with `code lab-files/lab24-capstone.md` (Cloud Shell's editor) or `nano`, and replace every `TODO`. Work section by section. Use the pricing calculator for the cost table.

When you are done, this shows how many `TODO`s are left:

```bash
grep -c TODO lab-files/lab24-capstone.md || echo "No TODO left. Well done."
```

**One possible design** (read it only after you have tried):

| Need | One reasonable choice |
| --- | --- |
| RTO, RPO, availability | 1 hour, 5 minutes, 99.9 % |
| Entry | Front Door (Standard tier, USD 35 a month; or Premium for the managed web application firewall) |
| Web shop and API | Container Apps in Singapore, at least 2 replicas across zones, scaling on HTTP load |
| Database | Azure SQL Database, General Purpose, zone-redundant, with a geo-replica in East Asia in a failover group (meets RPO 5 minutes, RTO 1 hour) |
| Covers and invoices | Storage with ZRS, private endpoint, and a lifecycle rule to cool tier after 90 days. Or GZRS if the files must survive a region loss |
| Background work | Service Bus Standard queue (dead-lettering) and a Container Apps job or Function that sends emails and makes invoices |
| Secrets | Key Vault with RBAC; managed identities for every app; no keys in config |
| Network | Hub and spoke; private endpoints for SQL, Storage and Key Vault; NAT gateway for outbound |
| Operations | Log Analytics with alerts on errors and latency; budgets per resource group; policies for Singapore and required tags; a lock on the database group |
| DR | Warm standby: in a disaster, fail over the SQL failover group and start the app in East Asia from the same template; Front Door moves users |

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| Step 2 shows only empty tables | Nothing to advise on (you cleaned up), or Advisor has not run yet | Normal. Advisor refreshes about once a day |
| `(RBACAccessDenied)` or `401` in step 3 | Cost data needs billing read rights | Sign in with the account you used to sign up (lab 01) |
| `(BadRequest) ... Cost Management is not supported` or empty rows in step 3 | Some offer types, or a brand-new subscription, have no cost data yet | Wait 24 hours and try again, or use the portal's Cost analysis |
| `Budget start date must be ... first of the month` | The date was changed | Copy step 4 again |
| `Value cannot be null ... contactEmails` | `MY_EMAIL` is empty | Run step 1 with your own email |
| Step 5 prints nothing | The price list's answer changed shape, or the network failed | Run `head -c 300 lab-files/lab24-prices.json` to see what came back |

## Check

```bash
bash labs/24-well-architected-and-cost-review/check.sh
```

**You should see:** `PASS: practicals-lab24-rg has a budget of USD 1, and your capstone design has no TODO left`. If you have not finished the capstone, the check says how many `TODO`s are left.

## Clean up

```bash
bash labs/24-well-architected-and-cost-review/cleanup.sh
```

**You should see:** `Deleted resource group practicals-lab24-rg`. Your capstone stays in `lab-files/lab24-capstone.md` (copy it somewhere safe; Cloud Shell can lose files).

You have finished the course. Run the clean-up kit once more (`make cleanup-plan`, then `make nuke`) to be sure nothing is left running.

## New words

- **Azure Well-Architected Framework:** Microsoft's guidance for good cloud design, in five pillars.
- **Pillar:** one of reliability, security, cost optimization, operational excellence and performance efficiency.
- **Trade-off:** getting more of one thing by accepting less of another.
- **Azure Advisor:** free recommendations for your resources, by pillar.
- **Cost Management query:** a question to your bill, grouped by service, group, tag or time.
- **Retail prices API:** Microsoft's public list of every Azure price.
- **Reservation:** a 1- or 3-year commitment to a size in a region, for a large discount.
- **Savings plan:** a 1- or 3-year commitment to spend an amount per hour on compute, for a discount that follows your usage.
- **Spot:** spare capacity at a discount, which Azure can take back at any time.
- **Right-sizing:** changing resources to the size they really need.
- **Azure Hybrid Benefit:** a discount for using your own Windows Server or SQL Server licences in Azure.
- **Capstone:** a final project that uses everything you learned.

## What you learned

- Every design is a set of trade-offs; the five pillars make them visible.
- Tags, budgets and Cost Management queries turn a bill into answers and early warnings.
- Reservations and savings plans can save 30 to 60 % on steady load, but only after right-sizing.
- You can now take a business brief and turn it into an Azure design, with costs and risks written down.

**Try it yourself:** pick one of your own real projects. Write its RTO, RPO and monthly budget, then fill in sections 3 to 5 of the capstone template for it.
