# Lab G06: Knowledge with citations (RAG)

## What you will build

A runbook search for the CloudOps assistant that works by **retrieval**: the runbooks are cut into chunks, each chunk is turned into a vector, and a question finds the closest chunks. Every answer names the chunks it came from:

```text
$ python lab-files/g06/knowledge.py ask "How do I free space on a full disk?"
Answer: From the runbook 'Disk full on a VM': 1. Find the full disk: `df -h`. ... [disk-full#1] 5. If the disk is still over 85 percent, raise a change request ... [disk-full#5] ...
Citations: disk-full#1, disk-full#5, disk-full#0
```

You measure it with 8 test questions (did the right runbook come back?), fix two misses, and keep the chunks in memory or in **Chroma**, a local vector database. The optional paid part runs the same search on three Google Cloud services and compares them.

## Before you start

- [ ] Labs G01 and G02 are done.
- [ ] You are in the `ai-agent-labs` folder.
- [ ] For the optional paid part only: the paid part of lab G01, and gcp-practicals lab 24 (BigQuery basics) helps.

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes | USD 0. **Optional paid part:** embeddings and BigQuery, under USD 0.01. RAG Engine can cost from about USD 0.09 an hour while its database runs: read the warning there. |

## Steps

### Step 1: Set up the shell

```bash
. gcp/.venv/bin/activate
export CLOUDOPS_MODEL=fake
mkdir -p lab-files/g06
cp -r gcp/G06-knowledge/${FROM:-start}/. lab-files/g06/
ls lab-files/g06
```

**You should see:** `knowledge.py  paid_rag.py`

### Step 2: Fill the gaps

Open `lab-files/g06/knowledge.py`.

**TODO 1** (in `chunks`): one chunk for the opening lines of each runbook, and one for each numbered step. Replace the two TODO comment lines with:

```python
        for n, text in enumerate(parts):
            out.append({"id": f"{book['id']}#{n}", "runbook": book["id"], "title": book["title"],
                        "text": f"{book['title']}. {text}"})
```

Each chunk starts with its runbook's title, so a step like "Find the full disk" still says which problem it belongs to. The id, `disk-full#1`, is what a person uses to check the answer.

**TODO 2** (in `search_runbooks`): put the chunk id after each piece of text. Replace the TODO lines and the `cited = ...` line with:

```python
        cited = " ".join(f"{h['text'].split('. ', 1)[-1]} [{h['id']}]" for h in same)
```

### Step 3: Index the runbooks

```bash
python lab-files/g06/knowledge.py index
```

**You should see:** `Indexed 47 chunks from 8 runbooks (memory store)`

The embedder in `knowledge.py` is a **hashing trick**: each word adds 1 to one of 256 slots, and the vector is scaled to length 1. It is free, needs no download, and gives the same vector every time. It matches words, not meanings. The paid part swaps in a real embedding model.

### Step 4: Search

```bash
python lab-files/g06/knowledge.py search "disk full"
```

**You should see:**

