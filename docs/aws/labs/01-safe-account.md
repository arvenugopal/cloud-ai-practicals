# Lab 01: Safe account

## What you will build

A new AWS account that is protected by multi-factor sign-in (MFA) and emails you before you spend more than USD 5.

## Before you start

- [ ] An email address you can open now. Use one you do not already use for AWS.
- [ ] A mobile phone with an authenticator app (Google Authenticator, Microsoft Authenticator or similar).
- [ ] A debit or credit card. AWS asks for it to check you are a real person. On the Free plan you are not charged unless you upgrade to a paid plan.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0 |

## Steps

### Part A: Sign up (in the browser)

1. Open the [AWS Free Tier page](https://aws.amazon.com/free/) and click **Create a free account**.
2. Enter your email address and an account name, for example `my-practicals`.
3. AWS emails you a code. Type it in.
4. Make a strong password for the **root user**. The root user is the owner of the account and can do anything, including closing it. Write the password in a password manager.
5. Choose the **Free plan** when AWS asks which plan you want.
6. Fill in your contact details and card details, then confirm your phone number with the code AWS sends.
7. Wait for the email that says your account is ready. This is usually a few minutes.

**You should see:** the AWS Console home page, with your account name in the top right corner.

### Part B: Turn on MFA for the root user

MFA means that a password alone is not enough to sign in. You also need the 6-digit code on your phone.

1. In the top right corner, click your account name, then **Security credentials**.
2. Under **Multi-factor authentication (MFA)**, click **Assign MFA device**.
3. Give it a name, for example `my-phone`, choose **Authenticator app**, and click **Next**.
4. Scan the QR code with your authenticator app.
5. Type two codes in a row from the app, then click **Add MFA**.

**You should see:** your device listed under **Multi-factor authentication (MFA)**.

### Part C: Pick the Singapore region

1. In the top bar, find the region name (it may say **N. Virginia** or similar).
2. Click it and choose **Asia Pacific (Singapore) ap-southeast-1**.

**You should see:** **Singapore** in the top bar. Every lab uses this region.

### Part D: Set a USD 5 budget alert

You can do this with clicks, but we will use the command line, because you will use it in every lab after this one.

1. In the top bar, click the CloudShell icon (a small square with `>_` inside). A terminal opens at the bottom of the page. The first start takes about a minute.
2. Copy this block, paste it into CloudShell and press Enter. Change the email address to your own first.

```bash
export AWS_REGION=ap-southeast-1
export MY_EMAIL="you@example.com"   # change this to your email
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "Account: $ACCOUNT_ID  Email: $MY_EMAIL"
```

**You should see:**

```text
Account: 123456789012  Email: you@example.com
```

Your account number is 12 digits. Yours will be different.

3. Create the budget:

```bash
aws budgets create-budget \
  --account-id "$ACCOUNT_ID" \
  --budget '{"BudgetName":"practicals-5-usd","BudgetLimit":{"Amount":"5","Unit":"USD"},"TimeUnit":"MONTHLY","BudgetType":"COST"}' \
  --notifications-with-subscribers "[
    {\"Notification\":{\"NotificationType\":\"ACTUAL\",\"ComparisonOperator\":\"GREATER_THAN\",\"Threshold\":80,\"ThresholdType\":\"PERCENTAGE\"},
     \"Subscribers\":[{\"SubscriptionType\":\"EMAIL\",\"Address\":\"$MY_EMAIL\"}]},
    {\"Notification\":{\"NotificationType\":\"FORECASTED\",\"ComparisonOperator\":\"GREATER_THAN\",\"Threshold\":100,\"ThresholdType\":\"PERCENTAGE\"},
     \"Subscribers\":[{\"SubscriptionType\":\"EMAIL\",\"Address\":\"$MY_EMAIL\"}]}
  ]"
```

**You should see:** nothing. No output means it worked.

This budget emails you when your real spend passes USD 4 (80 percent), or when AWS expects you to pass USD 5 by the end of the month.

4. Look at the budget you made:

```bash
aws budgets describe-budgets --account-id "$ACCOUNT_ID" \
  --query "Budgets[].{Name:BudgetName,Limit:BudgetLimit.Amount,Unit:BudgetLimit.Unit}" \
  --output table
```

**You should see:**

```text
---------------------------------------
|           DescribeBudgets           |
+-------+---------------------+-------+
| Limit |        Name         | Unit  |
+-------+---------------------+-------+
|  5.0  |  practicals-5-usd   |  USD  |
+-------+---------------------+-------+
```

### Part E: Turn on free tier usage emails

1. In the search bar at the top, type **Billing** and open **Billing and Cost Management**.
2. In the left menu, click **Billing preferences**.
3. Under **Alert preferences**, click **Edit**, tick **Receive AWS Free Tier alerts**, and click **Update**.

**You should see:** **Receive AWS Free Tier alerts: On**.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| The sign-up page says your card was declined | Some cards block small test charges from abroad | Try another card, or tell your bank to allow the charge |
| `Unable to locate credentials` in CloudShell | CloudShell did not finish starting | Close the CloudShell tab, open it again and wait for the prompt |
| `AccessDeniedException ... budgets:ModifyBudget` | You are signed in as a user without billing rights | Sign in as the root user for this lab only, or ask the account owner |
| `DuplicateRecordException` | A budget with this name already exists | You already did this step. Go to the check |
| `Parameter validation failed` | The email still says `you@example.com`, or a quote went missing | Run Part D step 2 again with your own email, then paste step 3 again |

## Check

```bash
bash labs/01-safe-account/check.sh
```

Or, if you did not download this repo into CloudShell, run:

```bash
aws budgets describe-budget --account-id "$ACCOUNT_ID" --budget-name practicals-5-usd \
  --query "Budget.BudgetLimit.Amount" --output text
```

**You should see:** `5.0` (or `5`).

## Clean up

**Keep this budget.** It protects you for every lab after this one. Lab 12 tells you when it is safe to delete it.

## New words

- **Root user:** the owner login of the account. It can do everything. Use it only for account and billing tasks.
- **MFA (multi-factor authentication):** signing in needs your password and a code from your phone.
- **Region:** a group of AWS data centres in one area of the world. `ap-southeast-1` is Singapore.
- **CloudShell:** a terminal in your browser, already signed in to your account.
- **Budget:** a spending limit that sends you an email. It does not stop spending by itself.

## What you learned

- How to make an AWS account and protect it with MFA.
- That a budget warns you but does not block spending, so you still need to clean up.
- How to run your first AWS CLI commands in CloudShell.

**Try it yourself:** add a third alert at 50 percent of the budget. Hint: use `aws budgets create-notification`.
