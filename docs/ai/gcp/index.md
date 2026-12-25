# Google Cloud track (G01 to G11)

This track builds the CloudOps assistant on Google Cloud, one layer per lab, with the Agent Development Kit (ADK) and the Google Gen AI SDK. Every lab runs free first, on the fake model or a local Ollama model, on your own machine. Then each lab has an **Optional paid part** that runs the same thing on the managed service in Singapore (`asia-southeast1`), with its price and the full procedure. No later lab needs an optional part.

## Before you start

- [ ] The shared labs [S0](../shared/S0-setup.md) to [S3](../shared/S3-evals-tracing-guards.md) are done.
- [ ] For the optional paid parts only: [gcp-practicals](../../gcp/index.md) labs 01 to 03 (a project with billing, gcloud, and IAM).
- [ ] Lab G01 step 1 makes this track's own environment, `gcp/.venv`. Every lab starts with `. gcp/.venv/bin/activate`.

## The labs

| Lab | What you will do | Time | Cost (free path) | Optional paid part, rough cost |
| --- | --- | --- | --- | --- |
| [G01](G01-model-calls.md) | Function calling and JSON output with the Gen AI SDK | 40 min | USD 0 | Gemini in Singapore, under USD 0.01 |
| [G02](G02-first-adk-agent.md) | Your first ADK agent, run three ways, tested with `adk eval` | 40 min | USD 0 | The agent and its 23 test cases on Gemini, under USD 0.05 |
| [G03](G03-mcp-and-a2a.md) | MCP tools and an A2A hand-off in ADK | 45 min | USD 0 | The same agent on Gemini, under USD 0.01 |
| [G04](G04-multi-agent.md) | A supervisor, specialists, workflow agents, and LangGraph for comparison | 50 min | USD 0 | The supervisor on Gemini, under USD 0.01 |
| [G05](G05-sessions-memory.md) | Sessions, state and memory | 40 min | USD 0 | Agent Platform Sessions and Memory Bank, under USD 0.05 if deleted the same day |
| [G06](G06-knowledge.md) | Runbook search with citations (RAG) | 45 min | USD 0 | Real embeddings and BigQuery, under USD 0.01. RAG Engine from about USD 0.09 an hour while its database runs |
| [G07](G07-safety.md) | Guards before the model, after it and before every tool | 45 min | USD 0 | Model Armor, inside its free 2 million tokens a month: USD 0 |
| [G08](G08-approval-data-protection.md) | Human approval through a queue, and redaction | 50 min | USD 0 | Pub/Sub and Sensitive Data Protection, inside their free tiers: USD 0 |
| [G09](G09-identity-gateway.md) | Agent identity, a registry and a gateway policy | 40 min | USD 0 | A real Agent Identity and Agent Gateway, under USD 0.01 |
| [G10](G10-evals-tracing.md) | A regression gate, traces, and a judge model | 45 min | USD 0 | Cloud Trace (free tier) and the Gen AI evaluation service, under USD 0.05 |
| [G11](G11-deploy-cost.md) | Build a container, deploy, count the cost, tear down to zero | 60 min | USD 0 | Budget, Cloud Run, Cloud Build and Agent Runtime, under USD 0.10 if torn down the same day |

All together: about 8 hours 40 minutes, and USD 0 on the free path. If you do every optional part and delete each one the same day, it stays under USD 0.50.

## Clean up

Each lab has its own `cleanup.sh`. For everything the track could have left, on this machine and in your project, use the track's clean-up kit:

```bash
bash gcp/cleanup-track.sh            # dry run: lists what is left and its rough cost, deletes nothing
```

To delete what it lists, run `bash gcp/cleanup-track.sh --yes`. It asks you to type your project id, deletes, checks again and prints `PASS` when nothing is left. Add `--lab g07` to look at one lab only.

Every cloud resource the labs make carries the labels `course=ai-agent-labs`, `track=gcp` and `lab=gNN`, so the kit finds it. Run the dry run at the end of every paid part.
