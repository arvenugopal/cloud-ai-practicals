# Lab 10: Infrastructure as code

## What you will build

The storage account from lab 04, the network from lab 05 and the server from lab 06, all built again from code with **Terraform**, in one command, and deleted again in one command.

## Before you start

- [ ] Labs 04, 05 and 06 are done, so you know what each part does.
- [ ] Their clean-up scripts have run. This lab builds new copies in its own group, `practicals-lab10-rg`.
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals`.
- [ ] You have about an hour in one sitting. Cloud Shell without storage forgets your files when the session ends, and that includes Terraform's record of what it built. The clean-up script still works if that happens.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | Free tier. Only the server and its disk could cost anything, and a new account's 12-month free amounts cover them (lab 06). Without the free amounts, the server costs USD 0.0118 an hour in Southeast Asia. Destroy everything the same day. |
| **Optional paid part** | USD 0.005 an hour for a public IP address (about USD 3.65 a month). No free amount covers it. Doing the part and destroying it within an hour costs about one US cent. |

## Why this matters

Clicking and typing commands is fine for learning, but nobody can repeat it exactly. With **infrastructure as code**, the files in the `terraform/` folder are the single truth. You can review them, keep them in Git, build the same thing in another subscription, and delete it all cleanly.

## Steps

### Step 1: Check Terraform is ready

Cloud Shell already has Terraform.

```bash
terraform version
```

**You should see:** `Terraform v1.9.8` or newer. Any version 1.9 or newer works.

### Step 2: Read the code

```bash
ls terraform/
sed -n '1,30p' terraform/storage.tf
```

**You should see** seven files, then the first part of `storage.tf`. Each `resource` block is one thing in Azure. Compare it with the commands you typed in lab 04: the same storage account, private, TLS 1.2, versioned, with a lifecycle rule.

| File | What it builds |
| --- | --- |
| `versions.tf` | Which Terraform and Azure provider to use, the tags, and the resource group |
| `variables.tf` | Settings you can change, like your name, the server size and whether the server gets a public address |
| `storage.tf` | Lab 04: the storage account, container and lifecycle rule |
| `network.tf` | Lab 05: the virtual network, two subnets and the firewall |
| `server.tf` | Lab 06: the network card and server, and a public address only if you ask for one |
| `cloud-init.yaml` | The start-up script for the server |
| `outputs.tf` | The values Terraform prints at the end |

### Step 3: Start Terraform in the folder

```bash
export ARM_SUBSCRIPTION_ID=$(az account show --query id -o tsv)
export OWNER="${OWNER:-student}"   # change student to your name if you like
terraform -chdir=terraform init -input=false
```

**You should see:** `Terraform has been successfully initialized!`

`init` downloads the Azure **provider** (`azurerm`), the plugin that turns Terraform code into Azure API calls. `ARM_SUBSCRIPTION_ID` tells it which subscription to build in. It signs in with your Cloud Shell login.

### Step 4: Check the code is tidy and valid

```bash
terraform -chdir=terraform fmt -check
terraform -chdir=terraform validate
```

**You should see:** `Success! The configuration is valid.`

### Step 5: See the plan before anything changes

```bash
terraform -chdir=terraform plan -input=false -var "owner=$OWNER" -out=tfplan
```

**You should see** a long list of resources with a `+` next to them, ending with:

```text
Plan: 12 to add, 0 to change, 0 to destroy.
```

Nothing is built yet. A plan is a preview. Read it like you would read a bill before paying.

### Step 6: Build it

```bash
terraform -chdir=terraform apply -input=false tfplan
terraform -chdir=terraform output
```

**You should see**, after three to five minutes:

```text
Apply complete! Resources: 12 added, 0 changed, 0 destroyed.

Outputs:

resource_group = "practicals-lab10-rg"
server_url = "no public address (see the optional paid part)"
storage_account = "practicals1a2b3c4d10"
vnet_id = "/subscriptions/.../virtualNetworks/practicals-vnet"
```

### Step 7: Look at the page from inside the server

The server has no public address, just like in lab 06. Ask it for its own page with Run Command. The command waits for the start-up script first, which needs two or three minutes after the server is running.

```bash
az vm run-command invoke --resource-group practicals-lab10-rg --name practicals-vm \
  --command-id RunShellScript --scripts "cloud-init status --wait; curl -s http://localhost" \
  --query "value[0].message" -o tsv
