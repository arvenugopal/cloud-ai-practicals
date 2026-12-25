# Lab 12: Clean-up and bill

## What you will build

A habit: checking that nothing is left running anywhere in your subscription, and reading your bill so you know exactly where money goes.

## Before you start

- [ ] You have done the labs you wanted to do.
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 30 minutes | USD 0. Resource Graph and Cost Management are free. |

## Steps

### Step 1: Run every lab's clean-up script

It is safe to run a clean-up script twice. If there is nothing to delete, it says so. Deleting groups with servers or databases in them takes a few minutes each.

```bash
for script in labs/*/cleanup.sh; do
  echo "== $script"
  bash "$script" || echo "   (check the message above)"
done
```

**You should see** one `==` line per lab, each followed by a short "Deleted ..." or "Nothing to clean up" message.

### Step 2: Add the Resource Graph command

**Azure Resource Graph** searches every resource in every region of your subscription in one go, with KQL (the same language as lab 11).

```bash
az extension add --name resource-graph --upgrade --yes
az graph query -q "Resources | summarize Count = count() by type | order by Count desc" \
  --query "data[]" -o table
```

**You should see** a short table of resource types and how many of each you have. After the clean-up it may be empty, or show only things Azure made by itself, such as `microsoft.network/networkwatchers`.

### Step 3: Look for leftovers

This script asks Azure about every kind of thing these labs make, plus the usual surprise costs: servers that are not deallocated, loose disks, public addresses, registries and databases, and (for labs 13 to 23) load balancers, gateways, firewalls, clusters and vaults. It also checks the things lab 22 makes above resource groups: custom roles, the management group, policy assignments and locks. Unlike some clouds, these searches cover **every region** of your subscription at once.

```bash
bash labs/12-cleanup-and-bill/find-leftovers.sh
```

**You should see** a list of `ok` lines and one or two `note` lines, ending with:

```text
ok    anything tagged Project=azure-practicals (Resource Graph)
ok    resource groups named practicals-* (except lab 01)
...
note  groups Azure made by itself (NetworkWatcherRG is free): NetworkWatcherRG
note  kept until you finish (lab 01): practicals-lab01-rg

Nothing left from the practicals. Well done.
```

If a line starts with `LEFT`, it names what is still there. Run the clean-up script of that lab, or delete it in the portal, then run the check again. Resource Graph can take a minute to notice a deletion, so wait a minute before you worry.

### Step 4: Search one more way

`az resource list` asks the normal Azure API instead of Resource Graph. Both should agree.

```bash
az resource list --tag Project=azure-practicals --query "[].{Group:resourceGroup, Name:name, Type:type}" -o table
az group list --query "[].{Name:name, Region:location}" -o table
```

**You should see** an empty first list, then only your kept group `practicals-lab01-rg` and the groups Azure made by itself.

### Step 5: Read your bill in the portal

1. In the portal search bar, type **Cost Management** and open it.
2. In the left menu, click **Cost analysis**. Change the view to **Cost by resource** or group by **Service name**.
3. Set the date range to **This month**. You should see each service from the labs, with a few cents at most.
4. In the left menu, click **Credits** (or **Billing**, then **Credits + Commitments**). Check how much of your free credit is left.
5. In the left menu, click **Budgets**, then `practicals-5-usd`. The bar shows how much of the USD 5 you used this month.

**You should see** costs of a few cents at most, and those cents taken from your credit. Cost data is updated a few times a day, so today's use may not show until tomorrow.

### Step 6: Read your bill from the command line

The budget from lab 01 shows how much you spent this month:

```bash
az consumption budget show --budget-name practicals-5-usd \
  --query "{Limit:amount, SpentThisMonth:currentSpend.amount, Unit:currentSpend.unit}" -o table
```

**You should see:**

```text
Limit    SpentThisMonth    Unit
-------  ----------------  ------
5.0      0.12              USD
```

And this asks Cost Management for this month's cost of each service:

