# Lab A06: Knowledge from runbooks, with citations

## What you will build

An agent that answers "how do I" questions from the team's runbooks, cites the exact chunk each fact came from, and says "I found nothing" instead of guessing:

```text
$ python3 lab-files/a06/rag.py ask "How do I fix a disk that is full?"
retrieved disk-full#3                score 0.399
retrieved disk-full#7                score 0.346
retrieved disk-full#2                score 0.278
Answer: 1. Find the full disk: `df -h`. ... [disk-full#3] 5. If the disk is still over 85 percent, ... [disk-full#7] ...
Citations: every citation is in the retrieved text
```

The free path does the whole flow on your machine: runbooks in S3 (moto), chunks, vectors, search, answer, citation check. The optional paid part builds the same thing in AWS: a **Bedrock Knowledge Base** that stores its vectors in **Amazon S3 Vectors**.

## Before you start

- [ ] Lab [A02](A02-first-strands-agent.md) is done.
- [ ] You know what plain RAG is (retrieve some text, put it in the prompt). This lab is about doing it so that answers can be checked.
- [ ] For the optional paid part only: [aws-practicals](../../aws/index.md) labs 01 to 04 (account, CLI, IAM, and S3 storage).

## Time and cost

| Time | Cost |
| --- | --- |
| 45 minutes, plus 40 minutes for the paid part | USD 0 for the steps. The optional paid part costs less than USD 0.05 if you delete it the same day. |

## Steps

### Step 1: Set up the shell and copy the start file

```bash
. .venv/bin/activate
export CLOUDOPS_STATE_DIR=lab-files/a06/state
mkdir -p lab-files/a06
cp aws/A06-knowledge/start/rag.py lab-files/a06/
echo "Model: ${CLOUDOPS_MODEL:-fake}"
```

**You should see:** `Model: fake`

### Step 2: Ingest the runbooks

**Ingest** is everything that happens before the first question: store the documents, cut them into **chunks**, turn each chunk into a **vector**, and save the vectors in an **index**. Read `ingest` in `lab-files/a06/rag.py`: it uses a fake S3 from moto, so the upload and download are real boto3 calls that never leave your machine.

```bash
python3 lab-files/a06/rag.py ingest
```

**You should see:**

```text
Uploaded 8 runbooks to s3://cloudops-runbooks-local/runbooks/ (moto)
Indexed 63 chunks into lab-files/a06/index.json
```

Each chunk is one paragraph or one numbered step, and gets an id such as `disk-full#3`: the runbook's name and the chunk's number. That id is what the answer cites.

Here a vector is a list of words with weights (rare words weigh more). A Knowledge Base uses an **embedding model** instead, which turns text into 1,024 numbers that capture meaning, so "disk is full" also finds "no space left". The search works the same way: the chunks whose vectors point most nearly the same way as the question's vector win.

### Step 3: Retrieve the best chunks

Fill `TODO 1` in `retrieve_local`:

```python
    scored.sort(key=lambda c: c["score"], reverse=True)
    return [c for c in scored[:top_k] if c["score"] >= MIN_SCORE]
```

The second line does two jobs: it keeps the best `top_k`, and it drops chunks that score below `MIN_SCORE`. Without that floor, every question gets three chunks, even a question the runbooks know nothing about.

### Step 4: Answer with a citation after every fact

Fill `TODO 2` in `grounded_answer`:

```python
    return " ".join(f"{c['text']} [{c['id']}]" for c in chunks)
```

The fake model answers with exactly this text. A real model writes its own sentences; the system prompt in `ask` tells it to put the chunk id after each fact, in the same `[id]` form.

### Step 5: Ask three questions

```bash
python3 lab-files/a06/rag.py ask "How do I fix a disk that is full?"
python3 lab-files/a06/rag.py ask "What should I do about replica lag on a database?"
python3 lab-files/a06/rag.py ask "How do I bake sourdough bread?"
```

**You should see:**

