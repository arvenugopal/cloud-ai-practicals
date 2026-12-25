# Lab 09: Containers

## What you will build

A web app running in a **container** on **Azure Container Apps**, with a public web address, for free. You read the recipe for your own small web server image, and can build it on your laptop. In the **Optional paid part** you store your own image in a private registry (**Azure Container Registry**) and run it instead, for about USD 0.17 a day.

## Before you start

- [ ] Labs 01 to 03 are done.
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals`.
- [ ] Optional: Docker Desktop on your own laptop, for Part B and paid step 3, route 2. Cloud Shell cannot run containers itself.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | USD 0. Container Apps gives every subscription 180,000 vCPU-seconds, 360,000 GiB-seconds and 2 million requests free each month, always. This app scales to zero when nobody calls it. |
| **Optional paid part** | USD 0.1666 a day for a Basic registry in Southeast Asia (about USD 5 a month). Building images in Azure is free for the first 6,000 seconds a month, then USD 0.0001 a second. Doing the part and deleting the registry the same day costs about USD 0.17. |

## Why this matters

A **container** packs an app together with everything it needs (language, libraries, files), so it runs the same on your laptop and in the cloud. Most new cloud apps ship as containers. The steps are always the same: write a `Dockerfile`, **build** an image, **push** it to a registry, and **run** it.

## Steps

### Part A: Set up and read the recipe

#### Step 1: Set up the shell

```bash
export LOCATION=southeastasia
export RG=practicals-lab09-rg
export SUB_ID=$(az account show --query id -o tsv)
export ACR="practicals$(echo "$SUB_ID" | tr -d '-' | cut -c1-8)09"
export ENV_NAME=practicals-lab09-env
export APP=practicals-lab09-app
az group create --name "$RG" --location "$LOCATION" \
  --tags Project=azure-practicals Lab=09 -o none
echo "Registry: $ACR.azurecr.io"
```

**You should see:** `Registry: practicals1a2b3c4d09.azurecr.io`. The registry is only made if you do the optional paid part, but its name is ready now.

#### Step 2: Read the Dockerfile

```bash
cat labs/09-containers/app/Dockerfile
```

**You should see** the recipe. Read it line by line:

- `FROM mcr.microsoft.com/azurelinux/base/python:3.12`: start from a small Linux with Python, from Microsoft's own registry.
- `COPY site/ ./site/`: copy the web page into the image.
- `EXPOSE 80`: the app listens on port 80.
- `CMD [...]`: the command that runs when the container starts. Here it is Python's built-in web server.

### Part B (optional, laptop with Docker): Build and run it locally

Do this part on your own laptop, in a terminal, inside a copy of this repo (`git clone https://github.com/arvenugopal/azure-practicals.git`). Skip it if you only use Cloud Shell.

```bash
# needs docker
docker build -t practicals-hello:v1 labs/09-containers/app
docker run -d --name practicals-hello -p 8080:80 practicals-hello:v1
curl -s --retry 15 --retry-all-errors --retry-delay 1 http://localhost:8080 | grep "<h1>"
docker rm -f practicals-hello
```

**You should see:** `<h1>Hello from my first Azure container</h1>`. `--retry` makes `curl` try again for a few seconds while the container starts. `-p 8080:80` sends your laptop's port 8080 to the container's port 80.

### Part C: Run a container on Container Apps

#### Step 3: Turn on Container Apps for your subscription

New subscriptions must switch on each service family once. This takes a minute or two the first time.

```bash
az provider register --namespace Microsoft.App --wait
az provider show --namespace Microsoft.App --query registrationState -o tsv
```

**You should see:** `Registered`

#### Step 4: Make a Container Apps environment

An **environment** is the shared space where your container apps run, like a small private cluster that Azure looks after.

```bash
az containerapp env create --resource-group "$RG" --name "$ENV_NAME" --location "$LOCATION" \
  --logs-destination none --tags Project=azure-practicals Lab=09 \
  --query properties.provisioningState -o tsv
```

**You should see**, after two to four minutes: `Succeeded`

`--logs-destination none` skips paying for stored logs. You can still watch live logs in step 6.

#### Step 5: Run a container

