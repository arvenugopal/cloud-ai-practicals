# When you are stuck

Most problems in these labs come from a few causes. Find your error message below.

## 1. Login and credentials

| What you see | Fix |
| --- | --- |
| `Unable to locate credentials` | In CloudShell: close it and open it again. On a laptop: run `aws sso login` (see lab 03, Part E). |
| `ExpiredToken` or `The security token included in the request is expired` | Your session ended. Sign in again through your access portal, then open CloudShell again. |
| `Roles may not be assumed by root accounts` | You are signed in as root. Sign in as your admin user from lab 03. |

## 2. Permissions

| What you see | Fix |
| --- | --- |
| `AccessDenied` or `is not authorized to perform` | The message names the missing action, for example `s3:CreateBucket`. Check you are signed in as your **admin** user, not the read-only role from lab 03. Run `aws sts get-caller-identity` to see who you are. |
| `AccessDeniedException` on billing or budgets | As root, open **Account** and turn on **IAM user and role access to Billing information**. |

## 3. Region

| What you see | Fix |
| --- | --- |
| A resource you made "is gone" | You are looking at another region. Check the region in the top bar says **Singapore**. |
| `Could not connect to the endpoint URL` | The region name has a typo. Run `aws configure set region ap-southeast-1` and `export AWS_REGION=ap-southeast-1`. |
| `IllegalLocationConstraintException` | Your shell and your command use different regions. Run the lab's step 1 again. |

## 4. Variables and new shells

Every lab starts with a **Step 1: Set up the shell** block. If you close CloudShell, or it times out after 20 to 30 minutes of no use, the variables like `$BUCKET` or `$VPC_ID` are gone.

| What you see | Fix |
| --- | --- |
| An empty value, like `--bucket ""`, or `NoSuchBucket` | Run step 1 of the lab again. |
| `InvalidVpcID.NotFound` or a blank ID | Run the lab's clean-up script, then start the lab again from step 1. The clean-up finds things by their tags, so it works in a new shell. |
| `command not found: terraform` | Run `export PATH="$HOME/bin:$PATH"` (lab 10, step 1). |

## 5. Money and billing

| What you see | Fix |
| --- | --- |
| A budget alert email | Run `make cleanup-plan` to see everything the labs made and what it costs, then `make nuke` to delete it all (see below). |
| A cost you do not expect | Open **Billing and Cost Management**, then **Bills**, find the service, then use lab 12 to find and delete it. |
| You think something is still running in another region | Run step 3 of lab 12. |
| You want to stop everything at once | Use the clean-up kit, below. |

### The clean-up kit

From the repo folder (`cd ~/aws-practicals`):

1. `make cleanup-plan` (or `bash cleanup-all.sh`) lists everything any lab made, with a rough cost per hour or month. It deletes nothing.
2. `make nuke` (or `bash cleanup-all.sh --yes`) asks you to type your 12-digit account ID, which `aws sts get-caller-identity --query Account --output text` prints. It then runs every lab's clean-up from lab 24 back to lab 01, and checks again with lab 12's `find-leftovers.sh`.
3. It ends with `PASS`, or with `LEFT` lines. Some things take minutes to go away (databases, CloudFront, EKS, NAT gateways). Wait five minutes and run `make nuke` again.

| What you see | Fix |
| --- | --- |
| `Stopped. Nothing was deleted.` | The account ID you typed did not match. Type the 12 digits only. |
| `Cannot reach your AWS account` | Sign in again, or open CloudShell (part 1 above). |
| `could not check: ...AccessDenied...` | You are not signed in as your admin user (part 2 above). |
| `make: command not found` | Use `bash cleanup-all.sh` and `bash cleanup-all.sh --yes` instead. |
| `LEFT: KMS keys not yet scheduled for deletion` | Run `bash labs/21-encryption-and-secrets/cleanup.sh`. AWS deletes the key 7 days later. |
| `LEFT: classic load balancers` | Lab 20's public Service was not deleted before the cluster. In the EC2 console, **Load Balancers**, delete it. |

## 6. Advanced labs (13 to 24)

| What you see | Fix |
| --- | --- |
| `You can only create 2 VPC environments` in CloudShell | Labs 14 to 17 use CloudShell VPC environments. Delete old ones: **Actions**, **Delete**. |
| A command in a CloudShell VPC environment waits and then times out | That tab is inside a private network on purpose. Run AWS commands in the normal CloudShell tab unless the lab says otherwise. |
| `429 Too Many Requests` or `toomanyrequests` from `public.ecr.aws` | Wait five minutes and try again, or log in to ECR Public (lab 09, **If it goes wrong**). |
| A lab takes 10 minutes or more at a `wait` line | Databases, CloudFront, EKS and Transit Gateways are slow to create and delete. That is normal. |
| `DependencyViolation` when a clean-up deletes a VPC | Something still uses it (an endpoint, a NAT gateway, a CloudShell VPC environment). Delete the environment, wait two minutes, and run the clean-up again. |

## Copy and paste problems

- Copy the **whole** block, from the first line to the last. A missing `\` at the end of a line breaks a long command.
- If a command waits with a `>` prompt, a quote is missing. Press `Ctrl+C` and copy the block again.
- In CloudShell, paste with `Ctrl+Shift+V` (or `Cmd+V` on a Mac). Allow the browser to paste if it asks.

## Still stuck?

1. Read the exact error message slowly. AWS errors usually name what is wrong.
2. Run the lab's `check.sh`. Its `FAIL` line says which part is missing.
3. Run the lab's `cleanup.sh`, then start the lab again from step 1. It is safe to repeat any lab.
