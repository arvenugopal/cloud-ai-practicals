# Lab 10: Infrastructure as code

## What you will build

The bucket from lab 04, the network from lab 05 and the server from lab 06, all built again from code with Terraform, in one command, and deleted again in one command.

## Before you start

- [ ] Labs 04, 05 and 06 are done, so you know what each part does.
- [ ] Their clean-up scripts have run. This lab builds new copies with different names.
- [ ] You are in CloudShell as your admin user, in `~/aws-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | Under USD 1. Only the `t3.micro` server costs anything, and it is covered by the Free plan credits. Destroy everything the same day. |

## Why this matters

Clicking and typing commands is fine for learning, but nobody can repeat it exactly. With **infrastructure as code**, the files in the `terraform/` folder are the single truth. You can review them, keep them in Git, build the same thing in another account, and delete it all cleanly.

## Steps

### Step 1: Install Terraform in CloudShell

CloudShell keeps your home folder, so you install Terraform once into `~/bin`.

```bash
# real account only
mkdir -p ~/bin
curl -sSLo /tmp/terraform.zip https://releases.hashicorp.com/terraform/1.9.8/terraform_1.9.8_linux_amd64.zip
unzip -o /tmp/terraform.zip terraform -d ~/bin && rm /tmp/terraform.zip
export PATH="$HOME/bin:$PATH"
terraform version
```

**You should see:** `Terraform v1.9.8` (any version 1.9 or newer works).

### Step 2: Read the code

```bash
ls terraform/
sed -n '1,25p' terraform/storage.tf
```

**You should see** six `.tf` files, then the first part of `storage.tf`. Each `resource` block is one thing in AWS. Compare it with the commands you typed in lab 04: the same bucket, private, versioned, with a lifecycle rule.

| File | What it builds |
| --- | --- |
| `versions.tf` | Which Terraform and AWS provider to use, the region and the tags |
| `variables.tf` | Settings you can change, like your name |
| `storage.tf` | Lab 04: the bucket |
| `network.tf` | Lab 05: the VPC, subnets, gateway, routes and firewall |
| `server.tf` | Lab 06: the role and the server |
| `outputs.tf` | The values Terraform prints at the end |

### Step 3: Start Terraform in the folder

```bash
export AWS_REGION=ap-southeast-1
export OWNER="${OWNER:-student}"   # change student to your name if you like
terraform -chdir=terraform init -input=false
```

**You should see:** `Terraform has been successfully initialized!`

`init` downloads the AWS **provider**, the plugin that turns Terraform code into AWS API calls.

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
Plan: 15 to add, 0 to change, 0 to destroy.
```

Nothing is built yet. A plan is a preview. Read it like you would read a bill before paying.

### Step 6: Build it

```bash
terraform -chdir=terraform apply -input=false tfplan
terraform -chdir=terraform output
```

**You should see**, after one to two minutes:

```text
Apply complete! Resources: 15 added, 0 changed, 0 destroyed.

Outputs:

bucket_name = "practicals-123456789012-lab10"
server_url = "http://13.229.30.40"
vpc_id = "vpc-0a1b2c3d4e5f67890"
```

### Step 7: Open the page

```bash
# real account only
sleep 90
curl -s "$(terraform -chdir=terraform output -raw server_url)"
```

**You should see:** `<h1>Hello from a server built by Terraform</h1>`

### Step 8: Change one thing and see only that change

Make old file versions last 60 days instead of 30:

```bash
sed -i 's/noncurrent_days = 30/noncurrent_days = 60/' terraform/storage.tf
terraform -chdir=terraform plan -input=false -var "owner=$OWNER" -out=tfplan
```

**You should see** one resource marked with `~` (change) and:

```text
Plan: 0 to add, 1 to change, 0 to destroy.
```

Terraform compares the code with what is really in AWS and changes only the difference.

```bash
terraform -chdir=terraform apply -input=false tfplan
```

**You should see:** `Apply complete! Resources: 0 added, 1 changed, 0 destroyed.`

### Step 9: Look at the state

Terraform remembers what it built in a **state** file.

```bash
terraform -chdir=terraform state list
```

**You should see** a list of 15 resources and data sources, such as `aws_s3_bucket.files` and `aws_vpc.main`.

The state file is in `terraform/terraform.tfstate`. Never edit it by hand, and never commit it to Git (this repo's `.gitignore` already blocks it). Teams keep it in an S3 bucket instead.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `terraform: command not found` | A new CloudShell session lost `PATH` | Run `export PATH="$HOME/bin:$PATH"` |
| `No valid credential sources found` | You are on a laptop without a login | Run `aws sso login` (lab 03, Part E), or use CloudShell |
| `BucketAlreadyExists` | The lab 04 bucket name is taken | This lab uses `-lab10` in the name. Check `storage.tf` was not edited |
| `Error acquiring the state lock` | An earlier run was stopped half way | Wait a minute and run again. If it stays, run `terraform -chdir=terraform force-unlock` with the ID it shows |
| `Saved plan is stale` | You changed something after making the plan | Run the `plan ... -out=tfplan` command again, then `apply` |
| `InvalidParameterValue ... iamInstanceProfile` | The new role was not ready yet | Run steps 5 and 6 again |

## Check

```bash
bash labs/10-infrastructure-as-code/check.sh
```

**You should see:** `PASS: Terraform manages 15 resources, including the bucket, the VPC and the server`

## Clean up

One command deletes everything Terraform built, in the right order.

```bash
bash labs/10-infrastructure-as-code/cleanup.sh
```

**You should see:** `Destroy complete! Resources: 15 destroyed.` and then `Deleted everything from lab 10`.

## New words

- **Infrastructure as code (IaC):** describing cloud resources in files, and letting a tool build them.
- **Terraform:** a popular IaC tool that works with AWS, Google Cloud, Azure and more.
- **Provider:** the Terraform plugin for one platform, here AWS.
- **Resource:** one thing Terraform manages, like a bucket.
- **Data source:** something Terraform reads but does not manage, like the latest AMI.
- **Plan:** the preview of what Terraform will add, change or destroy.
- **State:** Terraform's record of what it built.

## What you learned

- How three labs of commands become about 200 lines of code that build in one go.
- Always plan, read the plan, then apply.
- Terraform changes only what differs, and destroys cleanly in the right order.

**Try it yourself:** build only the bucket and the network, with no server, by adding `-var "create_server=false"` to the plan. How many resources does the plan add now?