This step runs Microsoft's small sample image, `mcr.microsoft.com/k8se/quickstart`. It is public, so you need no registry of your own. (The optional paid part swaps it for your own image.)

```bash
export FQDN=$(az containerapp create --resource-group "$RG" --name "$APP" \
  --environment "$ENV_NAME" \
  --image mcr.microsoft.com/k8se/quickstart:latest \
  --ingress external --target-port 80 \
  --cpu 0.25 --memory 0.5Gi --min-replicas 0 --max-replicas 1 \
  --tags Project=azure-practicals Lab=09 \
  --query properties.configuration.ingress.fqdn -o tsv)
echo "Your app: https://$FQDN"
```

**You should see**, after one to two minutes: `Your app: https://practicals-lab09-app.kindwave-1a2b3c4d.southeastasia.azurecontainerapps.io`

What the options mean:

- `--image ...`: which image to run.
- `--ingress external --target-port 80`: give the app a public HTTPS address, and send traffic to port 80 in the container.
- `--cpu 0.25 --memory 0.5Gi`: a quarter of a CPU and half a GB of memory, the smallest size.
- `--min-replicas 0`: when nobody calls the app, no copy runs, so it costs nothing.

#### Step 6: Open it and watch the logs

```bash
# real account only
curl -s -o /dev/null -w "%{http_code}\n" "https://$FQDN"
az containerapp logs show --resource-group "$RG" --name "$APP" --type console --tail 5
```

**You should see** `200` (the page loaded), then a few log lines. The first call can take 10 to 20 seconds while a copy starts from zero. Open the same address in your browser to see Microsoft's welcome page.

#### Step 7: See the revision

Every time you change the app, Container Apps makes a new **revision** and moves the traffic to it.

```bash
az containerapp revision list --resource-group "$RG" --name "$APP" \
  --query "[].{Revision:name, Active:properties.active, Traffic:properties.trafficWeight}" -o table
```

**You should see** one revision, active, with `Traffic` `100`.

## Optional paid part: Your own image in your own registry

Do this part only if you want to run the image you read about in Part A. Skip it and nothing later in the course breaks: no other lab needs it.

| Cost | |
| --- | --- |
| Container registry (Basic, Southeast Asia) | USD 0.1666 a day, about USD 5 a month. It includes 10 GB of storage. |
| Building in Azure (`az acr build`) | Free for the first 6,000 seconds a month, then USD 0.0001 a second. One build takes about a minute. |
| This part, if you delete the registry the same day | About USD 0.17 |

A new account's 12-month free amounts include one **Standard** registry. If your account is less than 12 months old, you can use `--sku Standard` in paid step 1 and pay nothing for the registry. After the 12 months, Standard costs USD 0.6666 a day, so this lab uses Basic.

#### Paid step 1: Make a private registry

```bash
az acr create --resource-group "$RG" --name "$ACR" --location "$LOCATION" \
  --sku Basic --admin-enabled false --tags Project=azure-practicals Lab=09 \
  --query "{Registry:loginServer, Sku:sku.name, AdminUser:adminUserEnabled}" -o table
```

**You should see:**

```text
Registry                          Sku    AdminUser
--------------------------------  -----  -----------
practicals1a2b3c4d09.azurecr.io   Basic  False
```

`AdminUser` is `False` on purpose: nobody gets a shared registry password. Azure logins and managed identities are used instead. The money clock starts now.

#### Paid step 2: Build the image in Azure (route 1)

`az acr build` sends the `app` folder to Azure, and Azure builds the image there and stores it in your registry. You do not need Docker for this.

```bash
az acr build --registry "$ACR" --image hello:v1 labs/09-containers/app
```

**You should see** the build log, ending with:

```text
Run ID: ca1 was successful after 45s
```

If you see `TasksOperationsNotAllowed`, read the next step.

#### Paid step 3: If paid step 2 is refused (route 2)

Azure pauses `az acr build` for subscriptions that run on **free credits**. If paid step 2 printed `(TasksOperationsNotAllowed)`, you have two choices:

- Move the subscription to pay-as-you-go (portal: **Subscriptions**, your subscription, **Upgrade**). Your free credit and free amounts stay. Then run paid step 2 again.
- Or build on your laptop with Docker (Part B) and push from there. Sign in on the laptop first with `az login`:

