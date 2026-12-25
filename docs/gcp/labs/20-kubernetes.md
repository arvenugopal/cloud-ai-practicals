# Lab 20: Kubernetes

## What you will build

A small web app on **Kubernetes**: a **Deployment** that keeps copies of it running, a **Service** that gives them one address, a rolling update and a rollback, and a **Horizontal Pod Autoscaler** that adds copies under load. You learn all of it for free on a tiny Kubernetes cluster that runs inside Cloud Shell with **kind**. The **Optional paid part** runs the same files on **GKE Autopilot**, Google's managed Kubernetes, with a public address.

## Before you start

- [ ] Labs 01, 02 and 09 are done. Lab 09 (containers and images) matters most.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes (plus 45 for the Optional paid part) | USD 0. kind runs a whole Kubernetes cluster inside Docker in Cloud Shell. The **Optional paid part** (GKE Autopilot) has its own cost line. |

## Steps

### Step 1: Set up the shell

```bash
export PROJECT_ID=$(gcloud config get project)
export REGION=asia-southeast1
mkdir -p lab-files
echo "Project: $PROJECT_ID  Region: $REGION"
```

**You should see:** `Project: practicals-1225-a1b2c3  Region: asia-southeast1`

### Step 2: Get kind

**kind** ("Kubernetes in Docker") runs a Kubernetes cluster as Docker containers on your own machine. Cloud Shell has Docker and `kubectl` (the Kubernetes command line), but not kind, so download it once into `~/bin`:

```bash
# needs docker
mkdir -p "$HOME/bin"
if ! command -v kind > /dev/null; then
  curl -fsSLo "$HOME/bin/kind" https://kind.sigs.k8s.io/dl/v0.33.0/kind-linux-amd64
  chmod +x "$HOME/bin/kind"
fi
export PATH="$HOME/bin:$PATH"
kind version
kubectl version --client
```

