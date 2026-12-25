# Lab 24: Architecture review and cost

## What you will build

Three things an architect does every week. First, a **BigQuery** query on a public dataset, checked for cost **before** it runs. Second, a review of this course's own design against Google's **Well-Architected Framework**, with the recommendations Google's **Active Assist** gives you for free, plus your budgets and how **committed use discounts** work. Third, your **capstone**: a one-page design of your own app, written with everything from labs 01 to 23.

## Before you start

- [ ] You have done most of labs 01 to 23. The more you did, the easier the capstone.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 90 minutes (half of it writing) | USD 0. BigQuery's first 1 TiB of queries and 10 GiB of storage a month are free, and this lab's query reads well under 1 GiB. Recommendations, budgets and the pricing calculator are free. This lab buys nothing. |

## Steps

### Step 1: Set up the shell

```bash
export PROJECT_ID=$(gcloud config get project)
export REGION=asia-southeast1
mkdir -p lab-files
gcloud services enable bigquery.googleapis.com recommender.googleapis.com
echo "Project: $PROJECT_ID"
```

**You should see:** `Project: practicals-1225-a1b2c3`

### Step 2: Check what a query costs before you run it

**BigQuery** is Google's data warehouse: you ask questions of huge tables in SQL, and pay by the bytes each query reads (on-demand). Google shares many **public datasets**. This one lists US baby names since 1910.

A **dry run** tells you how many bytes a query would read, without running it and without cost:

```bash
bq query --use_legacy_sql=false --dry_run \
  'SELECT name, SUM(number) AS total FROM `bigquery-public-data.usa_names.usa_1910_current` WHERE year >= 2000 GROUP BY name ORDER BY total DESC LIMIT 10'
```

**You should see:** `Query successfully validated. Assuming the tables are not modified, running this query will process ... bytes of data.`, with a number in the low hundreds of millions of bytes (a few tenths of a GB at most). The free tier covers 1 TiB a month, so you could run this query thousands of times for free.

BigQuery stores each **column** separately, and you pay only for the columns you read. `SELECT *` reads every column, so it costs more: always name the columns you need.

### Step 3: Run it, with a safety limit

`--maximum_bytes_billed` makes BigQuery refuse any query that would read more than you allow. Here: 1 GB. The result is saved in a **dataset** (a folder of tables) of your own. The public data lives in the `US` location, so your dataset must be in `US` too.

```bash
bq --location=US mk --dataset --label=course:gcp-practicals --label=lab:24 \
  --description="gcp-practicals lab 24" "$PROJECT_ID:practicals_lab24"
bq query --use_legacy_sql=false --maximum_bytes_billed=1000000000 \
  --destination_table="$PROJECT_ID:practicals_lab24.top_names" --replace \
  'SELECT name, SUM(number) AS total FROM `bigquery-public-data.usa_names.usa_1910_current` WHERE year >= 2000 GROUP BY name ORDER BY total DESC LIMIT 10'
bq head -n 5 "$PROJECT_ID:practicals_lab24.top_names"
```

**You should see** `Dataset 'practicals-1225-a1b2c3:practicals_lab24' successfully created.`, a table of 10 names with totals, and the first 5 rows again from your own table. Dataset names use `_`, not `-`.

### Step 4: Review the course against the Well-Architected Framework

The **Google Cloud Well-Architected Framework** is Google's checklist for good designs. It has six **pillars**. Here is the course's own design, reviewed against them. Read each row, and note one thing you would improve.

