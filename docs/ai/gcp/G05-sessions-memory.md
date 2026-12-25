# Lab G05: Sessions, state and memory

## What you will build

The CloudOps assistant that remembers, at three levels:

- a **session**: one conversation, with every message and tool call in it,
- **state**: small facts the agent keeps, for this session (`turns`) or for the user across all sessions (`user:questions_asked`),
- **memory**: what the agent can look up from earlier, finished conversations.

```text
$ python lab-files/g05/sessions_demo.py recall "degraded"
Memory search for 'degraded': 2 match(es)
  cloudops_assistant: 1 resource(s) match (status=degraded): db-orders-replica (database, prod, degraded, ...
  user: Is there anything degraded right now?
```

You keep them in memory first, then in a SQLite file that survives a restart. The optional paid part moves them to **Agent Platform Sessions** and **Memory Bank** in Singapore.

## Before you start

- [ ] Labs G01 and G02 are done.
- [ ] You are in the `ai-agent-labs` folder.
- [ ] For the optional paid part only: the paid part of lab G01.

## Time and cost

| Time | Cost |
| --- | --- |
| 40 minutes | USD 0. **Optional paid part:** Sessions and Memory Bank, under USD 0.05 if you delete them the same day. |

## Steps

### Step 1: Set up the shell

```bash
. gcp/.venv/bin/activate
export CLOUDOPS_MODEL=fake
mkdir -p lab-files/g05
cp -r gcp/G05-sessions-memory/${FROM:-start}/. lab-files/g05/
rm -f lab-files/g05/agent.db
ls lab-files/g05
```

**You should see:** `paid_memory_bank.py  sessions_demo.py`

### Step 2: Fill the gaps

Open `lab-files/g05/sessions_demo.py`.

**TODO 1** (in `count_turns`, which ADK runs after every turn): write two numbers to the state. Replace the TODO line and `return None` with:

```python
    state["turns"] = state.get("turns", 0) + 1
    state["user:questions_asked"] = state.get("user:questions_asked", 0) + 1
```

The prefix decides who shares a key: no prefix is this session only, `user:` is every session of this user, `app:` is every user, and `temp:` is thrown away when the turn ends.

**TODO 2** (in `session_service`): keep sessions in a SQLite file. Replace the TODO line and the `raise` with:

```python
        return SqliteSessionService(db_path=DB)
```

**TODO 3** (in `cmd_remember`): copy a finished session into memory. Replace the TODO line and the `raise` with:

```python
    await SqliteMemoryService(DB).add_session_to_memory(session)
```

### Step 3: A session in memory

```bash
python lab-files/g05/sessions_demo.py ask --store memory "Which VMs are running in prod?" "Is there anything degraded right now?"
```

**You should see:**

```text
cloudops_assistant: calls get_inventory {"resource_type": "vm", "environment": "prod", "status": "running"}
cloudops_assistant: get_inventory returned 464 characters
Answer: 2 resource(s) match (type=vm, environment=prod, status=running): web-01 (vm, prod, running); web-02 (vm, prod, running).
cloudops_assistant: calls get_inventory {"status": "degraded"}
cloudops_assistant: get_inventory returned 354 characters
Answer: 1 resource(s) match (status=degraded): db-orders-replica (database, prod, degraded, replica lag 340 seconds).
Session s1: 10 events, state {'turns': 2, 'user:questions_asked': 2}
```

Two questions, one session: 10 **events** (each question, each tool call, each tool result, each answer, and the state changes). Now run one more question, in a new process:

```bash
python lab-files/g05/sessions_demo.py ask --store memory "Is there anything degraded right now?" | tail -1
```

**You should see:** `Session s1: 5 events, state {'turns': 1, 'user:questions_asked': 1}`

The first conversation is gone. `InMemorySessionService` keeps sessions only while the program runs. Fine for tests and `adk run`; useless for a service that restarts.

### Step 4: A session in SQLite

