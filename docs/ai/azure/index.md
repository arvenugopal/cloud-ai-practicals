# Azure track (Z01 to Z11)

This track builds the CloudOps assistant on Azure, one layer per lab, on top of the shared labs S0 to S3. It uses **Microsoft Agent Framework** for the agent code and **Microsoft Foundry** for the managed services.

Every lab runs free first: on the fake model (or a free local model in Ollama) and on small local fakes of the Azure services, on your own machine. Then each lab has an **Optional paid part** with the real Azure service, its Southeast Asia (Singapore) price and the full procedure. No later lab needs an optional part, so you can do the whole track for USD 0.

## Before you start

- [ ] The shared labs [S0](../shared/S0-setup.md) to [S3](../shared/S3-evals-tracing-guards.md) are done. You have the `.venv` folder from S0.
- [ ] For the optional paid parts only: [azure-practicals](../../azure/index.md) labs 01 to 03 (subscription and budget alert, Azure CLI and Cloud Shell, identity and roles). Later paid parts name the other azure-practicals labs they need (storage, containers, Terraform, monitoring).

Lab Z01 step 1 installs this track's packages into `.venv` once:

```bash
. .venv/bin/activate
pip install --quiet -r requirements.txt -r azure/requirements.txt
pip install --quiet -e . -e azure
```

## The labs

Times are for the free part, then the paid part. The free part of every lab costs USD 0.

| Lab | What you will do | Time | Optional paid part | Paid part cost (Southeast Asia, December 2026) |
| --- | --- | --- | --- | --- |
| [Z01](Z01-model-calls.md) | Model calls through the Responses API: structured JSON and a tool call | 30 + 20 min | A Foundry resource, project and gpt-4.1-mini deployment | less than USD 0.01 in tokens (USD 0.40 and USD 1.60 per million input and output tokens); no hourly charge |
| [Z02](Z02-first-agent.md) | First Agent Framework agent: tools, middleware, sessions | 30 + 10 min | The agent on a Foundry model, and a Foundry prompt agent | less than USD 0.01 in tokens |
| [Z03](Z03-mcp-and-a2a.md) | MCP tools and an A2A agent | 40 + 60 min | The MCP server in Container Apps behind API Management | about USD 0.30 if deleted within 2 hours (APIM Developer USD 0.0658 an hour, registry USD 0.1666 a day) |
| [Z04](Z04-multi-agent-workflows.md) | Multi-agent workflows: sequential, handoff, group chat | 40 + 10 min | The workflows on a Foundry model | less than USD 0.01 |
| [Z05](Z05-memory.md) | Short-term and long-term memory | 30 + 20 min | Cosmos DB serverless as the memory store | less than USD 0.01 (USD 0.285 per million RUs) |
| [Z06](Z06-knowledge.md) | Knowledge: search the runbooks with citations | 40 + 25 min | Foundry IQ on Azure AI Search Free tier | USD 0 on Free; Basic is USD 0.101 an hour if Free cannot hold it |
| [Z07](Z07-safety.md) | Safety: prompt attacks and output checks | 45 + 20 min | A Foundry guardrail with Prompt Shields | less than USD 0.01 in tokens |
| [Z08](Z08-approval-and-data-protection.md) | Human approval with Durable Functions, and PII redaction | 40 + 40 min | Durable Functions on Flex Consumption, Azure Language PII | under USD 0.10 |
| [Z09](Z09-identity.md) | Identity: least privilege for the agent | 30 + 25 min | A managed identity and real role assignments | USD 0 (a few tokens) |
| [Z10](Z10-tracing-and-evals.md) | Tracing and a regression gate on the golden set | 30 + 30 min | Application Insights traces and a Foundry evaluation | less than USD 0.01 (5 GB a month of logs free) |
| [Z11](Z11-deploy-and-cost.md) | Deploy behind the Responses protocol, and compare costs | 45 + 60 min | Container Apps with Terraform, then a Foundry hosted agent | under USD 0.30 the same day (registry USD 0.1666 a day; hosted agent about USD 0.074 an hour per session) |

## Where the paid parts put things

Every paid part loads the same settings with `. azure/lib/paid-env.sh`: region `southeastasia`, resource group `rg-agentlabs-azure` (Z11 makes its own, `rg-agentlabs-z11`), and the tags `course=ai-agent-labs track=azure lab=z0N` on every resource. The tags are how the clean-up kit finds them.

## The clean-up kit

Each lab has a `cleanup.sh` that stops its local servers and deletes its folder in `lab-files/`. For the whole track:

```bash
bash azure/cleanup-track.sh
```

**You should see** a dry run: what the track could have left in Azure (with a rough cost for each kind of resource), soft-deleted names, local servers and folders, and `N item(s) found.` Nothing is deleted. Without `az login` it checks only this machine.

To delete, add `--yes`. It asks you to type your subscription ID, deletes the track's resource groups and tagged resources, purges soft-deleted Foundry and API Management names, runs every lab's `cleanup.sh`, checks again and prints `PASS: nothing from the Azure track is left`. Add `--lab z03` to do only one lab.

```bash
# real account only
bash azure/cleanup-track.sh --yes
```

The repo's [clean-up kit](../index.md#the-clean-up-kit) covers the shared labs.
