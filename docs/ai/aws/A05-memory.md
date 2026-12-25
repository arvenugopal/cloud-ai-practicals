# Lab A05: Short-term and long-term memory

## What you will build

An agent that remembers. Within one session it keeps the conversation (short-term memory). Across sessions it keeps what it learned about each user (long-term memory), such as "I only care about prod":

```text
$ python3 lab-files/a05/memory_agent.py --user alice --session s2 "Which databases are degraded?"
Short-term: 0 earlier message(s) in session s2
Long-term: ['I only care about prod']
Answer: 1 resource(s) match (type=database, status=degraded): db-orders-replica (database, prod, degraded, replica lag 340 seconds).
```

The code uses the **AgentCore Memory** API: events, actors, sessions, strategies and namespaces. The free path keeps the memory in a file on your machine with the same API. The optional paid part swaps in the real service with one variable.

## Before you start

- [ ] Lab [A02](A02-first-strands-agent.md) is done. You saw `agent.messages` there.
- [ ] For the optional paid part only: [aws-practicals](../../aws/index.md) labs 01 to 03.

## Time and cost

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0 for the steps. The optional paid part costs less than USD 0.01 if you delete the memory the same day. |

## Steps

### Step 1: Set up the shell and copy the start file

```bash
. .venv/bin/activate
export CLOUDOPS_STATE_DIR=lab-files/a05/state
mkdir -p lab-files/a05
cp aws/A05-memory/start/memory_agent.py lab-files/a05/
echo "Memory: ${CLOUDOPS_MEMORY:-local}"
```

**You should see:** `Memory: local`

### Step 2: The words AgentCore Memory uses

| Word | In this lab |
| --- | --- |
| **Memory** | one store, with an id. Here: `cloudops_memory_local` |
| **Actor** | who the memory is about: the user, `alice` |
| **Session** | one conversation: `s1`, `s2` |
| **Event** | one turn written to the memory: the question and the answer |
| **Strategy** | a rule that pulls lasting facts out of events, for example the user's preferences |
| **Namespace** | where a strategy puts what it found: `/preferences/alice` |
| **Memory record** | one lasting fact, such as "I only care about prod" |

Events are short-term memory. Memory records are long-term memory. The real service runs strategies with a model in the background; the local stand-in in `aws/awslab/local_memory.py` runs one simple rule at once: a sentence that starts with "I prefer", "I like", "I only", "always" or "never" becomes a preference.

### Step 3: Write and read memory

Open `lab-files/a05/memory_agent.py`. Fill the three gaps:

