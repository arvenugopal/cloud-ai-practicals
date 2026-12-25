#!/usr/bin/env python3
"""Copy the lab pages from the four lab repos into docs/ and write mkdocs.yml.

Run it from this repo with the four lab repos cloned next to it:

    ../aws-practicals  ../gcp-practicals  ../azure-practicals  ../ai-agent-labs

    python3 scripts/sync_labs.py

The site is built only from docs/, so a change in a lab repo never breaks the
site. Run this script again, check `mkdocs build --strict`, and commit docs/.
"""
from __future__ import annotations

import os
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SRC = Path(os.environ.get("LAB_REPOS", HERE.parent))
DOCS = HERE / "docs"
SITE_URL = "https://arvenugopal.github.io/cloud-ai-practicals/"

CLOUDS = [
    ("aws", "aws-practicals", "AWS"),
    ("gcp", "gcp-practicals", "Google Cloud"),
    ("azure", "azure-practicals", "Azure"),
]
AI_TRACKS = [("gcp", "Google Cloud track"), ("aws", "AWS track"), ("azure", "Azure track")]
REPO_KEYS = {repo: key for key, repo, _ in CLOUDS} | {"ai-agent-labs": "ai"}

LINK = re.compile(r"(?<!!)\[([^\]]*)\]\(([^)\s]+)\)")
FENCE = re.compile(r"^(```|~~~)")


def title_of(md: Path) -> str:
    for line in md.read_text().splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return md.parent.name


def collect() -> list[tuple[Path, Path, str]]:
    """Return (source README, page path under docs/, nav title)."""
    pages = []
    for key, repo, _ in CLOUDS:
        root = SRC / repo
        pages.append((root / "README.md", Path(key) / "index.md", "Start here"))
        for lab in sorted((root / "labs").iterdir()):
            if (lab / "README.md").exists():
                pages.append((lab / "README.md", Path(key) / "labs" / f"{lab.name}.md", title_of(lab / "README.md")))
        for extra, name in (("STUCK.md", "When you are stuck"), ("GLOSSARY.md", "Glossary")):
            if (root / extra).exists():
                pages.append((root / extra, Path(key) / extra.lower(), name))
    root = SRC / "ai-agent-labs"
    pages.append((root / "README.md", Path("ai") / "index.md", "Start here"))
    for lab in sorted((root / "labs").iterdir()):
        if (lab / "README.md").exists():
            pages.append((lab / "README.md", Path("ai") / "shared" / f"{lab.name}.md", title_of(lab / "README.md")))
    for track, _ in AI_TRACKS:
        pages.append((root / track / "README.md", Path("ai") / track / "index.md", "Track overview"))
        for lab in sorted(p for p in (root / track).iterdir() if p.is_dir() and re.match(r"[GAZ]\d\d", p.name)):
            if (lab / "README.md").exists():
                pages.append((lab / "README.md", Path("ai") / track / f"{lab.name}.md", title_of(lab / "README.md")))
    for extra, name in (("STUCK.md", "When you are stuck"), ("GLOSSARY.md", "Glossary")):
        if (root / extra).exists():
            pages.append((root / extra, Path("ai") / extra.lower(), name))
    return pages


def rewrite(text: str, src: Path, page: Path, mapping: dict[Path, Path]) -> str:
    """Point links at site pages; turn links to repo files into plain names."""

    def fix(m: re.Match) -> str:
        label, target = m.group(1), m.group(2)
        url, _, anchor = target.partition("#")
        anchor = f"#{anchor}" if anchor else ""
        gh = re.match(r"https://github\.com/arvenugopal/([\w.-]+)/?$", url)
        if gh and gh.group(1) in REPO_KEYS:
            dest = Path(REPO_KEYS[gh.group(1)]) / "index.md"
            return f"[{label}]({os.path.relpath(dest, page.parent)})"
        if re.match(r"^[a-z]+:", url) or url.startswith("#") or not url:
            return m.group(0)
        resolved = (src.parent / url).resolve()
        if resolved.is_dir() and (resolved / "README.md").exists():
            resolved = resolved / "README.md"
        if resolved in mapping:
            return f"[{label}]({os.path.relpath(mapping[resolved], page.parent)}{anchor})"
        return f"{label} (`{url}` in the lab repo)" if label.strip("`") != url else f"`{url}`"

    out, in_fence = [], False
    for line in text.splitlines():
        if line.startswith("**Read online:**"):
            continue  # the site does not need a link to itself
        if FENCE.match(line.strip()):
            in_fence = not in_fence
        out.append(line if in_fence else LINK.sub(fix, line))
    return "\n".join(out) + "\n"