```bash
python lab-files/g05/sessions_demo.py ask --store sqlite --session s1 "Is there anything degraded right now?" | tail -1
python lab-files/g05/sessions_demo.py ask --store sqlite --session s1 "What did compute cost in the last 7 days?" | tail -1
python lab-files/g05/sessions_demo.py ask --store sqlite --session s2 "Which certificates expire soon?" | tail -1
```

**You should see:**

```text
Session s1: 5 events, state {'turns': 1, 'user:questions_asked': 1}
Session s1: 10 events, state {'turns': 2, 'user:questions_asked': 2}
Session s2: 5 events, state {'turns': 1, 'user:questions_asked': 3}
```

Three separate processes, and nothing was lost. Session `s2` starts with `turns` at 1, because `turns` belongs to a session, but `user:questions_asked` carries on at 3, because it belongs to the user.

### Step 5: Read a session back

```bash
python lab-files/g05/sessions_demo.py show --session s1
python3 -c "import sqlite3; print(sorted(r[0] for r in sqlite3.connect('lab-files/g05/agent.db').execute(\"select name from sqlite_master where type='table' and name not like '%fts%'\")))"
```

**You should see:**

```text
Session s1: 10 events, state {'turns': 2, 'user:questions_asked': 3}
  user                 Is there anything degraded right now?
  cloudops_assistant   calls get_inventory
  ...
  user                 What did compute cost in the last 7 days?
  cloudops_assistant   calls get_cost
  ...
All sessions of lab-user: s1, s2
['app_states', 'events', 'sessions', 'user_states']
```

