# Lab Z05: Memory

## What you will build

Two kinds of memory for the CloudOps agent:

| Memory | What it keeps | How |
| --- | --- | --- |
| Short-term (conversation state) | this conversation, so "what did I ask before?" works | an Agent Framework `AgentSession`, saved to a JSON file between runs |
| Long-term (preferences) | facts about a user that matter next week, like "show costs in SGD" | a **context provider** that reads a preference store before each run and writes to it after |

```text
$ python3 lab-files/z05/memory_agent.py --user alice "Remember: show costs in SGD and keep answers short."
[alice] Remember: show costs in SGD and keep answers short.
  -> Noted. I will remember that.
$ python3 lab-files/z05/memory_agent.py --user alice "What do you know about me?"
[alice] What do you know about me?
  -> You told me: show costs in SGD and keep answers short.
```

The free store is a JSON file. The optional paid part swaps in **Azure Cosmos DB serverless** with two methods changed and nothing else.

## Before you start

- [ ] Labs [Z01](Z01-model-calls.md) and [Z02](Z02-first-agent.md) are done.
- [ ] For the optional paid part: [azure-practicals](../../azure/index.md) labs 01 to 03 (subscription, CLI, identity and roles).

## Time and cost

| Time | Cost |
| --- | --- |
| 30 minutes free part, 20 minutes paid part | USD 0 for the free part. Paid part: Cosmos DB serverless costs USD 0.285 per million request units and USD 0.25 per GB a month in Southeast Asia. This lab uses a few hundred request units and a few KB: less than USD 0.01. |

## Steps

### Step 1: Set up the shell

```bash
. .venv/bin/activate
export CLOUDOPS_MODEL=fake
export CLOUDOPS_STATE_DIR=lab-files/z05/state
mkdir -p lab-files/z05
```

### Step 2: Copy the starter file

```bash
cp azure/Z05-memory/start/memory_agent.py lab-files/z05/memory_agent.py
grep -n "TODO" lab-files/z05/memory_agent.py || echo "No TODO left: the gaps are filled."
```

**You should see** two gaps in the `PreferenceMemory` class: `TODO 1` in `before_run` and `TODO 2` in `after_run`.

### Step 3: Short-term memory, the conversation

A model remembers nothing between calls. Everything it knows about the conversation is in the messages you send. An `AgentSession` keeps those messages. `session.to_dict()` turns it into plain JSON, so it can live in a file, a database or a cookie, and `AgentSession.from_dict()` brings it back. Run two separate processes with the same session file:

```bash
python3 lab-files/z05/memory_agent.py --session lab-files/z05/session.json "Which VMs are running in prod?"
python3 lab-files/z05/memory_agent.py --session lab-files/z05/session.json "What did I ask before?"
```

**You should see:**

```text
[alice] Which VMs are running in prod?
  -> 2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).
Saved the conversation to lab-files/z05/session.json. Questions in it: 1
[alice] What did I ask before?
  -> Earlier you asked: Which VMs are running in prod?
Saved the conversation to lab-files/z05/session.json. Questions in it: 2
```

Look inside the file: `head -c 600 lab-files/z05/session.json`. It holds every message, tool calls and tool results too. A conversation grows with every turn, and you pay for all of it on every model call. That is why long-term memory keeps short facts, not whole conversations.

### Step 4: Fill gap 1, read preferences before each run

A **context provider** runs `before_run` before every model turn and `after_run` after it. In `before_run` it can add instructions, messages or tools for this run only. Replace the `pass` line under `# TODO 1` with:

```python
            context.extend_instructions(self.source_id, "Saved preferences of this user: " + "; ".join(facts))
```

Keep the twelve spaces at the start.

### Step 5: Fill gap 2, save new preferences after each run

Replace the `pass` line under `# TODO 2` with:

```python
                self.store.add(self.user_id, found.group(1).strip())
```

Keep the sixteen spaces at the start. Stuck? Copy the finished file:

```bash
cp azure/Z05-memory/solution/memory_agent.py lab-files/z05/memory_agent.py
```

### Step 6: Long-term memory across runs and users

```bash
python3 lab-files/z05/memory_agent.py --user alice "Remember: show costs in SGD and keep answers short."
python3 lab-files/z05/memory_agent.py --user alice "What do you know about me?"
python3 lab-files/z05/memory_agent.py --user bob "What do you know about me?"
cat lab-files/z05/preferences.json
```

**You should see:**

```text
[alice] Remember: show costs in SGD and keep answers short.
  -> Noted. I will remember that.
[alice] What do you know about me?
  -> You told me: show costs in SGD and keep answers short.
[bob] What do you know about me?
  -> I do not know anything about you yet.
{
  "alice": [
    "show costs in SGD and keep answers short."
  ]
}
```

Three separate processes, no session file, and Alice's preference still came back. Bob saw nothing: memory is kept **per user**. Mixing users' memories is a real privacy bug, and the check for this lab tests it.

### Step 7: Think about what to remember

This lab only saves what the user asks it to (`Remember: ...`). Agents that save facts on their own need rules: never save secrets or personal data (lab Z08 redacts them), cap how much you keep (the store keeps the last 20 facts), and let a user see and delete their memory.

### Step 8 (optional): With a real local model

```bash
# needs ollama
CLOUDOPS_MODEL=ollama python3 lab-files/z05/memory_agent.py --user alice "What did compute cost in the last 7 days?"
```