| Pillar | What the course does well | What a production design adds |
| --- | --- | --- |
| **Operational excellence** | Everything is a command or Terraform (labs 02, 10), with logs, alerts and dashboards (lab 11), and every lab has a check and a clean-up | A CI/CD pipeline, change reviews, runbooks and on-call |
| **Security, privacy and compliance** | Least-privilege service accounts (03), private servers and IAP (05, 06), private databases (14), firewall policies (16), own keys and secrets (21), IAM conditions (22) | An organisation with guardrails set at the top, no service account keys, audit log reviews |
| **Reliability** | Regional groups with autohealing and autoscaling (13), Kubernetes self-healing (20), Pub/Sub dead letters (18), backups and DR patterns (23) | Measured SLOs, multi-region designs where RTO needs it, restore drills on a schedule |
| **Cost optimization** | A budget alert first (01), always-free and small sizes, clean-up the same day, labels on everything (12) | Budgets per team, right-sizing from recommendations, committed use discounts for steady load |
| **Performance optimization** | Autoscaling (13, 19, 20), Cloud CDN (17), load balancers close to users (13) | Load tests, caching data (Memorystore), choosing regions by where users are |
| **Sustainability** | Serverless that scales to zero (08, 18, 19) and clean-up of idle resources (12) | Low-carbon regions where possible, and switching off non-production at night |

### Step 5: Read Google's recommendations for your project

**Active Assist** looks at how you really use your project and suggests changes. The **Recommender** gives the advice, with an estimated saving or security gain. Two useful ones:

```bash
gcloud recommender recommendations list --project="$PROJECT_ID" --location=global \
  --recommender=google.iam.policy.Recommender \
  --format="table(description, priority, stateInfo.state)"
gcloud recommender recommendations list --project="$PROJECT_ID" --location="${REGION}-b" \
  --recommender=google.compute.instance.IdleResourceRecommender \
  --format="table(description, primaryImpact.costProjection.cost.units)"
```

**You should see** either `Listed 0 items.` or advice like `Replace the current role with a smaller role to cover the permissions needed.` The IAM recommender needs about 90 days of history, and the idle server recommender needs a server that has run a while, so a new project often has none. That is fine: you now know where to look. In the console, the **Recommendation Hub** (search for "Recommendations") shows them all on one page.

### Step 6: Look at your budgets

The budget from lab 01 is still there. Read it from the command line:

```bash
export BILLING=$(gcloud billing projects describe "$PROJECT_ID" --format="value(billingAccountName.basename())")
gcloud billing budgets list --billing-account="$BILLING" \
  --format="table(displayName, amount.specifiedAmount.units, thresholdRules[].thresholdPercent.list())"
```

**You should see:**

```text
DISPLAY_NAME       UNITS  THRESHOLD_PERCENT
practicals-5-usd   5      0.5,0.9,1.0
```

Remember: a budget **emails** you. It does not stop spending by itself.

### Step 7: Know how committed use discounts work (do not buy one)

When a load runs all day, every day, paying the on-demand price is wasteful. Google offers lower prices for a promise:

| Discount | What you promise | Typical saving | Good for |
| --- | --- | --- | --- |
| **Sustained use discount** | Nothing: given by itself to some machine types that run most of the month | Up to about 30% on those types | Older machine families like N1 and N2 |
| **Committed use discount (CUD), resource-based** | A fixed amount of vCPU and memory in one region for 1 or 3 years | Up to about 57%, more for some types | Steady servers and GKE nodes |
| **Committed use discount, spend-based (flexible)** | A fixed amount of spend per hour for 1 or 3 years | Up to about 46% | Steady use that moves between machine types and regions, Cloud Run, Cloud SQL |
| **Spot VMs** | Nothing, but Google may stop them at any time | 60 to 91% | Batch work that can restart |

A commitment **cannot be cancelled**: you pay every month for its whole term, even if you stop using it. Never buy one for a lab or a project you are still learning on. To see that you have none:

```bash
gcloud compute commitments list
```

