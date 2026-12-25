# Lab 20: Kubernetes

## What you will build

A small **Kubernetes** cluster on your own laptop with **kind** (Kubernetes in Docker), for free. You learn the everyday `kubectl` commands, run an app as a **Deployment**, give it a stable name with a **Service**, watch Kubernetes replace a broken copy, and make it scale by itself with a **Horizontal Pod Autoscaler**. In the **Optional paid part** you run the same files on **Azure Kubernetes Service (AKS)**, open the app to the internet, and delete the cluster.

## Before you start

- [ ] Labs 01, 02 and 09 are done (you know what a container is).
- [ ] For the free part: a laptop with **Docker Desktop** (or Docker Engine on Linux) running, and about 4 GB of free memory. Cloud Shell cannot run kind, because it cannot run containers.
- [ ] For the optional paid part: Cloud Shell (it already has `kubectl`), in `~/azure-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 75 minutes | USD 0. kind runs on your own laptop. Nothing is made in Azure. |
| **Optional paid part** (AKS) | Control plane on the **Free** tier: USD 0. One `Standard_B2als_v2` node (2 CPUs, 4 GB): USD 0.0472 an hour. Its 64 GB Premium SSD disk: USD 10.21 a month (about USD 0.014 an hour). Two public IP addresses (one for the cluster's outbound traffic, one for your app): USD 0.005 an hour each. The cluster's Standard load balancer: covered by the free account's 750 hours, else USD 0.025 an hour. About USD 0.10 if you delete it within an hour. |

## Why this matters

**Kubernetes** is the most common way to run many containers on many servers. You tell it **what** you want ("two copies of this image, reachable at this name, between 2 and 5 copies depending on CPU"), in YAML files called **manifests**, and it keeps making it true: it restarts crashed containers, replaces lost servers, and spreads the work. The same manifests run on your laptop and on any cloud. Architects pick Kubernetes (AKS on Azure) when a team runs many services and wants full control; for simpler needs, Container Apps (lab 09) runs containers on Kubernetes without showing it.

| | Container Apps (lab 09) | AKS (this lab) |
| --- | --- | --- |
| You manage | Apps only | Apps, nodes, upgrades, add-ons |
| Kubernetes API (`kubectl`) | Hidden | Full access |
| Scale to zero | Yes | Not for the nodes (at least one node runs) |
| Cost when idle | Nothing | The nodes, always |

## Steps

### Step 1: Install kind and kubectl on your laptop

Pick the line for your computer and run it in a terminal (not Cloud Shell):

```text
macOS (Homebrew):       brew install kind kubectl
Windows (winget):       winget install Kubernetes.kind Kubernetes.kubectl
Linux (x86-64):         see https://kind.sigs.k8s.io/docs/user/quick-start/#installation
                        and https://kubernetes.io/docs/tasks/tools/install-kubectl-linux/
```

Then check both, and that Docker is running:

```bash
# needs kind
kind version
kubectl version --client
docker info --format '{{.ServerVersion}}'
```

**You should see** a kind version such as `kind v0.27.0 go1.24.0 linux/amd64`, a `Client Version` for kubectl, and a Docker version number. If `docker info` fails, start Docker Desktop and try again.

Get this repo on your laptop too, and work inside it:

```bash
# needs kind
git clone https://github.com/arvenugopal/azure-practicals.git ~/azure-practicals 2>/dev/null || true
cd ~/azure-practicals
```

### Step 2: Make a cluster

```bash
# needs kind
kind create cluster --name practicals --wait 120s
kubectl cluster-info --context kind-practicals
kubectl get nodes
```

**You should see**, after one to three minutes:

```text
NAME                       STATUS   ROLES           AGE   VERSION
practicals-control-plane   Ready    control-plane   60s   v1.32.2
```

The whole cluster is one Docker container on your laptop, which plays both the **control plane** (the brain) and a **node** (a server that runs your containers).

### Step 3: Read the manifests

```bash
cat labs/20-kubernetes/k8s/deployment.yaml
cat labs/20-kubernetes/k8s/service.yaml
cat labs/20-kubernetes/k8s/hpa.yaml
```

**You should see** three YAML files. The important lines:

- Deployment: `replicas: 2` (two copies), `selector` and `labels` `app: hello` (how Kubernetes finds its own pods), the image, `resources.requests` (each copy asks for 50 millicores, a twentieth of a CPU), and two **probes**: **readiness** (send traffic only when `/` answers) and **liveness** (restart the container if `/` stops answering).
- Service: `selector: app: hello` and `port: 80`. Every pod with that label gets traffic sent to `http://hello`.
- HPA: keep average CPU near 50 % of what the pods asked for, with 2 to 5 pods.

