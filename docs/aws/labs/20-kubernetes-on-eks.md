# Lab 20: Kubernetes on EKS

## What you will build

A small **Kubernetes** cluster on your own machine with **kind** (Kubernetes in Docker), for free. You learn the everyday `kubectl` commands, run an app as a **Deployment**, give it a stable name with a **Service**, watch Kubernetes replace a broken copy, and make it scale by itself with a **Horizontal Pod Autoscaler**. In the **Optional paid part** you run the same files on **Amazon EKS**, open the app to the internet through an AWS load balancer, and delete the cluster.

```text
free:  your laptop --> Docker --> kind cluster "practicals" --> Deployment hello (2 to 5 Pods) <-- Service hello <-- HPA
paid:  AWS --> EKS control plane --> 1 node (t3.medium) --> the same Deployment, Service and HPA
                                                       <-- Service hello-public (AWS load balancer) <-- internet
```

## Before you start

- [ ] Labs 01, 02 and 09 are done (you know what a container image is).
- [ ] For the free part: a laptop with **Docker Desktop** (or Docker Engine on Linux) running, with about 4 GB of free memory, and this repo cloned on it. CloudShell has Docker, but its 1 vCPU and 2 GB of memory are usually too small for kind.
- [ ] For the optional paid part: CloudShell, in `~/aws-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 75 minutes | USD 0. kind runs on your own machine. Nothing is made in AWS. |
| **Optional paid part** (EKS) | About USD 0.19 an hour in Singapore: EKS control plane USD 0.10 an hour, one `t3.medium` node USD 0.0528 an hour, its public IPv4 address USD 0.005 an hour, its 20 GB gp3 disk about USD 0.003 an hour, and the load balancer for the public Service USD 0.028 an hour. Making the cluster takes about 20 minutes. Delete it the same day. |

## Why this matters

**Kubernetes** is the most common way to run many containers on many servers. You tell it **what** you want ("two copies of this image, reachable at this name, between 2 and 5 copies depending on CPU") in YAML files called **manifests**, and it keeps making it true. The same manifests run on a laptop and on any cloud. On AWS you choose between:

| | ECS on Fargate (lab 09) | EKS |
| --- | --- | --- |
| API | AWS's own | Standard Kubernetes (`kubectl`, Helm, operators) |
| You manage | Task definitions and services | Manifests, nodes (or Fargate profiles), add-ons, upgrades |
| Fixed cost | None | USD 0.10 an hour per cluster, plus nodes |
| Good for | Simple container apps on AWS | Teams that already use Kubernetes, or need to run the same platform on several clouds |

## Steps

### Step 1: Install kind and kubectl

On macOS with Homebrew, the simplest way is `brew install kind kubectl`. On Windows, use WSL 2 (a Linux shell) and follow the Linux way. On Linux or WSL, this installs them into `~/bin` if they are missing:

```bash
# needs docker
mkdir -p "$HOME/bin"
export PATH="$HOME/bin:$PATH"
OS=$(uname -s | tr '[:upper:]' '[:lower:]')
ARCH=$(uname -m); [[ "$ARCH" == x86_64 ]] && ARCH=amd64; [[ "$ARCH" == aarch64 ]] && ARCH=arm64
if ! command -v kind > /dev/null; then
  curl -fsSLo "$HOME/bin/kind" "https://kind.sigs.k8s.io/dl/v0.33.0/kind-${OS}-${ARCH}"
  chmod +x "$HOME/bin/kind"
fi
if ! command -v kubectl > /dev/null; then
  curl -fsSLo "$HOME/bin/kubectl" "https://dl.k8s.io/release/$(curl -fsSL https://dl.k8s.io/release/stable.txt)/bin/${OS}/${ARCH}/kubectl"
  chmod +x "$HOME/bin/kubectl"