**You should see:** `Listed 0 items.` Exact discounts change over time and by machine type. Check the [committed use discounts page](https://cloud.google.com/docs/cuds) before you plan with them.

### Step 8: Estimate a design's cost

The **Google Cloud pricing calculator** turns a design into a monthly estimate. Open the [pricing calculator](https://cloud.google.com/products/calculator), and add, all in Singapore (`asia-southeast1`):

1. Cloud Run: 1 million requests a month, 1 vCPU, 512 MiB, 200 ms each.
2. Cloud SQL for PostgreSQL: Enterprise, `db-f1-micro`, 10 GB SSD, zonal.
3. Cloud Storage: 50 GB Standard.

**You should see** a monthly total, with Cloud SQL as the largest part (lab 14 says about USD 13 a month for the instance alone). Now change Cloud SQL to high availability and see the total grow. This is how you show a manager the cost of each reliability choice before anything is built.

### Step 9: Write your capstone design

Pick an app you know: a clinic's booking site, a school's homework portal, a shop. Copy the template and fill in every `TODO`:

```bash
cp -n labs/24-architecture-and-cost/capstone-template.md lab-files/capstone.md
grep -c "TODO" lab-files/capstone.md
```

**You should see** a number, like `24`: that is how many `TODO`s are left. Open the file in the Cloud Shell Editor (**Open Editor** at the top of Cloud Shell, then `lab-files/capstone.md`), write your design, and run the `grep` line again until it prints `0`. `cp -n` never overwrites a file you already started.

Good capstones are short and specific: "Cloud Run, because traffic is spiky and drops to zero at night" beats "Cloud Run, because it is good".

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `BigQuery error in query operation: ... Access Denied` | The BigQuery service was just switched on | Wait one minute and try again |
| `Query exceeded limit for bytes billed: 1000000000` | The query reads more than your limit | Good: the limit worked. Read fewer columns or add a `WHERE` |
| `Cannot read and write in different locations: source: US, destination: asia-southeast1` | Your dataset is not in `US` | Run `bq rm -r -f -d "$PROJECT_ID:practicals_lab24"`, then step 3 again with `--location=US` |
| `Already Exists: Dataset ...` | You ran step 3 before | Fine. The query's `--replace` overwrites the table |
| `PERMISSION_DENIED` from the recommender | The Recommender service is not on yet | Run step 1 again and wait one minute |
| No budget listed in step 6 | Lab 01, Part F was skipped, or the budget is on another billing account | Do lab 01, Part F. It takes two minutes |
| `grep` prints `0` but the check fails | `lab-files/capstone.md` is missing a section | Run `diff <(grep '^## ' labs/24-architecture-and-cost/capstone-template.md) <(grep '^## ' lab-files/capstone.md)` to see which heading is missing |

## Check

```bash
bash labs/24-architecture-and-cost/check.sh
```

**You should see:** `PASS: practicals_lab24.top_names exists and lab-files/capstone.md has all 8 sections and no TODO left`

## Clean up

The script deletes the BigQuery dataset and its table. It keeps `lab-files/capstone.md`, because that is your work: copy it somewhere safe before you shut the project down (lab 12, step 6).

```bash
bash labs/24-architecture-and-cost/cleanup.sh
```

**You should see:** `Deleted the BigQuery dataset practicals_lab24 (your capstone file is kept)`

## New words

- **BigQuery:** Google's data warehouse for SQL questions on very large tables.
- **Public dataset:** a BigQuery dataset that Google shares with everyone.
- **Dataset:** a folder of BigQuery tables, in one location.
- **On-demand pricing:** paying for the bytes each query reads.
- **Dry run:** checking a query and its cost without running it.
- **Columnar storage:** each column stored apart, so a query reads only the columns it names.
- **Maximum bytes billed:** a limit that makes BigQuery refuse a query that would cost more.
- **Well-Architected Framework:** Google's checklist for good cloud designs, in six pillars.
- **Pillar:** one area of the framework, like reliability or cost.
- **Active Assist and Recommender:** Google's suggestions for saving money and tightening security, from your real use.
- **Committed use discount (CUD):** a lower price for a promise of 1 or 3 years of use. It cannot be cancelled.
- **Sustained use discount:** an automatic discount for some machine types that run most of the month.
- **Spot VM:** a cheap server that Google may stop at any time.
- **Pricing calculator:** Google's page for estimating a design's monthly cost.
- **Capstone:** a final project that brings everything together.

## What you learned

- Check a query's cost with a dry run, and cap it with a bytes limit, before you run it.
- How to review a design pillar by pillar, and where Google's own recommendations and your budgets live.
- Discounts reward steady use, but commitments cannot be undone, so estimate first and commit last.

**Try it yourself:** change the query in step 3 to find the most popular names in one year of your choice (`WHERE year = 2010`), run it as a dry run first, and compare the bytes with step 2. Why is it the same, even though fewer rows match? (Hint: think about columns.)
