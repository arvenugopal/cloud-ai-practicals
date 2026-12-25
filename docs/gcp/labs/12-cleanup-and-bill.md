# Lab 12: Clean-up and bill

## What you will build

A habit: checking that nothing is left running anywhere in your project, reading your bill so you know exactly where money went, and, when you are done, shutting the whole project down.

## Before you start

- [ ] You have done the labs you wanted to do.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 30 minutes | USD 0. Cloud Asset Inventory searches, Billing reports and deleting things are free. |

## Steps

### Step 1: See what is still there (dry run)

`cleanup-all.sh` at the top of the repo lists everything any lab made, found by the `course=gcp-practicals` label and the `practicals-` name, with a rough cost for each. On its own, it only **looks**. It deletes nothing.

```bash
bash cleanup-all.sh
```

**You should see** one line per kind of thing. If you forgot to clean up lab 04, for example:

```text
Dry run: nothing is deleted. Project: practicals-1225-a1b2c3

  servers (labs 06, 10)                                none
  disks (labs 06, 10)                                  none
  static IP addresses (lab 06 optional)                none
  ...
  Cloud Storage buckets (labs 04, 08, 09, 10)          practicals-lab04-practicals-1225-a1b2c3
                                                       cost: a few US cents per GB a month; small lab files cost far less than one cent
  Cloud Run services (labs 08, 09)                     none
  ...

  Kept on purpose: the project practicals-1225-a1b2c3 and the practicals-5-usd budget (lab 01).

1 item(s) found.

To delete everything listed above, run: make nuke   (or: bash cleanup-all.sh --yes)
```

### Step 2: Delete everything the labs made

`--yes` asks you to type your project ID, so you cannot run it by accident. Then it runs every lab's `cleanup.sh`, from the last lab (24) back to lab 01, and checks again at the end. Labs 13 to 24 are the advanced labs: their clean-ups run too, and do nothing for labs you did not do.

```bash
bash cleanup-all.sh --yes
```

**You should see** the question, then one `== labs/NN-.../cleanup.sh` line per lab with its message, and at the end:

```text
Type your project ID (practicals-1225-a1b2c3) to delete everything the labs made: practicals-1225-a1b2c3
== labs/24-architecture-and-cost/cleanup.sh
Deleted the BigQuery dataset practicals_lab24 (your capstone file is kept)
== labs/23-backup-and-dr/cleanup.sh
...
PASS: nothing from the practicals is left in practicals-1225-a1b2c3
```

`make nuke` does the same as `bash cleanup-all.sh --yes`, and `make cleanup-plan` does the same as step 1.

### Step 3: Search everything with Cloud Asset Inventory

**Cloud Asset Inventory** lists every resource in your project, of every kind, in every region, in one search.

```bash
export PROJECT_ID=$(gcloud config get project)
gcloud services enable cloudasset.googleapis.com
gcloud asset search-all-resources --scope="projects/$PROJECT_ID" \
  --format="table(assetType.basename(), displayName, location)"
```

**You should see** a short table. After the clean-up it holds only things Google keeps by itself, such as the `default` network, its firewall rules and subnets, the project itself, and service accounts Google made, like `...-compute@developer.gserviceaccount.com`. All of those are free.

Search only for what the labs labelled:

```bash
gcloud asset search-all-resources --scope="projects/$PROJECT_ID" \
  --query="labels.course:gcp-practicals" --format="table(assetType.basename(), displayName)"
```

**You should see** only one line, the project itself (lab 01 labelled it).

### Step 4: Look for leftovers

This script asks Google Cloud about every kind of thing these labs make, in every region, plus the usual surprise costs: servers, loose disks and static addresses.

```bash
bash labs/12-cleanup-and-bill/find-leftovers.sh
```

**You should see** a list of `ok` lines, ending with:

```text
ok    servers (labs 06, 10)
ok    disks (labs 06, 10)
...
ok    anything else labelled course=gcp-practicals (Cloud Asset Inventory)

note  kept on purpose until you finish: the project practicals-1225-a1b2c3 and the practicals-5-usd budget (lab 01)

Nothing left from the practicals. Well done.
```

If a line starts with `LEFT`, it names what is still there and which lab made it. Run that lab's clean-up script, then run this step again. A line that starts with `????` means a search failed. Read the message on that line.

### Step 5: Read your bill in the console