fi
kind version
kubectl version --client
docker info --format 'Docker {{.ServerVersion}}'
```

**You should see** a kind version such as `kind v0.33.0 go1.25 linux/amd64`, a `Client Version` for kubectl, and a Docker version. If `docker info` fails, start Docker Desktop and try again. Check the [kind quick start](https://kind.sigs.k8s.io/docs/user/quick-start/) for a newer version number.

### Step 2: Make a cluster

```bash
# needs docker
kind create cluster --name practicals --wait 180s
kubectl cluster-info --context kind-practicals
kubectl get nodes
```

**You should see**, after one to three minutes:

```text
NAME                       STATUS   ROLES           AGE   VERSION
practicals-control-plane   Ready    control-plane   60s   v1.3x.x
```

The whole cluster is one Docker container on your machine. It plays both the **control plane** (the brain, which stores what you asked for) and a **node** (a server that runs your containers).

### Step 3: Look inside the cluster

Kubernetes runs its own parts as Pods too, in the `kube-system` **namespace** (a folder for Kubernetes objects):

```bash
# needs docker
kubectl get namespaces
kubectl get pods -n kube-system
```

**You should see** the namespaces `default`, `kube-system` and a few more, then Pods such as `coredns-...` (the cluster's DNS), `etcd-practicals-control-plane` (its database), `kube-apiserver-...` (the API that `kubectl` talks to) and `kube-scheduler-...` (which picks a node for each Pod), all `Running`.

### Step 4: Read the manifests

```bash
cat labs/20-kubernetes-on-eks/k8s/deployment.yaml
cat labs/20-kubernetes-on-eks/k8s/service.yaml
cat labs/20-kubernetes-on-eks/k8s/hpa.yaml
```

**You should see** three YAML files. The lines that matter:

- Deployment: `replicas: 2` (two copies), `selector` and `labels` `app: hello` (how Kubernetes finds its own Pods), the image, `resources.requests` (each copy asks for 50 millicores, a twentieth of a CPU), and two **probes**: **readiness** (send traffic only when `/` answers) and **liveness** (restart the container if `/` stops answering).
- Service: `selector: app: hello` and `port: 80`. Every Pod with that label gets traffic sent to `http://hello`.
- HPA: keep the average CPU near 50 % of what the Pods asked for, with 2 to 5 Pods.

### Step 5: Run the app

```bash
# needs docker
kubectl apply -f labs/20-kubernetes-on-eks/k8s/deployment.yaml -f labs/20-kubernetes-on-eks/k8s/service.yaml
kubectl rollout status deployment/hello --timeout=180s
kubectl get deployment,service -l project=aws-practicals
kubectl get pods -l app=hello -o wide
```

**You should see** `deployment "hello" successfully rolled out`, then the Deployment `2/2` ready, the Service with a `CLUSTER-IP`, and two Pods `Running`, each with its own address.

`kubectl apply` is **declarative**: you say what you want, and Kubernetes works out what to change. Run it again and nothing changes.

### Step 6: Reach the app

The Service's address works only inside the cluster. `kubectl port-forward` opens a tunnel from your machine's port 8081 to it.

```bash
# needs docker
kubectl port-forward service/hello 8081:80 > /dev/null 2>&1 &
PF_PID=$!
sleep 3
curl -s --retry 5 --retry-connrefused http://localhost:8081 | grep -o '<title>.*</title>'
kill "$PF_PID"
```

**You should see:** `<title>Welcome to nginx!</title>`

### Step 7: Break a Pod and watch it heal, then scale by hand

```bash
# needs docker
kubectl delete pod "$(kubectl get pods -l app=hello -o jsonpath='{.items[0].metadata.name}')" --wait=false
kubectl scale deployment hello --replicas=3
kubectl rollout status deployment/hello --timeout=180s
kubectl get pods -l app=hello
```

**You should see** three Pods `Running`, one or two only seconds old. The Deployment saw a Pod was missing and made a new one, then added one more because you asked for three.

### Step 8: Add metrics and the autoscaler

The HPA needs **metrics-server**, which collects CPU use from every node. kind does not include it, so install it, with one change that lets it trust kind's self-signed certificates:

```bash
# needs docker
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
kubectl -n kube-system patch deployment metrics-server --type=json \
  -p='[{"op": "add", "path": "/spec/template/spec/containers/0/args/-", "value": "--kubelet-insecure-tls"}]'
kubectl -n kube-system rollout status deployment/metrics-server --timeout=180s
kubectl apply -f labs/20-kubernetes-on-eks/k8s/hpa.yaml
sleep 60
kubectl get hpa hello
```

**You should see** `deployment "metrics-server" successfully rolled out`, then:

```text
NAME    REFERENCE          TARGETS       MINPODS   MAXPODS   REPLICAS   AGE
hello   Deployment/hello   cpu: 0%/50%   2         5         3          60s
```