```bash
# real account only
az acr login --name "$ACR"
docker tag practicals-hello:v1 "$ACR.azurecr.io/hello:v1"
docker push "$ACR.azurecr.io/hello:v1"
```

**You should see** the layers upload, ending with `v1: digest: sha256:...`.

#### Paid step 4: See the image in the registry

```bash
az acr repository list --name "$ACR" -o tsv
az acr repository show-tags --name "$ACR" --repository hello -o tsv
```

**You should see:** `hello`, then `v1`.

#### Paid step 5: Run your own image

First give the app the right to pull from your registry with its own managed identity (lab 03), then switch it to your image.

```bash
az containerapp registry set --resource-group "$RG" --name "$APP" \
  --server "$ACR.azurecr.io" --identity system -o none
az containerapp update --resource-group "$RG" --name "$APP" \
  --image "$ACR.azurecr.io/hello:v1" --query properties.latestRevisionName -o tsv
```

**You should see** the name of a new revision, such as `practicals-lab09-app--0000002`.

- `--identity system`: the app gets a managed identity with the right to pull from your registry. No passwords.

```bash
# real account only
curl -s "https://$FQDN" | grep "<h1>"
```

**You should see:** `<h1>Hello from my first Azure container</h1>`. Run step 7 again: there are now two revisions, and the new one has all the traffic.

**Try it yourself:** change `Version 1` to `Version 2` in `labs/09-containers/app/site/index.html`, build `hello:v2` (paid step 2 or 3), then run `az containerapp update --resource-group "$RG" --name "$APP" --image "$ACR.azurecr.io/hello:v2"`.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `(TasksOperationsNotAllowed)` in paid step 2 | Free-credit subscriptions cannot use `az acr build` right now | Use paid step 3 |
| `The registry name ... is already in use` | Someone else has this name | Add a letter to `ACR` in step 1, for example put `x` before `09` |
| `MissingSubscriptionRegistration ... Microsoft.App` | Step 3 was skipped or is not finished | Run step 3 and wait for `Registered` |
| `unauthorized: authentication required` on `docker push` | The laptop is not signed in to the registry | Run `az login`, then `az acr login --name "$ACR"` |
| The app shows `Error: ImagePullBackOff` or never starts | The image name or tag is wrong, or the image was never pushed | Run paid step 4. The tag must be `v1` |
| `curl` waits a long time the first time | The app is starting from zero copies | Wait 20 seconds and try again |
| `exec format error` in the logs | The image was built on an Apple Silicon (ARM) laptop | Build again with `docker build --platform linux/amd64 ...` |

## Check

```bash
bash labs/09-containers/check.sh
```

**You should see:** `PASS: practicals-lab09-app runs quickstart:latest with a public address on port 80`. If you did the optional paid part, it names `hello:v1` from your registry instead.

On a real account, the check also opens the page.

## Clean up

Deleting the group deletes the environment, the app, and the registry if you made one. The registry is the only part that costs money every day, so never leave it for later.

```bash
bash labs/09-containers/cleanup.sh
```

**You should see:** `Deleted resource group practicals-lab09-rg`

## New words

- **Container:** an app packed with everything it needs, so it runs the same everywhere.
- **Image:** the packed, read-only file a container starts from.
- **Dockerfile:** the recipe for building an image.
- **Tag:** the version name after the `:`, like `hello:v1`.
- **Registry:** a store for images. **Azure Container Registry (ACR)** is your private one.
- **Container Apps:** runs containers for you, with no servers or cluster to look after.
- **Environment:** the shared space where container apps run.
- **Ingress:** the way traffic gets in to an app from outside.
- **Replica:** one running copy of the app.
- **Revision:** one version of a container app's settings and image.

## What you learned

- Build an image, push it to a registry, run it: the same three steps on every cloud.
- Container Apps runs any image you point it at, and gives it an HTTPS address.
- An app can pull from a private registry with a managed identity, with no passwords (optional paid part).
- Scale to zero means you pay only while someone is using the app.

**Try it yourself:** run a second revision with a setting changed: `az containerapp update --resource-group "$RG" --name "$APP" --cpu 0.5 --memory 1.0Gi`. Run step 7 again: there are now two revisions.
