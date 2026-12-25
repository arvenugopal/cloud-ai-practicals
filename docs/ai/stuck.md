# When you are stuck

Most problems in these labs come from a few causes. Find your error message below. If it is not here, run `make doctor` first: it finds most setup problems.

## 1. Python and the virtual environment

| What you see | Fix |
| --- | --- |
| `cloudops: command not found` | The venv is not active in this terminal. Run `. .venv/bin/activate` from the repo folder. |
| `ModuleNotFoundError: No module named 'cloudops_core'` (or `mcp`, `a2a`, `presidio_analyzer`) | Activate the venv, then run lab S0, step 4 again. |
| `requires a different Python: 3.10.x not in '>=3.11'` | Your Python is too old. See lab S0, **If it goes wrong**. |
| `No space left on device` | Run `rm -rf ~/.cache/pip`. In a cloud shell, delete old folders in your home folder. |
| A new terminal "forgot" everything | Each lab starts with **Step 1: Set up the shell**. Run it again in every new terminal. |

## 2. The model

| What you see | Fix |
| --- | --- |
| Answers look like `2 resource(s) match ...` | That is the fake model. It is the default, and it is meant to look like that. Set `CLOUDOPS_MODEL=ollama` for a real one. |
| `httpx.ConnectError: [Errno 111] Connection refused` with `CLOUDOPS_MODEL=ollama` | Ollama is not running. Start the Ollama app, or `ollama serve` in another terminal. |
| `model "llama3.2" not found` | Run `ollama pull llama3.2`. |
| `does not support tools` | That Ollama model cannot call tools. Use `llama3.2`, or another model whose page on ollama.com shows **tools**. |
| `401 Unauthorized` with `CLOUDOPS_MODEL=openai_compatible` | The key is missing. The variable named in `CLOUDOPS_OPENAI_KEY_ENV` (default `OPENAI_API_KEY`) must hold it. Never write the key in a file. |
| A real model calls the wrong tool | Normal for small models. Measure it with `cloudops eval` (lab S3) and improve the tool descriptions. |

## 3. Servers and ports (lab S2)

| What you see | Fix |
| --- | --- |
| `Not up after 30 seconds` | Read the server's log in `lab-files/s2/`. The last lines say why. |
| `address already in use` | A server from an earlier try still runs. Run `bash labs/S2-mcp-and-a2a/cleanup.sh`, then start again. |
| `Connection refused` after it worked before | The server stopped, or you closed the terminal that started it. Run lab S2, steps 1, 5 and 8 again. |

## 4. Cleaning up

From the repo folder:

1. `make cleanup-plan` (or `bash cleanup-all.sh`) lists the lab servers, containers and `lab-files/` folders that are left. It deletes nothing.
2. `make nuke` (or `bash cleanup-all.sh --yes`) asks you to type `yes`, then runs every lab's clean-up from S3 back to S0, and checks again.
3. It ends with `PASS`, or lists what is left.

| What you see | Fix |
| --- | --- |
| `Stopped. Nothing was deleted.` | You did not type `yes` exactly. |
| A server is still listed after `make nuke` | Run `pkill -9 -f 'cloudops-mcp|cloudops-a2a'`, then `make cleanup-plan`. |
| `make: command not found` | Use `bash cleanup-all.sh` and `bash cleanup-all.sh --yes` instead. |

The shared labs make nothing in any cloud, so they cannot add to your cloud bill. The cloud tracks each add their own clean-up.
