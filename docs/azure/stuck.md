# When you are stuck

Most problems in these labs come from five causes. Find your error message below. Part 6 is about the clean-up kit (`make cleanup-plan` and `make nuke`), and part 7 about the advanced labs (13 to 24).

## 1. Sign-in and subscription

| What you see | Fix |
| --- | --- |
| `Please run 'az login' to setup account.` | In Cloud Shell: close it and open it again. On a laptop: run `az login`. |
| `The refresh token has expired` or `AADSTS700082` | Your sign-in is old. On a laptop, run `az login` again. In Cloud Shell, close and reopen it. |
| `(SubscriptionNotFound)` or the wrong subscription in `az account show` | Run `az account list -o table`, then `az account set --subscription "<name or id>"`. |
| `(ReadOnlyDisabledSubscription)` or `The subscription is disabled` | Your 30-day free credit period ended or the credit is used up. In the portal, open **Subscriptions**, click yours, and choose **Upgrade** to move to pay-as-you-go. |

## 2. Permissions

| What you see | Fix |
| --- | --- |
| `(AuthorizationFailed) ... does not have authorization to perform action` | The message names the missing action. Check you are signed in as yourself (the account owner), not the lab 03 reader user. Run `az account show --query user.name -o tsv` to see who you are. |
| `You do not have the required permissions needed to perform this operation` on storage files | You need a data role (lab 04, step 3). After adding it, wait two minutes. |
| `Insufficient privileges to complete the operation` on users | You signed in with a work or school account. Lab 03 explains the guest-user way. |

## 3. Region

| What you see | Fix |
| --- | --- |
| A resource you made "is gone" | It is in another region or group. Run `az resource list --tag Project=azure-practicals -o table` to find it. |
| `(LocationNotAvailableForResourceType)` | The variable `LOCATION` is empty or has a typo. Run `export LOCATION=southeastasia`. |
| `SkuNotAvailable` or `high demand in Southeast Asia` | The region is busy for that service right now. The lab's **If it goes wrong** table names a size or region to try instead. |

## 4. Variables and new shells

Every lab starts with a **Step 1: Set up the shell** block. Cloud Shell without storage forgets everything (variables and files) when the session ends, after about 20 minutes of no typing.

| What you see | Fix |
| --- | --- |
| An empty value, like `--name ""`, or `ResourceGroupNotFound` | Run step 1 of the lab again. |
| `No such file or directory: labs/...` | The labs folder is gone. Run `cd ~/azure-practicals 2>/dev/null \|\| { git clone https://github.com/arvenugopal/azure-practicals.git ~/azure-practicals && cd ~/azure-practicals; }` |
| `No such file or directory: lab-files/...` | Files you made in the lab are gone with the old session. Run the lab again from step 1. |
| You cannot remember what you made | Run the lab's clean-up script, then start the lab again from step 1. The clean-up finds things by their resource group, so it works in a new shell. |

## 5. Money and billing

| What you see | Fix |
| --- | --- |
| A budget alert email | Run `make cleanup-plan` to see everything the labs made, with rough costs. Then run `make nuke` to delete it, or the clean-up script of one lab. |
| A cost from an **Optional paid part** (public IP address, container registry) | These cost money by the hour or day until you delete them. Run that lab's clean-up script, or `make nuke`. |
| A cost you do not expect | Open **Cost Management**, then **Cost analysis**, group by **Resource**, then use lab 12 to find and delete it. |
| You think something is still running somewhere | Run step 3 of lab 12. Its searches cover every region. |

## 6. The clean-up kit

| What you see | Fix |
| --- | --- |
| `make: command not found` | Run the script itself: `bash cleanup-all.sh` for the dry run, `bash cleanup-all.sh --yes` to delete. |
| `No such file or directory: cleanup-all.sh` | You are not in the repo folder. Run `cd ~/azure-practicals` (or clone it again, part 4), then try again. |
| `That is not the subscription ID. Nothing was deleted.` | You typed something else. Copy the ID from the `Subscription:` line at the top (the part in brackets) and run `make nuke` again. |
| `FAIL: you are not signed in` | In Cloud Shell, close it and open it again. On a laptop, run `az login`. |
| `still deleting: practicals-labNN-rg` | Azure is still deleting it. Wait 10 minutes and run `make cleanup-plan`. If the group is gone, you are done. |
| `LEFT:` lines at the end | Groups can take a few more minutes to go. Run `make nuke` again. If the same thing stays, it may not be from the practicals (the finder also lists every server, public address and registry in the subscription). Check it in the portal before you delete it by hand. |
| `(ScopeLocked)` or `cannot perform delete operation because following scope(s) are locked` | Someone put a lock on the group. In the portal, open the group, then **Locks**, delete the lock, and run `make nuke` again. |
| You deleted the lab 01 budget by mistake | Do lab 01, Part E again. It takes two minutes. |

## 7. The advanced labs (13 to 24)

| What you see | Fix |
| --- | --- |
| `AuthorizationPermissionMismatch`, `Forbidden` or `Unauthorized` right after a step gave you a data role | New role assignments take one to two minutes to reach a service. Wait two minutes and run the step again. |
| `MissingSubscriptionRegistration` | The service family is not turned on yet. Run `az provider register --namespace <the namespace in the message> --wait`, then try again. |
| `QuotaExceeded`, or a bill for a disk | The free account covers two 64 GB disks and a few CPUs. Run one lab with servers at a time, and its clean-up before the next. |
| `RequestDisallowedByPolicy` in a lab other than 22 | A policy from lab 22 (or your company) is assigned above that lab's group. Run `bash labs/22-governance-at-scale/cleanup.sh`, or read the message: it names the policy. |
| `ScopeLocked` | A lock from lab 22 is still there. Run `az lock list -o table`, then `az lock delete --ids <id>`. |
| `VaultAlreadyExists` for `practicals-kv-...` | Lab 21's vault from an earlier try is deleted but kept for 7 days. Run `az keyvault recover --name <name>`, or wait. |
| A Recovery Services vault cannot be deleted | It still holds backups. Run `bash labs/23-backup-and-disaster-recovery/cleanup.sh`. Backups kept by soft delete stop it for 14 days; it costs nothing meanwhile. |
| A group named `practicals-lab20-nodes-rg` will not delete | AKS manages it. Delete the cluster's group, `practicals-lab20-rg`, and this one goes with it. |
| Something in an **Optional paid part** keeps costing money | Run that lab's `cleanup.sh`, or `make nuke`. Check with `make cleanup-plan`. |

## Copy and paste problems

- Copy the **whole** block, from the first line to the last. A missing `\` at the end of a line breaks a long command.
- If a command waits with a `>` prompt, a quote is missing. Press `Ctrl+C` and copy the block again.
- In Cloud Shell, paste with `Ctrl+Shift+V` (or `Cmd+V` on a Mac), or right-click and choose **Paste**. Allow the browser to paste if it asks.

## Still stuck?

1. Read the exact error message slowly. Azure errors usually start with a code in brackets, like `(AuthorizationFailed)`, that names what is wrong.
2. Run the lab's `check.sh`. Its `FAIL` line says which part is missing.
3. Run the lab's `cleanup.sh`, then start the lab again from step 1. It is safe to repeat any lab.
