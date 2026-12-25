# Lab Z06: Knowledge with agentic retrieval and citations

## What you will build

A knowledge tool for the CloudOps agent that answers from the runbooks and **cites** every step it uses:

```text
$ python3 lab-files/z06/knowledge.py "The disk on web-01 is full and then the service went down. What do I do?"
Step 1: Find the full disk: `df -h`. Note the mount point that is over 90 percent. [1] Step 2: Find the biggest folders: ... [2] Step 1: Check the load balancer: are any targets healthy? ... [3] Step 2: Check the VMs behind it: ... [4]
Sources: [1] Disk full on a VM (disk-full-step1); [2] Disk full on a VM (disk-full-step2); [3] Service down (service-down-step1); [4] Service down (service-down-step2)
```

Plain retrieval runs one search for the whole question. **Agentic retrieval** first plans: it splits the question into sub-queries, searches for each, merges the hits and numbers them. That is how one question about two problems finds both runbooks. The optional paid part does the same in **Foundry IQ**, the knowledge layer of Microsoft Foundry, built on Azure AI Search.

## Before you start

- [ ] Labs [Z01](Z01-model-calls.md) and [Z02](Z02-first-agent.md) are done.
- [ ] You know the shared runbooks in `shared/scenario/runbooks/` (lab S1 used them through `search_runbooks`).
- [ ] For the optional paid part: [azure-practicals](../../azure/index.md) labs 01 to 03.

## Time and cost

| Time | Cost |
| --- | --- |
| 40 minutes free part, 25 minutes paid part | USD 0 for the free part. The paid part uses the Azure AI Search **Free** tier (USD 0, one per subscription). If your region's Free tier cannot hold a knowledge base, Basic costs USD 0.101 an hour in Southeast Asia; delete it the same hour. |

## Steps

### Step 1: Set up the shell

```bash
. .venv/bin/activate
export CLOUDOPS_MODEL=fake
mkdir -p lab-files/z06
cp azure/Z06-knowledge/start/knowledge.py lab-files/z06/knowledge.py
grep -n "TODO" lab-files/z06/knowledge.py || echo "No TODO left: the gaps are filled."
```

**You should see** two gaps: `TODO 1` in `agentic_retrieve` and `TODO 2` in `cited_answer`.

### Step 2: Look at the chunks

A runbook is too long to cite as a whole. `chunk_runbooks()` cuts each one into one chunk per numbered step, with an ID like `disk-full-step1`, so a citation points at the exact step.

```bash
python3 -c "
import sys; sys.path.insert(0, 'lab-files/z06')
from knowledge import chunk_runbooks
chunks = chunk_runbooks()
print(len(chunks), 'chunks'); print(chunks[0])"
```

