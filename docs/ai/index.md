# AI agent labs


Hands-on labs for building AI agents that are fit for production: not a chat demo, but an agent that calls tools, talks to other agents, is tested, traced, kept within a budget, and never changes anything without a person saying yes.

You build one agent all the way through: a **CloudOps assistant** for a small platform team. It answers questions from the team's runbooks, checks a (simulated) cloud inventory and cost data, and raises change requests that a person must approve.

You do not need any AI experience. Every lab tells you exactly what to type, what you should see, what to do when it goes wrong, and how to clean up.

## Who this is for

- You have done the cloud practicals: [aws-practicals](../aws/index.md), [gcp-practicals](../gcp/index.md) or [azure-practicals](../azure/index.md). You can open a cloud shell, use the CLI, and you know what IAM, storage, containers and Terraform are.
- You can copy and paste commands, and read a little Python.
- You want to build agents, not watch videos about them.

This repo starts at tool calling. It does not teach prompting basics or plain RAG theory again.

## How it is laid out

```text
labs/      the shared labs S0 to S3: run on a laptop or a cloud shell, USD 0
gcp/       Google Cloud track, G01 to G11
aws/       AWS track, A01 to A11
azure/     Azure track, Z01 to Z11
shared/    the code every lab and track uses:
  scenario/        8 runbooks, inventory.json, cost.json, and 30 test questions (golden.jsonl)
  cloudops_core/   tools, model backends, the agent loop, cost meter, redaction, evals, tracing, policy
  mcp_inventory/   an MCP server for the inventory and cost tools, and an A2A second agent
  policies/        the tool permission rule in Rego
tests/     unit tests, and a runner that runs every lab's commands
```

Every track builds the same layers, in the same order, with that cloud's own services:

| Layer | Shared labs (free, local) | In each cloud track |
| --- | --- | --- |
| Model | fake model, optional Ollama (S1) | the cloud's model service |
| Agent framework | a plain Python loop (S1) | the cloud's agent framework |
| Tools and protocols | MCP server, A2A agent (S2) | managed MCP and A2A |
| Memory | the conversation in the loop (S1) | the cloud's memory service |
| Knowledge (RAG) | keyword search over runbooks (S1) | the cloud's search and vector stores |
| Safety | refusal and policy check (S3) | the cloud's guardrails |
| Identity and policy | Rego and Python policy (S3) | the cloud's agent identity and policy |
| Observability and evals | OpenTelemetry traces, golden set (S3) | the cloud's tracing and evaluation |
| Runtime | your terminal | the cloud's agent runtime |
| Human approval | change requests a person approves (S3) | a real approval workflow |
| Data protection (PII) | Presidio redaction (S3) | the cloud's data protection |
| Cost control | token meter and budget (S3) | real prices and budgets |

## The labs

Do the shared labs first, in order. Then pick one cloud track, or do all three.

| Lab | What you do | Time | Cost |
| --- | --- | --- | --- |
| [S0 Setup](shared/S0-setup.md) | Make a Python environment, install the pinned packages, run `make doctor` | 20 min | USD 0 |
| [S1 Agent loop](shared/S1-agent-loop.md) | Write a tool-calling agent loop in plain Python: tool choice, tool run, stop rule, max steps | 40 min | USD 0 |
| [S2 MCP and A2A](shared/S2-mcp-and-a2a.md) | Run an MCP server, call its tools from the agent, and hand work to a second agent over A2A | 45 min | USD 0 |
| [S3 Evals, tracing and guards](shared/S3-evals-tracing-guards.md) | Score the agent on a golden set, read traces, redact personal data, meter cost, block changes without approval | 60 min | USD 0 |

| Track | Labs | Status |
| --- | --- | --- |
| [Google Cloud](gcp/index.md) | G01 to G11 | ready, clean-up: `bash gcp/cleanup-track.sh` |
| [AWS](aws/index.md) | A01 to A11 | ready, clean-up: `bash aws/cleanup-track.sh` |
| [Azure](azure/index.md) | Z01 to Z11 | ready, clean-up: `bash azure/cleanup-track.sh` |

**Optional paid parts.** The shared labs cost nothing. Each cloud track keeps its core free, on a fake or local model; anything more goes in a section called **Optional paid part**, with its price and every step, so you choose.

