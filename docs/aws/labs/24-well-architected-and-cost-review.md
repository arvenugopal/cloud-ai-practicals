# Lab 24: Well-Architected and cost review

## What you will build

The habits of an architect, using free AWS tools:

1. **Cost allocation tags** and a **tag-filtered budget**, so every dollar can be traced to a project.
2. A **Well-Architected Tool** review of a workload, with answers, risks and a **milestone**.
3. A tour of **Compute Optimizer**, **Trusted Advisor** and the ways to pay less (**Savings Plans**, **Reserved Instances**, **Spot**).
4. A **capstone design**: an architecture for a real-looking brief, using what you built in labs 13 to 23, with its cost.

## Before you start

- [ ] Labs 01 to 12 are done, and as many of labs 13 to 23 as you like.
- [ ] You are in CloudShell as your admin user, in `~/aws-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 90 minutes (half of it is the design exercise, on paper) | USD 0. Cost allocation tags, budgets without actions, the Well-Architected Tool and Compute Optimizer's standard recommendations are free. The S3 bucket holds nothing. |

Prices are from the [AWS Budgets](https://aws.amazon.com/aws-cost-management/aws-budgets/pricing/), [Well-Architected Tool](https://aws.amazon.com/well-architected-tool/pricing/) and [Compute Optimizer](https://aws.amazon.com/compute-optimizer/pricing/) pricing pages, checked in December 2026. This lab has no optional paid part.

## Why this matters

The **AWS Well-Architected Framework** is how AWS (and the Solutions Architect exam) judges a design. It has six **pillars**:

| Pillar | The question it asks | Where you met it |
| --- | --- | --- |
| Operational excellence | Can we run, watch and change it safely? | Labs 10, 11 |
| Security | Is every layer protected, with least privilege and encryption? | Labs 03, 15, 21, 22 |
| Reliability | Does it survive failures and recover? | Labs 13, 14, 23 |
| Performance efficiency | Does it use the right resources, and scale? | Labs 13, 17, 19, 20 |
| Cost optimization | Does it avoid waste, and pay the lowest price that works? | Labs 01, 12, this lab |
| Sustainability | Does it use no more energy and hardware than needed? | Labs 08, 19 (serverless), 13 (scale in) |

## Steps

### Step 1: Set up the shell

```bash
export AWS_REGION=ap-southeast-1
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
BUCKET="practicals-review-${ACCOUNT_ID}"
mkdir -p lab-files
echo "Account: $ACCOUNT_ID"
```

**You should see:** `Account: 123456789012`

### Step 2: See what the tags can find

Every lab tagged its resources `Project=aws-practicals` and `Lab=NN`. Make one more tagged thing, with a second tag that a finance team would use, then ask AWS for everything with the project tag:

```bash
aws s3api create-bucket --bucket "$BUCKET" --create-bucket-configuration LocationConstraint="$AWS_REGION" > /dev/null
aws s3api put-bucket-tagging --bucket "$BUCKET" \
  --tagging 'TagSet=[{Key=Project,Value=aws-practicals},{Key=Lab,Value=24},{Key=CostCenter,Value=training}]'
aws resourcegroupstaggingapi get-resources --tag-filters Key=Project,Values=aws-practicals \
  --query "ResourceTagMappingList[].ResourceARN" --output text | tr '\t' '\n' | cut -d: -f3 | sort | uniq -c
```

**You should see** a count per service, at least `1 s3`, and more if resources from other labs still exist.

### Step 3: Turn the tags into bill columns

A tag shows up in the bill only after you **activate** it as a **cost allocation tag**. It then appears in Cost Explorer and in budgets from about 24 hours later, for costs from that moment on.

```bash
# real account only
aws ce list-cost-allocation-tags --tag-keys Project Lab CostCenter \
  --query "CostAllocationTags[].[TagKey,Status]" --output text
aws ce update-cost-allocation-tags-status --cost-allocation-tags-status \
  TagKey=Project,Status=Active TagKey=Lab,Status=Active TagKey=CostCenter,Status=Active
