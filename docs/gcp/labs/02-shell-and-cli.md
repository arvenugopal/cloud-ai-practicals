# Lab 02: Shell and CLI

## What you will build

A working command line for Google Cloud: your project and region set as defaults, the services you need switched on, and these labs downloaded into Cloud Shell.

## Before you start

- [ ] Lab 01 is done: you have a project with billing linked, and the budget exists.

## Time and cost

| Time | Cost |
| --- | --- |
| 30 minutes | USD 0. Cloud Shell is free, and switching on a service costs nothing. |

## Steps

### Part A: Open Cloud Shell

1. Open the [Google Cloud console](https://console.cloud.google.com).
2. At the top of the page, check that the project picker shows **GCP practicals**. If not, click it and choose it.
3. Click **Activate Cloud Shell** (the `>_` button, top right) and wait for the prompt.

**You should see:**

```text
you@cloudshell:~ (practicals-1225-a1b2c3)$
```

Cloud Shell gives you a 5 GB home folder that is kept between sessions. The computer itself is new every time, so anything you install outside your home folder is gone next time. After about an hour of no typing, the session ends. Click **Reconnect** to start again.

### Part B: Your first commands

1. Ask `gcloud` who you are and which project you are using:

```bash
gcloud auth list
gcloud config list
```

**You should see** (your values will be different):

```text
Credentialed Accounts
ACTIVE  ACCOUNT
*       you@gmail.com

[core]
account = you@gmail.com
disable_usage_reporting = True
project = practicals-1225-a1b2c3
```

2. Save the project ID in a variable, and look at the project:

```bash
export PROJECT_ID=$(gcloud config get project)
gcloud projects describe "$PROJECT_ID"
```

**You should see:**

```text
createTime: '2026-12-25T02:15:40.123Z'
labels:
  course: gcp-practicals
  lab: '01'
lifecycleState: ACTIVE
name: GCP practicals
projectId: practicals-1225-a1b2c3
projectNumber: '123456789012'
```

Every project has two names: the **project ID** you chose and a **project number** Google gave it. Some commands want one, some the other.

### Part C: Set your default region and zone

A **region** is a place with Google data centres, like Singapore (`asia-southeast1`). A **zone** is one data centre inside a region, like `asia-southeast1-b`. These labs use Singapore, except lab 06.

```bash
gcloud config set compute/region asia-southeast1
gcloud config set compute/zone asia-southeast1-b
gcloud config get compute/region
```

**You should see:**

```text
Updated property [compute/region].
Updated property [compute/zone].
asia-southeast1
```

### Part D: Switch on the services you need

In a new project, most services (APIs) are off. This switches on the ones the next labs use. It takes a minute or two.

```bash
gcloud services enable compute.googleapis.com storage.googleapis.com \
  iam.googleapis.com cloudresourcemanager.googleapis.com
gcloud services list --enabled --format="value(config.name)" | sort
```

**You should see** a list that includes:

```text
cloudresourcemanager.googleapis.com
compute.googleapis.com
iam.googleapis.com
storage.googleapis.com
```

Switching on a service is free. You pay only for what you make with it.

### Part E: Output formats and filters

Every `gcloud` command can show its answer in different ways. You choose with `--format`, and you pick rows with `--filter`.

1. List the zones in Singapore, as a table:

```bash
gcloud compute zones list --filter="region:asia-southeast1" \
  --format="table(name, status)"
```

**You should see:**

```text
NAME               STATUS
asia-southeast1-b  UP
asia-southeast1-a  UP
asia-southeast1-c  UP
```

2. The same project, three ways. Run each one and compare:

```bash
gcloud projects describe "$PROJECT_ID" --format=json
gcloud projects describe "$PROJECT_ID" --format="table(projectId, projectNumber, lifecycleState)"
gcloud projects describe "$PROJECT_ID" --format="value(projectNumber)"
```

**You should see** the same project as JSON, as a table, and then only the number. Use `json` to read details, `table` to look at a list, and `value(...)` to save one value into a variable.

3. Save one value in a variable:

```bash
export PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format="value(projectNumber)")
echo "Project number: $PROJECT_NUMBER"
```

**You should see:** `Project number: 123456789012`

4. Get help on any command. Add `--help` to the end. Press `q` to leave the help page.

```bash
gcloud storage buckets create --help
```

**You should see** what the command does, then its flags. Flags in square brackets `[ ]` are optional.

### Part F: Download these labs into Cloud Shell

You can copy commands from this page, but it is easier to have the labs in Cloud Shell, so you can run the check and clean-up scripts.

```bash
# real account only
cd ~
git clone https://github.com/arvenugopal/gcp-practicals.git
cd gcp-practicals
ls labs
```

**You should see** the twelve lab folders, from `01-safe-account` to `12-cleanup-and-bill`.

Cloud Shell keeps your home folder, so the labs stay. Start every lab with this line. It goes to the labs folder, and downloads it again if it is gone:

```bash
# real account only
cd ~/gcp-practicals 2>/dev/null || { git clone https://github.com/arvenugopal/gcp-practicals.git ~/gcp-practicals && cd ~/gcp-practicals; }
```

Now run the lab 01 check too:

```bash
bash labs/01-safe-account/check.sh
```

**You should see:** `PASS: project practicals-1225-a1b2c3 has billing on and the practicals-5-usd budget exists`

### Part G (optional): The CLI on your own laptop

Do this only if you want to work outside the browser. Cloud Shell is enough for every lab.

1. Install the Google Cloud CLI by following the steps for your system on the [install page](https://cloud.google.com/sdk/docs/install).
2. Sign in and choose your project. A browser window opens. Sign in there with your Google account.

```bash
# real account only
gcloud init
gcloud auth application-default login
gcloud config get project
```

**You should see** your project ID. `gcloud init` signs in the `gcloud` command. `gcloud auth application-default login` signs in programs you run, like Python scripts and Terraform. Cloud Shell does both for you.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `(unset)` from `gcloud config get project` | No project is chosen | Run `gcloud config set project practicals-...` with your project ID from lab 01 |
| `The project property is set to the empty string` | Same as above | Same as above |
| `ERROR: (gcloud.services.enable) FAILED_PRECONDITION: Billing account for project ... is not found` | The project is not linked to billing | Do lab 01 Part E again |
| `PERMISSION_DENIED: ... does not have permission to access projects instance` | You chose a project that is not yours, or mistyped it | Run `gcloud projects list` and copy your project ID |
| `Invalid choice: 'storge'` | A typo in the command | `gcloud` shows the nearest correct words. Copy the block again |
| `fatal: destination path 'gcp-practicals' already exists` | You downloaded the labs before | Fine. Run `cd ~/gcp-practicals` |
| `No such file or directory: labs/...` | You are not in the labs folder | Run the `cd ~/gcp-practicals ...` line from Part F |
| `gcloud: command not found` on a laptop | The CLI is not installed, or the terminal was open before you installed it | Close the terminal, open a new one, and try again |

## Check

```bash
bash labs/02-shell-and-cli/check.sh
```

**You should see:** `PASS: gcloud uses project practicals-1225-a1b2c3, region asia-southeast1, and the Compute and Storage services are on`

## Clean up

Nothing was made in this lab. Your settings stay for the next labs.

```bash
bash labs/02-shell-and-cli/cleanup.sh
```

**You should see:** `Nothing to clean up. Your gcloud settings stay for the next labs.`

## New words

- **CLI (command line interface):** typing commands instead of clicking.
- **gcloud:** the Google Cloud CLI. Most things you can click in the console have a `gcloud` command too.
- **Project number:** a second, numeric name Google gives every project.
- **Region:** a place with Google data centres, like `asia-southeast1` (Singapore).
- **Zone:** one data centre inside a region, like `asia-southeast1-b`.
- **Enable an API:** switch on one Google Cloud service in your project.
- **`--format`:** chooses how an answer looks: `json`, `table(...)` or `value(...)`.
- **`--filter`:** keeps only the rows you want.

## What you learned

- Cloud Shell gives you a ready, signed-in terminal with a home folder that is kept.
- `gcloud config` remembers your project, region and zone.
- Services start switched off in a new project, and switching them on is free.

**Try it yourself:** list the Singapore regions' machine types that have the word `micro` in their name. Hint: `gcloud compute machine-types list --filter="zone:asia-southeast1-b AND name~micro"`.