### Step 4: Run the app

```bash
# needs kind
kubectl apply -f labs/20-kubernetes/k8s/deployment.yaml -f labs/20-kubernetes/k8s/service.yaml
kubectl rollout status deployment/hello --timeout=180s
kubectl get deployment,pods,service -l project=azure-practicals -o wide
kubectl get pods -l app=hello -o wide
```

**You should see** `deployment "hello" successfully rolled out`, then the Deployment with `2/2` ready, the Service with a `CLUSTER-IP`, and two pods `Running`, each with its own pod address.

`kubectl apply` is **declarative**: you say what you want, and Kubernetes works out what to change. Run it again and nothing changes.

### Step 5: Reach the app

The Service's address only works inside the cluster. `kubectl port-forward` opens a tunnel from your laptop's port 8080 to it.

```bash
# needs kind
kubectl port-forward service/hello 8080:80 > /dev/null 2>&1 &
sleep 3
curl -s http://localhost:8080 | head -n 5
kill %1
```

**You should see** the first lines of the sample app's HTML page.

### Step 6: Break a pod and watch it heal

```bash
# needs kind
kubectl delete pod "$(kubectl get pods -l app=hello -o jsonpath='{.items[0].metadata.name}')"
kubectl get pods -l app=hello
```

**You should see** a new pod with a new name, `ContainerCreating` or `Running`, a few seconds old. The Deployment wants two copies, saw one, and made another. Run the second command again after 10 seconds: both are `Running`.

### Step 7: Scale by hand

```bash
# needs kind
kubectl scale deployment hello --replicas=4
kubectl rollout status deployment/hello --timeout=120s
kubectl get pods -l app=hello
```

**You should see** four pods `Running`. Scaling by hand works, but you have to watch the load yourself. Next, Kubernetes does it for you.

### Step 8: Add metrics and the autoscaler

The HPA needs **metrics-server**, which collects CPU use from every node. kind does not include it, so install it, with one change that lets it trust kind's self-signed certificates:

```bash
# needs kind
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
kubectl patch deployment metrics-server -n kube-system --type=json \
  -p '[{"op": "add", "path": "/spec/template/spec/containers/0/args/-", "value": "--kubelet-insecure-tls"}]'
kubectl rollout status deployment/metrics-server -n kube-system --timeout=180s
kubectl apply -f labs/20-kubernetes/k8s/hpa.yaml
sleep 60
kubectl top pods -l app=hello
kubectl get hpa hello
```

**You should see** each pod's CPU (a few `m`, millicores) and memory, then:

```text
NAME    REFERENCE          TARGETS       MINPODS   MAXPODS   REPLICAS   AGE
hello   Deployment/hello   cpu: 2%/50%   2         5         4          60s
```

Within about five minutes the HPA scales the idle app down from 4 to its minimum, 2.

### Step 9: Make the app busy and watch it scale out

This starts a pod that calls the app in a loop, as fast as it can:

```bash
# needs kind
kubectl run load --image=busybox:1.36 --restart=Never -- /bin/sh -c "while true; do wget -q -O /dev/null http://hello; done"
for i in 1 2 3 4 5 6 7 8; do kubectl get hpa hello --no-headers; sleep 30; done
```

**You should see**, over four minutes, `TARGETS` climb above `50%` and `REPLICAS` rise to 3, 4 or 5:

```text
hello   Deployment/hello   cpu: 180%/50%   2     5     2     9m
hello   Deployment/hello   cpu: 140%/50%   2     5     4     9m
hello   Deployment/hello   cpu: 70%/50%    2     5     5     10m
```

Stop the load. About five minutes later the HPA scales back to 2:

```bash
# needs kind
kubectl delete pod load
```

### Step 10: Delete the cluster

```bash
# needs kind
kind delete cluster --name practicals
kind get clusters
```

**You should see** `Deleting cluster "practicals" ...`, then `No kind clusters found.`