## The fake model

Every lab runs first on a **fake model**: a few lines of Python that pick a tool from keywords and answer with the tool's summary. It needs no network and no account, and gives the same answer every time. That is what makes the labs testable, and it lets you learn the moving parts before you pay for a real model.

Then you swap in a real one with one environment variable:

| `CLOUDOPS_MODEL` | What it uses |
| --- | --- |
| `fake` (the default) | the fake model |
| `ollama` | a free local model through [Ollama](https://ollama.com) (`CLOUDOPS_OLLAMA_MODEL`, default `llama3.2`) |
| `openai_compatible` | any server with an OpenAI-style chat completions API (`CLOUDOPS_OPENAI_BASE_URL`, `CLOUDOPS_OPENAI_MODEL`, and the name of the variable that holds the key in `CLOUDOPS_OPENAI_KEY_ENV`). The cloud tracks use this. |

Keys are only ever read from environment variables. Never put a key in a file in this repo.

## Where to type the commands

On your laptop (macOS, Linux, or Windows with WSL), or in a cloud shell. Run every command from the repo folder, after `. .venv/bin/activate` (lab S0 makes it).

Some steps start with one of these lines:

```text
# once per machine
# needs ollama
# needs docker
# needs opa
# needs node
```

`# once per machine` is for things you do once, like the `git clone`. The `# needs` lines mark optional steps that need that program. Every other step is tested automatically (see [Testing](#testing)).

## The clean-up kit

The shared labs make nothing in any cloud, so there is no bill to stop. They do start local servers (S2), maybe a Jaeger container (S3), and write files under `lab-files/`.

| Command | What it does |
| --- | --- |
| `make cleanup-plan` (or `bash cleanup-all.sh`) | **Dry run.** Lists the lab servers still running, `ai-labs-*` containers, and folders under `lab-files/`. Deletes nothing. |
| `make nuke` (or `bash cleanup-all.sh --yes`) | Asks you to type `yes`, runs every lab's `cleanup.sh` from S3 back to S0, checks again and prints `PASS` or what is left. |

The kit keeps `.venv`, because every lab needs it. Each cloud track has its own clean-up for the cloud resources it makes: `bash gcp/cleanup-track.sh`, `bash aws/cleanup-track.sh` and `bash azure/cleanup-track.sh`. Each one lists what it finds first, and deletes only after you type your account, project or subscription ID.

## When you are stuck

1. Read the **If it goes wrong** part of the lab.
2. Read [STUCK.md](stuck.md). It has the fixes for the most common problems.
3. Check the words you do not know in [GLOSSARY.md](glossary.md).
4. Run `make doctor`. It finds most setup problems.

## Testing

On every push, the CI (see `.github/workflows/ci.yml`) runs:

- `ruff` on all Python, `shellcheck` on every script, and `tests/check_links.py` on every link between pages,
- `pytest`: the tools, the three model backends (the two network ones against recorded replies), the agent loop and its stop rules, the MCP server in process and over stdio, the A2A agent, the policy (the Python rule and the Rego file must agree on 360 cases), redaction with Presidio and with the fallback, the eval harness, and OTLP trace export,
- `cloudops eval --min-score 1.0` on the golden set,
- `tests/run_labs.py`: every `bash` block of every shared lab, in order, as a reader would run them, on the fake model, then each lab's `check.sh` and `cleanup.sh`, then the clean-up kit three ways.

Steps marked `# needs ollama`, `# needs docker`, `# needs opa` or `# needs node` are skipped in CI and listed at the end of the run. The test machine has none of them, so those optional steps are **not tested automatically**. The fake model also cannot prove that a real model gives the same answers as the **You should see** blocks: it is there to test the plumbing.

To run the tests yourself:

```bash
. .venv/bin/activate
pip install -r requirements-dev.txt
make lint
make test
make labs   # runs S0 to S3 for real, including a fresh install into .venv
```

## What comes next

The Google Cloud, AWS and Azure tracks, G01 to G11, A01 to A11 and Z01 to Z11, build the same CloudOps assistant on each cloud's agent services, reusing `shared/cloudops_core` and the same golden set, so you can compare the clouds on the same agent.
