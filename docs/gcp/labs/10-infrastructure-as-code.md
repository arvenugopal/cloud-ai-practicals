# Lab 10: Infrastructure as code

## What you will build

The bucket from lab 04, the network from lab 05 and the server from lab 06, all built again from code with **Terraform**, in one command, and deleted again in one command.

## Before you start

- [ ] Labs 04, 05 and 06 are done, so you know what each part does.
- [ ] Their clean-up scripts have run. This lab builds new copies with new names (`practicals-tf-...` and `practicals-lab10-...`). Run `bash labs/06-virtual-machine/cleanup.sh` now if you have not: only **one** `e2-micro` server a month is free, so two at once would cost money.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | About USD 0.01, the same as lab 06: the `e2-micro` server and its standard disk are always free in `us-central1`, and its public address costs USD 0.005 an hour after the first free hour each month. The network is free, and the bucket holds no files. Destroy everything the same day. |

## Why this matters

Clicking and typing commands is fine for learning, but nobody can repeat it exactly. With **infrastructure as code**, the files in the `terraform/` folder are the single truth. You can review them, keep them in Git, build the same thing in another project, and delete it all cleanly.

## Steps

### Step 1: Check Terraform is ready

Cloud Shell already has Terraform.

```bash
terraform version
```

**You should see:** `Terraform v1.9.8` or another version. Any version 1.5 or newer works.

### Step 2: Read the code

```bash
ls terraform/
sed -n '1,30p' terraform/storage.tf
```

**You should see** seven files, then the first part of `storage.tf`. Each `resource` block is one thing in Google Cloud. Compare it with the commands you typed in lab 04: the same private, versioned bucket with a lifecycle rule.

| File | What it builds |
| --- | --- |
| `versions.tf` | Which Terraform and which Google provider to use, and the labels for everything |
| `variables.tf` | Settings you can change, like your project ID and the regions |
| `storage.tf` | Lab 04: the bucket, its versioning and lifecycle rules |
| `network.tf` | Lab 05 and 06: the network, three subnets and two firewall rules |
| `server.tf` | Lab 06: the `e2-micro` server |
| `startup.sh` | The start-up script for the server |
| `outputs.tf` | The values Terraform prints at the end |

### Step 3: Start Terraform in the folder

```bash
export PROJECT_ID=$(gcloud config get project)
export TF_VAR_project_id="$PROJECT_ID"
gcloud services enable compute.googleapis.com storage.googleapis.com
terraform -chdir=terraform init -input=false
```

**You should see:** `Terraform has been successfully initialized!`

`init` downloads the Google **provider**, the plugin that turns Terraform code into Google Cloud API calls. `TF_VAR_project_id` fills in the `project_id` variable, so you do not have to type it each time. Terraform signs in with your Cloud Shell login.

### Step 4: Check the code is tidy and valid

```bash
terraform -chdir=terraform fmt -check
terraform -chdir=terraform validate
```

**You should see:** `Success! The configuration is valid.`

`fmt -check` prints nothing when the code is tidy. `validate` checks the code makes sense, without asking Google anything.

### Step 5: See the plan before anything changes

```bash
terraform -chdir=terraform plan -input=false -out=tfplan
```

**You should see** a list of resources with a `+` next to them, ending with:

```text
Plan: 8 to add, 0 to change, 0 to destroy.
```

Nothing is built yet. A **plan** is a preview. Read it like you would read a bill before paying. `-out=tfplan` saves it, so the next step builds exactly this.

### Step 6: Build it

```bash
terraform -chdir=terraform apply -input=false tfplan
terraform -chdir=terraform output
```

**You should see**, after one to two minutes:

```text
Apply complete! Resources: 8 added, 0 changed, 0 destroyed.

Outputs:

bucket_name = "practicals-lab10-practicals-1225-a1b2c3"
network_name = "practicals-tf-vpc"
server_url = "http://34.123.45.89"
```

### Step 7: Open the page

The start-up script needs one or two minutes after the server starts.

```bash
# real account only
sleep 120
curl -s "$(terraform -chdir=terraform output -raw server_url)"
```

