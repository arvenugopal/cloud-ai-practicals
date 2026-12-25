# Lab 01: Safe account

## What you will build

A new Google Cloud account protected by 2-Step Verification, your own project for these labs, and a budget that emails you before you spend more than USD 5.

## Before you start

- [ ] A Google account (a Gmail address works). Use one you have never used for Google Cloud, so you get the Free Trial.
- [ ] A mobile phone for 2-Step Verification.
- [ ] A debit or credit card. Google asks for it to check you are a real person. The Free Trial does not charge it.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. Projects, budgets and Cloud Shell are free. |

## Steps

### Part A: Sign up for the Free Trial (in the browser)

1. Open the [Google Cloud free program page](https://cloud.google.com/free) and click **Get started for free**.
2. Sign in with your Google account.
3. Choose your country, read the terms, and tick the box to accept them.
4. Fill in your details and your card. Depending on your country, Google may also ask you to verify a bank account.
5. Click the button that starts the trial (it says **Start free** or **Start my free trial**).

**You should see:** the Google Cloud console at `console.cloud.google.com`, with a welcome message and your credit.

What you get today:

- **USD 300 Welcome credit** to spend in your first **90 days**.
- **20+ always-free products**, such as one small `e2-micro` server a month in some US regions, Cloud Run, Firestore and 50 GiB of logs a month, up to monthly limits.
- **No surprise charges.** A Free Trial account does not bill your card. When the 90 days pass or the credit runs out, Google stops your resources unless you choose to upgrade to a paid account.

Google changes the offer from time to time. Read the [free features page](https://cloud.google.com/free/docs/free-cloud-features) on the day you sign up.

### Part B: Turn on 2-Step Verification

2-Step Verification means a password alone is not enough to sign in. You also need your phone. This protects your Google Cloud account and your email.

1. Open [2-Step Verification in your Google account](https://myaccount.google.com/signinoptions/twosv) and sign in.
2. Click **Turn on 2-Step Verification** and follow the steps. A phone prompt or an authenticator app is best.
3. Open **Backup codes** on the same page, download them, and keep them somewhere safe and offline.

**You should see:** **2-Step Verification is on**.

If you use a work or school account, your organisation controls this. Skip this part.

### Part C: Open Cloud Shell

**Cloud Shell** is a small Linux computer that Google runs for you, in your browser. It already has the `gcloud` command, Git, Python, Docker and Terraform.

1. In the console, click the **Activate Cloud Shell** button in the top right (a small square with `>_` inside).
2. Click **Continue** if it asks.
3. If a box asks you to **Authorize Cloud Shell**, click **Authorize**.

**You should see** a terminal at the bottom of the page with a prompt like this:

```text
you@cloudshell:~$
```

### Part D: Make your own project

A **project** is a box for everything you make in Google Cloud. Billing, permissions and clean-up all work per project. The trial made one called "My First Project", but you make a fresh one so lab 12 can delete everything in one go.

A project ID must be unique across all of Google Cloud. This block adds today's date and six random characters to make sure.

1. Copy this block, paste it into Cloud Shell, and press Enter:

```bash
export PROJECT_ID="practicals-$(date +%m%d)-$(od -An -N3 -tx1 /dev/urandom | tr -d ' \n')"
echo "Your project ID is: $PROJECT_ID"
gcloud projects create "$PROJECT_ID" --name="GCP practicals" \
  --labels=course=gcp-practicals,lab=01
```

**You should see:**

```text
Your project ID is: practicals-1225-a1b2c3
Create in progress for [https://cloudresourcemanager.googleapis.com/v1/projects/practicals-1225-a1b2c3].
Waiting for [operations/create_project.global.123456789] to finish...done.
Enabling service [cloudapis.googleapis.com] on project [practicals-1225-a1b2c3]...
Operation "operations/acat.p2-123456789012-abcd" finished successfully.
```

Write your project ID down. Yours will be different.

2. Make it the project every later command uses:

```bash
gcloud config set project "$PROJECT_ID"
gcloud config get project
```

**You should see:**

```text
Updated property [core/project].
practicals-1225-a1b2c3
```

Cloud Shell keeps this setting, even in a new session. The prompt now shows the project in brackets: `you@cloudshell:~ (practicals-1225-a1b2c3)$`.

### Part E: Link the project to your billing account

A **billing account** is how Google Cloud is paid. The Free Trial made one for you, holding your USD 300 credit. A project uses no paid service until it is linked to one.

1. Find your billing account ID:

```bash
export BILLING_ACCOUNT=$(gcloud billing accounts list --filter=open=true \
  --format="value(name.basename())" --limit=1)
echo "Billing account: $BILLING_ACCOUNT"
```

**You should see:** `Billing account: 01A2B3-C4D5E6-F7A8B9`. Yours will be different.

2. Link your project to it:

```bash
gcloud billing projects link "$PROJECT_ID" --billing-account="$BILLING_ACCOUNT"
```

**You should see:**

```text
billingAccountName: billingAccounts/01A2B3-C4D5E6-F7A8B9
billingEnabled: true
name: projects/practicals-1225-a1b2c3/billingInfo
projectId: practicals-1225-a1b2c3
```

### Part F: Set a USD 5 budget alert

A **budget** watches your spending and emails you. It does not stop spending by itself, so you still clean up after every lab.

1. Turn on the budget service for your project. Google Cloud calls each service an **API**, and most start switched off.

```bash
gcloud services enable billingbudgets.googleapis.com
```

**You should see:** `Operation "operations/acf.p2-..." finished successfully.` It can take up to a minute.

2. Make the budget:

```bash
gcloud billing budgets create --billing-account="$BILLING_ACCOUNT" \
  --display-name="practicals-5-usd" \
  --budget-amount=5USD \
  --credit-types-treatment=exclude-all-credits \
  --threshold-rule=percent=0.5 \
  --threshold-rule=percent=0.9 \
  --threshold-rule=percent=1.0,basis=forecasted-spend
```

**You should see** the new budget printed, with `displayName: practicals-5-usd` and `units: '5'`.

What the options mean:

- `--budget-amount=5USD`: the budget is USD 5 a month.
- `--credit-types-treatment=exclude-all-credits`: count what your usage really costs, before the Free Trial credit pays for it. Without this, the credit hides all spending and the alert never fires during the trial.
- `--threshold-rule=percent=0.5` and `0.9`: email at USD 2.50 and USD 4.50 of real spending.
- `percent=1.0,basis=forecasted-spend`: email when Google expects you to pass USD 5 by the end of the month.

The emails go to the billing account's administrators. That is you.

3. Look at your budget:

```bash
gcloud billing budgets list --billing-account="$BILLING_ACCOUNT" \
  --format="table(displayName, amount.specifiedAmount.units, amount.specifiedAmount.currencyCode)"
```

**You should see:**

```text
DISPLAY_NAME      UNITS  CURRENCY_CODE
practicals-5-usd  5      USD
```

### Part G: See your credit

1. In the console, open the menu (three lines, top left) and click **Billing**.
2. Click **Credits** in the left menu.

**You should see** your Free Trial credit, the amount left, and the date it ends.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| The sign-up page says your card was declined | Some cards block small checks from abroad | Try another card, or tell your bank to allow it |
| You are not offered the Free Trial | This Google account, or this card, has used Google Cloud before | Each person gets one Free Trial. You can still do the labs on a paid account, with the same budget |
| `ERROR: (gcloud.projects.create) Project creation failed. The project ID you specified is already in use` | Someone has that ID | Run Part D step 1 again. It makes a new random ID |
| `You have run out of projects quota` | New accounts can make only a few projects | Delete a project you do not need in **IAM and admin > Manage resources**, or use the one you have and set `PROJECT_ID` to it |
| `Billing account ... is not found` or `BILLING_ACCOUNT` is empty | Cloud Shell restarted, or the trial is not finished setting up | Wait a minute, then run Part E step 1 again |
| `Cloud billing quota exceeded` when linking | The billing account has too many projects linked | Unlink "My First Project" in **Billing > Account management**, then try again |
| `API [billingbudgets.googleapis.com] not enabled` | Part F step 1 did not finish | Run Part F step 1 again and wait a minute |
| `Budget amount currency must match the billing account currency` | Your billing account is not in USD | Use your own currency in `--budget-amount`, for example `450INR`, `25MYR` or `7SGD` |
| `PERMISSION_DENIED` on billing commands | You are signed in with another Google account | Check `gcloud config get account`. Sign in with the account that made the trial |

## Check

```bash
bash labs/01-safe-account/check.sh
```

You have not downloaded these labs into Cloud Shell yet (lab 02 shows how). Until then, run this instead:

```bash
gcloud billing budgets list --billing-account="$BILLING_ACCOUNT" \
  --filter="displayName=practicals-5-usd" --format="value(displayName)"
```

**You should see:** `PASS: project practicals-1225-a1b2c3 has billing on and the practicals-5-usd budget exists` (or just `practicals-5-usd` from the second command).

## Clean up

**Keep this project and this budget.** The budget protects you for every lab after this one, and an empty project costs nothing. Lab 12 tells you when and how to delete them.

```bash
bash labs/01-safe-account/cleanup.sh
```

**You should see:** `Nothing to clean up. Keep your project and the practicals-5-usd budget until lab 12.`

## New words

- **Free Trial:** 90 days and USD 300 of credit for new Google Cloud users.
- **Always free (Free Tier):** small monthly amounts of some products that stay free, trial or not.
- **2-Step Verification:** signing in needs your password and your phone.
- **Cloud Shell:** a terminal in your browser, already signed in, with `gcloud` installed.
- **Project:** a box for everything you make. Billing, permissions and clean-up work per project.
- **Project ID:** the project's unique name, like `practicals-1225-a1b2c3`. It can never be reused.
- **Billing account:** how Google Cloud is paid. Projects are linked to it.
- **API (service):** one Google Cloud product, like the budget service. Most start switched off in a new project.
- **Budget:** a spending limit that sends you an email. It does not stop spending by itself.
- **Label:** a `key=value` tag, like `course=gcp-practicals`, that helps you find things later.

## What you learned

- How to start the Free Trial and protect the account with 2-Step Verification.
- That everything lives in a project, and a project needs a billing account.
- That a budget warns you but does not block spending, so you still need to clean up.

**Try it yourself:** add a fourth alert at 25 percent. Hint: run `gcloud billing budgets update` with the budget's ID (from `gcloud billing budgets list --billing-account="$BILLING_ACCOUNT" --format="value(name.basename())"`), `--billing-account="$BILLING_ACCOUNT"` and `--add-threshold-rule=percent=0.25`.
