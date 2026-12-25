# Lab 06: Virtual machine

## What you will build

A small Linux server (an EC2 instance) that shows a web page, which you can reach from your browser and log in to without any SSH key or open SSH port.

## Before you start

- [ ] Labs 01 to 03 are done. Lab 05 is not needed: this lab uses the **default VPC** that every account already has.
- [ ] You are in CloudShell as your admin user, in `~/aws-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 60 minutes | Free tier. A `t3.micro` server is covered by the Free plan credits. If you forget to delete it, it costs about USD 0.013 an hour, about USD 10 a month. |

## Steps

### Step 1: Set up the shell

```bash
export AWS_REGION=ap-southeast-1
TAGS='{Key=Project,Value=aws-practicals},{Key=Lab,Value=06}'
mkdir -p lab-files
VPC_ID=$(aws ec2 describe-vpcs --filters Name=is-default,Values=true --query "Vpcs[0].VpcId" --output text)
AMI_ID=$(aws ssm get-parameter \
  --name /aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64 \
  --query Parameter.Value --output text)
echo "Default VPC: $VPC_ID  Image: $AMI_ID"
```

**You should see:** `Default VPC: vpc-0123...  Image: ami-0a1b...`

The image (AMI) is the starting disk of your server. Here it is the latest Amazon Linux 2023. Asking AWS for it this way means you always get the current one.

### Step 2: Give the server permission to be managed

To log in without SSH, the server needs a role that lets **Session Manager** talk to it.

```bash
cat > lab-files/ec2-trust.json <<'JSON'
{
  "Version": "2012-10-17",
  "Statement": [{"Effect": "Allow", "Principal": {"Service": "ec2.amazonaws.com"}, "Action": "sts:AssumeRole"}]
}
JSON
aws iam create-role --role-name practicals-ec2-ssm \
  --assume-role-policy-document file://lab-files/ec2-trust.json \
  --tags Key=Project,Value=aws-practicals > /dev/null
aws iam attach-role-policy --role-name practicals-ec2-ssm \
  --policy-arn arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore
aws iam create-instance-profile --instance-profile-name practicals-ec2-ssm > /dev/null
aws iam add-role-to-instance-profile --instance-profile-name practicals-ec2-ssm \
  --role-name practicals-ec2-ssm
aws iam wait instance-profile-exists --instance-profile-name practicals-ec2-ssm
echo "Role ready"
```

**You should see:** `Role ready`

An **instance profile** is the box that carries a role into a server.

### Step 3: Open port 80 only

```bash
SG_ID=$(aws ec2 create-security-group --group-name practicals-vm-web \
  --description "Web only for practicals VM" --vpc-id "$VPC_ID" \
  --tag-specifications "ResourceType=security-group,Tags=[$TAGS]" \
  --query GroupId --output text)
aws ec2 authorize-security-group-ingress --group-id "$SG_ID" \
  --protocol tcp --port 80 --cidr 0.0.0.0/0 > /dev/null
echo "Firewall: $SG_ID"
```

**You should see:** `Firewall: sg-0abc...`

### Step 4: Write the start-up script

**User data** is a script that runs once, the first time the server starts. This one installs a web server and writes a page.

```bash
cat > lab-files/user-data.sh <<'SCRIPT'
#!/bin/bash
dnf install -y httpd
echo "<h1>Hello from my first AWS server</h1>" > /var/www/html/index.html
systemctl enable --now httpd
SCRIPT
head -n 3 lab-files/user-data.sh
```

**You should see** the first three lines of the script.

### Step 5: Start the server

```bash
INSTANCE_ID=$(aws ec2 run-instances \
  --image-id "$AMI_ID" --instance-type t3.micro \
  --security-group-ids "$SG_ID" \
  --iam-instance-profile Name=practicals-ec2-ssm \
  --user-data file://lab-files/user-data.sh \
  --metadata-options HttpTokens=required \
  --tag-specifications "ResourceType=instance,Tags=[{Key=Name,Value=practicals-vm},$TAGS]" \
  --query "Instances[0].InstanceId" --output text)
echo "Starting $INSTANCE_ID ..."
aws ec2 wait instance-running --instance-ids "$INSTANCE_ID"
PUBLIC_IP=$(aws ec2 describe-instances --instance-ids "$INSTANCE_ID" \
  --query "Reservations[0].Instances[0].PublicIpAddress" --output text)