```text
0.686  [disk-full#1]  Disk full on a VM. 1. Find the full disk: `df -h`. Note the mount point that is 
0.625  [disk-full#5]  Disk full on a VM. 5. If the disk is still over 85 percent, raise a change reque
0.365  [disk-full#2]  Disk full on a VM. 2. Find the biggest folders: `sudo du -xh /var --max-depth=2 
```

The number is the **cosine similarity**: 1 means the same direction, 0 means nothing in common.

### Step 5: Measure, then fix the misses

`gcp/G06-knowledge/data/questions.jsonl` has 8 questions, each with the runbook that should answer it. They are worded the way people ask, not the way the runbooks are written. Run them first without help:

```bash
G06_EXPAND=0 python lab-files/g06/knowledge.py eval
```

**You should see** 6 hits and 2 misses:

```text
...
MISS  cost-spike               top 3: failed-deploy-rollback, disk-full, failed-deploy-rollback
MISS  service-down             top 3: cost-spike, high-cpu, expired-tls-cert
Hit rate at 3: 6/8
```

"The bill doubled" shares no word with the cost-spike runbook, and "the website returns errors" none with service-down. Now run it with the small synonym table in `knowledge.py` (`SYNONYMS`), which adds `cost budget` to a question that says `bill`, and so on:

```bash
python lab-files/g06/knowledge.py eval --min 8
```

**You should see:** `Hit rate at 3: 8/8`

This is the habit that matters: measure retrieval on its own, with questions in your users' words, before you judge the model's answers. A synonym table is the cheap fix; a real embedding model (paid part) learns synonyms from data.

### Step 6: Answer with citations

```bash
python lab-files/g06/knowledge.py ask "How do I free space on a full disk?"
```

**You should see:**

```text
cloudops_assistant: calls search_runbooks {"query": "How do I free space on a full disk?"}
cloudops_assistant: search_runbooks returned 1454 characters
Answer: From the runbook 'Disk full on a VM': 1. Find the full disk: `df -h`. Note the mount point that is over 90 percent. [disk-full#1] 5. If the disk is still over 85 percent, raise a change request to resize the disk. Resizing a prod disk needs a person to approve it. [disk-full#5] **When to use:** a disk usage alert fires above 90 percent, or an app logs `No space left on device`. **Approval needed:** no, for steps 1 to 4. Yes, for step 5 (resizing a disk in prod). `df -h` shows the mount point under 80 percent, and the alert clears within 10 minutes. [disk-full#0]
Citations: disk-full#1, disk-full#5, disk-full#0
```

And a question the runbooks cannot answer:

```bash
python lab-files/g06/knowledge.py ask "How do I bake bread?" | tail -2
```

**You should see:**

```text
Answer: No runbook matches. Try other words.
Citations: none
```

Saying "I do not know" when nothing matches is as important as citing when something does. The agent's instruction tells a real model the same: answer only from the chunks, cite each fact, or say no chunk answers.

### Step 7 (optional): Keep the chunks in Chroma

The memory store is rebuilt on every run. **Chroma** keeps the chunks and vectors in a folder, so you index once. Install it with `pip install -r gcp/requirements-optional.txt` first.

```bash
# needs chromadb
python lab-files/g06/knowledge.py index --store chroma
python lab-files/g06/knowledge.py eval --store chroma --min 8 | tail -1
du -sh lab-files/g06/chroma
```

**You should see:**

```text
Indexed 47 chunks from 8 runbooks (chroma store)
Hit rate at 3: 8/8
```

and a folder of a few hundred KB. Same vectors, same results: the store changes where vectors live, not which chunks come back.

## Optional paid part: real embeddings, BigQuery, RAG Engine

Three ways to do the same retrieval on Google Cloud, all in `asia-southeast1`:

| Option | You manage | Cost shape | Good for |
| --- | --- | --- | --- |
| BigQuery vector search | chunking, embeddings, the SQL | storage and bytes scanned; small tables stay in the free tier (10 GiB storage, 1 TiB queries a month) | data you already keep in BigQuery |
| RAG Engine | nothing but the files | the embedding model, plus a Spanner database (RagManagedDb) billed by the hour while provisioned | a managed corpus your agent queries with one tool |
| Agent Search (formerly Vertex AI Search) | nothing but the data store | per 1,000 queries, plus index storage (see its pricing page) | search over websites and large document sets, with ranking |

This part does the first two. Agent Search is set up in the console and is not part of this lab.

**Cost** (pricing pages checked December 2026). `gemini-embedding-001`: USD 0.15 a million input tokens. The 47 chunks and 8 questions are about 3,000 tokens: USD 0.0005 per run. BigQuery: inside the free tier. **RAG Engine:** the corpus itself is free, but its RagManagedDb runs on Spanner. On the Basic tier that is 100 processing units, at least USD 0.09 an hour (the us-central1 Spanner price; Singapore costs more), until you set the tier back to Unprovisioned in step 7. Do steps 5 to 7 in one sitting.

1. Do paid steps 1 and 2 of lab G01 if this is a new shell, then switch on the APIs:

   ```bash
   # real account only
   gcloud services enable aiplatform.googleapis.com bigquery.googleapis.com
   ```

2. Run the 8 questions on a real embedding model:

   ```bash
   # real account only
   cd lab-files/g06 && python paid_rag.py embed-eval; cd ../..
   ```

   **You should see** `Hit rate at 3 with gemini-embedding-001: 8/8`, without any synonym table. The model learned that "bill" and "cost" are close.

3. Load the chunks and their vectors into BigQuery, in a dataset in Singapore with the course labels, and search:

   ```bash
   # real account only
   cd lab-files/g06 && python paid_rag.py bigquery-load && python paid_rag.py bigquery-search "the bill doubled this week"; cd ../..
   ```

   **You should see** `Loaded 47 chunks into PROJECT.ai_agent_labs_g06.chunks`, then three `cost-spike` chunks. The search is one SQL query with `VECTOR_SEARCH(...)`: open `paid_rag.py` and read it.

4. Delete the dataset:

   ```bash
   # real account only
   cd lab-files/g06 && python paid_rag.py bigquery-delete; cd ../..
   ```

5. RAG Engine. Look at the tier first: Basic or Scaled means a Spanner database is already billed in this region of your project.

   ```bash
   # real account only
   cd lab-files/g06 && python paid_rag.py rag-engine-tier; cd ../..
   ```

   **You should see** `RAG Engine tier in asia-southeast1:` and a tier name. If it says `unprovisioned`, RAG Engine sets up its database when you make the first corpus, and that can take several minutes.

6. Make a corpus, upload the 8 runbooks (RAG Engine chunks and embeds them itself), and search:

   ```bash
   # real account only
   cd lab-files/g06 && python paid_rag.py rag-engine-create; cd ../..
   export CORPUS=projects/YOUR_PROJECT_NUMBER/locations/asia-southeast1/ragCorpora/YOUR_CORPUS_ID
   cd lab-files/g06 && python paid_rag.py rag-engine-search "$CORPUS" "The website returns errors for everyone"; cd ../..
   ```

   Use the corpus name that the first command printed. **You should see** chunks from `service-down`. To give an ADK agent this corpus as a tool, ADK has `VertexAiRagRetrieval`.

7. Delete the corpus, and stop the Spanner database:

   ```bash
   # real account only
   cd lab-files/g06 && python paid_rag.py rag-engine-delete "$CORPUS" && python paid_rag.py rag-engine-tier --unprovision; cd ../..
   ```

   **You should see** `Deleted projects/.../ragCorpora/...` and `RAG Engine tier in asia-southeast1: unprovisioned`. Unprovisioned deletes the data of every corpus in this region of the project. If you use RAG Engine for other work, skip `--unprovision` and delete only the corpus.

**Check nothing is left:** `bash gcp/cleanup-track.sh --lab g06` lists the BigQuery dataset and any corpus whose name starts with `ai-agent-labs-`.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Indexed 0 chunks from 8 runbooks` | TODO 1 is open | Step 2 |
| `Citations: none` for the disk question | TODO 2 is open | Step 2 |
| `Hit rate at 3: 6/8` with `--min 8`, and exit code 1 | `G06_EXPAND=0` is still set in your shell | `unset G06_EXPAND` |
| `ModuleNotFoundError: No module named 'chromadb'` | The optional package is not installed | `pip install -r gcp/requirements-optional.txt` |
| `google.api_core.exceptions.Forbidden: 403 Access Denied: ... bigquery.datasets.create` (paid part) | Your account cannot make datasets | Give yourself `roles/bigquery.admin` on the project for the lab |
| `RuntimeError: Operation ... failed to create RagCorpus` (paid part) | RAG Engine is still setting up its database, or the region is not supported | Wait five minutes and run again; check the tier with step 5 |

## Check

```bash
bash gcp/G06-knowledge/check.sh
```

**You should see:** `PASS: 8 of 8 questions find their runbook, and answers cite their chunks`

## Clean up

```bash
bash gcp/G06-knowledge/cleanup.sh
```

**You should see:** `Deleted lab-files/g06`

## New words

- **RAG (retrieval augmented generation):** find the right text first, then let the model answer from it.
- **Chunk:** a small piece of a document that is stored and found on its own.
- **Embedding:** a list of numbers that stands for a piece of text. Close texts get close vectors.
- **Cosine similarity:** how close two vectors point, from 0 (nothing alike) to 1 (the same).
- **Hit rate at 3:** how often the right document is in the top 3 results.
- **Citation:** the id of the chunk a fact came from, so a person can check it.
- **Vector database:** a store that finds the nearest vectors fast, such as Chroma, BigQuery vector search or RAG Engine's RagManagedDb.

## What you learned

- How to cut documents into chunks that still make sense alone.
- How to measure retrieval by itself, and fix misses before blaming the model.
- How to make an agent cite its sources, and say so when nothing matches.
- What BigQuery vector search and RAG Engine do for you, and what each costs.

**Try it yourself:** add a ninth question to a copy of `questions.jsonl` in your own words, for example "The certificate warning shows in the browser", and see if it finds `expired-tls-cert`. If not, add one entry to `SYNONYMS`, not more: every synonym can also pull the wrong runbook up.