It is an ordinary SQLite file: `sessions`, `events`, and the state at three levels (`app_states`, `user_states`, and the session's own, in `sessions`). Step 6 adds the memory tables to the same file. `DatabaseSessionService` does the same on PostgreSQL or MySQL, for a service with more than one copy running.

### Step 6: From session to memory

A session is one conversation. **Memory** is what an agent can search across all past conversations of a user.

```bash
python lab-files/g05/sessions_demo.py remember --session s1
python lab-files/g05/sessions_demo.py recall "degraded"
```

**You should see:**

```text
Saved session s1 (10 events) to memory in lab-files/g05/agent.db
Memory search for 'degraded': 2 match(es)
  cloudops_assistant: 1 resource(s) match (status=degraded): db-orders-replica (database, prod, degraded, replica lag 340 seconds).
  user: Is there anything degraded right now?
```

`SqliteMemoryService` stores each event's text and finds it with SQLite's full-text search: words, not meanings. Memory Bank in the paid part uses Gemini to pick out the facts worth keeping ("this user looks after db-orders-replica") and finds them by meaning.

### Step 7: Let the agent use memory

`--with-memory` adds ADK's `preload_memory` tool. Before each turn it searches memory for the question and puts what it finds into the prompt.

```bash
python lab-files/g05/sessions_demo.py ask --store sqlite --session s3 --with-memory "Is there anything degraded right now?" | tail -2
```

**You should see:**

```text
Answer: 1 resource(s) match (status=degraded): db-orders-replica (database, prod, degraded, replica lag 340 seconds).
Session s3: 5 events, state {'turns': 1, 'user:questions_asked': 4}
```

The fake model ignores what memory found; a real model reads it. The other way is the `load_memory` tool, which the model calls only when it decides it needs to remember. `preload_memory` costs tokens on every turn; `load_memory` costs a model decision.

## Optional paid part: Agent Platform Sessions and Memory Bank

The same agent with `VertexAiSessionService` and `VertexAiMemoryBankService`. Both live in an **Agent Runtime** instance (Agent Runtime was called Agent Engine until April 2026). Here the instance holds no code: it is only a home for sessions and memories, so no compute runs.

**Cost** (Agent Platform pricing page, December 2026). Sessions and Memory Bank are billed since 1 September 2026: storage USD 0.30 a GiB-month, writes 1 vCPU-hour (USD 0.085) per 1 million operations, reads 1 vCPU-hour per 3 million. This lab writes a few dozen events: far under USD 0.01. Memory Bank also calls Gemini to pick out facts, and an embedding model to search them: a few thousand tokens, under USD 0.01. The agent's own Gemini calls: under USD 0.01. Total under USD 0.05.

1. Do paid steps 1 and 2 of lab G01 if this is a new shell, and use Gemini:

   ```bash
   # real account only
   export CLOUDOPS_MODEL=gemini
   ```

2. Make the Agent Runtime instance in Singapore, with the course labels:

   ```bash
   # real account only
   python lab-files/g05/paid_memory_bank.py create
   ```

   **You should see** (it takes about a minute):

   ```text
   Created projects/123456789012/locations/asia-southeast1/reasoningEngines/4567890123456789012
   Its id: 4567890123456789012
   ```

   Keep the id: `export RUNTIME_ID=4567890123456789012` (your own number).

3. Run a conversation, turn it into memories, and search them:

   ```bash
   # real account only
   python lab-files/g05/paid_memory_bank.py demo "$RUNTIME_ID"
   ```

   **You should see** the agent answer, then Memory Bank's facts, for example `Memory Bank found 1 memories:` and `The user looks after db-orders-replica.` Memory generation can take up to a minute; if it finds nothing, run the demo again.

4. See the instance in the console: **Agent Platform > Agent Runtime** in region `asia-southeast1`, its **Sessions** and **Memories** tabs.

5. Delete the instance, with its sessions and memories:

   ```bash
   # real account only
   python lab-files/g05/paid_memory_bank.py delete "$RUNTIME_ID"
   ```

   **You should see:** `Deleted projects/.../reasoningEngines/4567890123456789012`

**Check nothing is left:** `bash gcp/cleanup-track.sh --lab g05` lists any Agent Runtime instance with the label `lab=g05`.

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `NotImplementedError: TODO 2: keep sessions in SQLite` | TODO 2 is open | Step 2 |
| The state stays `{}` | TODO 1 is open | Step 2 |
| `AttributeError: 'NoneType' object has no attribute 'events'` in `remember` | There is no session with that id in the file | Run step 4 first, with the same `--session` |
| `sqlite3.OperationalError: database is locked` | Two programs write the file at the same time | Wait for the other one to end, then run again |
| `google.api_core.exceptions.PermissionDenied: 403` (paid part) | Your account lacks a role on Agent Platform | Give yourself `roles/aiplatform.user` (gcp-practicals lab 03 shows how) |
| `Memory Bank found 0 memories` (paid part) | Memories are generated in the background | Wait a minute and run the demo again |

## Check

```bash
bash gcp/G05-sessions-memory/check.sh
```

**You should see:** `PASS: sessions survive a restart in SQLite, user state is shared, and memory finds the old conversation`

## Clean up

```bash
bash gcp/G05-sessions-memory/cleanup.sh
```

**You should see:** `Deleted lab-files/g05`

If you did the paid part and lost the id: `bash gcp/cleanup-track.sh --lab g05`, then the same with `--yes`.

## New words

- **Session:** one conversation: its events and its state. A session service stores sessions (`InMemorySessionService`, `SqliteSessionService`, `DatabaseSessionService`, `VertexAiSessionService`).
- **Event:** one thing that happened in a session: a message, a tool call, a tool result, a state change.
- **State:** a small dictionary saved with the session. Keys with `user:` or `app:` are shared wider; `temp:` keys are not saved.
- **Memory:** what an agent can search from earlier, finished conversations.
- **Memory Bank:** Agent Platform's managed memory. It uses Gemini to extract facts and finds them by meaning.
- **Agent Runtime:** Agent Platform's managed home for agents, and for their sessions and memories. It was called Agent Engine.

## What you learned

- The difference between a session, state and memory, and what each costs.
- Why a real service needs sessions in a database, not in memory.
- How state prefixes decide who shares a value.
- How to give an agent memory of earlier conversations, free and managed.

**Try it yourself:** write a tool `remember_owner(resource_id: str, tool_context: ToolContext) -> dict` that saves `tool_context.state["user:owns"] = resource_id`, and put `You look after {user:owns?}.` in the instruction. Then start a new session and print its state.
