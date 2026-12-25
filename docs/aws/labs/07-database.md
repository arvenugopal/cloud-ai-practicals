# Lab 07: Database

## What you will build

A DynamoDB table that stores notes for different users, and the commands to add, read, change, find and delete them.

## Before you start

- [ ] Labs 01 to 03 are done.
- [ ] You are in CloudShell as your admin user, in `~/aws-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 30 minutes | Free tier. DynamoDB's always-free tier includes 25 GB of storage and 25 read and 25 write capacity units. This table uses 5 of each. |

## Steps

### Step 1: Set up the shell

```bash
export AWS_REGION=ap-southeast-1
TABLE=practicals-notes
echo "Table: $TABLE"
```

**You should see:** `Table: practicals-notes`

### Step 2: Make the table

Every item needs a key. Here the key has two parts: the **partition key** `user` (who owns the note) and the **sort key** `note_id` (which note). Together they must be unique.

```bash
aws dynamodb create-table --table-name "$TABLE" \
  --attribute-definitions AttributeName=user,AttributeType=S AttributeName=note_id,AttributeType=S \
  --key-schema AttributeName=user,KeyType=HASH AttributeName=note_id,KeyType=RANGE \
  --provisioned-throughput ReadCapacityUnits=5,WriteCapacityUnits=5 \
  --tags Key=Project,Value=aws-practicals Key=Lab,Value=07 \
  --query TableDescription.TableStatus --output text
aws dynamodb wait table-exists --table-name "$TABLE"
echo "Table is ready"
```

**You should see:** `CREATING`, then after a few seconds `Table is ready`.

`S` means the value is a string (text). `HASH` is the partition key and `RANGE` is the sort key.

### Step 3: Add three notes

DynamoDB writes each value with its type, for example `{"S": "text"}` for a string or `{"N": "3"}` for a number.

```bash
aws dynamodb put-item --table-name "$TABLE" --item \
  '{"user":{"S":"asha"},"note_id":{"S":"001"},"text":{"S":"Buy milk"},"done":{"BOOL":false}}'
aws dynamodb put-item --table-name "$TABLE" --item \
  '{"user":{"S":"asha"},"note_id":{"S":"002"},"text":{"S":"Finish lab 07"},"done":{"BOOL":false}}'
aws dynamodb put-item --table-name "$TABLE" --item \
  '{"user":{"S":"ben"},"note_id":{"S":"001"},"text":{"S":"Call the bank"},"done":{"BOOL":true}}'
echo "Added 3 notes"
```

**You should see:** `Added 3 notes`

### Step 4: Read one note by its full key

```bash
aws dynamodb get-item --table-name "$TABLE" \
  --key '{"user":{"S":"asha"},"note_id":{"S":"002"}}' \
  --query "Item.text.S" --output text
```

**You should see:** `Finish lab 07`

### Step 5: Find all notes for one user

A **query** finds items by partition key. It is fast because DynamoDB knows exactly where to look.

```bash
aws dynamodb query --table-name "$TABLE" \
  --key-condition-expression "#u = :u" \
  --expression-attribute-names '{"#u":"user"}' \
  --expression-attribute-values '{":u":{"S":"asha"}}' \
  --query "Items[].[note_id.S,text.S]" --output table
```

**You should see:**

```text
------------------------------
|            Query           |
+------+---------------------+
|  001 |  Buy milk           |
|  002 |  Finish lab 07      |
+------+---------------------+
```

`#u` is a stand-in for the word `user`, because `user` is a reserved word in DynamoDB.

### Step 6: Mark a note as done

```bash
aws dynamodb update-item --table-name "$TABLE" \
  --key '{"user":{"S":"asha"},"note_id":{"S":"002"}}' \
  --update-expression "SET done = :d" \
  --expression-attribute-values '{":d":{"BOOL":true}}' \
  --return-values UPDATED_NEW --query "Attributes.done.BOOL" --output text
```

**You should see:** `True`

### Step 7: Delete a note and count what is left

```bash
aws dynamodb delete-item --table-name "$TABLE" \
  --key '{"user":{"S":"asha"},"note_id":{"S":"001"}}'
aws dynamodb scan --table-name "$TABLE" --select COUNT --query Count --output text
```

**You should see:** `2`

A **scan** reads the whole table. It is fine for a tiny table, but slow and costly on a big one. Use a query when you can.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `ResourceInUseException: Table already exists` | You made the table before | Carry on with step 3 |
| `ResourceNotFoundException` | The table name is wrong, or `$TABLE` is empty in a new shell | Run step 1 again |
| `ValidationException: One or more parameter values were invalid: Missing the key` | An item lacks `user` or `note_id` | Every item needs both key parts |
| `ValidationException ... reserved keyword: user` | You wrote `user` directly in an expression | Use `#u` with `--expression-attribute-names`, as in step 5 |
| `Error parsing parameter '--item': Invalid JSON` | A quote or brace went missing while copying | Copy the whole command again |

## Check

```bash
bash labs/07-database/check.sh
```

**You should see:** `PASS: table practicals-notes is active and has 2 notes`

## Clean up

```bash
bash labs/07-database/cleanup.sh
```

**You should see:** `Deleted table practicals-notes`

## New words

- **DynamoDB:** AWS's managed key-value and document database. No servers to run.
- **Item:** one record in a table, like one row.
- **Partition key:** the main part of the key. It decides where the item is stored.
- **Sort key:** the second part of the key. It orders items with the same partition key.
- **Query:** find items by key. Fast.
- **Scan:** read every item. Slow on big tables.
- **Capacity units:** how many reads and writes per second the table can do.

## What you learned

- How to design a simple two-part key around the question you will ask ("all notes for one user").
- The difference between get, query and scan.
- That a managed database needs no server, patching or backups to set up by hand.

**Try it yourself:** add a note for `ben` with a number attribute `priority` set to `1`, using `{"N":"1"}`.
