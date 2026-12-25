# Lab 07: Database

## What you will build

A Cosmos DB database on the lifetime free tier, with a `products` container, three items you add from a small Python script, and the two ways to read them back: by key and by query.

## Before you start

- [ ] Labs 01 and 02 are done.
- [ ] You are in Cloud Shell (Bash), in `~/azure-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | Free tier. Cosmos DB's free tier gives the first 1000 RU/s of speed and 25 GB of storage free, for the life of the account. This lab uses 400 RU/s and a few kilobytes. Only one free-tier account is allowed per subscription. Without the free tier, 400 RU/s costs about USD 0.03 to 0.04 an hour. |

## Why this matters

Most apps need somewhere to keep records: users, orders, products. **Cosmos DB** is Azure's managed database for JSON documents. You do not install or patch anything. You make a container, put items in, and read them back.

Two ideas matter most:

- **Partition key:** a field in every item, here `category`, that Cosmos DB uses to spread items over its servers. Reads are cheapest when you give the partition key.
- **RU/s (request units per second):** how much work per second you have paid for. Reading one small item by its key costs about 1 RU.

## Steps

### Step 1: Set up the shell

```bash
export LOCATION=southeastasia
export RG=practicals-lab07-rg
export SUB_ID=$(az account show --query id -o tsv)
export COSMOS="practicals-$(echo "$SUB_ID" | cut -c1-8)-lab07"
az group create --name "$RG" --location "$LOCATION" \
  --tags Project=azure-practicals Lab=07 -o none
echo "Your Cosmos DB account will be called: $COSMOS"
```

**You should see:** `Your Cosmos DB account will be called: practicals-1a2b3c4d-lab07`

The name becomes part of a web address, so it must be unique across all of Azure.

### Step 2: Make the account on the free tier

This is the slowest step in all the labs. It takes 5 to 10 minutes. Let it run.

```bash
az cosmosdb create --resource-group "$RG" --name "$COSMOS" \
  --locations regionName="$LOCATION" failoverPriority=0 isZoneRedundant=False \
  --enable-free-tier true --default-consistency-level Session \
  --tags Project=azure-practicals Lab=07 \
  --query "{Name:name, FreeTier:enableFreeTier, Endpoint:documentEndpoint}" -o table
```

**You should see:**

```text
Name                      FreeTier    Endpoint
------------------------  ----------  ----------------------------------------------------------
practicals-1a2b3c4d-lab07 True        https://practicals-1a2b3c4d-lab07.documents.azure.com:443/
```

`FreeTier` must say `True`. You can only choose the free tier when you make the account, not later.

### Step 3: Make a database and a container

The database gets 400 RU/s, shared by every container in it. That is inside the free 1000 RU/s.

```bash
az cosmosdb sql database create --resource-group "$RG" --account-name "$COSMOS" \
  --name shop --throughput 400 -o none
az cosmosdb sql container create --resource-group "$RG" --account-name "$COSMOS" \
  --database-name shop --name products --partition-key-path /category \
  --query "{Container:name, PartitionKey:resource.partitionKey.paths[0]}" -o table
```

**You should see:**

```text
Container    PartitionKey
-----------  --------------
products     /category
```

### Step 4: Check the speed you are paying for

```bash
az cosmosdb sql database throughput show --resource-group "$RG" --account-name "$COSMOS" \
  --name shop --query resource.throughput -o tsv
```

**You should see:** `400`

### Step 5: Get the address and the key

The Python script needs the account's address (**endpoint**) and a **key** (a long password for the database). Keep the key secret: never put it in Git or in a chat.

```bash
export COSMOS_ENDPOINT=$(az cosmosdb show --resource-group "$RG" --name "$COSMOS" \
  --query documentEndpoint -o tsv)
export COSMOS_KEY=$(az cosmosdb keys list --resource-group "$RG" --name "$COSMOS" \
  --type keys --query primaryMasterKey -o tsv)
