# When you are stuck

Most problems in these labs come from a few causes. Find your error message below. Part 7 covers the advanced labs (13 to 24).

## 1. Sign-in and project

| What you see | Fix |
| --- | --- |
| `You do not currently have an active account selected` | In Cloud Shell: close it and open it again, and click **Authorize** if asked. On a laptop: run `gcloud auth login`. |
| `Reauthentication failed` or `There was a problem refreshing your current auth tokens` | Your sign-in is old. On a laptop, run `gcloud auth login` again. In Cloud Shell, close and reopen it. |
| `(unset)` from `gcloud config get project`, or `The required property [project] is not currently set` | Run `gcloud projects list`, then `gcloud config set project <your project ID>`. |
| Commands work on the wrong project | The project in brackets in the Cloud Shell prompt is the one in use. Run `gcloud config set project <your project ID>`. |
| `Could not default to a client project` in Python or Terraform on a laptop | Run `gcloud auth application-default login`. Cloud Shell does this for you. |

## 2. Permissions

| What you see | Fix |
| --- | --- |
| `PERMISSION_DENIED` or `does not have ... access` or `Required '...' permission` | The message names the missing permission. Check you are yourself, the project Owner: `gcloud config get account`. Check you did not add `--impersonate-service-account` (lab 03). |
| `Permission 'iam.serviceAccounts.getAccessToken' denied` | Impersonation needs the Token Creator role (lab 03, step 5). After adding it, wait two minutes. |
| `Build failed because the default service account is missing required IAM permissions` | Give the build robot its role: lab 08 step 4 (or lab 09 step 5). Wait two minutes, then try again. |
| A change to roles "does nothing" | Role changes can take a few minutes to reach every Google server. Wait two minutes and try again. |

## 3. Services (APIs) that are switched off

In a new project, most Google Cloud services are off. Switching one on is free.

| What you see | Fix |
| --- | --- |
| `API [compute.googleapis.com] not enabled on project` or `SERVICE_DISABLED` | Run `gcloud services enable compute.googleapis.com` with the name from the message, wait a minute, and try again. |
| `Would you like to enable and retry? (y/N)` | Type `y`. It switches the service on and runs your command again. |
| `Billing account for project ... is not found` or `This API method requires billing to be enabled` | Link the project to billing: lab 01, Part E. |

## 4. Region and zone

| What you see | Fix |
| --- | --- |
| A resource you made "is gone" | It is in another region or zone. Run `bash labs/12-cleanup-and-bill/find-leftovers.sh`: it looks in every region. |
| `ZONE_RESOURCE_POOL_EXHAUSTED` or `does not have enough resources available` | That zone is busy right now. Use another zone in the same region, like `-b` or `-c` instead of `-a`. |
| `Invalid value for field 'zone'` or `Unknown zone` | The variable is empty or has a typo. Run step 1 of the lab again. |
| Lab 06 or 10 costs more than expected | The free `e2-micro` is free only in `us-west1`, `us-central1` and `us-east1`, with a `pd-standard` disk of 30 GB or less, and only one server's worth of hours a month. |

## 5. Variables and new shells

Every lab starts with a **Step 1: Set up the shell** block. Cloud Shell keeps your home folder (the labs, `lab-files/` and your `gcloud` settings), but it forgets **variables** like `$BUCKET` when the session ends, after about an hour of no typing.

| What you see | Fix |
| --- | --- |
| An empty value, like `gs:///hello.txt` or `--zone=""` | Run step 1 of the lab again. |
| `No such file or directory: labs/...` | You are not in the labs folder. Run `cd ~/gcp-practicals 2>/dev/null \|\| { git clone https://github.com/arvenugopal/gcp-practicals.git ~/gcp-practicals && cd ~/gcp-practicals; }` |
| `No such file or directory: lab-files/...` | You skipped the step that makes that file. Run the lab again from step 1. |
| You cannot remember what you made | Run `make cleanup-plan`. It lists everything the labs made, with rough costs. Then run the lab's clean-up script, or `make nuke` for everything. |

## 6. Money and billing

| What you see | Fix |
| --- | --- |
| A budget alert email | Run `make cleanup-plan` to see what exists and what it costs, then `make nuke` (or the clean-up of the lab it names). |
| A cost you do not expect | Open **Billing > Reports**, group by **SKU** to see the exact item, then use lab 12 to find and delete it. |
| You think something is still running somewhere | Run `bash labs/12-cleanup-and-bill/find-leftovers.sh`. Its searches cover every region. |
| `make nuke` ends with `Something is left` | Deleting can take a minute to show. Wait two minutes and run `make find-leftovers`. If a line still says `LEFT`, run that lab's `cleanup.sh`. |
| `Stopped. Nothing was deleted.` from `make nuke` | The project ID you typed did not match. Copy it exactly from the question. |
| `Your free trial has ended` or resources stopped by themselves | The 90 days or the USD 300 are used up. In **Billing**, choose **Upgrade** to go on, or shut the project down (lab 12, step 6). |
| You want everything gone for good | Shut down the project: lab 12, step 6. It deletes everything in it, and you can undo it for 30 days. |

## 7. Advanced labs (13 to 24)

| What you see | Fix |
| --- | --- |
| `Quota '...' exceeded` (CPUS, IN_USE_ADDRESSES, VPN_TUNNELS, regional quota for GKE) | New Free Trial accounts have small quotas. Use fewer servers or tunnels, as the lab's **If it goes wrong** table says, or ask for more in **IAM & Admin > Quotas**. |
| A role you just gave "does not work" (`403`, `PERMISSION_DENIED`, `getAccessToken denied`) | Roles can take two minutes to reach every server. Wait, then run the step again. |
| `Cannot connect to the Docker daemon` (labs 14, 20) | Close Cloud Shell, open it again, and run the lab's Docker step again. |
| `kind: command not found` (lab 20) | Run `export PATH="$HOME/bin:$PATH"`. Lab 20, step 2 puts kind there. |
| `kubectl` talks to the wrong cluster, or `connection to the server ... was refused` | Run `kubectl config get-contexts`, then `kubectl config use-context kind-practicals` (or the `gke_...` one). |
| `name is unavailable` or `already exists` for a Cloud SQL instance or Firestore database you deleted | Google keeps some names for a while after a delete. Use another name, as the lab's table says. |
| `KeyRing ... already exists` (lab 21) | Normal: Google never deletes key rings or keys. Go on with the next command. |
| A step says it needs an organisation (labs 16, 22) | Personal accounts have none. Those steps are optional: skip them. |
| `make nuke` lists `forwarding rules` or `GKE clusters` as LEFT | Load balancers and clusters take a few minutes to delete. Wait five minutes and run `make find-leftovers`. |

## Copy and paste problems

- Copy the **whole** block, from the first line to the last. A missing `\` at the end of a line breaks a long command.
- If a command waits with a `>` prompt, a quote is missing. Press `Ctrl+C` and copy the block again.
- In Cloud Shell, paste with `Ctrl+V` (or `Cmd+V` on a Mac), or right-click and choose **Paste**. Allow the browser to paste if it asks.
- If a command shows a long page and waits, it is a help or list page. Press `q` to leave it.

## Still stuck?

1. Read the exact error message slowly. Google Cloud errors usually name the cause in capitals, like `PERMISSION_DENIED`, `NOT_FOUND` or `ALREADY_EXISTS`.
2. Run the lab's `check.sh`. Its `FAIL` line says which part is missing.
3. Run the lab's `cleanup.sh`, then start the lab again from step 1. It is safe to repeat any lab.
