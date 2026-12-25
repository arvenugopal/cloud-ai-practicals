# Lab 07: Database

## What you will build

A **Firestore** database in Singapore, and a short Python program that adds, reads, searches, changes and deletes records in it.

## Before you start

- [ ] Labs 01 and 02 are done.
- [ ] You are in Cloud Shell, in `~/gcp-practicals`.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. Firestore is always free up to 1 GiB stored, 50,000 reads, 20,000 writes and 20,000 deletes a day per project. This lab uses about 20 of each. |

## How Firestore stores data

Firestore is a **NoSQL document database**. There are no tables with fixed columns. Instead:

- A **document** is one record, like one book. It holds **fields**, like `title` and `year`, and has an ID, like `b1`.
- A **collection** is a group of documents, like `practicals-books`.
- Two documents in the same collection may have different fields.

```text
practicals-books        (collection)
  b1                    (document)
    title: "Things Fall Apart"
    author: "Chinua Achebe"
    year: 1958
```

## Steps

### Step 1: Set up the shell

```bash
export PROJECT_ID=$(gcloud config get project)
export REGION=asia-southeast1
mkdir -p lab-files
gcloud services enable firestore.googleapis.com
echo "Project: $PROJECT_ID  Region: $REGION"
```

**You should see:** `Project: practicals-1225-a1b2c3  Region: asia-southeast1`

### Step 2: Make the database

Each project can have one free Firestore database, called `(default)`. You choose its region once, and you cannot change it later.

```bash
gcloud firestore databases create --location="$REGION" --type=firestore-native
```

**You should see** a few lines about the new database, including these:

```text
response:
  '@type': type.googleapis.com/google.firestore.admin.v1.Database
  locationId: asia-southeast1
  name: projects/practicals-1225-a1b2c3/databases/(default)
  type: FIRESTORE_NATIVE
```

If you see `done: false` instead, the database is still being made. Wait a minute before step 3.

### Step 3: Look at the database

```bash
gcloud firestore databases describe --database="(default)" \
  --format="yaml(name, locationId, type)"
```

**You should see:**

```text
locationId: asia-southeast1
name: projects/practicals-1225-a1b2c3/databases/(default)
type: FIRESTORE_NATIVE
```

### Step 4: Get the Python library

Programs talk to Firestore through a **client library**. A **virtual environment** (venv) is a private folder for Python libraries, so this lab does not change anything else on Cloud Shell.

```bash
python3 -m venv lab-files/venv
. lab-files/venv/bin/activate
pip install --quiet google-cloud-firestore
python3 -c "import google.cloud.firestore; print('google-cloud-firestore is ready')"
```

**You should see:** `google-cloud-firestore is ready`. Your prompt now starts with `(venv)`.

### Step 5: Read the program

```bash
cat labs/07-database/items.py
```

**You should see** a short program in five parts, each with a comment:

1. **Add** three books with `set()`.
2. **Read** one book by its ID with `get()`.
3. **Query** the books from 1990 or later with `where()`.
4. **Update** one field of one book with `update()`.
5. **Delete** one book with `delete()`, then list what is left with `stream()`.

It signs in with your Cloud Shell login and uses the project in `$PROJECT_ID`.

### Step 6: Run the program

```bash
# real account only
python3 labs/07-database/items.py
```

**You should see:**

```text
1. Added 3 books
2. Read b2: The God of Small Things by Arundhati Roy
3. Books from 1990 or later: The God of Small Things, The Ministry for the Future
4. Updated b1: read = True
5. Deleted b3. Left: b1, b2
```

It is safe to run it again. `set()` writes the same three books again, so you see the same five lines.

### Step 7: See your data in the console

1. In the console search bar, type **Firestore** and open it.
2. Click **(default)**, then **Firestore Studio** in the left menu if it is not already open.
3. Click the collection **practicals-books**, then the document **b1**.

**You should see** the fields `author`, `read`, `title` and `year`. Only `b1` has `read`, because only `b1` was updated. You can add, change and delete documents here by clicking, too.

### Step 8: Leave the virtual environment

```bash
deactivate 2>/dev/null || true
echo "Back to the normal Python"
```

**You should see:** `Back to the normal Python`. The `(venv)` at the start of your prompt is gone.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Database '(default)' already exists` | You made it before | Fine. Go on with step 3 |
| `The database (default) does not exist for project ...` | Step 2 did not finish, or the clean-up ran | Run step 2 again and wait a minute |
| `This project already has a database in Datastore mode` | The project's database was made in the older Datastore mode | Use a new project for this lab, or read the [Firestore modes page](https://cloud.google.com/datastore/docs/firestore-or-datastore) |
| `KeyError: 'PROJECT_ID'` | The variable is empty because Cloud Shell restarted | Run step 1 again |
| `ModuleNotFoundError: No module named 'google'` | The virtual environment is not active | Run the `. lab-files/venv/bin/activate` line from step 4 again |
| `403 Missing or insufficient permissions` | You are not signed in as the project Owner | Check `gcloud config get account` |
| `FAILED_PRECONDITION: The query requires an index` | Only for queries on two or more fields. This lab does not need one | Copy `items.py` again from the repo |

## Check

```bash
bash labs/07-database/check.sh
```

**You should see:** `PASS: Firestore (default) is a Native database in asia-southeast1`

## Clean up

The clean-up deletes the whole `(default)` database with all its documents.

```bash
bash labs/07-database/cleanup.sh
```

**You should see:** `Deleted Firestore database (default) and the lab 07 virtual environment`

## New words

- **Firestore:** Google Cloud's managed NoSQL document database.
- **NoSQL:** a database without fixed tables and columns.
- **Document:** one record, with fields and an ID.
- **Collection:** a group of documents.
- **Field:** one named value in a document, like `year: 1958`.
- **Query:** a search, like "every book from 1990 or later".
- **Index:** a sorted list that makes queries fast. Firestore makes one for every single field by itself.
- **Client library:** a package that lets a program talk to a Google Cloud service.
- **Virtual environment (venv):** a private folder of Python libraries for one project.

## What you learned

- Firestore keeps documents in collections, and documents can differ from each other.
- A program adds, reads, queries, updates and deletes documents with a few lines of code.
- The free daily amounts are large enough for learning and small apps.

**Try it yourself:** add a fourth book with your favourite title in Firestore Studio, then change the query in `items.py` to `">=", 1950` and run the program again. Which books does step 3 print now?