## Optional paid part: Run it on AKS

Do this part only if you want to see the same files on a real Azure cluster. Skip it and nothing later in the course breaks: no other lab needs it. Run it in Cloud Shell, in `~/azure-practicals`.

| Cost | |
| --- | --- |
| AKS control plane, **Free** tier | USD 0 (no uptime SLA; the **Standard** tier with an SLA is USD 0.10 an hour) |
| One node, `Standard_B2als_v2` (2 CPUs, 4 GB) | USD 0.0472 an hour |
| Node's 64 GB Premium SSD disk | USD 10.21 a month, about USD 0.014 an hour |
| Two public IP addresses | USD 0.005 an hour each |
| Standard load balancer | Free account's 750 hours, else USD 0.025 an hour |
| This part, if you delete the cluster within an hour | About USD 0.10 |

#### Paid step 1: Make the cluster

```bash
export LOCATION=southeastasia
export RG=practicals-lab20-rg
export AKS=practicals-lab20-aks
az group create --name "$RG" --location "$LOCATION" --tags Project=azure-practicals Lab=20 -o none
az aks create --resource-group "$RG" --name "$AKS" --location "$LOCATION" \
  --tier free --node-count 1 --node-vm-size Standard_B2als_v2 --node-osdisk-size 64 \
  --enable-cluster-autoscaler --min-count 1 --max-count 2 \
  --network-plugin azure --network-plugin-mode overlay \
  --node-resource-group practicals-lab20-nodes-rg --generate-ssh-keys \
  --tags Project=azure-practicals Lab=20 \
  --query "{Cluster:name, Tier:sku.tier, Version:kubernetesVersion, State:provisioningState}" -o table
```

**You should see**, after five to ten minutes:

```text
Cluster               Tier    Version    State
--------------------  ------  ---------  ---------
practicals-lab20-aks  Free    1.32.7     Succeeded
```

The money clock started when the node was made.

- `--tier free`: no charge for the control plane, and no uptime promise. Production clusters use `standard`.
- `--enable-cluster-autoscaler --min-count 1 --max-count 2`: AKS adds a second node if pods cannot fit, and removes it when they can. The HPA adds pods; the **cluster autoscaler** adds nodes for them.
- `--network-plugin azure --network-plugin-mode overlay`: pods get addresses from a private range that does not use up your network's addresses.
- `--node-resource-group`: AKS keeps the nodes, disks and load balancer in a second group that it manages. Giving it a `practicals-` name makes it easy to find.

#### Paid step 2: Connect kubectl to the cluster

```bash
az aks get-credentials --resource-group "$RG" --name "$AKS" --overwrite-existing
```

```bash
# real account only
kubectl get nodes -o wide
```

**You should see** one node `Ready`, such as `aks-nodepool1-12345678-vmss000000`.

#### Paid step 3: Deploy the same app, with a public address

AKS includes metrics-server, so the HPA works at once. `service-public.yaml` is a Service of type **LoadBalancer**: AKS asks Azure for a public IP address and adds a rule for it to the cluster's load balancer.

```bash
# real account only
kubectl apply -f labs/20-kubernetes/k8s/deployment.yaml -f labs/20-kubernetes/k8s/service.yaml \
  -f labs/20-kubernetes/k8s/service-public.yaml -f labs/20-kubernetes/k8s/hpa.yaml
kubectl rollout status deployment/hello --timeout=300s
kubectl get service hello-public
```

**You should see** the rollout finish, then `hello-public` with an `EXTERNAL-IP`. If it says `<pending>`, wait a minute and run the last line again.

```bash
# real account only
export APP_IP=$(kubectl get service hello-public -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
curl -s "http://$APP_IP" | head -n 5
kubectl get hpa hello
```

**You should see** the app's page, then the HPA with `2` replicas. Open `http://` and the address in your browser too.

Run step 9 here as well (without `# needs kind`, the commands are the same) to watch it scale on Azure. If the pods no longer fit on one node, `kubectl get nodes` shows a second node a few minutes later.

#### Paid step 4: Stop paying

Deleting the cluster deletes its nodes, disks, load balancer and public addresses (the whole `practicals-lab20-nodes-rg` group).

```bash
az aks delete --resource-group "$RG" --name "$AKS" --yes
az group delete --name "$RG" --yes
kubectl config delete-context "$AKS" > /dev/null 2>&1 || true
az group exists --name practicals-lab20-nodes-rg
```