```

**You should see** each tag `Inactive`, then nothing (it worked). If a tag is missing from the list, AWS has not seen it in a bill yet; try again tomorrow.

In the console, **Billing and Cost Management**, **Cost Explorer**, choose **Group by: Tag**, **Project**: each project's cost, by day. A budget can watch one tag too:

### Step 4: Make a budget for one project

```bash
cat > lab-files/project-budget.json <<'JSON'
{
  "BudgetName": "practicals-project-tag",
  "BudgetLimit": {"Amount": "2", "Unit": "USD"},
  "TimeUnit": "MONTHLY",
  "BudgetType": "COST",
  "CostFilters": {"TagKeyValue": ["user:Project$aws-practicals"]}
}
JSON
aws budgets create-budget --account-id "$ACCOUNT_ID" --budget file://lab-files/project-budget.json
aws budgets describe-budgets --account-id "$ACCOUNT_ID" \
  --query "Budgets[].[BudgetName,BudgetLimit.Amount,TimeUnit]" --output table
```

**You should see** a table with `practicals-5-usd` (lab 01, the whole account) and `practicals-project-tag` (only things tagged `Project=aws-practicals`). `user:` marks a tag you made, as opposed to AWS's own `aws:` tags.

### Step 5: Review a workload with the Well-Architected Tool

The **Well-Architected Tool** walks you through the framework's questions for one **workload**, records your answers, and lists **high** and **medium risks**. Make a workload for the capstone design in step 8:

```bash
# real account only
WORKLOAD_ID=$(aws wellarchitected create-workload --workload-name practicals-capstone \
  --description "Capstone design from aws-practicals lab 24" --environment PREPRODUCTION \
  --aws-regions ap-southeast-1 --review-owner "$(aws sts get-caller-identity --query Arn --output text)" \
  --lenses wellarchitected --tags Project=aws-practicals,Lab=24 --query WorkloadId --output text)
aws wellarchitected list-answers --workload-id "$WORKLOAD_ID" --lens-alias wellarchitected \
  --pillar-id costOptimization --query "AnswerSummaries[].[QuestionId,QuestionTitle]" --output text | head -n 4
```

**You should see** the first cost questions, such as `cloud-financial-management  How do you implement cloud financial management?`

Answer the first cost question with its first two best practices, then read the risk counts:

```bash
# real account only
QUESTION=$(aws wellarchitected list-answers --workload-id "$WORKLOAD_ID" --lens-alias wellarchitected \
  --pillar-id costOptimization --query "AnswerSummaries[0].QuestionId" --output text)
aws wellarchitected get-answer --workload-id "$WORKLOAD_ID" --lens-alias wellarchitected --question-id "$QUESTION" \
  --query "Answer.Choices[0:3].[ChoiceId,Title]" --output text
# shellcheck disable=SC2046
aws wellarchitected update-answer --workload-id "$WORKLOAD_ID" --lens-alias wellarchitected --question-id "$QUESTION" \
  --selected-choices $(aws wellarchitected get-answer --workload-id "$WORKLOAD_ID" --lens-alias wellarchitected \
    --question-id "$QUESTION" --query "Answer.Choices[0:2].ChoiceId" --output text) \
  --notes "Budgets per project tag (lab 24), clean-up kit (lab 12)" --query "Answer.Risk" --output text
aws wellarchitected create-milestone --workload-id "$WORKLOAD_ID" --milestone-name "first review" \
  --query MilestoneNumber --output text
aws wellarchitected get-lens-review --workload-id "$WORKLOAD_ID" --lens-alias wellarchitected \
  --query "LensReview.RiskCounts" --output json