If `TARGETS` says `<unknown>/50%`, wait another minute: metrics-server needs a little time. Within about five minutes the idle app goes down from 3 Pods to the minimum, 2.

### Step 9: Make the app busy and watch it scale out

This starts a Pod that calls the app in a loop, as fast as it can:

```bash
# needs docker
kubectl run load --image=public.ecr.aws/docker/library/busybox:1.36 --restart=Never --labels=project=aws-practicals \
  -- /bin/sh -c "while true; do wget -q -O /dev/null http://hello; done"
sleep 120
kubectl get hpa hello
kubectl get pods -l app=hello
```

**You should see** `TARGETS` above `50%` and `REPLICAS` growing to 4 or 5, with new Pods in the list. Then stop the load:

```bash
# needs docker
kubectl delete pod load --wait=false
```

About five minutes later the HPA brings the Pods back down to 2. Leave the cluster running for the check; the clean-up deletes it.

## Optional paid part: Run it on EKS

Do this part only if you want to see the same files on a real AWS cluster. Skip it and nothing later in the course breaks: no other lab needs it. Run it in **CloudShell**, in `~/aws-practicals`.

| Cost (Singapore, `ap-southeast-1`) | |
| --- | --- |
| EKS control plane (standard support) | USD 0.10 an hour |
| One node, `t3.medium` (2 vCPUs, 4 GB) | USD 0.0528 an hour |
| Node's public IPv4 address | USD 0.005 an hour |
| Node's 20 GB gp3 disk | USD 0.096 per GB a month, about USD 0.003 an hour |
| Load balancer for `hello-public` (Classic Load Balancer) | USD 0.028 an hour, plus USD 0.008 per GB |
| **This part, if you delete it within an hour** | **About USD 0.20**, taken from your Free plan credits |

