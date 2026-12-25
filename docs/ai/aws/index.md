# AWS track (A01 to A11)

This track builds the CloudOps assistant on AWS, one layer per lab, with Strands Agents, the Bedrock Converse API and Amazon Bedrock AgentCore. Every lab runs free first, on the fake model or a local Ollama model, on your own machine, with moto (a fake AWS) and cedarpy where a lab needs AWS services or policies. Then each lab has an **Optional paid part** that runs the same thing on the managed service in Singapore (`ap-southeast-1`), with its price and the full procedure. No later lab needs an optional part.

## Before you start

- [ ] The shared labs [S0](../shared/S0-setup.md) to [S3](../shared/S3-evals-tracing-guards.md) are done.
- [ ] For the optional paid parts only: [aws-practicals](../../aws/index.md) labs 01 to 03 (a safe account with a budget, the AWS CLI, and an IAM user or role you sign in with). AWS CloudShell is fine.
- [ ] Lab A01 step 1 installs this track's packages into the same `.venv` as the shared labs. Every lab starts with `. .venv/bin/activate`.

## The labs

| Lab | What you will do | Time | Cost (free path) | Optional paid part, rough cost |
| --- | --- | --- | --- | --- |
| [A01](A01-model-calls.md) | Tool use and JSON output with the Bedrock Converse API | 40 min | USD 0 | Converse on Amazon Nova Lite, under USD 0.01 |
| [A02](A02-first-strands-agent.md) | Your first Strands agent with three tools | 40 min | USD 0 | The agent on Bedrock, under USD 0.01 |
| [A03](A03-mcp-and-a2a.md) | MCP tools and an A2A hand-off in Strands | 45 min | USD 0 | AgentCore Gateway in front of a Lambda, under USD 0.01 if cleaned up the same day |
| [A04](A04-multi-agent.md) | A supervisor, a graph and a swarm, and LangGraph for comparison | 45 min | USD 0 | The three patterns on Bedrock, under USD 0.02 |
| [A05](A05-memory.md) | Short-term and long-term memory | 40 min | USD 0 | AgentCore Memory, under USD 0.01 if deleted the same day |
| [A06](A06-knowledge.md) | Runbook search with citations (RAG) | 45 min | USD 0 | Bedrock Knowledge Base on S3 Vectors, under USD 0.05 if deleted the same day |
| [A07](A07-safety.md) | Input and output guards, tested with 40 messages | 45 min | USD 0 | Amazon Bedrock Guardrails, under USD 0.05 |
| [A08](A08-approval-and-data-protection.md) | Human approval with Step Functions, and redaction | 50 min | USD 0 | Step Functions, SNS and Comprehend, under USD 0.01 |
| [A09](A09-identity-and-policy.md) | Identity and tool policy with Cedar | 45 min | USD 0 | AgentCore Policy and Identity, under USD 0.01 (plus the A03 gateway if you make it again) |
| [A10](A10-observability-and-evals.md) | A regression gate and traces | 40 min | USD 0 | AgentCore Observability and Evaluations, under USD 0.05 |
| [A11](A11-deploy-and-cost.md) | Package, deploy with Terraform, compare costs, tear down to zero | 45 min | USD 0 | AgentCore Runtime with Terraform and a budget, under USD 0.05 if destroyed the same day |

All together: about 8 hours, and USD 0 on the free path. If you do every optional part and delete each one the same day, it stays under USD 0.30. Prices were read on the AWS pricing pages and the AWS Price List API for `ap-southeast-1` on 25 December 2026. Each lab's paid part shows its own table: check it again before you run it.

## Clean up

Every lab has its own `cleanup.sh`, and every lab's Clean up step runs it. Everything the paid parts make is named `cloudops...` and tagged `course=ai-agent-labs`, so one script can find what is left in your account:

```bash
# real account only
bash aws/cleanup-track.sh
```

**You should see** a list of every kind of resource the track can make, with `none` or the names found, and a rough cost for what is left. This is a dry run: it deletes nothing.

To delete what it found:

```bash
# real account only
bash aws/cleanup-track.sh --yes
```

It asks you to type your AWS account ID, deletes everything it listed, checks again and prints `PASS`, or what is still there. Run it once for each region you used (`AWS_REGION=... bash aws/cleanup-track.sh`). A service you have no permission to list shows `NOT CHECKED`: look at it yourself in the console.