1. In the console, open the menu (three lines, top left) and click **Billing**.
2. Click **Reports** in the left menu. Set the time range to **This month** (or **Last 90 days**), and **Group by** to **Service**.
3. Look at the table under the chart. Each service from the labs shows its cost, and the **Credits** column shows the Free Trial credit that paid for it.
4. Change **Group by** to **SKU** to see the exact item, such as `External IP Charge on a Standard VM`.
5. Click **Credits** in the left menu to see how much of your USD 300 is left.
6. Click **Budgets & alerts**, then `practicals-5-usd`, to see how much of the USD 5 you used this month.

**You should see** costs of a few US cents at most, all paid by credits. Billing data arrives a few times a day, so today's use may show only tomorrow.

### Step 6: Decide what to keep

- **If you go on to the AI practicals:** keep the project and the `practicals-5-usd` budget. They keep protecting you.
- **If you are finished with Google Cloud:** shut down the whole project. This is the cleanest clean-up there is: it stops everything in the project at once, including things no script knows about, and stops all billing for it.

Shutting down is safe to change your mind about for 30 days. During that time the project is marked for deletion, and you can bring it back with `gcloud projects undelete`. After 30 days, Google deletes it for good. The project ID can never be used again.

```bash
# real account only
# Only if you are finished with Google Cloud:
export PROJECT_ID=$(gcloud config get project)
export BILLING_ACCOUNT=$(gcloud billing projects describe "$PROJECT_ID" \
  --format="value(billingAccountName.basename())")
gcloud projects delete "$PROJECT_ID"
BUDGET=$(gcloud billing budgets list --billing-account="$BILLING_ACCOUNT" \
  --filter="displayName=practicals-5-usd" --format="value(name)")
gcloud billing budgets delete "$BUDGET"
```

`gcloud projects delete` asks you to confirm. Type `Y`.

**You should see:**

```text
Your project will be deleted.
Do you want to continue (Y/n)?  Y
Deleted [https://cloudresourcemanager.googleapis.com/v1/projects/practicals-1225-a1b2c3].

You can undo this operation for a limited period by running the command below.
    $ gcloud projects undelete practicals-1225-a1b2c3
```

If you are on the Free Trial and do not upgrade, Google also closes the trial billing account by itself after 90 days or when the credit runs out.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `LEFT  servers (labs 06, 10)` | A server is still there, maybe only stopped (its disk and address still cost) | Run `bash labs/06-virtual-machine/cleanup.sh` and `bash labs/10-infrastructure-as-code/cleanup.sh` |
| `LEFT  static IP addresses` | The lab 06 optional address was not released. It costs USD 0.01 an hour | Run `bash labs/06-virtual-machine/cleanup.sh` |
| `LEFT  Cloud Storage buckets` with `run-sources-...` or `..._cloudbuild` | Buckets that lab 08 or 09 deploys made | Run the clean-up of lab 08 and lab 09 |
| `LEFT  Firestore databases` | The lab 07 database | Run `bash labs/07-database/cleanup.sh` |
| `Stopped. Nothing was deleted.` from `cleanup-all.sh --yes` | The project ID you typed did not match | Run it again, and copy the ID exactly as shown in the brackets |
| `????  ... could not check` | A search failed, often because you are signed in as someone else | Run `gcloud config get account` and `gcloud config get project`, then try again |
| `PERMISSION_DENIED` on Cloud Asset Inventory | The service was just switched on | Wait two minutes and run step 3 again |
| The bill shows a cost you do not expect | Something ran for longer than planned | In **Reports**, group by **SKU** to find it, then use step 4 |

## Check

```bash
bash labs/12-cleanup-and-bill/check.sh
```

**You should see:** `PASS: nothing from the practicals is left in practicals-1225-a1b2c3`

## Clean up

This whole lab is the clean-up. Nothing more to delete.

```bash
bash labs/12-cleanup-and-bill/cleanup.sh
```

**You should see:** `Nothing to clean up in lab 12. To shut down the whole project, see step 6 of lab 12.`

## New words

- **Leftover:** a resource you forgot. It keeps costing money.
- **Dry run:** a run that only shows what would happen, and changes nothing.
- **Cloud Asset Inventory:** searches every resource in a project, of every kind, in every region.
- **Billing reports:** the console page that splits your costs by service, SKU, project and day.
- **SKU:** one priced item on the bill, like one hour of an external IP address.
- **Credits:** Free Trial money. It pays your bill first.
- **Shut down a project:** delete the project and everything in it. You can undo it for 30 days.

## What you learned

- Clean up the same day, then check with a search that covers every region.
- Labels and a name prefix make leftovers easy to find, even in a new shell.
- Budgets warn you, credits pay for a while, but only clean-up stops the cost.

**Try it yourself:** set a calendar reminder to run `make cleanup-plan` and open **Billing > Reports** on the first day of each month.