echo "Endpoint: $COSMOS_ENDPOINT  Key length: ${#COSMOS_KEY}"
```

**You should see:** the endpoint, then `Key length: 88`. The script prints only the length, so the key itself never appears on your screen.

### Step 6: Read the script

```bash
sed -n '17,22p' labs/07-database/items.py
```

**You should see** the three products the script adds. Each one has an `id`, a `category` (the partition key), a `name` and a `price`. Cosmos DB does not need a fixed table layout: any item can have any fields.

### Step 7: Add the items

```bash
# real account only
pip install --user --quiet azure-cosmos
python3 labs/07-database/items.py add
```

**You should see:**

```text
Added Mango (fruit)
Added Banana (fruit)
Added Coconut water (drink)
```

### Step 8: Read one item by its key

```bash
# real account only
python3 labs/07-database/items.py get
```

**You should see:** `Item 1 is Mango, price 2.5`

This is a **point read**: you give the `id` and the partition key, and Cosmos DB goes straight to the item.

### Step 9: Find items with a query

```bash
# real account only
python3 labs/07-database/items.py query
python3 labs/07-database/items.py count
```

**You should see:**

```text
Mango: 2.5
Banana: 0.8
Products in the container: 3
```

The query uses SQL, the same language most databases use: `SELECT c.name, c.price FROM c WHERE c.category = 'fruit'`.

### Step 10: Look at your items in the portal

1. In the portal search bar, type the name of your Cosmos DB account and open it.
2. In the left menu, click **Data Explorer**.
3. Open **shop**, then **products**, then **Items**.

**You should see** your three items. Click one to see its JSON, including fields Azure added, like `_ts` (the time it was last changed).

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Free tier has already been applied to another Azure Cosmos DB account in this subscription` | Only one free-tier account is allowed per subscription | Delete the other one, or run step 2 with `--enable-free-tier false` and delete this lab the same day |
| `ServiceUnavailable ... high demand in Southeast Asia region` | Singapore is busy for new Cosmos DB accounts | Run steps 1 and 2 again with `export LOCATION=eastasia` (Hong Kong) |
| `DatabaseAccountNameExists` or `already in use` | Someone else has this name | Add a letter to `COSMOS` in step 1, for example `-lab07x` |
| `KeyError: 'COSMOS_ENDPOINT'` | Cloud Shell restarted and lost the variables | Run step 1 and step 5 again |
| `ModuleNotFoundError: No module named 'azure.cosmos'` | The library is not installed in this session | Run `pip install --user azure-cosmos` |
| `(NotFound) Resource Not Found` from the script | The database or container name differs from `shop` and `products` | Run step 3 again exactly as written |

## Check

```bash
bash labs/07-database/check.sh
```

**You should see:** `PASS: practicals-1a2b3c4d-lab07 is on the free tier with container products partitioned by /category`

## Clean up

```bash
bash labs/07-database/cleanup.sh
```

**You should see**, after up to 10 minutes: `Deleted resource group practicals-lab07-rg`

## New words

- **Cosmos DB:** Azure's managed database for JSON documents.
- **Container:** where items live, like a table.
- **Item:** one record, written as JSON.
- **Partition key:** a field that decides where an item is stored. Give it when you read for the cheapest reads.
- **RU (request unit):** the cost of one database action. Reading one small item by key costs about 1 RU.
- **Throughput (RU/s):** how many request units per second you have paid for.
- **Point read:** reading one item by its `id` and partition key.
- **Endpoint and key:** the database's address and its password.

## What you learned

- How to make a managed database with no servers to look after.
- The free tier must be chosen when the account is made, and only once per subscription.
- Reading by key is cheaper and faster than a query, so pick the partition key with care.

**Try it yourself:** add a fourth product in the `drink` category by editing the `PRODUCTS` list in `items.py`, then run `add` and `count` again. Hint: give it a new `id`, such as `"4"`.