**You should see:** `<h1>Hello from a server built by Terraform</h1>`

### Step 8: Change one thing and see only that change

Make old file versions last 60 days instead of 30:

```bash
sed -i 's/days_since_noncurrent_time = 30/days_since_noncurrent_time = 60/' terraform/storage.tf
terraform -chdir=terraform plan -input=false -out=tfplan
```

**You should see** one resource marked with `~` (change), the line `~ days_since_noncurrent_time = 30 -> 60`, and:

```text
Plan: 0 to add, 1 to change, 0 to destroy.
```

Terraform compares the code with what is really in Google Cloud, and changes only the difference.

```bash
terraform -chdir=terraform apply -input=false tfplan
```

**You should see:** `Apply complete! Resources: 0 added, 1 changed, 0 destroyed.`

### Step 9: Look at the state

Terraform remembers what it built in a **state** file, `terraform/terraform.tfstate`.

```bash
terraform -chdir=terraform state list
```

**You should see:**

```text
google_compute_firewall.http
google_compute_firewall.iap_ssh
google_compute_instance.web
google_compute_network.vpc
google_compute_subnetwork.data
google_compute_subnetwork.us
google_compute_subnetwork.web
google_storage_bucket.lab04
```

Never edit the state file by hand. In a team, it lives in a shared, locked place, such as a Cloud Storage bucket, instead of on one person's disk.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `No value for required variable` ... `project_id` | `TF_VAR_project_id` is empty because Cloud Shell restarted | Run the first two lines of step 3 again |
| `Failed to query available provider packages` | Terraform cannot download the provider | Check your internet, then run step 3 again |
| `Unsupported Terraform Core version` | Cloud Shell's Terraform is older than 1.5 | Install a newer Terraform from the [install page](https://developer.hashicorp.com/terraform/install), in your home folder |
| `Error 409: Your previous request to create the named bucket succeeded and you already own it` | The bucket is left from an earlier try, outside Terraform's state | Run `bash labs/10-infrastructure-as-code/cleanup.sh`, then step 5 again |
| `The resource 'projects/.../networks/practicals-tf-vpc' already exists` | Same as above, for the network | Same as above |
| `Error 403: Compute Engine API has not been used in project` | The service is off | Run the `gcloud services enable` line from step 3, wait a minute, then step 5 again |
| `Saved plan is stale` | Something changed after you made the plan | Run the `plan` command again, then `apply` |
| `ZONE_RESOURCE_POOL_EXHAUSTED` | `us-central1-a` has no free servers right now | Run `export TF_VAR_vm_zone=us-central1-b`, then step 5 again |

## Check

```bash
bash labs/10-infrastructure-as-code/check.sh
```

**You should see:** `PASS: Terraform manages 8 resources and the server practicals-tf-vm is running`

## Clean up

`terraform destroy` deletes everything in the state, in the right order. If you lost the state file, the script deletes the same things by name with `gcloud` instead.

```bash
bash labs/10-infrastructure-as-code/cleanup.sh
```

**You should see:** `Destroy complete! Resources: 8 destroyed.` and then `Nothing from lab 10 is left`

## New words

- **Infrastructure as code (IaC):** describing cloud resources in files, and letting a tool build them.
- **Terraform:** a popular IaC tool that works with Google Cloud, AWS, Azure and many more.
- **Provider:** the plugin that lets Terraform talk to one cloud.
- **Resource block:** one thing Terraform builds, like `google_storage_bucket`.
- **Variable:** a setting you can change without editing the code.
- **Plan:** a preview of what Terraform will add, change or destroy.
- **Apply:** carry out a plan.
- **State:** Terraform's record of what it built.
- **Destroy:** delete everything in the state.

## What you learned

- Terraform turns lab 04 to 06 into eight resource blocks you can review and repeat.
- Always read the plan before you apply it.
- Change the code, not the cloud, and Terraform changes only the difference.

**Try it yourself:** add a fourth subnet, `practicals-tf-test` with the range `10.60.9.0/24`, by copying the `data` block in `network.tf`. Run plan and apply. The plan should say `1 to add`.
