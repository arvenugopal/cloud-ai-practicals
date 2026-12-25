# Lab 09: Containers

## What you will build

A container image of a small web page, built and tested in Cloud Shell, built again in the cloud with **Cloud Build**, stored in **Artifact Registry**, and run on the internet with **Cloud Run**. Then you ship a second version.

## Before you start

- [ ] Labs 01 and 02 are done. Lab 08 helps, but is not needed.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | USD 0. The image is about 25 MB, inside the 0.5 GB of Artifact Registry storage that is always free. Two builds use about two of the 2,500 free Cloud Build minutes a month, and Cloud Run is always free up to 2 million requests a month. |

## Steps

### Step 1: Set up the shell

```bash
export PROJECT_ID=$(gcloud config get project)
export REGION=asia-southeast1
export IMAGE="${REGION}-docker.pkg.dev/${PROJECT_ID}/practicals-repo/web"
mkdir -p lab-files
gcloud services enable artifactregistry.googleapis.com cloudbuild.googleapis.com run.googleapis.com
echo "Your image will be called: $IMAGE"
```

**You should see:** `Your image will be called: asia-southeast1-docker.pkg.dev/practicals-1225-a1b2c3/practicals-repo/web`

That long name says where the image lives: the region, your project, the repository and the image name.

### Step 2: Look at the files

Copy the app to `lab-files/web`, so you can change it later without changing the labs folder:

```bash
rm -rf lab-files/web
cp -r labs/09-containers/app lab-files/web
cat lab-files/web/Dockerfile
```

**You should see** three instructions:

- `FROM`: start from a small image that already has the **nginx** web server.
- `COPY`: put our `index.html` where nginx looks for pages.
- `EXPOSE 80`: the container listens on port 80.

A **Dockerfile** is the recipe. An **image** is what the recipe makes. A **container** is a running copy of an image.

### Step 3: Build and run it in Cloud Shell

Cloud Shell has Docker. Try the image here first.

```bash
# needs docker
docker build -t practicals-web:1 lab-files/web
docker run -d --name practicals-web -p 8080:80 practicals-web:1
sleep 2
curl -s --retry 5 --retry-connrefused http://localhost:8080 | grep "<h1>"
docker rm -f practicals-web
```

**You should see** the build lines end with the name `practicals-web:1`, then:

```text
3f2a9c0d7b1e5a8c...
    <h1>Hello from my first container on Cloud Run</h1>
practicals-web
```

The long number is the new container's ID.

`-p 8080:80` connects port 8080 of Cloud Shell to port 80 of the container. `docker rm -f` stops and removes the container.

### Step 4: Make a repository for your images

**Artifact Registry** stores images, close to where they run.

```bash
gcloud artifacts repositories create practicals-repo --repository-format=docker \
  --location="$REGION" --description="gcp-practicals lab 09" \
  --labels=course=gcp-practicals,lab=09
gcloud artifacts repositories list --location="$REGION" --format="table(name.basename(), format)"
```

**You should see:**

```text
Created repository [practicals-repo].
REPOSITORY       FORMAT
practicals-repo  DOCKER
```

### Step 5: Give the build robot its role

Cloud Build runs as the **Compute Engine default service account** in new projects, and it needs the **Cloud Run Builder** role to build and store images. If you did lab 08 and have not cleaned it up, it already has it, and this does no harm.

```bash
export PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format="value(projectNumber)")
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
  --role="roles/run.builder" --condition=None --format=none
```

**You should see:** `Updated IAM policy for project [practicals-1225-a1b2c3].`

### Step 6: Build it in the cloud

**Cloud Build** uploads your folder, runs the Dockerfile on Google's machines, and pushes the image to your repository. You do not need Docker for this.

```bash
gcloud builds submit lab-files/web --tag="$IMAGE:1"
```

**You should see**, after about a minute, the build steps and then:

```text
DONE
-------------------------------------------------------------------------------
ID                                    CREATE_TIME                DURATION  SOURCE                                                                  IMAGES                                                                        STATUS
1a2b3c4d-5e6f-7a8b-9c0d-1e2f3a4b5c6d  2026-12-25T04:10:12+00:00  21S       gs://practicals-1225-a1b2c3_cloudbuild/source/1766635810.12-abc.tgz  asia-southeast1-docker.pkg.dev/practicals-1225-a1b2c3/practicals-repo/web:1  SUCCESS
```

### Step 7: See the image in the repository

```bash
gcloud artifacts docker images list "${REGION}-docker.pkg.dev/${PROJECT_ID}/practicals-repo" \
  --include-tags --format="table(package.basename(), tags, createTime.date())"
```

**You should see:**

