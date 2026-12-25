# Glossary

Every new word from the labs, in one place. The lab in brackets is where it first appears.

| Word | Meaning |
| --- | --- |
| A2A, Agent2Agent (S2) | An open protocol for one agent to send work to another agent. |
| Agent (S1) | A program that uses a model to decide which tools to call, in a loop, until it can answer. |
| Agent card (S2) | The JSON file at `/.well-known/agent-card.json` that says who an A2A agent is, what it can do and where to call it. |
| Agent loop (S1) | Ask the model, run the tools it asks for, give it the results, repeat until it answers or a stop rule fires. |
| Artifact, A2A (S2) | A result an A2A task produces, such as a piece of text. |
| Backend, model (S1) | Where the model runs: `fake`, `ollama` or `openai_compatible` in these labs. |
| Budget, per run (S3) | The most one agent run may cost before it is stopped. |
| Change request (S1) | A written request to change something, such as restarting a VM. The agent may raise one; only a person may approve it. |
| Editable install (S0) | `pip install -e .`: installs the repo's own code so your changes work at once. |
| Eval (S3) | An automatic test of an agent's behaviour, scored over many cases. |
| Fake model (S0) | A stand-in for a real model that follows fixed rules, so tests always get the same answer. |
| GenAI conventions (S3) | OpenTelemetry's agreed names for model and agent spans, such as `chat` and `gen_ai.usage.input_tokens`. |
| Golden set (S3) | The fixed list of test questions, with the expected tool, arguments and keywords. |
| Human in the loop, human approval (S3) | A step that waits for a person before anything changes. |
| Jaeger (S3) | A free tracing tool with a web page that shows traces on a timeline. |
| JSON-RPC (S2) | A simple way to call a function over HTTP with JSON: a method, parameters and an id. |
| JSON schema (S1) | A JSON description of what arguments a tool takes, and of what type. |
| LLM judge (S3) | A model call that grades another model's answer, PASS or FAIL. |
| Max steps (S1) | The stop rule that ends the loop after a fixed number of model calls. |
| MCP, Model Context Protocol (S2) | An open protocol for giving agents tools, data and prompts. |
| MCP client, MCP server (S2) | The program (in the agent) that uses tools, and the program that offers them. |
| MCP Inspector (S2) | The official web page for testing an MCP server by hand. |
| Ollama (S0) | A free program that runs open models on your own machine. |
| OpenTelemetry, OTel, OTLP (S3) | The open standard for traces, metrics and logs; OTLP is how the data is sent. |
| OPA, Rego (S3) | Open Policy Agent, a policy engine, and Rego, the language its rules are written in. |
| Pinned version (S0) | An exact version in `requirements.txt`, so everyone gets the same package. |
| PII, personal data (S3) | Anything that identifies a person: names, emails, phone numbers, IDs. |
| Policy as code (S3) | Rules kept in a file that a program enforces, so they can be reviewed and changed on their own. |
| Presidio (S3) | Microsoft's open source library that finds and replaces personal data. |
| Redaction (S3) | Replacing personal data with a placeholder like `<EMAIL_ADDRESS>`. |
| Runbook (S0) | A short, step-by-step note on how to handle one kind of problem. |
| Scenario (S0) | The made-up company data the assistant works on. |
| Skill, A2A (S2) | One thing an A2A agent says it can do, listed on its card. |
| Span (S3) | One timed step inside a trace, such as one model call or one tool call. |
| stdio transport (S2) | The MCP client starts the server as a child process and talks through its input and output. |
| Stop rule (S1) | A limit that ends the agent loop: maximum steps, or a budget. |
| Streamable HTTP (S2) | MCP's transport over the web, for servers that run on their own. |
| Task, A2A (S2) | A2A's unit of work, with a state such as `TASK_STATE_COMPLETED`. |
| Token (S3) | The unit models read and write, about four characters of English. Models are priced per million tokens. |
| Tool call (S1) | The model's request to run a tool with some arguments. The model never runs it itself. |
| Tool result (S1) | What your code sends back to the model after it runs the tool. |
| Tool spec (S1) | A tool's name, description and JSON schema: all the model knows about it. |
| Trace (S3) | The record of one run, made of spans. |
| Virtual environment, venv (S0) | A folder with its own Python and packages, apart from the rest of the machine. |
