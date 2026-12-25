# Lab 03: Identity

## What you will build

A second user who can only **read**, a proof that Azure really blocks them from changing anything, and a **managed identity** (a login for programs, with no password) that has one narrow permission.

## Before you start

- [ ] Labs 01 and 02 are done.
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals` (lab 02, Part C).
- [ ] You know how to open a private (incognito) window in your browser.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. Users, roles and managed identities are free. |

## Why this matters

Your own login can do anything in the subscription, including deleting everything and spending money. Real teams give each person and each program only the rights it needs. This is called **least privilege**, and it is the first thing any cloud security review checks.

Azure has two parts for this:

- **Microsoft Entra ID** keeps the list of users and programs (who you are).
- **Role-based access control (RBAC)** says what each of them may do, and where (what you may do).

## Steps

### Step 1: Set up the shell

```bash
export LOCATION=southeastasia
export RG=practicals-lab03-rg
export SUB_ID=$(az account show --query id -o tsv)
export RG_ID="/subscriptions/$SUB_ID/resourceGroups/$RG"
az group create --name "$RG" --location "$LOCATION" \
  --tags Project=azure-practicals Lab=03 --query properties.provisioningState -o tsv
```

**You should see:** `Succeeded`

### Step 2: Find your directory name

Every Azure account comes with a **directory** (a Microsoft Entra tenant). When you signed up, Azure made one for you, and you are its administrator. New users get a name that ends with the directory's domain.

```bash
export DOMAIN=$(az ad signed-in-user show --query userPrincipalName -o tsv | sed 's/.*@//')
export READER_UPN="practicals-reader@$DOMAIN"
echo "New user will be: $READER_UPN"
```

**You should see** something like `New user will be: practicals-reader@yournamegmail.onmicrosoft.com`.

### Step 3: Make a user

The command makes a random first password. Copy both lines it prints into a note. You need them in step 5.

```bash
export READER_PASSWORD="Lab03-$(openssl rand -hex 6)-Aa1!"
export READER_ID=$(az ad user create \
  --display-name "Practicals Reader" \
  --user-principal-name "$READER_UPN" \
  --password "$READER_PASSWORD" \
  --force-change-password-next-sign-in true \
  --query id -o tsv)
echo "User:     $READER_UPN"
echo "Password: $READER_PASSWORD"
```

**You should see** the user name and a password like `Lab03-3f9a1c0b77d2-Aa1!`.

The user must choose a new password the first time they sign in.

### Step 4: Give the user the Reader role on one group only

A **role** is a list of allowed actions. **Reader** can look at everything but change nothing. The **scope** is where the role applies. Here it is only the lab 03 resource group, not the whole subscription.

```bash
az role assignment create \
  --assignee-object-id "$READER_ID" --assignee-principal-type User \
  --role Reader --scope "$RG_ID" \
  --query "{Role:roleDefinitionName, Scope:scope}" -o table
```

**You should see:**

```text
Role    Scope
------  -----------------------------------------------------------------------
Reader  /subscriptions/1a2b3c4d-.../resourceGroups/practicals-lab03-rg
```

### Step 5: Prove the reader cannot change anything

1. Open a **private** browser window and go to [portal.azure.com](https://portal.azure.com).
2. Sign in as the user from step 3 with the password from step 3. Choose a new password when asked.
3. Azure asks the new user to set up MFA (**More information required**). Follow the steps with your authenticator app. You can add a second account to the same app.
4. In the search bar, type **Resource groups** and open it. You see only `practicals-lab03-rg`. That is the scope at work.
5. Click `practicals-lab03-rg`, then **Delete resource group**.

**You should see** a red message that says the user does not have authorization to perform action `Microsoft.Resources/subscriptions/resourceGroups/delete`.

6. Still as the reader, open Cloud Shell in the private window (choose **Bash** and **No storage account required**) and try to add a tag:

```bash
az group show --name practicals-lab03-rg --query name -o tsv
az group update --name practicals-lab03-rg --set tags.Test=1
```

**You should see** the group name from the first command (reading works), then this error from the second:

```text
(AuthorizationFailed) The client 'practicals-reader@...' with object id '...' does not have authorization to perform action 'Microsoft.Resources/subscriptions/resourcegroups/write' over scope '/subscriptions/.../resourceGroups/practicals-lab03-rg' ...
```

That error is the point of this lab. Close the private window and go back to your own Cloud Shell.

### Step 6: Make a managed identity

Programs need logins too. A **managed identity** is a login for a program that Azure looks after. There is no password for anyone to leak. Apps and servers use the same idea.

```bash
export MI_PRINCIPAL=$(az identity create --resource-group "$RG" --name practicals-lab03-id \
  --location "$LOCATION" --tags Project=azure-practicals Lab=03 \
  --query principalId -o tsv)