Prices are from the [EKS pricing page](https://aws.amazon.com/eks/pricing/), the [EC2 On-Demand pricing page](https://aws.amazon.com/ec2/pricing/on-demand/) and the [Elastic Load Balancing pricing page](https://aws.amazon.com/elasticloadbalancing/pricing/), checked in December 2026. **Delete the cluster the same day**: the control plane alone costs about USD 73 a month.

#### Paid step 1: Make the two roles

The **cluster role** lets EKS manage AWS resources for the control plane. The **node role** lets the nodes join the cluster, set up Pod networking and pull images.

```bash
export AWS_REGION=ap-southeast-1
cat > lab-files/eks-trust.json <<'JSON'
{"Version": "2012-10-17",
 "Statement": [{"Effect": "Allow", "Principal": {"Service": "eks.amazonaws.com"}, "Action": "sts:AssumeRole"}]}
JSON
cat > lab-files/node-trust.json <<'JSON'
{"Version": "2012-10-17",
 "Statement": [{"Effect": "Allow", "Principal": {"Service": "ec2.amazonaws.com"}, "Action": "sts:AssumeRole"}]}
JSON
CLUSTER_ROLE=$(aws iam create-role --role-name practicals-eks-cluster \
  --assume-role-policy-document file://lab-files/eks-trust.json \
  --tags Key=Project,Value=aws-practicals Key=Lab,Value=20 --query Role.Arn --output text)
aws iam attach-role-policy --role-name practicals-eks-cluster --policy-arn arn:aws:iam::aws:policy/AmazonEKSClusterPolicy
NODE_ROLE=$(aws iam create-role --role-name practicals-eks-node \
  --assume-role-policy-document file://lab-files/node-trust.json \
  --tags Key=Project,Value=aws-practicals Key=Lab,Value=20 --query Role.Arn --output text)
for policy in AmazonEKSWorkerNodePolicy AmazonEKS_CNI_Policy AmazonEC2ContainerRegistryReadOnly; do
  aws iam attach-role-policy --role-name practicals-eks-node --policy-arn "arn:aws:iam::aws:policy/$policy"
done
echo "Roles: $CLUSTER_ROLE $NODE_ROLE"
```

**You should see:** `Roles: arn:aws:iam::123456789012:role/practicals-eks-cluster arn:aws:iam::123456789012:role/practicals-eks-node`

#### Paid step 2: Make the cluster

The cluster uses two default subnets, in two AZs. The money clock starts now.

```bash
VPC_ID=$(aws ec2 describe-vpcs --filters Name=is-default,Values=true --query "Vpcs[0].VpcId" --output text)
SUBNETS=$(aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VPC_ID" Name=default-for-az,Values=true \
  "Name=availability-zone,Values=ap-southeast-1a,ap-southeast-1b" --query "Subnets[].SubnetId" --output text)
aws eks create-cluster --name practicals-eks --role-arn "$CLUSTER_ROLE" \
  --resources-vpc-config "subnetIds=$(tr '\t' ',' <<< "$SUBNETS"),endpointPublicAccess=true" \
  --access-config authenticationMode=API_AND_CONFIG_MAP,bootstrapClusterCreatorAdminPermissions=true \
  --tags Project=aws-practicals,Lab=20 --query "cluster.[name,status]" --output text
echo "Making the control plane, about 10 minutes..."
aws eks wait cluster-active --name practicals-eks
aws eks describe-cluster --name practicals-eks --query "cluster.[status,version]" --output text
```

**You should see:** `practicals-eks  CREATING`, then about ten minutes later `ACTIVE  1.3x`. AWS runs the control plane for you in its own account, across three AZs.

#### Paid step 3: Add one node

A **managed node group** is an Auto Scaling group of EC2 servers that EKS sets up, joins to the cluster and patches for you.

```bash
# shellcheck disable=SC2086
aws eks create-nodegroup --cluster-name practicals-eks --nodegroup-name practicals-nodes \
  --node-role "$NODE_ROLE" --subnets $SUBNETS --instance-types t3.medium --disk-size 20 \
  --scaling-config minSize=1,maxSize=2,desiredSize=1 --capacity-type ON_DEMAND \
  --tags Project=aws-practicals,Lab=20 --query "nodegroup.status" --output text
echo "Starting the node, about 5 minutes..."
aws eks wait nodegroup-active --cluster-name practicals-eks --nodegroup-name practicals-nodes
echo "Node group ready"
```

**You should see:** `CREATING`, then `Node group ready`.

#### Paid step 4: Point kubectl at the cluster and deploy the same app

```bash
# real account only
aws eks update-kubeconfig --name practicals-eks --alias practicals-eks
kubectl get nodes -o wide
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
kubectl apply -f labs/20-kubernetes-on-eks/k8s/deployment.yaml -f labs/20-kubernetes-on-eks/k8s/service.yaml \
  -f labs/20-kubernetes-on-eks/k8s/hpa.yaml -f labs/20-kubernetes-on-eks/k8s/service-public.yaml
kubectl rollout status deployment/hello --timeout=300s
kubectl get service hello-public
```

**You should see** one node `Ready` (with an `ip-172-31-...` name), the rollout finish, then `hello-public` with an `EXTERNAL-IP` like `a1b2c3...ap-southeast-1.elb.amazonaws.com`. If it says `<pending>`, wait a minute and run the last line again.

EKS needs no `--kubelet-insecure-tls` patch: its nodes have proper certificates.

#### Paid step 5: Visit it, and scale it

```bash
# real account only
APP_HOST=$(kubectl get service hello-public -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')
sleep 120   # the new load balancer's name takes a minute or two to work
curl -s "http://$APP_HOST" | grep -o '<title>.*</title>'
kubectl get hpa hello
```

**You should see** `<title>Welcome to nginx!</title>` and the HPA with `2` replicas. Run step 9 here as well (the commands are the same; only `# needs docker` does not apply) to watch it scale on AWS.

#### Paid step 6: Stop paying

Delete the public Service **first**, so Kubernetes deletes the load balancer it asked AWS for. Then delete the node group and the cluster.

```bash
# real account only
kubectl delete -f labs/20-kubernetes-on-eks/k8s/service-public.yaml
sleep 60
kubectl config delete-context practicals-eks
```

```bash
aws eks delete-nodegroup --cluster-name practicals-eks --nodegroup-name practicals-nodes \
  --query "nodegroup.status" --output text
aws eks wait nodegroup-deleted --cluster-name practicals-eks --nodegroup-name practicals-nodes
aws eks delete-cluster --name practicals-eks --query "cluster.status" --output text
aws eks wait cluster-deleted --name practicals-eks
echo "EKS cluster deleted"
```

**You should see:** `DELETING` twice, then, after about 10 minutes, `EKS cluster deleted`.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Cannot connect to the Docker daemon` | Docker is not running | Start Docker Desktop and try again |
| `node(s) already exist for a cluster with the name "practicals"` | You made the cluster before | Fine. Go on, or run the clean-up first to start fresh |
| Pods stay `Pending` | Docker has too little memory | Give Docker Desktop more memory (**Settings**, **Resources**), or close other apps |
| `ErrImagePull` or `ImagePullBackOff` | The node cannot download the image, or hit a download limit (`429 Too Many Requests`) | Check your internet connection, wait a few minutes, then run `kubectl delete pod -l app=hello` to try again |
| HPA `TARGETS` stays `<unknown>/50%` | metrics-server is not working, or the Pods have no CPU request | Check step 8's patch ran. The Deployment must have `resources.requests.cpu` |
| `UnsupportedAvailabilityZoneException` on `create-cluster` | EKS cannot use a subnet's AZ | Use the subnets of other AZs in paid step 2 |
| Node group `CREATE_FAILED` with `NodeCreationFailure: Instances failed to join the kubernetes cluster` | The nodes cannot reach the control plane | Check the default subnets give public addresses (lab 05) and the node role has all three policies |
| `error: You must be logged in to the server (Unauthorized)` | kubectl uses a different identity than the one that made the cluster | Run `aws eks update-kubeconfig` as the same admin user that ran paid step 2 |
| `EXTERNAL-IP` stays `<pending>` for more than five minutes | AWS could not make the load balancer | Run `kubectl describe service hello-public` and read the events at the end |

## Check

For the free part, on your machine while the kind cluster still exists:

```bash
# needs docker
bash labs/20-kubernetes-on-eks/check.sh
```

**You should see:** `PASS: deployment hello has 2 ready Pod(s) behind service hello, and HPA hello scales between 2 and 5`

The same check works on EKS after paid step 4.

## Clean up

This deletes the kind cluster (if kind is installed here) and the EKS cluster, node group and roles (if they exist):

```bash
bash labs/20-kubernetes-on-eks/cleanup.sh
```

**You should see:** `Deleted the kind cluster practicals and the lab 20 EKS cluster, node group and roles`

## New words

- **Kubernetes:** a system that runs and looks after containers on many servers, from YAML descriptions.
- **Cluster, control plane, node:** a Kubernetes installation; its brain; a server that runs containers.
- **kind:** runs a whole Kubernetes cluster inside Docker on your machine.
- **kubectl:** the command-line tool for any Kubernetes cluster.
- **Manifest:** a YAML file that describes something you want in Kubernetes.
- **Pod:** one or more containers that run together. The smallest thing Kubernetes runs.
- **Deployment:** keeps a number of identical Pods running and rolls out new versions.
- **Namespace:** a folder for Kubernetes objects. Kubernetes' own parts live in `kube-system`.
- **Label and selector:** a tag on a Pod; a rule that picks Pods by their tags.
- **Service:** a stable name and address for a set of Pods. Type **LoadBalancer** also gets a cloud load balancer.
- **Readiness and liveness probes:** checks that decide whether a Pod gets traffic, and whether it is restarted.
- **Requests and limits:** the CPU and memory a container asks for, and may use at most.
- **Millicore (`m`):** a thousandth of a CPU.
- **metrics-server:** collects CPU and memory use for `kubectl top` and the HPA.
- **Horizontal Pod Autoscaler (HPA):** changes the number of Pods by CPU or other metrics.
- **EKS (Elastic Kubernetes Service):** Kubernetes on AWS, with the control plane run by AWS.
- **Managed node group:** EC2 servers that EKS starts, joins to the cluster and patches.
- **kubeconfig:** the file that tells kubectl which cluster to talk to, and as whom.

## What you learned

- Kubernetes keeps what you declare true: the right number of healthy Pods, behind a stable Service.
- Pods scale with the HPA, which needs metrics-server and CPU requests.
- The same manifests run on kind and on EKS. EKS adds AWS load balancers, IAM and managed nodes, and a fixed hourly price per cluster.

**Try it yourself:** change the image in `deployment.yaml` to `public.ecr.aws/nginx/nginx:mainline-alpine`, run `kubectl apply -f labs/20-kubernetes-on-eks/k8s/deployment.yaml`, and watch `kubectl rollout status deployment/hello`. Then run `kubectl rollout undo deployment/hello` and watch it go back.
