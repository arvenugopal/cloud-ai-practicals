# Lab 02: Shell and CLI

## What you will build

A working command line for Azure: first in Cloud Shell (nothing to install), then, if you want, on your own laptop.

## Before you start

- [ ] Lab 01 is done: you can sign in, MFA is on, and the budget exists.

## Time and cost

| Time | Cost |
| --- | --- |
| 30 minutes | USD 0. Cloud Shell with no storage account is free. |

## Steps

### Part A: Open Cloud Shell

1. Sign in to the [Azure portal](https://portal.azure.com).
2. Click the Cloud Shell icon in the top bar (a small square with `>_` inside).
3. If the top left of the Cloud Shell window says **PowerShell**, click it and switch to **Bash**.
4. Wait for the prompt. It looks like this:

**You should see:**

```text
yourname [ ~ ]$
```

Cloud Shell is a small Linux computer that Microsoft runs for you. It is already signed in as you, and it already has the Azure CLI (`az`), Git, Python and Terraform.

You chose **No storage account required** in lab 01. That keeps Cloud Shell free, but it also means your files are deleted when the session ends (after about 20 minutes of no typing). Part C shows the one command to get the labs back.

### Part B: Your first commands

1. Ask Azure who you are and which subscription you are using:

```bash
az account show --query "{Subscription:name, Id:id, User:user.name}" -o table
```

**You should see** (your values will be different):

```text
Subscription           Id                                    User
---------------------  ------------------------------------  -----------------
Azure subscription 1   1a2b3c4d-1111-2222-3333-444455556666  you@example.com
```

2. List every subscription you can use. Most beginners have just one. `IsDefault` shows the one your commands go to.

```bash
az account list --query "[].{Name:name, IsDefault:isDefault, State:state}" -o table
```

**You should see** your subscription with `IsDefault` set to `True` and `State` set to `Enabled`.

3. List your resource groups. You made `practicals-lab01-rg` in lab 01.

```bash
az group list --query "[].{Name:name, Region:location}" -o table
```

**You should see:**

```text
Name                 Region
-------------------  -------------
practicals-lab01-rg  southeastasia
```

You may see more groups, such as `NetworkWatcherRG`. Azure makes some groups by itself. That is normal.

4. List the regions you can use, and find Singapore:

```bash
az account list-locations --query "[?metadata.regionCategory=='Recommended'].{Name:name, Place:displayName}" -o table | head -n 12
az account list-locations --query "[?name=='southeastasia'].displayName" -o tsv
```

**You should see** a table of region names, then `Southeast Asia` on its own line.

5. Learn the three output styles. Run each one and compare:

```bash
az group show --name practicals-lab01-rg -o json
az group show --name practicals-lab01-rg --query "[name, location]" -o tsv
az group show --name practicals-lab01-rg -o table
```

**You should see** the same group printed three ways. Use `json` to read details, `tsv` (plain text) to save a value into a variable, and `table` to look at a list.

6. Use `--query` to pick one value, and save it in a variable:

```bash
GROUP_ID=$(az group show --name practicals-lab01-rg --query id -o tsv)
echo "$GROUP_ID"
```

**You should see:** `/subscriptions/1a2b3c4d-.../resourceGroups/practicals-lab01-rg`. That is the group's **resource ID**, its full name in Azure.

7. Get help on any command. Add `--help` to the end:

```bash
az group create --help | head -n 20
```

**You should see** the list of arguments for `az group create`, with `[Required]` next to the ones you must give.

### Part C: Download these labs into Cloud Shell

You can copy commands from this page, but it is easier to have the labs in Cloud Shell so you can run the check and clean-up scripts.

```bash
# real account only
cd ~
git clone https://github.com/arvenugopal/azure-practicals.git
cd azure-practicals
ls labs
```

**You should see** the twelve lab folders, from `01-safe-account` to `12-cleanup-and-bill`.

From now on, start every lab with this line. It downloads the labs again if Cloud Shell has forgotten them:

```bash
# real account only
cd ~/azure-practicals 2>/dev/null || { git clone https://github.com/arvenugopal/azure-practicals.git ~/azure-practicals && cd ~/azure-practicals; }
```

### Part D: Make and delete a practice group

This is how every lab ends: delete the group, and everything in it goes too.

```bash
az group create --name practicals-lab02-rg --location southeastasia \
  --tags Project=azure-practicals Lab=02 -o table
az group list --tag Project=azure-practicals --query "[].name" -o tsv
```

**You should see** a table with the new group, then two names: `practicals-lab01-rg` and `practicals-lab02-rg`. A **tag** is a label you can search by.

### Part E (optional): The CLI on your own laptop

Do this only if you want to work outside the browser. Cloud Shell is enough for every lab.

1. Install the Azure CLI by following the steps for your system on the [Azure CLI install page](https://learn.microsoft.com/en-us/cli/azure/install-azure-cli).
2. Sign in. A browser window opens. Sign in there with your Azure account and MFA.

```bash
# real account only
az login
az account show --query name -o tsv
```

**You should see** the name of your subscription.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| Cloud Shell shows a `PS /home/you>` prompt | You are in PowerShell, not Bash | Click **PowerShell** at the top left of Cloud Shell and choose **Bash**, or type `bash` |
| `Please run 'az login' to setup account.` | The Cloud Shell session expired | Close Cloud Shell and open it again |
| `ResourceGroupNotFound` | The group name has a typo, or lab 01 Part D was skipped | Run `az group list -o table` and check the name |
| `fatal: destination path 'azure-practicals' already exists` | You cloned the labs before | Fine. Run `cd ~/azure-practicals` |
| `No such file or directory: labs/...` | You are not in the labs folder | Run the `cd ~/azure-practicals ...` line from Part C |
| `az: command not found` on a laptop | The CLI is not installed, or the terminal was open before you installed it | Close the terminal, open a new one, and try again |

## Check

```bash
bash labs/02-shell-and-cli/check.sh
```

**You should see:** `PASS: the CLI works and can see subscription 1a2b3c4d-... and region southeastasia`

## Clean up

```bash
bash labs/02-shell-and-cli/cleanup.sh
```

**You should see:** `Deleted resource group practicals-lab02-rg`

## New words

- **CLI (command line interface):** typing commands instead of clicking.
- **Azure CLI:** the `az` command. Every Azure task you can click in the portal has an `az` command too.
- **Resource ID:** the full, unique name of anything in Azure. It starts with `/subscriptions/`.
- **JSON:** a text format with `{ }` and `" "` that computers read easily.
- **TSV:** plain text with tabs between values. Best for saving into a variable.
- **Tag:** a name and value you stick on a resource, like `Project=azure-practicals`, so you can find it later.

## What you learned

- Cloud Shell gives you a ready, signed-in terminal for free.
- `--query` picks the part of the answer you want, and `-o` sets how it looks.
- Deleting a resource group deletes everything inside it.

**Try it yourself:** print only the display names of the regions in Asia. Hint: `az account list-locations --query "[?metadata.geographyGroup=='Asia Pacific'].displayName" -o tsv`.
