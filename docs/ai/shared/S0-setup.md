# Lab S0: Set up your machine

## What you will build

A Python environment with every package the shared labs need, and one command that tells you the machine is ready:

```text
OK    agent loop on the fake model             2 steps, answer mentions web-01
...
Ready: yes. All required checks passed.
```

## Before you start

- [ ] You did the cloud practicals first ([aws-practicals](../../aws/index.md), [gcp-practicals](../../gcp/index.md) or [azure-practicals](../../azure/index.md)), so you know how to open a terminal and paste commands.
- [ ] You have a terminal: your laptop (macOS, Linux, or Windows with WSL), or a cloud shell (Google Cloud Shell, AWS CloudShell, Azure Cloud Shell).
- [ ] You have about 600 MB of free disk space.
- [ ] You can see the repo on GitHub. It is private for now, so you need to be added to it.

## Time and cost

| Time | Cost |
| --- | --- |
| 20 minutes | USD 0. Nothing runs in the cloud. |

## Steps

### Step 1: Get the code

```bash
# once per machine
git clone https://github.com/arvenugopal/ai-agent-labs.git
cd ai-agent-labs
```

**You should see:** `Cloning into 'ai-agent-labs'...` and then your prompt inside the new folder.

Git asks for your GitHub user name and a token because the repo is private. If you use the GitHub CLI, `gh repo clone arvenugopal/ai-agent-labs` does the same with your `gh` login.

From now on, run every command from this folder.

### Step 2: Check Python

```bash
python3 --version
```

**You should see** `Python 3.11` or newer, for example:

```text
Python 3.12.8
```

If you see 3.10 or older, read **If it goes wrong** below before you go on.

### Step 3: Make a virtual environment

A **virtual environment** is a folder with its own Python and its own packages. Whatever you install here does not touch the rest of your machine.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -c "import sys; print(sys.prefix)"
```

**You should see** a path that ends in `ai-agent-labs/.venv`. Your prompt may also start with `(.venv)`.

Every time you open a new terminal for these labs, run `. .venv/bin/activate` again.

### Step 4: Install the packages

```bash
pip install --quiet --no-cache-dir --upgrade pip
pip install --quiet --no-cache-dir -r requirements.txt
pip install --quiet --no-cache-dir -e .
pip list | grep -iE "^(mcp|a2a-sdk|presidio.analyzer|opentelemetry-sdk) "
```

**You should see:**

```text
a2a-sdk                                  1.4.1
mcp                                      2.4.1
opentelemetry-sdk                        1.46.2
presidio_analyzer                        2.2.366
```

This takes two to four minutes. `requirements.txt` pins every version, so your labs behave like the ones in this page. `pip install -e .` installs the repo's own code (`shared/cloudops_core` and `shared/mcp_inventory`) and the commands `cloudops`, `cloudops-mcp` and `cloudops-a2a`. `--no-cache-dir` saves disk space, which matters in a cloud shell.

### Step 5: Run the doctor

```bash
make doctor
```

**You should see:**

```text
OK    Python 3.11 or newer                     3.12.8
OK    inside a virtual environment             /home/you/ai-agent-labs/.venv
OK    package mcp                              2.4.1
OK    package a2a-sdk                          1.4.1
...
OK    scenario files                           12 resources, 5 cost services, 8 runbooks, 30 golden cases
OK    agent loop on the fake model             2 steps, answer mentions web-01
OK    PII redaction                            presidio, patterns only
INFO  spaCy model en_core_web_sm (optional)    not installed: names are not redacted
INFO  Ollama (optional)                        not reachable at http://localhost:11434: the fake model is used
INFO  Docker (optional, for Jaeger)            not found: traces print to the screen instead

Ready: yes. All required checks passed.
```

`OK` and `FAIL` lines are required. `INFO` lines are optional extras. You can do every shared lab without them.

### Step 6: Look around

```bash
ls shared/scenario shared/scenario/runbooks
head -c 300 shared/scenario/inventory.json; echo
```

**You should see** `cost.json`, `golden.jsonl`, `inventory.json` and `runbooks`, then eight runbook files such as `disk-full.md` and `high-cpu.md`, then the start of the inventory:

```text
{
  "as_of": "2026-12-24",
  "note": "Simulated inventory for the CloudOps assistant. Nothing here is a real resource.",
  "resources": [
    {"id": "web-01", "type": "vm", "environment": "prod", "status": "running", ...
```

This is the made-up company the CloudOps assistant works for: 12 resources, two weeks of daily cost, eight runbooks, and 30 test questions. Nothing in it is real, so you can break things freely.

## Optional extras

None of these are needed for S0 to S3. Each lab says when one helps.

| Extra | What it adds | How to get it |
| --- | --- | --- |
| spaCy model `en_core_web_sm` | Lab S3 also redacts names of people | `python -m spacy download en_core_web_sm` (about 13 MB, from spaCy's GitHub releases) |
| Ollama | A real model on your laptop, free, for labs S1 and S3 | Install from [ollama.com/download](https://ollama.com/download), then `ollama pull llama3.2` (about 2 GB). Needs about 4 GB of free memory, so use a laptop, not a cloud shell. |
| Docker | Lab S3 shows traces in Jaeger, a tracing web page | Docker Desktop, or Docker Engine on Linux |

## If it goes wrong

| What you see | What it means | Fix |
| --- | --- | --- |
| `Python 3.9.x` in step 2 (AWS CloudShell) | The shell's default Python is too old | Run `sudo dnf install -y python3.12`, then use `python3.12 -m venv .venv` in step 3 |
| `Python 3.10.x` on Ubuntu 22.04 | Too old for the MCP SDK | Run `sudo apt-get install -y python3.12-venv` if your system has it, or use a cloud shell |
| `The virtual environment was not created successfully because ensurepip is not available` | Debian and Ubuntu split venv into its own package | `sudo apt-get install -y python3-venv` (or `python3.12-venv`), then step 3 again |
| `No space left on device` during step 4 | The cloud shell's home disk is full | Run `rm -rf ~/.cache/pip`, delete old folders you do not need, and step 4 again |
| `make: command not found` | Some shells do not have make | Run `python -m cloudops_core doctor` instead |
| `cloudops: command not found` | The venv is not active in this terminal | Run `. .venv/bin/activate` |
| `FAIL  package ...  missing` | Step 4 stopped part way | Run step 4 again and read the last error it prints |

## Check

```bash
bash labs/S0-setup/check.sh
```

**You should see:** `PASS: Python, packages and the fake model all work`

## Clean up

```bash
bash labs/S0-setup/cleanup.sh
```

**You should see:** `Nothing to clean up for S0. The .venv folder stays, because the next labs need it.`

When you are finished with all the labs, `rm -rf .venv` frees about 400 MB.

## New words

- **Virtual environment (venv):** a folder with its own Python and packages, kept apart from the rest of the machine.
- **Pinned version:** an exact version number in `requirements.txt`, so everyone gets the same package.
- **Editable install (`pip install -e .`):** installs the repo's own code so that your changes to it work at once, without installing again.
- **Fake model:** a stand-in for a real model that follows fixed rules. It always gives the same answer, so tests can check it.
- **Scenario:** the made-up company data the assistant works on: inventory, cost, runbooks and test questions.

## What you learned

- How to make a clean Python environment for agent work, and get back into it later.
- That every lab here runs on a fake model first, so it costs nothing and works without a network.
- How to check a machine with one command before you start.

**Try it yourself:** run `cloudops --help` and read the list of commands. Each lab uses a few of them.
