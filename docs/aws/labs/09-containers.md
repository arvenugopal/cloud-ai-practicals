# Lab 09: Containers

## What you will build

A small website packed into a container image. You run it on your own machine (CloudShell), make a private image registry in ECR, and prepare everything ECS needs to run it. In the **Optional paid part** you push the image and run it on ECS Fargate, where AWS runs the container for you without any server to manage.

```text
index.html + Dockerfile --docker build--> image --docker push--> ECR --run task--> ECS Fargate --> http://public-ip
```

## Before you start

- [ ] Labs 01 to 03 are done. Lab 06 helps but is not needed.
- [ ] You are in CloudShell as your admin user, in `~/aws-practicals`. CloudShell already has Docker.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. Building and running the image in CloudShell is free. An empty ECR registry, a task definition, an ECS cluster, a role and a log group cost nothing. |
| **Optional paid part** (Fargate) | About USD 0.02 an hour while the task runs, plus under USD 0.01 a month for the image in ECR. Details and every step are in [Optional paid part](#optional-paid-part-run-it-on-fargate). |

## Steps

### Step 1: Set up the shell

```bash
export AWS_REGION=ap-southeast-1
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
REPO=practicals-web
REGISTRY="${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"
TAGS='{Key=Project,Value=aws-practicals},{Key=Lab,Value=09}'
mkdir -p lab-files/web
echo "Image will be: $REGISTRY/$REPO:v1"
```

**You should see:** `Image will be: 123456789012.dkr.ecr.ap-southeast-1.amazonaws.com/practicals-web:v1`

### Step 2: Write the website and the Dockerfile

A **Dockerfile** is the recipe for an image. This one starts from a small web server image and adds your page.

```bash
cat > lab-files/web/index.html <<'HTML'
<h1>Hello from a container on AWS</h1>
HTML
cat > lab-files/web/Dockerfile <<'DOCKER'
FROM public.ecr.aws/nginx/nginx:stable-alpine
COPY index.html /usr/share/nginx/html/index.html
EXPOSE 80
DOCKER
cat lab-files/web/Dockerfile
```

**You should see** the three lines of the Dockerfile.

We use the copy of `nginx` on AWS's public gallery (`public.ecr.aws`), so you do not hit Docker Hub's download limits.

### Step 3: Build and run it on your machine

```bash
# needs docker
docker build -t "$REPO:v1" lab-files/web
docker run -d --name practicals-web -p 8080:80 "$REPO:v1"
sleep 2
curl -s http://localhost:8080
```

**You should see**, after the build lines:

```text
<h1>Hello from a container on AWS</h1>
```

The same image will now run the same way on AWS. That is the main reason people use containers.

```bash
# needs docker
docker rm -f practicals-web
```

### Step 4: Make a private image registry

**ECR** stores your images. `scanOnPush` checks each image for known security problems.

```bash
aws ecr create-repository --repository-name "$REPO" \
  --image-scanning-configuration scanOnPush=true \
  --tags Key=Project,Value=aws-practicals Key=Lab,Value=09 \
  --query repository.repositoryUri --output text
```

**You should see:** `123456789012.dkr.ecr.ap-southeast-1.amazonaws.com/practicals-web`

### Step 5: Make the roles and log group ECS needs

The **task execution role** lets ECS pull your image and write logs.

```bash
cat > lab-files/ecs-trust.json <<'JSON'
{
  "Version": "2012-10-17",
  "Statement": [{"Effect": "Allow", "Principal": {"Service": "ecs-tasks.amazonaws.com"}, "Action": "sts:AssumeRole"}]
}
JSON
EXEC_ROLE=$(aws iam create-role --role-name practicals-ecs-exec \
  --assume-role-policy-document file://lab-files/ecs-trust.json \
  --tags Key=Project,Value=aws-practicals --query Role.Arn --output text)
aws iam attach-role-policy --role-name practicals-ecs-exec \
  --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy
aws logs create-log-group --log-group-name /practicals/web
echo "$EXEC_ROLE"
```

**You should see:** `arn:aws:iam::123456789012:role/practicals-ecs-exec`

### Step 6: Describe the task

A **task definition** says which image to run, how much CPU and memory to give it, and which port it uses.

```bash
cat > lab-files/taskdef.json <<JSON
{
  "family": "practicals-web",
  "requiresCompatibilities": ["FARGATE"],
  "networkMode": "awsvpc",
  "cpu": "256",
  "memory": "512",
  "executionRoleArn": "${EXEC_ROLE}",
  "containerDefinitions": [{
    "name": "web",
    "image": "${REGISTRY}/${REPO}:v1",
    "portMappings": [{"containerPort": 80, "protocol": "tcp"}],
    "essential": true,
    "logConfiguration": {
      "logDriver": "awslogs",
      "options": {
        "awslogs-group": "/practicals/web",
        "awslogs-region": "${AWS_REGION}",
        "awslogs-stream-prefix": "web"
      }
    }
  }]
}
JSON
aws ecs register-task-definition --cli-input-json file://lab-files/taskdef.json \
  --query "taskDefinition.[family,revision]" --output text
```

**You should see:** `practicals-web  1`

### Step 7: Make the cluster and the firewall

```bash
aws ecs create-cluster --cluster-name practicals \
  --tags key=Project,value=aws-practicals --query cluster.status --output text
VPC_ID=$(aws ec2 describe-vpcs --filters Name=is-default,Values=true --query "Vpcs[0].VpcId" --output text)
SUBNET=$(aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VPC_ID" Name=default-for-az,Values=true \
  --query "Subnets[0].SubnetId" --output text)
SG_ID=$(aws ec2 create-security-group --group-name practicals-ecs-web \
  --description "Web for practicals container" --vpc-id "$VPC_ID" \
  --tag-specifications "ResourceType=security-group,Tags=[$TAGS]" --query GroupId --output text)
aws ec2 authorize-security-group-ingress --group-id "$SG_ID" --protocol tcp --port 80 --cidr 0.0.0.0/0 > /dev/null
echo "Cluster ready. Subnet: $SUBNET  Firewall: $SG_ID"
```

**You should see:** `ACTIVE`, then `Cluster ready. Subnet: subnet-...  Firewall: sg-...`

Everything ECS needs is ready, and so far it has cost nothing. A cluster with no tasks is free. The money only starts when a task runs, which is the optional part below.

## Optional paid part: Run it on Fargate

Do this part only if you want to see your container running on AWS. Skip it and nothing later in the course breaks: no other lab needs it.

| Cost (Singapore, `ap-southeast-1`) | |
| --- | --- |
| Fargate task, 0.25 vCPU | USD 0.05056 per vCPU an hour, so USD 0.0126 an hour |
| Fargate task, 0.5 GB memory | USD 0.00553 per GB an hour, so USD 0.0028 an hour |
| Public IPv4 address of the task | USD 0.005 an hour |
| Image in ECR (about 20 MB) | USD 0.10 per GB a month, so under USD 0.01 a month |
| **This part, if you stop the task within an hour** | **About USD 0.02**, taken from your Free plan credits |

Prices are from the [Fargate pricing page](https://aws.amazon.com/fargate/pricing/), the [ECR pricing page](https://aws.amazon.com/ecr/pricing/) and the [VPC pricing page](https://aws.amazon.com/vpc/pricing/) (public IPv4), checked in December 2026.

#### Paid step 1: Push the image to ECR

```bash
# real account only
aws ecr get-login-password | docker login --username AWS --password-stdin "$REGISTRY"
docker tag "$REPO:v1" "$REGISTRY/$REPO:v1"
docker push "$REGISTRY/$REPO:v1"
```

**You should see** `Login Succeeded`, then upload lines, then a line that ends with `digest: sha256:... size: 1234`.

#### Paid step 2: Run one task

The money clock starts when this task starts.

```bash
# real account only
TASK_ARN=$(aws ecs run-task --cluster practicals --launch-type FARGATE \
  --task-definition practicals-web \
  --network-configuration "awsvpcConfiguration={subnets=[$SUBNET],securityGroups=[$SG_ID],assignPublicIp=ENABLED}" \
  --query "tasks[0].taskArn" --output text)
echo "Starting task, this takes about a minute..."
aws ecs wait tasks-running --cluster practicals --tasks "$TASK_ARN"
ENI=$(aws ecs describe-tasks --cluster practicals --tasks "$TASK_ARN" \
  --query "tasks[0].attachments[0].details[?name=='networkInterfaceId'].value" --output text)
TASK_IP=$(aws ec2 describe-network-interfaces --network-interface-ids "$ENI" \
  --query "NetworkInterfaces[0].Association.PublicIp" --output text)
curl -s "http://$TASK_IP"
```

**You should see:**

```text
Starting task, this takes about a minute...
<h1>Hello from a container on AWS</h1>
```

The same page as on your machine, now running on AWS.

#### Paid step 3: Read the container's log

```bash
# real account only
aws logs tail /practicals/web --since 10m
```

**You should see** nginx lines, including one for your `GET /` request.

#### Paid step 4: Stop paying

```bash
# real account only
aws ecs stop-task --cluster practicals --task "$TASK_ARN" --query "task.desiredStatus" --output text
aws ecs wait tasks-stopped --cluster practicals --tasks "$TASK_ARN"
echo "Task stopped"
```

**You should see:** `STOPPED`, then `Task stopped` about 30 seconds later. The clean-up below also stops any task that is still running.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Cannot connect to the Docker daemon` on a laptop | Docker Desktop is not running | Start Docker Desktop, or use CloudShell |
| `toomanyrequests` while building, with Docker Hub in the message | Docker Hub download limit | Keep the `public.ecr.aws/...` line in the Dockerfile |
| `429 Too Many Requests` or `toomanyrequests: Data limit exceeded` from `public.ecr.aws` | AWS's public gallery limits downloads by people who are not logged in | Wait five minutes and run step 3 again. If it happens again, log in to ECR Public first (free): `aws ecr-public get-login-password --region us-east-1 \| docker login --username AWS --password-stdin public.ecr.aws`, then run step 3 again |
| `no basic auth credentials` on push | The login in paid step 1 expired (it lasts 12 hours) | Run the `docker login` line in paid step 1 again |
| Task stops with `CannotPullContainerError` | The image is not in ECR, or the tag is wrong | Run paid step 1 again and check it ends with a `digest` line |
| Task runs but `curl` waits | Port 80 is not open, or the task has no public IP | Check step 7: the firewall rule; and paid step 2: `assignPublicIp=ENABLED` |
| `RepositoryAlreadyExistsException` | You made the registry before | Carry on with step 5 |

## Check

```bash
bash labs/09-containers/check.sh
```

**You should see:** `PASS: image registry, task definition and cluster are ready`

On a real account, if a task is running (the optional paid part), the check also fetches its page.

## Clean up

If you did the optional paid part, a running task costs money every hour until you stop it. The clean-up stops it.

```bash
bash labs/09-containers/cleanup.sh
```

**You should see:** `Stopped the task and deleted the cluster, registry, roles and logs from lab 09`

## New words

- **Container:** an app packed with everything it needs, so it runs the same everywhere.
- **Image:** the packed, read-only file a container starts from.
- **Dockerfile:** the recipe for building an image.
- **ECR (Elastic Container Registry):** AWS's private store for images.
- **ECS (Elastic Container Service):** AWS's service that runs containers.
- **Fargate:** ECS runs your container without you managing any server.
- **Task definition:** the settings for running a container: image, CPU, memory, ports, logs.
- **Task:** one running copy of a task definition.

## What you learned

- How to build an image once and run it the same way on your machine and on AWS.
- How to keep images private in ECR, with security scanning.
- That an ECS cluster and task definition cost nothing: Fargate costs money only while a task runs.

**Try it yourself:** change `index.html`, build `v2` and run it on your machine. If you did the optional paid part, push `v2`, update `taskdef.json` to use `:v2`, register it again and run a new task.