**You should see** `kind v0.33.0 ...` and `Client Version: v1.3x.x`. Check the [kind quick start](https://kind.sigs.k8s.io/docs/user/quick-start/) for a newer version number. Cloud Shell keeps `~/bin` between sessions, but if a new session cannot find `kind`, run `export PATH="$HOME/bin:$PATH"` again.

### Step 3: Make a cluster

A **cluster** is a set of machines (**nodes**) that Kubernetes runs your containers on. kind makes a one-node cluster in about a minute.

```bash
# needs kind
kind create cluster --name practicals --wait 120s
kubectl get nodes
```

**You should see:**

```text
Creating cluster "practicals" ...
 ✓ Ensuring node image (kindest/node:v1.3x.x) 🖼
 ...
Set kubectl context to "kind-practicals"
NAME                       STATUS   ROLES           AGE   VERSION
practicals-control-plane   Ready    control-plane   40s   v1.3x.x
```

`kubectl` now talks to this cluster. The **context** `kind-practicals` names which cluster it talks to.

### Step 4: Read the Deployment

In Kubernetes you do not start containers by hand. You write what you **want** in a YAML file (a **manifest**), and Kubernetes makes it so, and keeps it so.

```bash
cat labs/20-kubernetes/k8s/deployment.yaml
```

**You should see** a **Deployment** called `practicals-hello` that wants `replicas: 2` copies of Google's sample image `hello-app:1.0`, each asking for a quarter of a CPU (`250m`) and 512 MiB of memory. One running copy is a **Pod**: one or more containers that run together.

### Step 5: Apply it

```bash
# needs kind
kubectl apply -f labs/20-kubernetes/k8s/deployment.yaml
kubectl rollout status deployment/practicals-hello --timeout=180s
kubectl get pods -l app=practicals-hello -o wide
```

**You should see:**

```text
deployment.apps/practicals-hello created
deployment "practicals-hello" successfully rolled out
NAME                                READY   STATUS    RESTARTS   AGE   IP           NODE
practicals-hello-6d4b8c9f7d-2xkqp   1/1     Running   0          30s   10.244.0.5   practicals-control-plane
practicals-hello-6d4b8c9f7d-9wzrt   1/1     Running   0          30s   10.244.0.6   practicals-control-plane
```

`-l app=practicals-hello` picks Pods by their **label**. That is how a Deployment knows which Pods are its own.

### Step 6: Give the Pods one address with a Service

Pods come and go, and each new one gets a new address. A **Service** gives them one stable name and address, and shares the calls between them.

```bash
# needs kind
kubectl apply -f labs/20-kubernetes/k8s/service.yaml
kubectl get service practicals-hello
```

**You should see:**

```text
service/practicals-hello created
NAME               TYPE        CLUSTER-IP     EXTERNAL-IP   PORT(S)   AGE
practicals-hello   ClusterIP   10.96.120.33   <none>        80/TCP    1s
```

A `ClusterIP` Service is reachable only inside the cluster. To try it from Cloud Shell, open a tunnel to it for a moment with `port-forward`:

```bash
# needs kind
kubectl port-forward service/practicals-hello 8081:80 > lab-files/port-forward.log 2>&1 &
PF_PID=$!
sleep 3
curl -s --retry 5 --retry-connrefused http://localhost:8081
kill "$PF_PID"
```

**You should see:**

```text
Hello, world!
Version: 1.0.0
Hostname: practicals-hello-6d4b8c9f7d-2xkqp
```

### Step 7: See Kubernetes heal and scale

Delete one Pod by "accident", and ask for three copies instead of two:

```bash
# needs kind
POD=$(kubectl get pods -l app=practicals-hello -o jsonpath='{.items[0].metadata.name}')
kubectl delete pod "$POD" --wait=false
kubectl scale deployment practicals-hello --replicas=3
kubectl rollout status deployment/practicals-hello --timeout=180s
kubectl get pods -l app=practicals-hello
```

**You should see** three Pods `Running`, one or two of them only seconds old. The Deployment noticed a Pod was missing and made a new one, then added one more because you asked for three.

### Step 8: Roll out version 2, then roll back

A **rolling update** replaces Pods a few at a time, so the app never stops.

```bash
# needs kind
kubectl set image deployment/practicals-hello \
  hello=us-docker.pkg.dev/google-samples/containers/gke/hello-app:2.0
kubectl rollout status deployment/practicals-hello --timeout=180s
kubectl rollout history deployment/practicals-hello
kubectl rollout undo deployment/practicals-hello
kubectl rollout status deployment/practicals-hello --timeout=180s
kubectl get deployment practicals-hello -o jsonpath='{.spec.template.spec.containers[0].image}'; echo
```

**You should see** `successfully rolled out` twice, a history with revisions `1` and `2`, and at the end the image `...hello-app:1.0` again: the rollback put version 1 back.

### Step 9: Add the metrics the autoscaler needs

The autoscaler needs to know how busy each Pod is. **metrics-server** collects that. GKE has it built in. In kind you add it, and tell it to accept kind's self-made certificates:

```bash
# needs kind
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
kubectl -n kube-system patch deployment metrics-server --type=json \
  -p='[{"op": "add", "path": "/spec/template/spec/containers/0/args/-", "value": "--kubelet-insecure-tls"}]'
kubectl -n kube-system rollout status deployment/metrics-server --timeout=180s
```

**You should see** several `created` lines, `deployment.apps/metrics-server patched` and `deployment "metrics-server" successfully rolled out`.

### Step 10: Add a Horizontal Pod Autoscaler

```bash
# needs kind
cat labs/20-kubernetes/k8s/hpa.yaml
kubectl apply -f labs/20-kubernetes/k8s/hpa.yaml
sleep 60
kubectl get hpa practicals-hello
```

**You should see:**

```text
NAME               REFERENCE                     TARGETS       MINPODS   MAXPODS   REPLICAS   AGE
practicals-hello   Deployment/practicals-hello   cpu: 1%/50%   2         5         3          60s
```

The **Horizontal Pod Autoscaler (HPA)** keeps the average CPU near 50% of what the Pods asked for, with 2 to 5 Pods. If `TARGETS` shows `<unknown>`, the metrics are not ready: wait a minute and run the last command again. Soon the HPA brings the Pods down from 3 to 2, because they are idle.

### Step 11: Make it busy and watch it grow

Start a Pod that calls the app as fast as it can:

```bash
# needs kind
kubectl run practicals-load --image=mirror.gcr.io/library/busybox:1.36 --restart=Never \
  --labels=course=gcp-practicals,lab=20 \
  -- /bin/sh -c "while true; do wget -q -O- http://practicals-hello > /dev/null; done"
sleep 120
kubectl get hpa practicals-hello
kubectl get pods -l app=practicals-hello
```

**You should see** `TARGETS` well above `50%` and `REPLICAS` growing to 4 or 5, with new Pods in the list. Then stop the load:

```bash
# needs kind
kubectl delete pod practicals-load --wait=false
```

About five minutes later, the HPA brings the Pods back down to 2.

## Optional paid part: GKE Autopilot

Do this only if you want to. Nothing later in the course depends on it.

**Cost (Singapore):** every GKE cluster has a management fee of USD 0.10 an hour. The **GKE free tier** gives every billing account USD 74.40 of credit a month for this fee, which covers one Autopilot or zonal cluster all month, so if this is your only cluster the fee costs you nothing. In **Autopilot** you pay for what your Pods ask for: USD 0.0549 per vCPU an hour and USD 0.0060729 per GiB of memory an hour. Two Pods of this app (0.25 vCPU and 0.5 GiB each) cost about USD 0.034 an hour, five Pods about USD 0.085. The public address (a regional external passthrough Network Load Balancer) costs USD 0.028 an hour for its forwarding rule, plus USD 0.009 per GiB of data. The Gateway in part 6 adds a global forwarding rule at USD 0.025 an hour. So one hour costs about USD 0.10 to 0.15, plus USD 0.10 if the free tier credit is already used. Making the cluster takes about 10 minutes. **Delete it the same day.** Prices are on the [GKE pricing page](https://cloud.google.com/kubernetes-engine/pricing), the [SKU list](https://cloud.google.com/skus/?currency=USD&filter=Autopilot%20Pod%20asia-southeast1) and the [network pricing page](https://cloud.google.com/vpc/network-pricing#lb).

**GKE Autopilot** is Kubernetes where Google runs the nodes for you: you never see, patch or size a machine. You send Pods, and Google finds room for them. The same YAML files work.

1. Make the cluster. It is **regional**: its control plane and nodes spread over three zones.

```bash
gcloud services enable container.googleapis.com
gcloud container clusters create-auto practicals-autopilot --region="$REGION" \
  --release-channel=regular --labels=course=gcp-practicals,lab=20
```

**You should see**, after about 10 minutes, `Created [.../clusters/practicals-autopilot].` and a line with `STATUS` `RUNNING`.

2. Point `kubectl` at it. This adds a new context and switches to it:

```bash
gcloud container clusters get-credentials practicals-autopilot --region="$REGION"
```

**You should see:** `kubeconfig entry generated for practicals-autopilot.`

3. Deploy the same files as before, plus a Service with a public address:

```bash
# real account only
kubectl apply -f labs/20-kubernetes/k8s/
kubectl apply -f labs/20-kubernetes/gke/service-lb.yaml
kubectl rollout status deployment/practicals-hello --timeout=600s
kubectl get pods -l app=practicals-hello
```

**You should see** `created` for the Deployment, Service, HPA and `practicals-hello-lb`, and after a few minutes two Pods `Running`. The first Pods take longer than in kind, because Autopilot adds nodes for them.

4. Wait for the public address and call it:

```bash
# real account only
until [[ -n "$(kubectl get service practicals-hello-lb -o jsonpath='{.status.loadBalancer.ingress[0].ip}')" ]]; do
  echo "Waiting for the address ..."; sleep 10
done
export APP_IP=$(kubectl get service practicals-hello-lb -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
curl -s "http://$APP_IP"
```

**You should see** `Hello, world!` with `Version: 1.0.0` and a Pod's name, from a public address.

5. Make it busy as in step 11, and watch Autopilot add Pods (and nodes for them):

```bash
# real account only
kubectl run practicals-load --image=mirror.gcr.io/library/busybox:1.36 --restart=Never \
  --labels=course=gcp-practicals,lab=20 \
  -- /bin/sh -c "while true; do wget -q -O- http://practicals-hello > /dev/null; done"
sleep 180
kubectl get hpa practicals-hello
kubectl get nodes
kubectl delete pod practicals-load --wait=false
```

**You should see** the HPA grow the Deployment to 4 or 5 Pods, and more nodes than before.

6. (Optional) Expose the app through a **Gateway** too. The **Gateway API** is the newer, richer way to describe load balancers in Kubernetes. GKE turns this Gateway into a global external Application Load Balancer, like lab 13's. Make sure the Gateway API is on, then apply the file:

```bash
gcloud container clusters update practicals-autopilot --region="$REGION" --gateway-api=standard
```

```bash
# real account only
cat labs/20-kubernetes/gke/gateway.yaml
kubectl apply -f labs/20-kubernetes/gke/gateway.yaml
sleep 300
kubectl get gateway practicals-gateway
```

**You should see** an `ADDRESS` and `PROGRAMMED` `True`. Open `http://` and that address in your browser. It can take 5 to 10 minutes.

7. Delete the load balancers first, then the cluster. The lab's clean-up script does this too:

```bash
# real account only
kubectl delete -f labs/20-kubernetes/gke/ --ignore-not-found
```

```bash
gcloud container clusters delete practicals-autopilot --region="$REGION" --quiet
```

**You should see** the Services and Gateway `deleted`, and after a few minutes `Deleted [.../clusters/practicals-autopilot].`

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `kind: command not found` | `~/bin` is not on your path in this session | Run `export PATH="$HOME/bin:$PATH"` |
| `Cannot connect to the Docker daemon` | Docker is not running in this Cloud Shell session | Close Cloud Shell, open it again, run step 2 and step 3 again |
| `ERROR: failed to create cluster: node(s) already exist for a cluster with the name "practicals"` | You ran step 3 before | Fine. Run `kubectl config use-context kind-practicals` and go on with step 4 |
| `The connection to the server localhost:8080 was refused` | `kubectl` has no cluster to talk to | Run step 3 again, or `kubectl config use-context kind-practicals` |
| Pods stay `Pending` | The cluster has no room for them (kind) or is still adding nodes (Autopilot) | In kind, lower the replicas with `kubectl scale deployment practicals-hello --replicas=2`. In Autopilot, wait a few minutes |
| `ImagePullBackOff` | The image name is wrong or cannot be downloaded | Copy the step again exactly. Check `kubectl describe pod <name>` for the reason |
| HPA `TARGETS` stays `<unknown>` | metrics-server is not ready | Run step 9 again and wait two minutes |
| `bind: address already in use` in step 6 | Something else uses port 8081 | Use another port, like `8082:80` and `http://localhost:8082` |
| `Insufficient regional quota to satisfy request` when making the GKE cluster | New Free Trial accounts have small quotas | Ask for more quota in **IAM & Admin > Quotas**, or skip the Optional paid part |
| Service `EXTERNAL-IP` stays `<pending>` | Google is still making the load balancer | Wait two minutes. It can take up to five |

## Check

```bash
bash labs/20-kubernetes/check.sh
```

**You should see:** `PASS: kind cluster practicals runs practicals-hello with 2 or more ready Pods, a Service and an autoscaler (2 to 5)`

If you used GKE instead, the check says `PASS: GKE Autopilot cluster practicals-autopilot is RUNNING`.

## Clean up

The script deletes the kind cluster, and from the Optional paid part the Services, Gateway and the GKE cluster.

```bash
bash labs/20-kubernetes/cleanup.sh
```

**You should see:** `Deleted the kind cluster and the GKE Autopilot cluster of lab 20`

## New words

- **Kubernetes:** an open-source system that runs containers on a group of machines and keeps them as you described.
- **kind:** runs a small Kubernetes cluster inside Docker, for learning and testing.
- **kubectl:** the Kubernetes command line.
- **Cluster and node:** a cluster is the whole system, a node is one machine in it.
- **Context:** which cluster `kubectl` talks to.
- **Manifest:** a YAML file that describes what you want.
- **Pod:** one running copy of your app: one or more containers that run together.
- **Deployment:** keeps a number of identical Pods running, and updates them.
- **Label and selector:** a tag on a Pod, and a rule that picks Pods by their tags.
- **Service:** one stable name and address in front of a group of Pods.
- **ClusterIP and LoadBalancer:** a Service reachable inside the cluster only, or from the internet.
- **Rolling update and rollback:** replace Pods a few at a time, or go back to the version before.
- **Resource requests:** how much CPU and memory a Pod asks for.
- **Horizontal Pod Autoscaler (HPA):** adds or removes Pods to keep a target, like 50% CPU.
- **metrics-server:** collects CPU and memory use for the HPA.
- **GKE:** Google Kubernetes Engine, Google's managed Kubernetes.
- **Autopilot:** GKE mode where Google runs the nodes and you pay per Pod.
- **Gateway API:** the newer Kubernetes way to describe load balancers.

## What you learned

- You describe what you want in manifests, and Kubernetes keeps it so: it heals, scales, updates and rolls back.
- The same files run on a free local cluster and on GKE.
- Autopilot removes node work, and bills by what your Pods ask for, so set requests carefully.

**Try it yourself:** run three copies of a second app in the kind cluster and look at them: `kubectl create deployment practicals-second --image=us-docker.pkg.dev/google-samples/containers/gke/hello-app:2.0 --replicas=3`, then `kubectl get pods -l app=practicals-second`. The clean-up deletes it with the cluster.
