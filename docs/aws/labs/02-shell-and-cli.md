# Lab 02: Shell and CLI

## What you will build

A working command line for AWS: first in CloudShell (nothing to install), then, if you want, on your own laptop.

## Before you start

- [ ] Lab 01 is done: you can sign in, MFA is on, and the budget exists.
- [ ] The region in the top bar says **Singapore**.

## Time and cost

| Time | Cost |
| --- | --- |
| 30 minutes | USD 0. CloudShell is free. |

## Steps

### Part A: Open CloudShell

1. Sign in to the AWS Console.
2. Click the CloudShell icon in the top bar (a small square with `>_` inside), or type **CloudShell** in the search bar and open it.
3. Wait for the prompt. It looks like this:

**You should see:**

```text
[cloudshell-user@ip-10-130-61-42 ~]$
```

CloudShell is a small Linux computer that AWS runs for you. It is already signed in as you, and it keeps the files in your home folder between visits.

### Part B: Your first commands

1. Ask AWS who you are:

```bash
aws sts get-caller-identity
```

**You should see** (your numbers will be different):

```text
{
    "UserId": "123456789012",
    "Account": "123456789012",
    "Arn": "arn:aws:iam::123456789012:root"
}
```

`Arn` is the full name of who you are signed in as. Right now it ends in `root`. Lab 03 fixes that.

2. Check which region the CLI uses:

```bash
echo "Region: ${AWS_REGION:-not set}"
aws configure list
```

**You should see** a line with `region` and `ap-southeast-1`. If it says another region, run this:

```bash
export AWS_REGION=ap-southeast-1
aws configure set region ap-southeast-1
```

3. List the regions you can use, as a table:

```bash
aws ec2 describe-regions --query "Regions[].RegionName" --output table | head -n 12
```

**You should see** a table that starts like this:

```text
-------------------
| DescribeRegions |
+-----------------+
|  ap-south-1     |
|  eu-north-1     |
...
```

4. Learn the three output styles. Run each one and compare:

```bash
aws ec2 describe-availability-zones --query "AvailabilityZones[].ZoneName" --output json
aws ec2 describe-availability-zones --query "AvailabilityZones[].ZoneName" --output text
aws ec2 describe-availability-zones --query "AvailabilityZones[].ZoneName" --output table
```

**You should see** the same three zone names (`ap-southeast-1a`, `ap-southeast-1b`, `ap-southeast-1c`) printed three ways. Use `json` to read details, `text` to save a value into a variable, and `table` to look at a list.

5. Get help on any command. Press `q` to leave the help page.

```bash
# real account only
aws s3 help
```

### Part C: Download these labs into CloudShell

You can copy commands from this page, but it is easier to have the labs in CloudShell so you can run the check and clean-up scripts.

```bash
# real account only
cd ~
git clone https://github.com/arvenugopal/aws-practicals.git
cd aws-practicals
ls labs
```

**You should see** the twelve lab folders, from `01-safe-account` to `12-cleanup-and-bill`.

From now on, start every lab with `cd ~/aws-practicals`.

### Part D (optional): The CLI on your own laptop

Do this only if you want to work outside the browser. CloudShell is enough for every lab.

1. Install AWS CLI version 2 by following the steps for your system on the [AWS CLI install page](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html).
2. Check it works:

```bash
# real account only
aws --version
```

**You should see** something like `aws-cli/2.x.x Python/3.x.x ...`.

3. Do not create access keys for the root user to sign in from the laptop. Lab 03 shows the safe way, with `aws configure sso`.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| CloudShell says "Unable to start the environment" | CloudShell is not available in every region | Switch the region to Singapore and open it again |
| `Unable to locate credentials` | The session expired | Close CloudShell and open it again |
| `Could not connect to the endpoint URL` | The region name has a typo | Run `aws configure set region ap-southeast-1` |
| The help page does not close | It is a pager | Press `q` |
| `git: command not found` on a laptop | Git is not installed | Install Git from git-scm.com, or use CloudShell |

## Check

```bash
bash labs/02-shell-and-cli/check.sh
```

**You should see:** `PASS: the CLI works in region ap-southeast-1 for account 123456789012`

## Clean up

Nothing to delete. CloudShell is free and deletes its files if you do not use it for 120 days.

## New words

- **CLI (command line interface):** typing commands instead of clicking.
- **ARN (Amazon Resource Name):** the full, unique name of anything in AWS.
- **Availability zone:** one data centre group inside a region. Singapore has three.
- **JSON:** a text format with `{ }` and `" "` that computers read easily.

## What you learned

- CloudShell gives you a ready, signed-in terminal for free.
- `--query` picks the part of the answer you want, and `--output` sets how it looks.
- Every AWS action you click in the console has a CLI command too.

**Try it yourself:** print only the name of the first availability zone, as plain text. Hint: `AvailabilityZones[0].ZoneName`.