def cost_box(md: str) -> str:
    """The first table under '## Time and cost', or ''."""
    m = re.search(r"^## Time and cost\s*\n+((?:\|.*\n)+)", md, re.M)
    return m.group(1) if m else ""


def main() -> int:
    missing = [r for r in [c[1] for c in CLOUDS] + ["ai-agent-labs"] if not (SRC / r).exists()]
    if missing:
        print("Clone these next to this repo first:", ", ".join(missing))
        return 1
    pages = collect()
    mapping = {src.resolve(): page for src, page, _ in pages}
    for sub in ("aws", "gcp", "azure", "ai"):
        shutil.rmtree(DOCS / sub, ignore_errors=True)
    for src, page, _ in pages:
        dest = DOCS / page
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(rewrite(src.read_text(), src, page, mapping))

    # One page with every lab's time and cost box.
    lines = ["# Time and cost of every lab", "",
             "Every lab runs free first. Anything that costs money is an **Optional paid part**, "
             "with its price and every step, so you choose. Prices were checked in December 2026; "
             "check the provider's pricing page before you run a paid part.", ""]
    for src, page, title in pages:
        if page.name in ("index.md", "stuck.md", "glossary.md"):
            continue
        box = cost_box((DOCS / page).read_text())
        box = box.replace('](#', f'](' + page.as_posix() + '#')
        if box:
            lines += [f"## [{title}]({page.as_posix()})", "", box]
    (DOCS / "costs.md").write_text("\n".join(lines))

    # Navigation.
    def section(prefix: Path) -> list:
        return [{t: p.as_posix()} for _, p, t in pages if p.parent == prefix and p.name not in ("stuck.md", "glossary.md")]

    nav = [{"Home": "index.md"}, {"How the course works": "how-it-works.md"}]
    for key, _, name in CLOUDS:
        labs = section(Path(key) / "labs")
        nav.append({name: [{"Start here": f"{key}/index.md"},
                           {"Labs 01 to 12: basics": labs[:12]},
                           {"Labs 13 to 24: advanced": labs[12:]},
                           {"When you are stuck": f"{key}/stuck.md"},
                           {"Glossary": f"{key}/glossary.md"}]})
    ai = [{"Start here": "ai/index.md"}, {"Shared labs S0 to S3": section(Path("ai/shared"))}]
    for track, name in AI_TRACKS:
        ai.append({name: section(Path("ai") / track)})
    ai += [{"When you are stuck": "ai/stuck.md"}, {"Glossary": "ai/glossary.md"}]
    nav += [{"AI agent labs": ai}, {"Time and cost": "costs.md"}, {"Clean up": "cleanup.md"}]

    config = (HERE / "mkdocs.base.yml").read_text()
    config += "\nnav:\n" + "\n".join("  " + l for l in json_to_yaml(nav).splitlines()) + "\n"
    (HERE / "mkdocs.yml").write_text(config)
    print(f"Wrote {len(pages)} lab pages, costs.md and mkdocs.yml")
    return 0


def json_to_yaml(obj, indent: int = 0) -> str:
    """Tiny YAML writer for the nav (lists of one-key dicts and strings)."""
    pad = "  " * indent
    out = []
    for item in obj:
        (k, v), = item.items()
        k = k.replace('"', "'")
        if isinstance(v, list):
            out.append(f'{pad}- "{k}":')
            out.append(json_to_yaml(v, indent + 2))
        else:
            out.append(f'{pad}- "{k}": {v}')
    return "\n".join(out)


if __name__ == "__main__":
    sys.exit(main())