echo "Identity principal ID: $MI_PRINCIPAL"
```

**You should see:** `Identity principal ID: 9f8e7d6c-...`

### Step 7: Give the identity one narrow permission

**Storage Blob Data Reader** lets a program read files in storage accounts, and nothing else. Again the scope is only this resource group.

```bash
az role assignment create \
  --assignee-object-id "$MI_PRINCIPAL" --assignee-principal-type ServicePrincipal \
  --role "Storage Blob Data Reader" --scope "$RG_ID" -o none
az role assignment list --scope "$RG_ID" \
  --query "[].{Who:principalName, Type:principalType, Role:roleDefinitionName}" -o table
```

**You should see** two rows: the reader user with `Reader`, and the identity with `Storage Blob Data Reader`:

```text
Who                                        Type              Role
-----------------------------------------  ----------------  ------------------------
practicals-reader@yourname.onmicrosoft.com User              Reader
3c2b1a00-...                               ServicePrincipal  Storage Blob Data Reader
```

### Step 8: See who can do what on the whole subscription

```bash
az role assignment list --scope "/subscriptions/$SUB_ID" \
  --query "[].{Who:principalName, Role:roleDefinitionName}" -o table
```

**You should see** your own login with **Owner**. Nobody else has rights on the whole subscription. Keep it that way.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Insufficient privileges to complete the operation` in step 3 | You signed in with a work or school account, so you are not the directory admin | Invite a guest instead: in the portal open **Microsoft Entra ID**, **Users**, **New user**, **Invite external user**, and use a second personal email. Then use that guest's object ID as `READER_ID` |
| `Another object with the same value for property userPrincipalName already exists` | You made this user before | Fine. Run `export READER_ID=$(az ad user show --id "$READER_UPN" --query id -o tsv)` and go on with step 4 |
| `The specified password does not comply with password complexity requirements` | The random password was too simple | Run step 3 again. It makes a new one |
| `(PrincipalNotFound)` | The new user or identity has not reached every Azure server yet | Wait 30 seconds and run the step again |
| `(RoleAssignmentExists)` | You did this step before | Fine. Go to the next step |
| The reader sees no resource groups | The role has not reached the portal yet | Wait two minutes, then refresh the page |
| `ResourceGroupNotFound` or an empty scope | Cloud Shell restarted and lost the variables | Run step 1 and step 2 again |

## Check

```bash
bash labs/03-identity/check.sh
```

**You should see:** `PASS: practicals-reader has Reader and practicals-lab03-id has Storage Blob Data Reader on practicals-lab03-rg`

## Clean up

This deletes the reader user from your directory and deletes the resource group, which also deletes the identity and both role assignments.

```bash
bash labs/03-identity/cleanup.sh
```

**You should see:** `Deleted the reader user and resource group practicals-lab03-rg`

## New words

- **Microsoft Entra ID:** Azure's list of users, groups and program logins. It used to be called Azure Active Directory.
- **Directory (tenant):** your own copy of Entra ID. Its domain ends in `.onmicrosoft.com`.
- **RBAC (role-based access control):** decides what each user or program may do, and where.
- **Role:** a named list of allowed actions, like **Reader**, **Contributor** or **Owner**.
- **Scope:** where a role applies: a subscription, a resource group or one resource.
- **Role assignment:** "this person gets this role at this scope".
- **Managed identity:** a login for a program, looked after by Azure, with no password.
- **Least privilege:** give each person or program only the rights it needs.

## What you learned

- Azure separates who you are (Entra ID) from what you may do (RBAC).
- A role at a small scope is much safer than a big role on the whole subscription.
- Programs should use managed identities, not passwords or keys.

**Try it yourself:** give the reader user the **Contributor** role on the lab 03 group, then repeat step 5, part 6. The tag now works. Remove the role again with `az role assignment delete --assignee "$READER_ID" --role Contributor --scope "$RG_ID"`.
