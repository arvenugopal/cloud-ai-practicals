# Lab 12: Clean-up and bill

## What you will build

A habit: checking that nothing is left running, in every region, and reading your bill so you know exactly where money goes.

## Before you start

- [ ] You have done the labs you wanted to do.
- [ ] You are in CloudShell as your admin user, in `~/aws-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 30 minutes | USD 0. |
| **Optional paid part** (Cost Explorer from the shell) | USD 0.01 for one call. |

## Steps

### Step 1: Run every lab's clean-up script

It is safe to run a clean-up script twice. If there is nothing to delete, it says so. The [clean-up kit](../index.md#the-clean-up-kit) (`make nuke`) does the same from the last lab back to the first, and then runs step 2 for you.

```bash
export AWS_REGION=ap-southeast-1
for script in labs/*/cleanup.sh; do
  echo "== $script"
  bash "$script" || echo "   (check the message above)"
done
```

**You should see** one `==` line per lab, each followed by a short "Deleted ..." or "Nothing to clean up" message.

### Step 2: Look for leftovers in Singapore

This script asks AWS about every kind of thing these labs make, plus the usual surprise costs: running servers, loose disks, fixed IP addresses and NAT gateways.

```bash
bash labs/12-cleanup-and-bill/find-leftovers.sh
```

**You should see** a list of `ok` lines, ending with:

```text
Nothing left in ap-southeast-1. Well done.
```

If a line starts with `LEFT`, it names what is still there. Run the clean-up script of that lab, or delete it in the console, then run the check again.

### Step 3: Look for servers in every other region

The most common surprise bill is a server started by mistake in another region, which you never see because the console shows one region at a time.

```bash
for region in $(aws ec2 describe-regions --query "Regions[].RegionName" --output text); do
  count=$(aws ec2 describe-instances --region "$region" \
    --filters Name=instance-state-name,Values=pending,running,stopping,stopped \
    --query "length(Reservations[].Instances[])" --output text)
  [[ "$count" != "0" ]] && echo "$region: $count server(s)"
done
echo "Region sweep done"
```

**You should see:** only `Region sweep done`. Any line above it shows a region with servers still in it.

### Step 4: Read your bill in the console

1. In the search bar, type **Billing** and open **Billing and Cost Management**.
2. On the home page, look at **Month-to-date cost**. It should be close to USD 0.
3. In the left menu, click **Free Tier**. This shows how much of each free allowance you have used this month.
4. In the left menu, click **Bills**. Open a service, such as **Elastic Compute Cloud**, to see each line and its cost.
5. If your account shows **Credits**, check how much of the USD 100 to 200 you have left.

**You should see** costs of a few cents at most, and those cents taken from your credits.

### Step 5: Decide about the budget

- **If you go on to the AI practicals:** keep the `practicals-5-usd` budget. It keeps protecting you.
- **If you are finished with AWS:** you can delete it, and you can close the account in **Account** settings as the root user.

```bash
# real account only
# Only if you are finished with AWS:
aws budgets delete-budget --account-id "$(aws sts get-caller-identity --query Account --output text)" \
  --budget-name practicals-5-usd
```

## Optional paid part: Read the bill from the command line

Step 4 shows the same numbers in the console for free. Do this part only if you want the bill as a table in the shell. Nothing later depends on it.

| Cost | |
| --- | --- |
| Cost Explorer API | USD 0.01 for each call ([Cost Explorer pricing](https://aws.amazon.com/aws-cost-management/aws-cost-explorer/pricing/)). The command below is one call. |

#### Paid step 1: Ask Cost Explorer for this month's cost by service

```bash
# real account only
aws ce get-cost-and-usage \
  --time-period Start=$(date +%Y-%m-01),End=$(date -d tomorrow +%Y-%m-%d) \
  --granularity MONTHLY --metrics UnblendedCost --group-by Type=DIMENSION,Key=SERVICE \
  --query "ResultsByTime[0].Groups[?Metrics.UnblendedCost.Amount > '0.001'].[Keys[0],Metrics.UnblendedCost.Amount]" \
  --output table
```

**You should see** a short table of services and amounts. Cost Explorer updates about once a day, so today's usage may not show yet.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `LEFT: VPCs you made` | A lab 05 or lab 10 VPC is still there | Run `bash labs/05-networking/cleanup.sh` and `bash labs/10-infrastructure-as-code/cleanup.sh` |
| `LEFT: disks not attached to a server` | A disk was kept after a server was deleted | In EC2, click **Volumes**, tick it, **Actions**, **Delete volume** |
| `LEFT: IAM roles named practicals-*` | A clean-up stopped half way | Run the clean-up of lab 06, 08 or 09 again. Roles are free, but tidy is safer |
| A region shows servers in step 3 | A server was started there by mistake | Switch the console to that region, open EC2, and terminate it |
| `AccessDeniedException` on `ce get-cost-and-usage` | Billing access is off for non-root users | As root, open **Account**, and turn on **IAM user and role access to Billing information** |
| The bill shows a cost you do not expect | Something is still running, or ran for longer than planned | Open **Bills**, find the service, and search for it with step 2 |

## Check

```bash
bash labs/12-cleanup-and-bill/check.sh
```

**You should see:** `PASS: nothing from the practicals is left in ap-southeast-1`

## Clean up

This whole lab is the clean-up. Nothing more to delete.

## New words

- **Leftover:** a resource you forgot. It keeps costing money.
- **Elastic IP:** a fixed public address. It costs money while you hold it.
- **EBS volume:** a server's disk. It can outlive the server and keep costing money.
- **Cost Explorer:** AWS's tool to break your bill down by service and day.
- **Credits:** free money AWS gives new accounts. It pays your bill first.

## What you learned

- Clean up the same day, then check, then check other regions.
- The bill is easy to read once you know where to click: Bills, then a service, then each line.
- Budgets warn you; only clean-up stops the cost.

**Try it yourself:** set a calendar reminder to run `find-leftovers.sh` and look at **Bills** on the first day of each month.