`TODO 1` in `earlier_turns` (short-term: read this session's events):

```python
    events = memory.list_events(memoryId=MEMORY_ID, actorId=user, sessionId=session, includePayloads=True,
                                maxResults=20)["events"]
```

`TODO 2` in `what_we_know` (long-term: find what we know about this user):

```python
    found = memory.retrieve_memory_records(memoryId=MEMORY_ID, namespace=f"/preferences/{user}",
                                           searchCriteria={"searchQuery": question, "topK": 3})
    return [record["content"]["text"] for record in found["memoryRecordSummaries"]]
```

`TODO 3` in `remember` (write this turn as one event):

```python
    memory.create_event(memoryId=MEMORY_ID, actorId=user, sessionId=session, eventTimestamp=datetime.now(UTC),
                        payload=[{"conversational": {"role": "USER", "content": {"text": question}}},
                                 {"conversational": {"role": "ASSISTANT", "content": {"text": answer}}}])
```

These are the exact method names and keys of `boto3.client("bedrock-agentcore")`. The stand-in checks every call against boto3's own description of the API, so a wrong key fails here the same way it would on AWS.

### Step 4: Tell the agent something about yourself

```bash
python3 lab-files/a05/memory_agent.py --user alice --session s1 "I only care about prod. Which VMs are running in prod?"
```

**You should see:**

```text
Short-term: 0 earlier message(s) in session s1
Long-term: nothing known about alice yet
Answer: 2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).
```

### Step 5: Carry on in the same session

```bash
python3 lab-files/a05/memory_agent.py --user alice --session s1 "What did compute cost in the last 7 days?"
python3 lab-files/a05/memory_agent.py --user alice --session s1 --history
```

**You should see:**

```text
Short-term: 2 earlier message(s) in session s1
Long-term: ['I only care about prod']
Answer: compute cost USD 246.89 from 2026-12-18 to 2026-12-24, up 80 percent on the 7 days before.
user: I only care about prod. Which VMs are running in prod?
assistant: 2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 
user: What did compute cost in the last 7 days?
assistant: compute cost USD 246.89 from 2026-12-18 to 2026-12-24, up 80 percent on the 7 days before.
```

Each run is a new Python process, so the agent itself forgets everything. The program reads the session's events back and passes them to the agent as `messages=`. A real model reads those messages, so a follow-up such as "and in staging?" makes sense to it.

### Step 6: A new session remembers the preference, not the conversation

```bash
python3 lab-files/a05/memory_agent.py --user alice --session s2 "Which databases are degraded?"
python3 lab-files/a05/memory_agent.py --user bob --session s9 "Which databases are degraded?"
```

**You should see:**

```text
Short-term: 0 earlier message(s) in session s2
Long-term: ['I only care about prod']
Answer: 1 resource(s) match (type=database, status=degraded): db-orders-replica (database, prod, degraded, replica lag 340 seconds).
Short-term: 0 earlier message(s) in session s9
Long-term: nothing known about bob yet
Answer: 1 resource(s) match (type=database, status=degraded): db-orders-replica (database, prod, degraded, replica lag 340 seconds).
```

Session `s2` starts empty, but alice's preference is there, and it goes into the system prompt under "What you know about this user". Bob gets nothing of alice's: the namespace has the actor's id in it. That separation is what stops one user's memory leaking into another user's answers.

The fake model ignores the system prompt, so the answer does not change. Try step 8 on Ollama to see a model use it.

### Step 7: Look at what is stored

```bash
python3 -c "
import json
data = json.load(open('lab-files/a05/state/memory.json'))
print(len(data['events']), 'events;', len(data['records']), 'record(s):', [r['content']['text'] for r in data['records']])"
```

**You should see:** `4 events; 1 record(s): ['I only care about prod']`

Short-term memory grows with every turn, so the real service deletes events after a number of days you choose. Long-term records stay until you delete them. A memory can hold personal data: treat it like a database of your users.

### Step 8 (optional): See a real model use the memory

```bash
# needs ollama
CLOUDOPS_MODEL=ollama python3 lab-files/a05/memory_agent.py --user alice --session s3 "Which VMs are running?"
```

**You should see** an answer that lists only the prod VMs (web-01 and web-02), because the system prompt says alice only cares about prod. A small model does not always follow it. Run it twice.

## Optional paid part: AgentCore Memory

You create a real memory with a user preference strategy, point the same program at it, and watch the service pull out the preference by itself.

| What | Price in ap-southeast-1 | This part |
| --- | --- | --- |
| Short-term memory, ingestion | USD 1.00 per GB (each event counts as at least 12 KB) | about 10 events, 120 KB |
| Short-term memory, storage | USD 0.10 per GB-month | 120 KB for a day |
| Long-term memory records (built-in strategy) | USD 0.75 per 1,000 records a month | 1 to 3 records |
| Long-term memory retrieval | USD 0.50 per 1,000 retrievals | about 10 |
| Amazon Nova Lite tokens | USD 0.081 in, USD 0.324 out, per 1 million | about 10,000 tokens |
| **Total** | | **less than USD 0.01** |

Prices from the [AgentCore pricing page](https://aws.amazon.com/bedrock/agentcore/pricing/) and the AWS Price List API for `ap-southeast-1`, read on 25 December 2026.

**P1. Create the memory.** The strategy is in `aws/A05-memory/memory-strategies.json`: one user preference strategy that writes to `/preferences/{actorId}`. Events expire after 7 days.

```bash
# real account only
export AWS_REGION=ap-southeast-1
MEMORY_ID=$(aws bedrock-agentcore-control create-memory --name cloudops_memory --event-expiry-duration 7 \
  --memory-strategies file://aws/A05-memory/memory-strategies.json \
  --tags course=ai-agent-labs,lab=a05 --query memory.id --output text)
echo "MEMORY_ID=$MEMORY_ID" > lab-files/a05/paid.env
aws bedrock-agentcore-control wait memory-created --memory-id "$MEMORY_ID"
aws bedrock-agentcore-control get-memory --memory-id "$MEMORY_ID" --query "memory.[status,strategies[0].type]" --output text
```

**You should see:** `ACTIVE	USER_PREFERENCE` after two or three minutes.

**P2. Talk to it.**

```bash
# real account only
export CLOUDOPS_MEMORY=agentcore CLOUDOPS_MEMORY_ID=$MEMORY_ID CLOUDOPS_MODEL=bedrock
python3 lab-files/a05/memory_agent.py --user alice --session s1 "I only care about prod. Which VMs are running in prod?"
python3 lab-files/a05/memory_agent.py --user alice --session s1 "And which databases are degraded?"
```

**You should see** `Short-term: 2 earlier message(s) in session s1` on the second run, and an answer that understands "And" as a follow-up.

**P3. Wait for the strategy, then start a new session.** The service extracts preferences in the background, usually within a minute or two.

```bash
# real account only
sleep 90
aws bedrock-agentcore retrieve-memory-records --memory-id "$MEMORY_ID" --namespace /preferences/alice \
  --search-criteria '{"searchQuery":"which environment does alice care about","topK":3}' \
  --query "memoryRecordSummaries[].content.text" --output text
python3 lab-files/a05/memory_agent.py --user alice --session s2 "Which VMs are running?"
```

**You should see** a record in the service's own words, such as `The user is only interested in production resources.`, then `Long-term:` with that record, and an answer about prod VMs only. If the record list is empty, wait another minute and run it again.

**P4. Delete the memory.** `cleanup.sh` reads `paid.env` and deletes the memory with all its events and records.

```bash
# real account only
unset CLOUDOPS_MEMORY CLOUDOPS_MEMORY_ID CLOUDOPS_MODEL
bash aws/A05-memory/cleanup.sh
```

**You should see:** `Deleted AgentCore memory cloudops_memory-...` and `Deleted lab-files/a05`.

For a real app, Strands can keep its conversation in AgentCore Memory for you: `AgentCoreMemorySessionManager` in `bedrock_agentcore.memory.integrations.strands` does what `earlier_turns` and `remember` do here. You wrote them by hand once, so you know what it does.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Short-term: 0 earlier message(s)` every time | `TODO 1` still returns `[]`, or `TODO 3` does not write | Do step 3 |
| `ParamValidationError: ... Missing required parameter in input: "eventTimestamp"` | `create_event` is missing a key | Copy the `TODO 3` code again |
| `ParamValidationError: ... Unknown parameter in input: "memory_id"` | Python-style key names | The API uses camelCase: `memoryId`, `actorId`, `sessionId` |
| `Long-term:` stays empty in step 6 | The first question had no sentence starting with "I only", "I prefer" and so on | Ask step 4 again, as written |
| `ValidationException: ... eventExpiryDuration` | The value is out of range | Use a number of days from 3 to 3650 |
| `ResourceNotFoundException` in the paid part | `CLOUDOPS_MEMORY_ID` is not set, or the memory was deleted | `export CLOUDOPS_MEMORY_ID=$MEMORY_ID` |
| `AccessDeniedException ... bedrock-agentcore:CreateEvent` | Your login may not write to the memory | Use an administrator login, or ask your admin |

## Check

```bash
bash aws/A05-memory/check.sh
```

**You should see:** `PASS: the agent keeps a session's turns, remembers a user's preference across sessions, and keeps users apart`

## Clean up

```bash
bash aws/A05-memory/cleanup.sh
```

**You should see:** `Deleted lab-files/a05`. If you did the paid part, first `Deleted AgentCore memory ...`.

## New words

- **Short-term memory:** the turns of the current conversation, read back so the model sees them.
- **Long-term memory:** facts that last across conversations, such as a user's preferences.
- **Event:** one turn written to AgentCore Memory.
- **Memory strategy:** a rule (in AWS, a model with a prompt) that turns events into lasting memory records.
- **Namespace:** the path where memory records live, such as `/preferences/alice`. Putting the user's id in it keeps users apart.
- **Actor:** whose memory it is, usually the user.

## What you learned

- The difference between short-term and long-term memory, and why both matter.
- The AgentCore Memory API: create events, list a session's events, retrieve records.
- How memory gets into the agent: old turns as messages, lasting facts in the system prompt.
- Why namespaces per user matter, and that memory is personal data.

**Try it yourself:** add a second strategy to the stand-in: a sentence starting with "my team is" becomes a record in `/teams/<actorId>`. Then make `what_we_know` read both namespaces. In the paid part, the real service has a `semanticMemoryStrategy` for general facts; add it to `memory-strategies.json`.