```

**You should see** `status: done`, then `<h1>Hello from a server built by Terraform</h1>`.

### Step 8: Change one thing and see only that change

Make old file versions last 60 days instead of 30:

```bash
sed -i 's/delete_after_days_since_creation = 30/delete_after_days_since_creation = 60/' terraform/storage.tf
terraform -chdir=terraform plan -input=false -var "owner=$OWNER" -out=tfplan
```

**You should see** one resource marked with `~` (change) and:

```text
Plan: 0 to add, 1 to change, 0 to destroy.
```

Terraform compares the code with what is really in Azure and changes only the difference.

```bash
terraform -chdir=terraform apply -input=false tfplan
```

**You should see:** `Apply complete! Resources: 0 added, 1 changed, 0 destroyed.`

### Step 9: Look at the state

Terraform remembers what it built in a **state** file.

```bash
terraform -chdir=terraform state list
```

**You should see** a list of 13 entries, such as `azurerm_storage_account.files` and `azurerm_virtual_network.main`. The extra one, `data.azurerm_client_config.me`, is a **data source**: something Terraform reads (your subscription ID) but does not build.

The state file is `terraform/terraform.tfstate`. Never edit it by hand, and never commit it to Git (this repo's `.gitignore` already blocks it). It can hold secrets, like the server's key here. Teams keep it in a storage account instead, so it is never lost.

## Optional paid part: Give the server a public address

Do this part only if you want to open the page in your own browser. Skip it and nothing later in the course breaks.

| Cost | |
| --- | --- |
| Public IP address (Standard, Southeast Asia) | USD 0.005 an hour, about USD 3.65 a month. No free amount covers it. |
| This part, if you finish it or run the clean-up within an hour | About USD 0.01 |

It also shows the best part of infrastructure as code: one setting changes what Terraform builds.

### Paid step 1: Plan with the public address turned on

`variables.tf` has a setting called `public_ip`, which is `false` unless you say otherwise.

```bash
terraform -chdir=terraform plan -input=false -var "owner=$OWNER" -var "public_ip=true" -out=tfplan
```

**You should see** one `+` (the new address), one `~` (the network card, which gets the address), and:

```text
Plan: 1 to add, 1 to change, 0 to destroy.
```

### Paid step 2: Build it and open the page

```bash
terraform -chdir=terraform apply -input=false tfplan
terraform -chdir=terraform output server_url
```

**You should see** `Apply complete! Resources: 1 added, 1 changed, 0 destroyed.`, then `"http://20.198.30.40"` with your own address. The money clock starts now.

```bash
# real account only
curl -s "$(terraform -chdir=terraform output -raw server_url)"
```

**You should see:** `<h1>Hello from a server built by Terraform</h1>`. You can open the same address in your browser.

### Paid step 3: Take the address away again

Plan again **without** `-var "public_ip=true"`. Terraform sees that the code no longer wants an address, and removes it.

```bash
terraform -chdir=terraform plan -input=false -var "owner=$OWNER" -out=tfplan
terraform -chdir=terraform apply -input=false tfplan
```

**You should see** `Plan: 0 to add, 1 to change, 1 to destroy.`, then `Apply complete! Resources: 0 added, 1 changed, 1 destroyed.` The server is free again. If you run the clean-up next, you can skip this step: the clean-up destroys the address too.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `subscription ID could not be determined` | `ARM_SUBSCRIPTION_ID` is empty because Cloud Shell restarted | Run step 3 again |
| `StorageAccountAlreadyTaken` | The storage name is taken | This lab uses `10` at the end of the name. Check `storage.tf` was not edited |
| `SkuNotAvailable` for the server | The free size is sold out in Singapore right now | Wait an hour and run step 5 again |
| `Saved plan is stale` | You changed something after making the plan | Run the `plan ... -out=tfplan` command again, then `apply` |
| `Error acquiring the state lock` | An earlier run was stopped half way | Wait a minute and run again. If it stays, run `terraform -chdir=terraform force-unlock` with the ID it shows |
| `A resource with the ID ... already exists` | The group is left from an earlier try, and Terraform has no record of it | Run `bash labs/10-infrastructure-as-code/cleanup.sh`, then start again from step 3 |

## Check

```bash
bash labs/10-infrastructure-as-code/check.sh
```

**You should see:** `PASS: Terraform manages 13 entries, and practicals-lab10-rg has the storage account, the network and a running server`

## Clean up

One command deletes everything Terraform built, in the right order. If Cloud Shell has forgotten the state, the script deletes the resource group instead.

```bash
bash labs/10-infrastructure-as-code/cleanup.sh
```

**You should see:** `Destroy complete! Resources: 12 destroyed.` (13 if you kept the public address) and then `Deleted everything from lab 10`.

## New words

- **Infrastructure as code (IaC):** describing cloud resources in files, and letting a tool build them.
- **Terraform:** a popular IaC tool that works with Azure, AWS, Google Cloud and more.
- **Provider:** the Terraform plugin for one platform, here `azurerm` for Azure.
- **Resource:** one thing Terraform manages, like a storage account.
- **Data source:** something Terraform reads but does not manage, like your subscription ID.
- **Plan:** the preview of what Terraform will add, change or destroy.
- **State:** Terraform's record of what it built.

## What you learned

- How three labs of commands become about 250 lines of code that build in one go.
- Always plan, read the plan, then apply.
- Terraform changes only what differs, and destroys cleanly in the right order.

**Try it yourself:** build only the storage and the network, with no server, by adding `-var "create_server=false"` to the plan. How many resources does the plan add now?
