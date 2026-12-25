# Cloud and AI practicals

**Read online:** [arvenugopal.github.io/cloud-ai-practicals](https://arvenugopal.github.io/cloud-ai-practicals/)

This repo builds the course website for four lab repos:

| Repo | What it holds |
| --- | --- |
| `aws-practicals` | 24 AWS labs, basics to Solutions Architect Associate level |
| `gcp-practicals` | 24 Google Cloud labs, basics to Professional Cloud Architect level |
| `azure-practicals` | 24 Azure labs, basics to Solutions Architect Expert level |
| `ai-agent-labs` | 4 shared AI agent labs and 11 labs each on Google Cloud, AWS and Azure |

## How the site is built

The pages under `docs/` are copied from the lab repos' README files by `scripts/sync_labs.py`, which also writes `mkdocs.yml` from `mkdocs.base.yml`. The site is built only from `docs/`, so a change in a lab repo never breaks it.

To refresh the site after the labs change:

```bash
# with aws-practicals, gcp-practicals, azure-practicals and ai-agent-labs cloned next to this repo
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python3 scripts/sync_labs.py
mkdocs build --strict
mkdocs serve          # look at it on http://127.0.0.1:8000
git add docs mkdocs.yml && git commit -m "Refresh lab pages"
```

## Publishing

`.github/workflows/site.yml` checks every push with `mkdocs build --strict`. When GitHub Pages is turned on for this repo, it also publishes the site.

To turn Pages on: **Settings**, then **Pages**, then under **Build and deployment** set **Source** to **GitHub Actions**. Then open **Actions**, pick **site**, and click **Run workflow**. A GitHub Pages site is public, even when its repo is private. On a free GitHub plan, Pages needs the repo to be public.
