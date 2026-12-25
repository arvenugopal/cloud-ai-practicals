# Lab 01: Safe account

## What you will build

A new Azure account that is protected by multi-factor sign-in (MFA), with your first resource group and a budget that emails you before you spend more than USD 5.

## Before you start

- [ ] An email address you can open now. Use one you do not already use for Azure.
- [ ] A mobile phone with an authenticator app (Microsoft Authenticator, Google Authenticator or similar).
- [ ] A debit or credit card. Microsoft asks for it to check you are a real person. You are not charged on the free account unless you move to pay-as-you-go.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0 |

## Steps

### Part A: Sign up (in the browser)

1. Open the [Azure free account page](https://azure.microsoft.com/en-us/pricing/purchase-options/azure-account) and click **Try Azure for free**.
2. Sign in with a Microsoft account, or click **Create one** to make a new one with your email address.
3. Fill in your country, name and phone number. Microsoft sends a code by text message. Type it in.
4. Fill in your card details. Microsoft may hold a small amount for a few days to check the card, then gives it back.
5. Read the agreement, tick the box, and click **Sign up**.
6. Wait for the page that says your account is ready, then click **Go to Azure portal**.

**You should see:** the Azure portal home page at `portal.azure.com`, with your email address in the top right corner.

What you get today: a USD 200 credit to use in your first 30 days, and free monthly amounts of some popular services for 12 months. After 30 days, or when the credit is used up, Azure asks you to move to pay-as-you-go. If you do not move, your resources stop. Microsoft changes the offer from time to time, so read the [free account page](https://azure.microsoft.com/en-us/pricing/purchase-options/azure-account) on the day you sign up.

### Part B: Turn on MFA for your Microsoft account

MFA means that a password alone is not enough to sign in. You also need a code or a tap on your phone. Azure already asks for MFA when you sign in to the portal, but turning it on for the whole Microsoft account protects your email and everything else too.

1. Open [your Microsoft account security page](https://account.microsoft.com/security) and sign in.
2. Click **Manage how I sign in** (it may be called **Advanced security options**).
3. Under **Two-step verification**, click **Turn on** and follow the steps. Pick the authenticator app when asked.
4. Write down the recovery code it shows you, and keep it somewhere safe and offline.

**You should see:** **Two-step verification: ON**.

If you signed up with a work or school account, your organisation controls MFA. Skip this part.

### Part C: Open Cloud Shell

Azure has no region switch at the top of the page like some other clouds. Instead, you choose the region every time you make something. These labs always use **Southeast Asia** (`southeastasia`), which is in Singapore.

1. In the top bar, click the Cloud Shell icon (a small square with `>_` inside).
2. If it asks, choose **Bash**.
3. If it asks about storage, choose **No storage account required**, pick your subscription, and click **Apply**. This keeps Cloud Shell free.

**You should see** a terminal at the bottom of the page with a prompt like `yourname [ ~ ]$`. The first start takes about a minute.

### Part D: Make your first resource group

A **resource group** is a folder for Azure resources. Every lab puts what it makes in its own group, so clean-up is one command.

1. Copy this block, paste it into Cloud Shell and press Enter. Change the email address to your own first.

```bash
export LOCATION=southeastasia
export MY_EMAIL="you@example.com"   # change this to your email
export SUB_ID=$(az account show --query id -o tsv)
echo "Subscription: $SUB_ID  Email: $MY_EMAIL"
```

**You should see:**

```text
Subscription: 1a2b3c4d-1111-2222-3333-444455556666  Email: you@example.com
```

Your subscription ID is a long code with dashes. Yours will be different. A **subscription** is the account that gets the bill.

2. Make the resource group:

```bash
az group create --name practicals-lab01-rg --location "$LOCATION" \
  --tags Project=azure-practicals Lab=01 --query properties.provisioningState -o tsv
```

**You should see:** `Succeeded`

### Part E: Set a USD 5 budget alert

A budget watches your spending and emails you. The Azure CLI has a `budget` command, but it cannot add email alerts yet, so we send the request to Azure directly with `az rest`. You do not need to understand every line. Read the comments.

1. Write the budget into a file:

```bash
mkdir -p lab-files
START=$(date -u +%Y-%m-01)                 # budgets must start on the 1st of a month
END=$(date -u -d "$START +1 year" +%Y-%m-%d)
cat > lab-files/budget.json <<JSON
{
  "properties": {
    "category": "Cost",
    "amount": 5,
    "timeGrain": "Monthly",
    "timePeriod": {"startDate": "${START}T00:00:00Z", "endDate": "${END}T00:00:00Z"},
    "notifications": {
      "actual-80-percent": {
        "enabled": true, "operator": "GreaterThan", "threshold": 80,
        "thresholdType": "Actual", "contactEmails": ["$MY_EMAIL"]
      },
      "forecast-100-percent": {
        "enabled": true, "operator": "GreaterThan", "threshold": 100,
        "thresholdType": "Forecasted", "contactEmails": ["$MY_EMAIL"]
      }
    }
  }
}
JSON
grep -c contactEmails lab-files/budget.json
```

**You should see:** `2`. That is the two alerts.

2. Send it to Azure:

```bash
az rest --method put \
  --url "https://management.azure.com/subscriptions/$SUB_ID/providers/Microsoft.Consumption/budgets/practicals-5-usd?api-version=2023-05-01" \
  --body @lab-files/budget.json --query "properties.amount" -o tsv
```

**You should see:** `5.0` (or `5`).

This budget emails you when your real spend passes USD 4 (80 percent), or when Azure expects you to pass USD 5 by the end of the month.

3. Look at the budget you made:

```bash
az consumption budget list --query "[].{Name:name, Amount:amount, Grain:timeGrain}" -o table
```

**You should see:**

```text
Name              Amount    Grain
----------------  --------  -------
practicals-5-usd  5.0       Monthly
```

### Part F: See your credit

1. In the search bar at the top of the portal, type **Cost Management** and open it.
2. In the left menu, click **Credits** (on some accounts it is under **Billing**, then **Credits + Commitments**).

**You should see** your USD 200 credit (or the amount in your own currency) and how much is left.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| The sign-up page says your card was declined | Some cards block small test charges from abroad | Try another card, or tell your bank to allow the charge |
| `We're unable to complete your signup` | The phone, card or email was used for a free account before | Each person gets one free account. Use pay-as-you-go with the same budget instead |
| `Please run 'az login' to setup account.` in Cloud Shell | Cloud Shell did not finish starting | Close Cloud Shell, open it again and wait for the prompt |
| `(InvalidSubscriptionId)` or a blank subscription | `SUB_ID` is empty because Cloud Shell restarted | Run Part D step 1 again |
| `Budget start date must be ... first of the month` | The date was changed by hand | Paste Part E step 1 again exactly as it is |
| `(RBACAccessDenied)` on the budget | You are signed in with a user that has no billing rights | Sign in with the account you used to sign up |
| `Value cannot be null ... contactEmails` | The email still says `you@example.com`, or it is empty | Run Part D step 1 again with your own email, then Part E again |

## Check

```bash
bash labs/01-safe-account/check.sh
```

If you have not downloaded this repo into Cloud Shell yet (lab 02 shows how), run this instead:

```bash
az consumption budget show --budget-name practicals-5-usd --query amount -o tsv
```

**You should see:** `PASS: budget practicals-5-usd is USD 5 and practicals-lab01-rg exists` (or just `5.0` from the second command).

## Clean up

**Keep this budget and this resource group.** The budget protects you for every lab after this one, and the empty group costs nothing. Lab 12 tells you when it is safe to delete them.

```bash
bash labs/01-safe-account/cleanup.sh
```

**You should see:** `Nothing to clean up. Keep the practicals-5-usd budget until lab 12.`

## New words

- **Microsoft account:** the login you use for Azure, Outlook and other Microsoft services.
- **MFA (multi-factor authentication):** signing in needs your password and a code or tap on your phone.
- **Subscription:** the Azure account that gets the bill. Everything you make belongs to one.
- **Region:** a group of Azure data centres in one area. `southeastasia` is Singapore.
- **Resource group:** a folder for resources. Deleting the group deletes everything in it.
- **Cloud Shell:** a terminal in your browser, already signed in to your account.
- **Budget:** a spending limit that sends you an email. It does not stop spending by itself.

## What you learned

- How to make an Azure account and protect it with MFA.
- That you choose a region for each thing you make, and these labs always use `southeastasia`.
- That a budget warns you but does not block spending, so you still need to clean up.

**Try it yourself:** add a third alert at 50 percent of the budget. Hint: add one more entry under `notifications` in `lab-files/budget.json` with `"threshold": 50`, then run Part E step 2 again.