**You should see**, after five to ten minutes: `false`

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Cannot connect to the Docker daemon` | Docker is not running | Start Docker Desktop and try again |
| `kind: command not found` | kind is not installed | Do step 1 |
| `node(s) already exist for a cluster with the name "practicals"` | You made the cluster before | Fine. Go on, or run step 10 first to start fresh |
| Pods stay `Pending` | The laptop has too little memory for Docker | Give Docker Desktop more memory (Settings, Resources), or close other apps |
| `ImagePullBackOff` | The laptop cannot download the image | Check your internet connection and run `kubectl describe pod -l app=hello` |
| `kubectl top` says `metrics not available yet` | metrics-server has just started | Wait a minute and try again |
| HPA `TARGETS` shows `<unknown>/50%` | metrics-server is not working, or the pods have no CPU request | Check step 8's patch ran. The Deployment must have `resources.requests.cpu` |
| `QuotaExceeded` or `SkuNotAvailable` on `az aks create` | The size is sold out, or too many CPUs are in use | Delete servers from other labs, or try `--node-vm-size Standard_B2s_v2` (USD 0.106 an hour) |
| `EXTERNAL-IP` stays `<pending>` for more than five minutes | Azure could not make the public IP | Run `kubectl describe service hello-public` and read the events at the end |

## Check

For the free part, on your laptop while the kind cluster still exists:

```bash
# needs kind
bash labs/20-kubernetes/check.sh
```

**You should see:** `PASS: deployment hello has 2 ready pod(s) behind service hello, and HPA hello scales between 2 and 5`

The same check works on AKS after paid step 3.

## Clean up

On your laptop, step 10 deletes the kind cluster. For AKS, paid step 4 deletes everything. If you are not sure, this deletes the AKS group if it exists, and the kind cluster if kind is installed:

```bash
bash labs/20-kubernetes/cleanup.sh
```

**You should see:** `Deleted resource group practicals-lab20-rg` (and, on a laptop with kind, `Deleted kind cluster practicals`)

## New words

- **Kubernetes:** a system that runs and looks after containers on many servers, from YAML descriptions.
- **Cluster:** a Kubernetes control plane and its nodes.
- **Control plane:** the brain of a cluster: it stores what you asked for and makes it happen.
- **Node:** a server in the cluster that runs containers.
- **kind:** runs a whole Kubernetes cluster inside Docker on your laptop.
- **kubectl:** the command-line tool for any Kubernetes cluster.
- **Manifest:** a YAML file that describes something you want in Kubernetes.
- **Pod:** one or more containers that run together. The smallest thing Kubernetes runs.
- **Deployment:** keeps a number of identical pods running and rolls out new versions.
- **Label and selector:** a tag on a pod / a rule that picks pods by their tags.
- **Service:** a stable name and address for a set of pods.
- **Readiness and liveness probes:** checks that decide whether a pod gets traffic / gets restarted.
- **Requests and limits:** the CPU and memory a container asks for / may use at most.
- **Millicore (`m`):** a thousandth of a CPU.
- **metrics-server:** collects CPU and memory use for `kubectl top` and the HPA.
- **Horizontal Pod Autoscaler (HPA):** changes the number of pods by CPU or other metrics.
- **Cluster autoscaler:** changes the number of nodes when pods do not fit.
- **AKS (Azure Kubernetes Service):** Kubernetes on Azure, with the control plane run by Microsoft.
- **Node resource group:** the group where AKS keeps the cluster's servers, disks and load balancer.

## What you learned

- Kubernetes keeps what you declare true: the right number of healthy pods, behind a stable Service.
- Pods scale with the HPA; nodes scale with the cluster autoscaler. Both need sensible requests.
- The same manifests run on a laptop and on AKS. Only the way you reach the app changes.
- AKS's Free tier has no control-plane cost, but its nodes run, and cost money, all the time.

**Try it yourself:** change the image in `deployment.yaml` to `mcr.microsoft.com/azuredocs/aks-helloworld:v1`, run `kubectl apply -f labs/20-kubernetes/k8s/deployment.yaml`, and watch `kubectl rollout status deployment/hello`. Then run `kubectl rollout undo deployment/hello` and watch it go back.