**You should see** `39 chunks`, then the first chunk with `id`, `runbook`, `title`, `context` (the runbook's "When to use" line, searched but not quoted) and `content`.

### Step 3: Fill gap 1, search each sub-query and merge

`plan()` splits the question. `score()` ranks chunks for one query, with rare words counting more (the same idea as BM25). Replace the `pass` line under `# TODO 1` with:

```python
    for sub_query in plan(question):
        for chunk in score(sub_query, chunks, top=per_query):
            if chunk["id"] not in {h["id"] for h in hits}:
                hits.append(chunk)
```

### Step 4: Fill gap 2, number the hits

Replace the `pass` line under `# TODO 2` with:

```python
    for number, hit in enumerate(hits, 1):
        lines.append(f"{hit['content']} [{number}]")
```

Stuck? Copy the finished file:

```bash
cp azure/Z06-knowledge/solution/knowledge.py lab-files/z06/knowledge.py
```

### Step 5: See the plan and the hits

```bash
python3 lab-files/z06/knowledge.py --plan "The disk on web-01 is full and then the service went down. What do I do?"
```

**You should see:**

```text
Sub-queries: ['The disk on web-01 is full', 'the service went down. What do I do']
[1] disk-full-step1: Step 1: Find the full disk: `df -h`. Note the mount point that is over
[2] disk-full-step2: Step 2: Find the biggest folders: `sudo du -xh /var --max-depth=2 | so
[3] service-down-step1: Step 1: Check the load balancer: are any targets healthy? The inventor
[4] service-down-step2: Step 2: Check the VMs behind it: are they running? A stopped VM explai
```

Now compare with plain retrieval, one search for the whole question. Change `per_query=2` to see more, or run:

```bash
python3 -c "
import sys; sys.path.insert(0, 'lab-files/z06')
from knowledge import chunk_runbooks, score
for c in score('The disk on web-01 is full and then the service went down. What do I do?', chunk_runbooks(), top=4):
    print(c['id'])"
```

**You should see** mostly `disk-full` steps. One search for two problems favours the problem with more matching words. Planning first gives each problem its own search.

### Step 6: Ask the agent

```bash
python3 lab-files/z06/knowledge.py "The disk on web-01 is full and then the service went down. What do I do?"
python3 lab-files/z06/knowledge.py "How do I renew an expiring TLS certificate?"
```

**You should see** answers whose every sentence ends with a `[n]`, and a `Sources:` line that maps each number to a runbook step.

### Step 7: A question the runbooks do not cover

```bash
python3 lab-files/z06/knowledge.py "What is the weather in Paris?"
```

**You should see:** `No runbook covers that. I will not guess.` A knowledge tool that says "not found" is worth more than one that always returns something.

### Step 8 (optional): A real model writes the answer

```bash
# needs ollama
CLOUDOPS_MODEL=ollama python3 lab-files/z06/knowledge.py "Replica lag is high on db-orders-replica. What do I check first?"
```

**You should see** an answer in the model's own words that still carries `[1]`-style citations, because the instructions ask for them and the tool returns them.

## Optional paid part: Foundry IQ (Azure AI Search knowledge base)

You put the same chunks in an Azure AI Search index, and make a **knowledge source** and a **knowledge base** on it. That knowledge base is what Foundry IQ uses, and what a Foundry agent can connect to. The knowledge base here uses **minimal reasoning effort**: no model call inside AI Search. Your `plan()` sends the sub-queries as **intents**, so the paid part costs nothing beyond the search service.

| What | Price in Southeast Asia (Azure retail price list, December 2026) |
| --- | --- |
| Azure AI Search, Free tier | USD 0 (one free service per subscription, limited storage and queries) |
| Azure AI Search, Basic (only if Free cannot hold the knowledge base) | USD 0.101 an hour |
| Agentic retrieval tokens on Free | USD 0 (free meter) |

Southeast Asia supports agentic retrieval and semantic ranker (Foundry IQ region list, December 2026).

### Step P1: Make the search service

```bash
# real account only
. azure/lib/paid-env.sh
export SEARCH_NAME="agentlabs-search-${AZ_SUFFIX}"
az group create --name "$AZ_RG" --location "$AZ_LOCATION" --tags course=ai-agent-labs track=azure lab=z06
az search service create --name "$SEARCH_NAME" --resource-group "$AZ_RG" --location "$AZ_LOCATION" \
  --sku free --semantic-search free --tags course=ai-agent-labs track=azure lab=z06
```

**You should see** JSON with `"provisioningState": "succeeded"`. If it says you already have a free service, use that one or `--sku basic`.

### Step P2: Endpoint and key, in this shell only

```bash
# real account only
export SEARCH_ENDPOINT="https://${SEARCH_NAME}.search.windows.net"
SEARCH_ADMIN_KEY=$(az search admin-key show --service-name "$SEARCH_NAME" --resource-group "$AZ_RG" \
  --query primaryKey -o tsv)
export SEARCH_ADMIN_KEY
```

The key lives only in this shell's memory. Never write it into a file in the repo.

### Step P3: Make the index and the knowledge base, then ask

```bash
# real account only
cp azure/Z06-knowledge/solution/foundry_iq.py lab-files/z06/foundry_iq.py
python3 lab-files/z06/foundry_iq.py --setup
python3 lab-files/z06/foundry_iq.py "The disk on web-01 is full and then the service went down. What do I do?"
```

**You should see** `Uploaded 39 chunks. Knowledge base cloudops-kb is ready.`, then passages from both runbooks with `[n]` citations and a `Sources:` line of chunk IDs. The order may differ from the free part: AI Search ranks with its own BM25 and semantic ranker.

### Step P4 (optional): Connect it to a Foundry agent

In the [Foundry portal](https://ai.azure.com), open your project, then **Agents**, create or open an agent, and under **Knowledge** add **Foundry IQ** with the `cloudops-kb` knowledge base. Ask the agent a runbook question in the playground. Its answers now cite the same chunk IDs.

### Step P5: Clean up

```bash
# real account only
python3 lab-files/z06/foundry_iq.py --teardown
bash azure/cleanup-track.sh --lab z06 --yes
```

**You should see** `Deleted cloudops-kb, cloudops-runbooks-ks and cloudops-runbooks.`, then `PASS: nothing from the Azure track (lab z06) is left`.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `No runbook covers that. I will not guess.` for every question | Gap 1 is empty, so no hits come back | Do step 3 |
| The answer has no `[1]` | Gap 2 is empty | Do step 4 |
| `ModuleNotFoundError: No module named 'knowledge'` in step P3 | `foundry_iq.py` is not next to `knowledge.py` | Copy it into `lab-files/z06/` as step P3 does |
| `(ServiceQuotaExceeded) ... free` in step P1 | You already have a free search service | Use it (set `SEARCH_NAME` to its name) or use `--sku basic` |
| `HttpResponseError: ... knowledge bases are not supported` | That tier or region cannot hold a knowledge base | Delete the service and make it with `--sku basic` |
| `ClientAuthenticationError` or `403` | Wrong or missing admin key | Run step P2 again in the same shell |

## Check

```bash
bash azure/Z06-knowledge/check.sh
```

**You should see:** `PASS: retrieval merges sub-queries, and every answer cites its runbook steps`

## Clean up

```bash
bash azure/Z06-knowledge/cleanup.sh
```

**You should see:** `Deleted lab-files/z06`.

## New words

- **Chunk:** a small piece of a document that can be found and cited on its own.
- **Agentic retrieval:** retrieval that plans sub-queries, runs them, and merges the results, instead of one search.
- **Citation:** a marker like `[1]` that ties a sentence of the answer to the chunk it came from.
- **Foundry IQ:** Microsoft Foundry's knowledge layer, built on Azure AI Search knowledge bases.
- **Knowledge source / knowledge base:** in Azure AI Search, a source points at an index; a knowledge base groups sources and runs retrieval over them.
- **Intent:** a query you send to a knowledge base yourself, instead of letting a model plan it.
- **Reasoning effort:** how much model work a knowledge base does. Minimal means no model call.

## What you learned

- Why one search is not enough for a question with two problems.
- How to cut documents so citations point at something useful.
- How to make an agent say "not found" instead of guessing.
- How to put the same knowledge in Foundry IQ at no cost on the Free tier.

**Try it yourself:** change `plan()` to also split on the word `but`, and ask `The certificate expires soon but the replica lag is also high.` Check that both runbooks show up in the sources.