```

**You should see** the question's first choices (best practices), then a risk such as `MEDIUM` for your answer, a milestone number `1`, and risk counts such as `{"UNANSWERED": 57, "MEDIUM": 1}`.

Open **Well-Architected Tool** in the console, then **practicals-capstone**, to answer the other questions by clicking. Each high or medium risk links to an **improvement plan**. A **milestone** freezes the review as it is today, so you can show progress later.

### Step 6: Let AWS look for savings

| Tool | What it finds | Cost |
| --- | --- | --- |
| **Compute Optimizer** | Servers, Auto Scaling groups, EBS disks, Lambda functions and RDS databases that are too big or too small, from 14 days of CloudWatch data | Free for the standard recommendations; you opt in once |
| **Trusted Advisor** | Checks across cost, security, fault tolerance, performance and service limits, such as idle load balancers or open ports. Basic support gets the core security and service limit checks; Business support and up get all of them | Included in your support plan |
| **Cost Explorer** | Where the money went, by service, tag, account, day; forecasts | Free in the console; USD 0.01 per API call |
| **Cost Anomaly Detection** | An unusual jump in spend, by email | Free |

Opt in to Compute Optimizer (free; it needs about 14 days of data before it shows anything):

```bash
# real account only
aws compute-optimizer update-enrollment-status --status Active --query status --output text
aws compute-optimizer get-enrollment-status --query status --output text
```

**You should see:** `Active` twice.

### Step 7: Know the ways to pay less

| Option | You promise | Saving against On-Demand | Good for |
| --- | --- | --- | --- |
| **On-Demand** | Nothing | 0 % | Short, spiky or new workloads (this course) |
| **Compute Savings Plan** | A USD amount an hour for 1 or 3 years, any instance family, region, Fargate or Lambda | Up to 66 % | Steady use that may change shape |
| **EC2 Instance Savings Plan** | A USD amount an hour for one instance family in one region | Up to 72 % | Steady use of one family |
| **Reserved Instances** | One instance type (or a DB, cache, ...) for 1 or 3 years | Up to 72 % | RDS, ElastiCache, OpenSearch and other services Savings Plans do not cover |
| **Spot Instances** | Nothing, but AWS can take the server back with 2 minutes' notice | Up to 90 % | Batch jobs, CI, stateless workers in an Auto Scaling group |

The order that saves the most: first **turn off** and **right-size** (Compute Optimizer), then use **Spot** where interruptions are fine, then cover the steady rest with **Savings Plans**. Accounts on the Free plan cannot buy Savings Plans or Reserved Instances.

### Step 8: Capstone design

You are the architect for a Singapore online shop, "Kopi Corner". The brief:

- Web shop and API, 2,000 orders a day, 20 times more during a sale weekend.
- Order data must not be lost (RPO 5 minutes) and the shop may be down at most 1 hour (RTO 1 hour). Customer data stays in Singapore.
- Product photos for visitors all over South-East Asia.
- Card payments go to a payment company; staff log in with MFA; three teams (shop, payments, data) must not break each other's systems.
- Budget: as little as possible when nobody is buying.

Draw it on paper (boxes and arrows) and fill in this table:

| Need | Your choice | Lab | Pillar |
| --- | --- | --- | --- |
| Compute for the web shop | | | |
| Scaling for the sale weekend | | | |
| Database for orders | | | |
| Meeting RPO 5 minutes and RTO 1 hour | | | |
| Photos worldwide | | | |
| Order processing without losing orders | | | |
| Secrets and encryption | | | |
| Network layout | | | |
| Teams that must not break each other | | | |
| Watching it and paying less | | | |

Then answer three questions in the Well-Architected Tool (step 5), one each for reliability, security and cost, for your design.

<details>
<summary>One good answer (open it after you try)</summary>

| Need | A good choice | Lab | Pillar |
| --- | --- | --- | --- |
| Compute for the web shop | Containers on ECS Fargate (or EC2 in an Auto Scaling group) in private subnets, behind an Application Load Balancer, in 2 to 3 AZs | 09, 13 | Reliability, performance |
| Scaling for the sale weekend | Target tracking on CPU or requests per target, scheduled scaling before the sale | 13 | Performance, cost |
| Database for orders | RDS PostgreSQL Multi-AZ, encrypted, private, password in Secrets Manager; a read replica for reports | 14, 21 | Reliability, security |
| Meeting RPO 5 minutes and RTO 1 hour | Automated backups with point-in-time recovery (RPO about 5 minutes); AWS Backup daily copies; a tested restore runbook. Within one region this meets both; a pilot light in another region adds protection against a region failure | 23 | Reliability |
| Photos worldwide | S3 private bucket behind CloudFront with OAC | 17 | Performance, security |
| Order processing without losing orders | API Gateway and Lambda put orders in SQS with a DLQ; Step Functions for payment, stock and shipping; EventBridge for "order placed" events | 18, 19 | Reliability |
| Secrets and encryption | KMS customer managed key, SSE-KMS on buckets, Secrets Manager with rotation | 21 | Security |
| Network layout | VPC with public subnets (load balancer only) and private subnets (apps, database); S3 and DynamoDB gateway endpoints; NAT gateway only if apps need the internet | 05, 15 | Security, cost |
| Teams that must not break each other | One account per team and per stage in AWS Organizations, SCP guardrails (Singapore only), IAM Identity Center logins | 22 | Security |
| Watching it and paying less | CloudWatch alarms and dashboards; tags and budgets per team; Compute Optimizer; Savings Plans after three months of steady use | 11, 24 | Operations, cost |

A rough monthly cost in Singapore at quiet times: ALB about USD 18, two small Fargate tasks about USD 22, RDS `db.t4g.micro` Multi-AZ with 20 GB about USD 43, a NAT gateway about USD 43 (or nothing with endpoints only), plus a few dollars for S3, CloudFront, SQS, Lambda and KMS. The NAT gateway is the biggest single item to question.

</details>

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `DuplicateRecordException` ... `practicals-project-tag` | The budget exists from an earlier try | Carry on |
| `AccessDeniedException` on `ce` or `budgets` commands | Billing access is off for IAM users | As root: **Account**, **IAM user and role access to Billing information**, **Activate** |
| `ValidationException` ... `Tag keys not found` on `update-cost-allocation-tags-status` | AWS has not seen the tag on a bill yet | Wait a day and run step 3 again |
| `ConflictException` ... `practicals-capstone` | The workload exists from an earlier try | Run the clean-up, or use the existing one: `aws wellarchitected list-workloads` |
| `OptInRequiredException` from Compute Optimizer | The account is not opted in yet | Run the `update-enrollment-status` line in step 6 |

## Check

```bash
bash labs/24-well-architected-and-cost-review/check.sh
```

**You should see:** `PASS: practicals-review-123456789012 carries Project, Lab and CostCenter tags, and budget practicals-project-tag watches the Project tag`

On a real account, the check also looks for the `practicals-capstone` workload.

## Clean up

```bash
bash labs/24-well-architected-and-cost-review/cleanup.sh
```

**You should see:** `Deleted the lab 24 bucket, budget and Well-Architected workload`. The cost allocation tags stay active; they cost nothing and keep your bill readable.

## New words

- **Well-Architected Framework and pillars:** AWS's six-part checklist for good designs.
- **Well-Architected Tool, workload, lens, milestone:** the free console tool; the system you review; a set of questions (the framework is the main lens); a saved snapshot of a review.
- **High and medium risk:** answers that show a best practice is missing.
- **Cost allocation tag:** a tag activated for billing, so costs can be grouped by it.
- **Compute Optimizer:** free recommendations to right-size servers, disks, functions and databases.
- **Trusted Advisor:** AWS's checks for cost, security, fault tolerance, performance and limits.
- **Right-sizing:** changing a resource to the smallest size that does the job.
- **Savings Plan and Reserved Instance:** a 1 or 3-year promise in exchange for a lower price.
- **Spot Instance:** spare capacity at up to 90 % off that AWS can take back.
- **RPO and RTO:** see lab 23.

## What you learned

- Tags, budgets and Cost Explorer turn a bill into answers: which project, which team, which day.
- The Well-Architected Tool turns the six pillars into questions and a list of risks to fix.
- Saving money starts with switching off and right-sizing; commitments come last.

**Try it yourself:** answer all six pillars for your capstone in the Well-Architected Tool, make a second milestone, and compare the risk counts of the two milestones.