echo "Running. Public address: $PUBLIC_IP"
```

**You should see**, after about a minute:

```text
Starting i-0123456789abcdef0 ...
Running. Public address: 13.229.10.20
```

If `run-instances` says the role is not found, wait 10 seconds and run step 5 again. New roles take a few seconds to reach EC2.

### Step 6: Open the web page

The start-up script needs about two minutes after the server is running.

```bash
# real account only
sleep 90
curl -s "http://$PUBLIC_IP"
```

**You should see:** `<h1>Hello from my first AWS server</h1>`

You can also paste `http://` and the address into your browser. Use `http`, not `https`.

### Step 7: Log in to the server without a key

```bash
# real account only
aws ssm describe-instance-information \
  --query "InstanceInformationList[].{Id:InstanceId,Status:PingStatus}" --output table
```

**You should see** your instance with `Status` set to `Online`. If the list is empty, wait one more minute.

Now log in. In the console, open **EC2**, click **Instances**, tick `practicals-vm`, click **Connect**, choose the **Session Manager** tab, and click **Connect**. A terminal opens in a new tab. Try:

```text
sh-5.2$ cat /var/www/html/index.html
<h1>Hello from my first AWS server</h1>
sh-5.2$ exit
```

You just logged in to a server that has no SSH port open and no key. Every session is also logged by AWS.

### Step 8: Stop and start

A stopped server costs nothing for compute, but its disk still costs a little.

```bash
aws ec2 stop-instances --instance-ids "$INSTANCE_ID" --query "StoppingInstances[0].CurrentState.Name" --output text
aws ec2 wait instance-stopped --instance-ids "$INSTANCE_ID"
aws ec2 start-instances --instance-ids "$INSTANCE_ID" --query "StartingInstances[0].CurrentState.Name" --output text
aws ec2 wait instance-running --instance-ids "$INSTANCE_ID"
aws ec2 describe-instances --instance-ids "$INSTANCE_ID" \
  --query "Reservations[0].Instances[0].PublicIpAddress" --output text
```

**You should see** `stopping`, then `pending`, then a public address. The address is usually **different** from before. Servers get a new public address after a stop unless you pay for a fixed one (an Elastic IP).

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Value (practicals-ec2-ssm) for parameter iamInstanceProfile.name is invalid` | The new role has not reached EC2 yet | Wait 10 seconds and run step 5 again |
| `InvalidGroup.Duplicate` | The security group exists from an earlier try | Run `bash labs/06-virtual-machine/cleanup.sh`, then start from step 1 |
| `curl` waits and then fails | The page is not ready, or port 80 is not open | Wait two more minutes. Then check step 3 ran |
| Session Manager says the instance is not connected | The agent has not checked in yet | Wait two minutes. Check step 2 ran before step 5 |
| `VcpuLimitExceeded` or `Unsupported` | The instance type is not available to your account | Try `--instance-type t3.small` (also free-tier eligible on the Free plan) |

## Check

```bash
bash labs/06-virtual-machine/check.sh
```

**You should see:** `PASS: practicals-vm is running with Session Manager role and only port 80 open`

On a real account, the check also fetches the web page.

## Clean up

This one matters. A forgotten server is the most common surprise bill.

```bash
bash labs/06-virtual-machine/cleanup.sh
```

**You should see:** `Terminated the lab 06 server and deleted its firewall and role`

## New words

- **EC2 (Elastic Compute Cloud):** AWS virtual servers.
- **Instance:** one virtual server.
- **AMI (Amazon Machine Image):** the starting disk for a server.
- **Instance type:** the size of the server, for example `t3.micro` (2 virtual CPUs, 1 GB memory).
- **User data:** a script that runs the first time a server starts.
- **Session Manager:** logs you in to a server through AWS, with no SSH port and no key.
- **Default VPC:** a ready-made VPC with public subnets in every region.
- **Terminate:** delete a server for good. **Stop** only pauses it.

## What you learned

- How to start a server, give it a job at boot, and reach it from the internet.
- How to log in without opening SSH, which is the safer default.
- Stopped servers still cost a little; terminated servers cost nothing.

**Try it yourself:** change the page text by logging in with Session Manager and running `sudo sh -c 'echo "<h1>Edited</h1>" > /var/www/html/index.html'`, then refresh the page.