```text
retrieved disk-full#3                score 0.399
retrieved disk-full#7                score 0.346
retrieved disk-full#2                score 0.278
Answer: 1. Find the full disk: `df -h`. Note the mount point that is over 90 percent. [disk-full#3] 5. If the disk is still over 85 percent, raise a change request to resize the disk. Resizing a prod disk needs a person to approve it. [disk-full#7] **Approval needed:** no, for steps 1 to 4. Yes, for step 5 (resizing a disk in prod). [disk-full#2]
Citations: every citation is in the retrieved text
retrieved database-replica-lag#7     score 0.677
retrieved database-replica-lag#3     score 0.664
retrieved database-replica-lag#6     score 0.608
Answer: Lag is under 5 seconds and the status is running. [database-replica-lag#7] 1. Check the replica status and its lag metric in the monitoring console. [database-replica-lag#3] 4. If the lag keeps growing for 30 minutes, raise a change request to rebuild the replica. A person must approve it. [database-replica-lag#6]
Answer: I found nothing in the runbooks about that, so I will not guess.
Citations: none needed, nothing was retrieved
```

Look at the replica lag answer: the top chunk is the runbook's **Check** line ("Lag is under 5 seconds"), not a step. Word overlap is a weak judge of meaning. That is why real systems use embedding models, and why you measure retrieval with test questions (lab A10) instead of trusting it.

### Step 6: Catch a citation that is not true

`check_citations` checks the answer against what was really retrieved. A model can make up an id, or cite a chunk that says something else. Try a made-up one:

```bash
python3 - <<'PY'
import sys
sys.path.insert(0, "lab-files/a06")
from rag import check_citations, retrieve_local

chunks = retrieve_local("How do I fix a disk that is full?")
print(check_citations("Restart the VM first. [high-cpu#4]", chunks))
print(check_citations("Clear the logs.", chunks))
PY
```

**You should see:**

```text
['high-cpu#4 was not retrieved']
['the answer cites nothing']
```

A check like this is cheap and runs on every answer. Lab A07 adds a stronger one: Bedrock Guardrails' grounding check, which asks a model whether the answer is supported by the source text.

## Optional paid part: Bedrock Knowledge Base on S3 Vectors

You build the same pipeline in AWS. The runbooks go in an S3 bucket. A Knowledge Base cuts them into chunks, embeds each one with Amazon Titan Text Embeddings V2, and stores the vectors in an S3 Vectors index. Your agent then calls the Knowledge Base's `Retrieve` API instead of `retrieve_local`.

```text
S3 bucket (runbooks) --ingestion job--> Titan Embeddings V2 --> S3 Vectors index <--Retrieve-- your agent
```

| What | Price in ap-southeast-1 | This part |
| --- | --- | --- |
| Titan Text Embeddings V2 | USD 0.028 per 1 million input tokens | about 5,000 tokens to ingest, plus each question |
| S3 Vectors storage | USD 0.066 per GB-month | under 1 MB |
| S3 Vectors writes (PUT) | USD 0.219 per GB uploaded | under 1 MB |
| S3 Vectors queries | USD 0.0027 per 1,000 requests, plus a small fee per GB processed | about 10 |
| S3 Standard for the runbooks | about USD 0.025 per GB-month | 15 KB |
| Amazon Nova Lite tokens | USD 0.081 in, USD 0.324 out, per 1 million | about 10,000 tokens |
| **Total** | | **less than USD 0.05** |