```bash
export SUB_ID=$(az account show --query id -o tsv)
az rest --method post \
  --url "https://management.azure.com/subscriptions/$SUB_ID/providers/Microsoft.CostManagement/query?api-version=2023-03-01" \
  --body '{"type":"ActualCost","timeframe":"MonthToDate","dataset":{"granularity":"None","aggregation":{"totalCost":{"name":"Cost","function":"Sum"}},"grouping":[{"type":"Dimension","name":"ServiceName"}]}}' \
  --query "properties.rows" -o table
```

**You should see** one row per service, with the cost first and the service name second, such as `0.0412  Container Registry  USD`.

### Step 7: Decide about the budget

- **If you go on to the AI practicals:** keep the `practicals-5-usd` budget and the empty `practicals-lab01-rg` group. They keep protecting you.
- **If you are finished with Azure:** delete them both. If you are on the free account and do not move to pay-as-you-go, Azure turns the subscription off by itself after 30 days.

```bash
# real account only
# Only if you are finished with Azure:
az consumption budget delete --budget-name practicals-5-usd
az group delete --name practicals-lab01-rg --yes
```

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `LEFT: resource groups named practicals-*` | A lab's clean-up was skipped or stopped half way | Run that lab's `cleanup.sh` again. Its number is in the group name |
| `LEFT: servers that are running or stopped` | A server is still on, or only stopped (stopped still costs) | Run `bash labs/06-virtual-machine/cleanup.sh` or `bash labs/10-infrastructure-as-code/cleanup.sh` |
| `LEFT: reader users made in lab 03` | The lab 03 user is still in your directory | Run `bash labs/03-identity/cleanup.sh`. Users are free, but tidy is safer |
| `LEFT: load balancers, NAT gateways, ...` or `LEFT: scale sets, AKS clusters, ...` | Something from labs 13 to 23 is still there. These cost money by the hour | The group name in the line has the lab number. Run that lab's `cleanup.sh` |
| `LEFT: custom roles`, `management group`, `policy assignments` or `locks` | Lab 22's clean-up did not run, or stopped half way | Run `bash labs/22-governance-at-scale/cleanup.sh` |
| `note  deleted key vaults Azure keeps for a few days` | Lab 21's vault has purge protection, so Azure keeps it, deleted, for 7 days | Nothing to do. It costs nothing and goes by itself |
| `note ... DefaultResourceGroup-SEA` | Azure made a default log workspace for a service | Open the group in the portal. If it holds only `DefaultWorkspace-...` and you made nothing else there, delete it |
| `'graph' is misspelled or not recognized` | The extension is not added in this session | Run step 2 |
| `(BillingAccessDenied)` or `(RBACAccessDenied)` on cost commands | You are not signed in with the account you used to sign up | Sign in with that account, or use the portal pages in step 5 |
| The bill shows a cost you do not expect | Something is still running, or ran for longer than planned | In **Cost analysis**, group by **Resource** to find it, then delete its group |

## Check

```bash
bash labs/12-cleanup-and-bill/check.sh
```

**You should see:** `PASS: nothing from the practicals is left in your subscription`

## Clean up

This whole lab is the clean-up. Nothing more to delete.

If the leftover finder lists things from many labs, the **clean-up kit** deletes them all in one go: `make cleanup-plan` shows what is there, and `make nuke` deletes it after you type your subscription ID. See [Clean up everything at once](../index.md#clean-up-everything-at-once).

```bash
bash labs/12-cleanup-and-bill/cleanup.sh
```

**You should see:** `Nothing to clean up in lab 12. To remove the budget too, see step 7 of the lab.`

## New words

- **Leftover:** a resource you forgot. It keeps costing money.
- **Azure Resource Graph:** searches every resource in every region of your subscriptions at once, with KQL.
- **Cost Management:** Azure's tool to see, break down and limit your spending.
- **Cost analysis:** the Cost Management page that splits your bill by service, group or resource.
- **Credit:** free money Azure gives new accounts. It pays your bill first.
- **NetworkWatcherRG:** a group Azure makes by itself when you make a network. It is free.

## What you learned

- Clean up the same day, then check with a search that covers every region.
- Tags and a name prefix make leftovers easy to find.
- Budgets warn you; only clean-up stops the cost.

**Try it yourself:** set a calendar reminder to run `find-leftovers.sh` and open **Cost analysis** on the first day of each month.