```text
IMAGE  TAGS  CREATE_TIME
web    1     2026-12-25T04:10:30
```

### Step 8: Run it on Cloud Run

```bash
gcloud run deploy practicals-web --image="$IMAGE:1" --port=80 \
  --region="$REGION" --allow-unauthenticated --max-instances=2 \
  --labels=course=gcp-practicals,lab=09
```

**You should see:**

```text
Deploying container to Cloud Run service [practicals-web] in project [practicals-1225-a1b2c3] region [asia-southeast1]
OK Deploying new service... Done.
  OK Creating Revision...
  OK Routing traffic...
  OK Setting IAM Policy...
Done.
Service [practicals-web] revision [practicals-web-00001-abc] has been deployed and is serving 100 percent of traffic.
Service URL: https://practicals-web-123456789012.asia-southeast1.run.app
```

`--port=80` tells Cloud Run that the container listens on port 80. Cloud Run expects port 8080 unless you say so.

### Step 9: Open it

```bash
export URL=$(gcloud run services describe practicals-web --region="$REGION" --format="value(status.url)")
echo "Open $URL in your browser"
```

```bash
# real account only
curl -s "$URL" | grep -E "<h1>|<p>"
```

**You should see:**

```text
    <h1>Hello from my first container on Cloud Run</h1>
    <p>Version 1</p>
```

### Step 10: Ship version 2

Change the page, build a new image with the tag `2`, and deploy it. Cloud Run makes a new **revision** and moves all traffic to it, with no downtime.

```bash
sed -i 's/Version 1/Version 2/' lab-files/web/index.html
gcloud builds submit lab-files/web --tag="$IMAGE:2"
gcloud run deploy practicals-web --image="$IMAGE:2" --region="$REGION"
gcloud run revisions list --service=practicals-web --region="$REGION" \
  --format="table(metadata.name, status.conditions[0].status, metadata.creationTimestamp.date())"
```

**You should see** two revisions, `practicals-web-00001-...` and `practicals-web-00002-...`. Refresh the page in your browser: it says **Version 2**.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Cannot connect to the Docker daemon` | Docker is not running in this Cloud Shell session | Close Cloud Shell, open it again, and run step 3 again. Or skip step 3: steps 4 to 10 do not need Docker |
| `bind: address already in use` in step 3 | A container from an earlier try still uses port 8080 | Run `docker rm -f practicals-web`, then step 3 again |
| `ALREADY_EXISTS: the repository already exists` | You ran step 4 before | Fine. Go on with step 5 |
| `PERMISSION_DENIED ... missing required IAM permissions` or `denied: Permission "artifactregistry.repositories.uploadArtifacts" denied` | Step 5 was skipped, or has not reached every server yet | Run step 5, wait two minutes, then step 6 again |
| `Name unknown: Repository "practicals-repo" not found` | Step 4 was skipped, or `IMAGE` is wrong | Run step 1 and step 4 again |
| `The user-provided container failed to start and listen on the port defined provided by the PORT=8080` | `--port=80` was left out | Run step 8 again exactly as written |
| The page still says Version 1 | Your browser kept the old page | Press `Ctrl+Shift+R` (or `Cmd+Shift+R` on a Mac) to reload |

## Check

```bash
bash labs/09-containers/check.sh
```

**You should see:** `PASS: practicals-web runs an image from practicals-repo at https://practicals-web-123456789012.asia-southeast1.run.app`

## Clean up

The script deletes the Cloud Run service, the repository with every image in it, the `..._cloudbuild` bucket that holds your uploaded code, the Cloud Run Builder role from step 5, and the local Docker image.

```bash
bash labs/09-containers/cleanup.sh
```

**You should see:** `Deleted service practicals-web, repository practicals-repo and the build bucket`

## New words

- **Container:** an app packed with everything it needs, so it runs the same everywhere.
- **Image:** the packed app, ready to run. A container is a running copy of an image.
- **Dockerfile:** the recipe for building an image.
- **Tag:** a version label on an image, like `:1` or `:2`.
- **Artifact Registry:** Google Cloud's store for images and other build results.
- **Repository:** a folder in Artifact Registry.
- **Cloud Build:** builds your code into an image on Google's machines.
- **Revision:** one deployed version of a Cloud Run service.

## What you learned

- How to build and test an image on your own machine, then build the same image in the cloud.
- How to store images in Artifact Registry and run them on Cloud Run.
- How to ship a new version with a new tag, and see each version as a revision.

**Try it yourself:** send half of the traffic to each version. Run `gcloud run services update-traffic practicals-web --region="$REGION" --to-revisions=LATEST=50,practicals-web-00001-abc=50`, using your own first revision name from step 10. Reload the page a few times.