Prices from the [Amazon Bedrock pricing page](https://aws.amazon.com/bedrock/pricing/), the [Amazon S3 pricing page](https://aws.amazon.com/s3/pricing/) (S3 Vectors tab) and the AWS Price List API for `ap-southeast-1`, read on 25 December 2026. Knowledge Bases themselves have no extra charge; you pay for the model calls and the vector store. Unlike OpenSearch Serverless, S3 Vectors has no hourly minimum, which is why this lab uses it.

**P1. Names and files.** Every name has your account ID in it, because S3 bucket names are global.

```bash
# real account only
export AWS_REGION=ap-southeast-1
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
echo "ACCOUNT=$ACCOUNT" > lab-files/a06/paid.env
for f in kb-trust kb-permissions storage data-source; do
  sed "s/ACCOUNT_ID/${ACCOUNT}/g" "aws/A06-knowledge/kb/$f.json" > "lab-files/a06/$f.json"
done
ls lab-files/a06/*.json
```

**You should see** `data-source.json`, `index.json`, `kb-permissions.json`, `kb-trust.json` and `storage.json`.

**P2. Put the runbooks in S3.**

```bash
# real account only
aws s3api create-bucket --bucket "cloudops-runbooks-${ACCOUNT}" \
  --create-bucket-configuration LocationConstraint=ap-southeast-1
aws s3api put-bucket-tagging --bucket "cloudops-runbooks-${ACCOUNT}" \
  --tagging 'TagSet=[{Key=course,Value=ai-agent-labs},{Key=lab,Value=a06}]'
aws s3 cp shared/scenario/runbooks/ "s3://cloudops-runbooks-${ACCOUNT}/runbooks/" --recursive
```

**You should see** eight `upload:` lines.

**P3. Make the vector bucket and index.** Titan V2 makes vectors of 1,024 numbers, so the index has `--dimension 1024`. The Knowledge Base keeps each chunk's text in metadata keys it names itself; marking them not filterable keeps the index small.

```bash
# real account only
aws s3vectors create-vector-bucket --vector-bucket-name "cloudops-vectors-${ACCOUNT}" \
  --tags course=ai-agent-labs,lab=a06
aws s3vectors create-index --vector-bucket-name "cloudops-vectors-${ACCOUNT}" --index-name runbooks \
  --data-type float32 --dimension 1024 --distance-metric cosine \
  --metadata-configuration '{"nonFilterableMetadataKeys":["AMAZON_BEDROCK_TEXT","AMAZON_BEDROCK_METADATA"]}'
aws s3vectors list-indexes --vector-bucket-name "cloudops-vectors-${ACCOUNT}" --query "indexes[].indexName" --output text
```

**You should see:** `runbooks`

**P4. Make the Knowledge Base's role.** It may read the runbooks bucket, call the embedding model, and use the index. Nothing else.

```bash
# real account only
aws iam create-role --role-name cloudops-a06-kb-role \
  --assume-role-policy-document file://lab-files/a06/kb-trust.json \
  --tags Key=course,Value=ai-agent-labs Key=lab,Value=a06 --query Role.Arn --output text
aws iam put-role-policy --role-name cloudops-a06-kb-role --policy-name runbooks-kb \
  --policy-document file://lab-files/a06/kb-permissions.json
sleep 10
```

**You should see** the role's ARN.

**P5. Create the Knowledge Base and its data source.**

```bash
# real account only
KB_ID=$(aws bedrock-agent create-knowledge-base --name cloudops-runbooks \
  --role-arn "arn:aws:iam::${ACCOUNT}:role/cloudops-a06-kb-role" \
  --knowledge-base-configuration file://aws/A06-knowledge/kb/kb-config.json \
  --storage-configuration file://lab-files/a06/storage.json \
  --tags course=ai-agent-labs,lab=a06 --query knowledgeBase.knowledgeBaseId --output text)
echo "KB_ID=$KB_ID" >> lab-files/a06/paid.env
until [ "$(aws bedrock-agent get-knowledge-base --knowledge-base-id "$KB_ID" --query knowledgeBase.status --output text)" = ACTIVE ]; do sleep 5; done
DS_ID=$(aws bedrock-agent create-data-source --knowledge-base-id "$KB_ID" --name runbooks \
  --data-source-configuration file://lab-files/a06/data-source.json --query dataSource.dataSourceId --output text)
echo "DS_ID=$DS_ID" >> lab-files/a06/paid.env
echo "Knowledge base $KB_ID, data source $DS_ID"
```

**You should see:** `Knowledge base ABCDEFGHIJ, data source KLMNOPQRST` with your own ids.

**P6. Ingest.** The ingestion job reads the bucket, chunks the files (300 tokens each by default), embeds them and writes the vectors.

```bash
# real account only
JOB_ID=$(aws bedrock-agent start-ingestion-job --knowledge-base-id "$KB_ID" --data-source-id "$DS_ID" \
  --query ingestionJob.ingestionJobId --output text)
until [[ "$(aws bedrock-agent get-ingestion-job --knowledge-base-id "$KB_ID" --data-source-id "$DS_ID" \
  --ingestion-job-id "$JOB_ID" --query ingestionJob.status --output text)" =~ ^(COMPLETE|FAILED)$ ]]; do sleep 10; done
aws bedrock-agent get-ingestion-job --knowledge-base-id "$KB_ID" --data-source-id "$DS_ID" \
  --ingestion-job-id "$JOB_ID" --query "ingestionJob.[status,statistics.numberOfNewDocumentsIndexed]" --output text
```

**You should see:** `COMPLETE	8` after a minute or two.

**P7. Retrieve from the CLI, then from your agent.**

```bash
# real account only
aws bedrock-agent-runtime retrieve --knowledge-base-id "$KB_ID" \
  --retrieval-query text="the app says no space left on device" \
  --query "retrievalResults[].[score,location.s3Location.uri]" --output text
CLOUDOPS_MODEL=bedrock python3 lab-files/a06/rag.py --kb "$KB_ID" ask "The app says no space left on device. What do I do?"
```

**You should see** `disk-full.md` at the top of the CLI list, even though the question shares almost no words with "Disk full on a VM": that is the embedding model at work. Then the agent's answer with citations such as `[disk-full#1]`, and `Citations: every citation is in the retrieved text`. Here the number after `#` is the result's rank, because the Knowledge Base chunks the files its own way.

**P8. Delete it all.** `cleanup.sh` reads `paid.env` and deletes the data source, the Knowledge Base, the vector index and bucket, the runbooks bucket and the role.

```bash
# real account only
bash aws/A06-knowledge/cleanup.sh
```

**You should see** one `Deleted` line for each, then `Deleted lab-files/a06`.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `FileNotFoundError: ... lab-files/a06/index.json` | You asked before you ingested | Do step 2 |
| Three chunks for the bread question | `TODO 1` keeps chunks below `MIN_SCORE` | Copy the `TODO 1` code again |
| `Citations: the answer cites nothing` | `TODO 2` returns text without ids | Do step 4 |
| `BucketAlreadyOwnedByYou` | The bucket is left from an earlier try | Go on to the next command |
| `ValidationException: ... dimension` from the ingestion job | The index's dimension does not match the embedding model | Delete the index and make it again with `--dimension 1024` |
| `AccessDeniedException` in the ingestion job's `failureReasons` | The role is missing a permission, or was not ready | Check `kb-permissions.json` has your account ID, wait a minute, start the job again |
| `Filterable metadata must have at most 2048 bytes` | The index was made without the non-filterable keys | Make the index again with `--metadata-configuration` as in P3 |
| `retrievalResults` is empty | The ingestion job has not finished, or failed | Run the `get-ingestion-job` command again |

## Check

```bash
bash aws/A06-knowledge/check.sh
```

**You should see:** `PASS: ingest builds the index, answers cite retrieved chunks, and an off-topic question gets no made-up answer`

## Clean up

```bash
bash aws/A06-knowledge/cleanup.sh
```

**You should see:** `Deleted lab-files/a06`. If you did the paid part, first a `Deleted` line for each AWS resource.

## New words

- **Ingest:** store documents, cut them into chunks, embed the chunks, and save the vectors in an index.
- **Chunk:** a small piece of a document that can be found and cited on its own.
- **Embedding model:** a model that turns text into a vector of numbers, so that texts with close meanings get close vectors.
- **Vector index:** a store that finds the vectors nearest to a question's vector. S3 Vectors is one; so is the local `index.json`.
- **Knowledge Base:** Bedrock's managed RAG: it runs ingestion jobs and answers `Retrieve` calls.
- **Citation:** the id of the chunk a fact came from, so a person (or a check) can confirm it.
- **Grounded answer:** an answer that only says what the retrieved text says.

## What you learned

- The parts of RAG: ingest, chunk, embed, index, retrieve, answer.
- Why a score floor matters: it lets the agent say "I found nothing" instead of guessing.
- How to cite chunks, and how to check every citation in code.
- How to build the same thing with a Bedrock Knowledge Base on S3 Vectors.

**Try it yourself:** set `MIN_SCORE` to `0.05` and ask the bread question again. Then set it to `0.5` and ask the disk question. Find the value where both behave. That trade-off is the same with a real embedding model; only the numbers change.
