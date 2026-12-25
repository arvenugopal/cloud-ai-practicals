# Lab 13: Load balancing and Auto Scaling

## What you will build

A group of small web servers that looks after itself: an **Auto Scaling group** keeps two servers running in two availability zones, replaces a server that dies, and adds servers when they get busy. In the **Optional paid part** you put an **Application Load Balancer** in front of them, so visitors use one address and only reach healthy servers.

```text
                       +--> server in ap-southeast-1a --+
visitor --> (optional) |                                |  Auto Scaling group
           load balancer --> server in ap-southeast-1b --+  min 2, max 4, CPU target 50%
```

## Before you start

- [ ] Labs 01 to 06 are done. Lab 06 showed you one server; this lab makes a group of them.
- [ ] You are in CloudShell as your admin user, in `~/aws-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | About USD 0.05 an hour while two servers run, taken from your Free plan credits: each `t3.micro` costs USD 0.0132 an hour and its public IPv4 address USD 0.005 an hour, in Singapore. The launch template, the Auto Scaling group and the scaling policy are free. Delete everything the same day. |
| **Optional paid part** (load balancer) | About USD 0.03 an hour more: USD 0.0252 an hour for the load balancer, plus USD 0.008 for each load balancer capacity unit (LCU) hour. A few test visits use far less than one LCU. |

## Why this matters

One server is one failure away from an outage. The exam answer, and the real-world answer, for "make it highly available and let it grow" is: servers from a **launch template**, in an **Auto Scaling group** spread over at least two availability zones, behind a **load balancer** with health checks. Auto Scaling replaces broken servers and follows demand; the load balancer hides the individual servers behind one name.

## Steps

### Step 1: Set up the shell

```bash
export AWS_REGION=ap-southeast-1
TAGS='{Key=Project,Value=aws-practicals},{Key=Lab,Value=13}'
mkdir -p lab-files
VPC_ID=$(aws ec2 describe-vpcs --filters Name=is-default,Values=true --query "Vpcs[0].VpcId" --output text)
SUBNET_A=$(aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VPC_ID" Name=availability-zone,Values=ap-southeast-1a \
  Name=default-for-az,Values=true --query "Subnets[0].SubnetId" --output text)
SUBNET_B=$(aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VPC_ID" Name=availability-zone,Values=ap-southeast-1b \
  Name=default-for-az,Values=true --query "Subnets[0].SubnetId" --output text)
AMI_ID=$(aws ssm get-parameter --name /aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64 \
  --query Parameter.Value --output text)
echo "VPC: $VPC_ID  Subnets: $SUBNET_A (1a) $SUBNET_B (1b)  Image: $AMI_ID"
```

**You should see:** `VPC: vpc-0123...  Subnets: subnet-0aaa... (1a) subnet-0bbb... (1b)  Image: ami-0a1b...`

Two subnets in two **availability zones** (AZs). If one AZ has a problem, the servers in the other keep working.

### Step 2: Open port 80

```bash
WEB_SG=$(aws ec2 create-security-group --group-name practicals-asg-web \
  --description "Web for practicals Auto Scaling group" --vpc-id "$VPC_ID" \
  --tag-specifications "ResourceType=security-group,Tags=[$TAGS]" --query GroupId --output text)
aws ec2 authorize-security-group-ingress --group-id "$WEB_SG" --protocol tcp --port 80 --cidr 0.0.0.0/0 > /dev/null
echo "Firewall: $WEB_SG"
```

**You should see:** `Firewall: sg-0abc...`

### Step 3: Make a launch template

A **launch template** is the recipe for one server: the image, the size, the firewall and a start-up script. The Auto Scaling group uses it every time it makes a server. This start-up script installs a web server and writes a page that says **which server and which AZ** answered.

```bash
cat > lab-files/asg-userdata.sh <<'SCRIPT'
#!/bin/bash
dnf install -y nginx
TOKEN=$(curl -s -X PUT http://169.254.169.254/latest/api/token -H "X-aws-ec2-metadata-token-ttl-seconds: 300")
ID=$(curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id)
AZ=$(curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/placement/availability-zone)
echo "<h1>Hello from $ID in $AZ</h1>" > /usr/share/nginx/html/index.html
systemctl enable --now nginx
SCRIPT
cat > lab-files/launch-template.json <<JSON
{
  "ImageId": "${AMI_ID}",
  "InstanceType": "t3.micro",
  "SecurityGroupIds": ["${WEB_SG}"],
  "UserData": "$(base64 -w0 lab-files/asg-userdata.sh)",
  "MetadataOptions": {"HttpTokens": "required"},
  "TagSpecifications": [
    {"ResourceType": "instance", "Tags": [{"Key": "Project", "Value": "aws-practicals"}, {"Key": "Lab", "Value": "13"}]},
    {"ResourceType": "volume", "Tags": [{"Key": "Project", "Value": "aws-practicals"}, {"Key": "Lab", "Value": "13"}]}
  ]
}
JSON
aws ec2 create-launch-template --launch-template-name practicals-web-lt \
  --version-description "nginx page v1" --launch-template-data file://lab-files/launch-template.json \
  --tag-specifications "ResourceType=launch-template,Tags=[$TAGS]" \
  --query "LaunchTemplate.[LaunchTemplateName,LatestVersionNumber]" --output text
```

**You should see:** `practicals-web-lt  1`

`HttpTokens: required` turns on **IMDSv2**, the safer way for a server to read its own details. Security reviews look for it.

### Step 4: Make the Auto Scaling group

```bash
aws autoscaling create-auto-scaling-group --auto-scaling-group-name practicals-web-asg \
  --launch-template 'LaunchTemplateName=practicals-web-lt,Version=$Latest' \
  --min-size 2 --max-size 4 --desired-capacity 2 \
  --vpc-zone-identifier "$SUBNET_A,$SUBNET_B" \
  --health-check-type EC2 --health-check-grace-period 120 \
  --tags Key=Project,Value=aws-practicals,PropagateAtLaunch=true Key=Lab,Value=13,PropagateAtLaunch=true \
         Key=Name,Value=practicals-asg-web,PropagateAtLaunch=true
aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names practicals-web-asg \
  --query "AutoScalingGroups[0].[MinSize,DesiredCapacity,MaxSize,VPCZoneIdentifier]" --output text
```

**You should see:** `2  2  4  subnet-0aaa...,subnet-0bbb...`

The money clock starts now: the group starts two servers, one in each AZ.

- **min 2:** never fewer than two servers, so one AZ can fail.
- **max 4:** never more than four, so a mistake cannot cost much.
- **desired 2:** how many it runs right now. Scaling changes this number.

### Step 5: Watch the servers come up

```bash
sleep 20
aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names practicals-web-asg \
  --query "AutoScalingGroups[0].Instances[].[InstanceId,AvailabilityZone,LifecycleState,HealthStatus]" --output table
```

**You should see** two servers, one in `ap-southeast-1a` and one in `ap-southeast-1b`, first `Pending`, then `InService` and `Healthy`. If they still say `Pending`, wait a minute and run the second command again.

Open each server's page. The start-up script takes about two minutes, so wait a little after `InService`:

```bash
# real account only
IDS=$(aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names practicals-web-asg \
  --query "AutoScalingGroups[0].Instances[].InstanceId" --output text)
# shellcheck disable=SC2086
for ip in $(aws ec2 describe-instances --instance-ids $IDS --query "Reservations[].Instances[].PublicIpAddress" --output text); do
  curl -s --max-time 5 "http://$ip"; echo
done
```

**You should see** two lines, with two different server IDs and two different AZs:

```text
<h1>Hello from i-0123... in ap-southeast-1a</h1>
<h1>Hello from i-0456... in ap-southeast-1b</h1>
```

### Step 6: Add a target tracking policy

A **target tracking** policy is like a thermostat: you pick a number (average CPU 50 %), and Auto Scaling adds or removes servers to stay near it.

```bash
cat > lab-files/cpu50.json <<'JSON'
{
  "PredefinedMetricSpecification": {"PredefinedMetricType": "ASGAverageCPUUtilization"},
  "TargetValue": 50
}
JSON
aws autoscaling put-scaling-policy --auto-scaling-group-name practicals-web-asg \
  --policy-name practicals-cpu-50 --policy-type TargetTrackingScaling \
  --target-tracking-configuration file://lab-files/cpu50.json > /dev/null
aws autoscaling describe-policies --auto-scaling-group-name practicals-web-asg \
  --query "ScalingPolicies[].[PolicyName,PolicyType,TargetTrackingConfiguration.TargetValue]" --output text
```

**You should see:** `practicals-cpu-50  TargetTrackingScaling  50.0`

AWS made two CloudWatch alarms for the policy, one to scale out and one to scale in:

```bash
# real account only
aws cloudwatch describe-alarms --alarm-name-prefix TargetTracking-practicals-web-asg \
  --query "MetricAlarms[].[AlarmName,StateValue]" --output table
```

**You should see** two alarms, one with `AlarmHigh` and one with `AlarmLow` in its name. The `AlarmLow` one is usually in `ALARM` state: the servers are idle, but the group cannot go below its minimum of 2.

### Step 7: Kill a server and watch it come back

```bash
VICTIM=$(aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names practicals-web-asg \
  --query "AutoScalingGroups[0].Instances[0].InstanceId" --output text)
aws autoscaling terminate-instance-in-auto-scaling-group --instance-id "$VICTIM" \
  --no-should-decrement-desired-capacity --query "Activity.Description" --output text
```

**You should see:** `Terminating EC2 instance: i-0123...`

`--no-should-decrement-desired-capacity` means "this server died, keep the number at 2". Wait two minutes, then look at what Auto Scaling did:

```bash
# real account only
sleep 120
aws autoscaling describe-scaling-activities --auto-scaling-group-name practicals-web-asg --max-items 3 \
  --query "Activities[].[StatusCode,Description]" --output table
```

**You should see** a `Successful` line `Terminating EC2 instance: i-0123...` and a newer line `Launching a new EC2 instance: i-0789...`. Nobody had to wake up for that.

### Step 8: Scale by hand

```bash
aws autoscaling set-desired-capacity --auto-scaling-group-name practicals-web-asg --desired-capacity 3
aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names practicals-web-asg \
  --query "AutoScalingGroups[0].DesiredCapacity" --output text
```

**You should see:** `3`. A minute later there are three servers. Then go back to two, to save money:

```bash
aws autoscaling set-desired-capacity --auto-scaling-group-name practicals-web-asg --desired-capacity 2
```

On a real account, the target tracking policy may also change the number by itself after a few minutes, because it follows CPU, not you.

## Optional paid part: Put a load balancer in front

Do this part only if you want to see a load balancer working. Skip it and nothing later in the course breaks: no other lab needs it.

| Cost (Singapore, `ap-southeast-1`) | |
| --- | --- |
| Application Load Balancer | USD 0.0252 an hour |
| Load balancer capacity units (LCU) | USD 0.008 per LCU an hour. A few test visits use far less than 1 LCU |
| **This part, if you delete it within an hour** | **About USD 0.03**, taken from your Free plan credits |

Prices are from the [Elastic Load Balancing pricing page](https://aws.amazon.com/elasticloadbalancing/pricing/), checked in December 2026.

An **Application Load Balancer** (ALB) gives the group one address. It sends each visit to a healthy server in a **target group**, and checks each server's health every few seconds.

#### Paid step 1: Make the load balancer's firewall and the target group

```bash
ALB_SG=$(aws ec2 create-security-group --group-name practicals-alb \
  --description "Load balancer for practicals lab 13" --vpc-id "$VPC_ID" \
  --tag-specifications "ResourceType=security-group,Tags=[$TAGS]" --query GroupId --output text)
aws ec2 authorize-security-group-ingress --group-id "$ALB_SG" --protocol tcp --port 80 --cidr 0.0.0.0/0 > /dev/null
TG_ARN=$(aws elbv2 create-target-group --name practicals-web-tg --protocol HTTP --port 80 \
  --vpc-id "$VPC_ID" --target-type instance \
  --health-check-path / --health-check-interval-seconds 10 \
  --healthy-threshold-count 2 --unhealthy-threshold-count 2 \
  --tags Key=Project,Value=aws-practicals Key=Lab,Value=13 \
  --query "TargetGroups[0].TargetGroupArn" --output text)
echo "Target group: $TG_ARN"
```

**You should see:** `Target group: arn:aws:elasticloadbalancing:ap-southeast-1:123456789012:targetgroup/practicals-web-tg/...`

#### Paid step 2: Make the load balancer and its listener

The money clock for this part starts now.

```bash
ALB_ARN=$(aws elbv2 create-load-balancer --name practicals-web-alb --type application \
  --scheme internet-facing --subnets "$SUBNET_A" "$SUBNET_B" --security-groups "$ALB_SG" \
  --tags Key=Project,Value=aws-practicals Key=Lab,Value=13 \
  --query "LoadBalancers[0].LoadBalancerArn" --output text)
aws elbv2 create-listener --load-balancer-arn "$ALB_ARN" --protocol HTTP --port 80 \
  --default-actions "Type=forward,TargetGroupArn=$TG_ARN" > /dev/null
aws elbv2 wait load-balancer-available --load-balancer-arns "$ALB_ARN"
ALB_DNS=$(aws elbv2 describe-load-balancers --load-balancer-arns "$ALB_ARN" \
  --query "LoadBalancers[0].DNSName" --output text)
echo "Load balancer: http://$ALB_DNS"
```

**You should see**, after two to four minutes: `Load balancer: http://practicals-web-alb-123456789.ap-southeast-1.elb.amazonaws.com`

#### Paid step 3: Connect the group to the load balancer

From now on, the group registers every new server in the target group, and uses the load balancer's health check (`ELB`) to decide whether a server is healthy. A server whose web page stops answering is replaced, even if the machine itself still runs.

```bash
aws autoscaling attach-load-balancer-target-groups --auto-scaling-group-name practicals-web-asg \
  --target-group-arns "$TG_ARN"
aws autoscaling update-auto-scaling-group --auto-scaling-group-name practicals-web-asg \
  --health-check-type ELB --health-check-grace-period 120
aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names practicals-web-asg \
  --query "AutoScalingGroups[0].[HealthCheckType,TargetGroupARNs[0]]" --output text
```

**You should see:** `ELB  arn:aws:elasticloadbalancing:...:targetgroup/practicals-web-tg/...`

#### Paid step 4: Visit the load balancer

```bash
# real account only
sleep 60
aws elbv2 describe-target-health --target-group-arn "$TG_ARN" \
  --query "TargetHealthDescriptions[].[Target.Id,TargetHealth.State]" --output text
for i in 1 2 3 4 5 6; do curl -s "http://$ALB_DNS"; echo; done
```

**You should see** two servers `healthy`, then six lines that switch between the two servers and AZs. One address, two servers: that is load balancing.

#### Paid step 5: Stop paying for the load balancer

```bash
aws autoscaling detach-load-balancer-target-groups --auto-scaling-group-name practicals-web-asg \
  --target-group-arns "$TG_ARN"
aws autoscaling update-auto-scaling-group --auto-scaling-group-name practicals-web-asg --health-check-type EC2
aws elbv2 delete-load-balancer --load-balancer-arn "$ALB_ARN"
aws elbv2 wait load-balancers-deleted --load-balancer-arns "$ALB_ARN"
aws elbv2 delete-target-group --target-group-arn "$TG_ARN"
echo "Load balancer deleted"
```

**You should see:** `Load balancer deleted`. The load balancer's firewall is deleted by the clean-up below (it can take a few minutes before AWS lets it go).

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `AlreadyExists` ... `practicals-web-asg` or `practicals-web-lt` | You made it before | Run `bash labs/13-load-balancing-and-auto-scaling/cleanup.sh`, then start again from step 1 |
| `InvalidGroup.Duplicate` | The firewall from an earlier try is still there | Same fix: run the clean-up, then start again |
| Servers stay `Pending`, and the activities say `We currently do not have sufficient t3.micro capacity` | That AZ is short of this size for a moment | Wait a few minutes; the group keeps trying. Or change `t3.micro` to `t3.small` in step 3 |
| The activities say `You have requested more vCPU capacity than your current vCPU limit` | New accounts can start only a few servers at once | Run lab 12's clean-up to stop other servers, or ask for more in **Service Quotas** |
| `curl` waits and prints nothing | The start-up script is still running, or port 80 is closed | Wait two minutes. Check step 2 ran |
| Targets stay `unhealthy` (optional part) | The page does not answer on `/`, or the server firewall blocks the load balancer | Run `curl` on each server as in step 5. Check `practicals-asg-web` allows port 80 |
| `ResourceInUse` when deleting a firewall | Servers or the load balancer still use it | Wait two minutes and run the clean-up again |

## Check

```bash
bash labs/13-load-balancing-and-auto-scaling/check.sh
```

**You should see:** `PASS: practicals-web-asg runs 2 to 4 servers from practicals-web-lt in 2 AZs, with a CPU 50% target tracking policy`

## Clean up

The servers cost money every hour until the group is deleted.

```bash
bash labs/13-load-balancing-and-auto-scaling/cleanup.sh
```

**You should see**, after two to five minutes: `Deleted the lab 13 load balancer, Auto Scaling group, servers, launch template and firewalls`

## New words

- **Launch template:** the recipe for a server: image, size, firewall, start-up script.
- **Auto Scaling group:** keeps a number of servers running from a launch template, between a minimum and a maximum.
- **Desired capacity:** how many servers the group runs right now.
- **Scaling policy:** a rule that changes the desired capacity.
- **Target tracking:** a scaling policy that keeps a metric, like average CPU, near a number.
- **Health check:** a regular test that a server works. `EC2` checks the machine; `ELB` checks the web page.
- **IMDSv2:** the safer, token-based way for a server to read its own details.
- **Application Load Balancer (ALB):** spreads web visits over healthy servers behind one address.
- **Target group:** the list of servers a load balancer sends traffic to, with its health check.
- **Listener:** the port and protocol a load balancer accepts, and where it sends the traffic.
- **LCU:** load balancer capacity unit, how AWS measures the work a load balancer does.

## What you learned

- High availability means at least two servers in at least two AZs, rebuilt automatically from a template.
- Auto Scaling replaces broken servers and follows demand between a minimum and a maximum.
- A load balancer gives one address and sends traffic only to healthy servers; with `ELB` health checks, Auto Scaling also replaces servers whose app is broken.

**Try it yourself:** make version 2 of the launch template with a different page (`aws ec2 create-launch-template-version`), then run `aws autoscaling start-instance-refresh --auto-scaling-group-name practicals-web-asg` and watch the group replace its servers one by one with `describe-instance-refreshes`.