**You should see** a `get_cost` answer that uses your saved preference, for example a cost in SGD or a very short answer. The model read it from the instructions that `before_run` added.

## Optional paid part: Cosmos DB serverless as the store

Cosmos DB **serverless** bills per request and per GB stored, with no hourly charge, which suits a lab and a small agent. You sign in with Microsoft Entra ID through a Cosmos DB data-plane role, so there is no key in any file.

| What | Price in Southeast Asia (Azure retail price list, December 2026) |
| --- | --- |
| Cosmos DB serverless, request units | USD 0.285 per 1 million RUs |
| Cosmos DB storage | USD 0.25 per GB a month |
| This part | less than USD 0.01 |

Foundry Agent Service also has managed **memory stores** (preview) that extract and store memories for you. This lab builds the store itself, so you can see every part of it.

### Step P1: Make the account, database and container

```bash
# real account only
. azure/lib/paid-env.sh
export COSMOS_NAME="agentlabs-cosmos-${AZ_SUFFIX}"
az group create --name "$AZ_RG" --location "$AZ_LOCATION" --tags course=ai-agent-labs track=azure lab=z05
az cosmosdb create --name "$COSMOS_NAME" --resource-group "$AZ_RG" \
  --locations regionName="$AZ_LOCATION" failoverPriority=0 isZoneRedundant=false \
  --capabilities EnableServerless --default-consistency-level Session \
  --tags course=ai-agent-labs track=azure lab=z05
az cosmosdb sql database create --account-name "$COSMOS_NAME" --resource-group "$AZ_RG" --name agentlabs
az cosmosdb sql container create --account-name "$COSMOS_NAME" --resource-group "$AZ_RG" \
  --database-name agentlabs --name preferences --partition-key-path /user_id
```

**You should see** three JSON documents. Creating the account takes about 5 minutes.

### Step P2: Let your user read and write data

`00000000-0000-0000-0000-000000000002` is the ID of the built-in **Cosmos DB Built-in Data Contributor** role. It is a data-plane role, separate from Azure RBAC roles like Contributor.

```bash
# real account only
az cosmosdb sql role assignment create --account-name "$COSMOS_NAME" --resource-group "$AZ_RG" \
  --role-definition-id 00000000-0000-0000-0000-000000000002 \
  --principal-id "$(az ad signed-in-user show --query id -o tsv)" --scope "/"
COSMOS_ENDPOINT=$(az cosmosdb show --name "$COSMOS_NAME" --resource-group "$AZ_RG" --query documentEndpoint -o tsv)
export COSMOS_ENDPOINT
echo "$COSMOS_ENDPOINT"
```

**You should see** an address like `https://agentlabs-cosmos-1a2b3c.documents.azure.com:443/`.

### Step P3: Run the same agent with the Cosmos store

```bash
# real account only
python3 lab-files/z05/memory_agent.py --store cosmos --user alice "Remember: show costs in SGD."
python3 lab-files/z05/memory_agent.py --store cosmos --user alice "What do you know about me?"
```

**You should see** the same answers as step 6. In the portal, open the account, then **Data Explorer**, `agentlabs`, `preferences`, **Items**: one item with `"id": "alice"` and the fact.

### Step P4: Clean up

```bash
# real account only
bash azure/cleanup-track.sh --lab z05 --yes
```

**You should see** `PASS: nothing from the Azure track (lab z05) is left`.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `What do you know about me?` answers `I do not know anything about you yet.` for Alice | Gap 1 or gap 2 is empty | Do steps 4 and 5; check `lab-files/z05/preferences.json` has Alice's fact |
| `Earlier you asked` is missing in step 3 | The second run did not use the same `--session` file | Use exactly the same path both times |
| `json.decoder.JSONDecodeError` | The session or preference file was cut short | Delete it and run again |
| `(Forbidden) Request blocked by Auth` in step P3 | The data-plane role is missing, or not active yet | Do step P2, wait 5 minutes |
| `KeyError: 'COSMOS_ENDPOINT'` | The endpoint is not exported in this shell | Run the last three lines of step P2 again |
| `(BadRequest) ... serverless is not supported` | The region has no serverless capacity right now | `export AZ_LOCATION=eastasia` and start again from step P1 |

## Check

```bash
bash azure/Z05-memory/check.sh
```

**You should see:** `PASS: the conversation survives a restart, and preferences are kept per user`

## Clean up

```bash
bash azure/Z05-memory/cleanup.sh
```

**You should see:** `Deleted lab-files/z05`. This also deletes the local preference store and the session file.

## New words

- **Conversation state (short-term memory):** the messages of one conversation. The model sees only what you send.
- **AgentSession:** Agent Framework's object for one conversation. It can be saved as JSON and loaded again.
- **Long-term memory:** short facts kept across conversations, usually per user.
- **Context provider:** code that runs before and after each agent run to add context (instructions, messages, tools) and to save what it learned.
- **Serverless (Cosmos DB):** pay per request and per GB, with no capacity to reserve.
- **Data-plane role:** a role that lets an identity read or write the data inside a service, like the Cosmos DB Built-in Data Contributor.

## What you learned

- The difference between the conversation and what the agent remembers about a user.
- How to save and resume a conversation.
- How a context provider adds memory to an agent without changing the agent.
- How to keep memory per user, and why that matters.

**Try it yourself:** add a `forget(user_id)` method to `JsonPreferenceStore` and make `after_run` call it when the user says `Forget everything about me.` Then check `preferences.json`.
