#!/usr/bin/env python3
"""Check local file links and GitHub heading anchors in living handoff docs."""
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def anchors(text):
    found, counts = set(), {}
    for title in re.findall(r"^#{1,6}\s+(.+?)\s*#*\s*$", text, re.M):
        slug = "".join(c for c in title.lower() if c in "_ -" or c.isspace()
                       or unicodedata.category(c)[0] in "LMN")
        slug = re.sub(r"\s", "-", slug)
        index = counts.get(slug, 0); counts[slug] = index + 1
        found.add(slug + (f"-{index}" if index else ""))
    return found


def check():
    paths = [ROOT / "README.md", *ROOT.glob("handoff/*.md"), ROOT / "handoff/verification/README.md",
             *ROOT.glob("apps/*/README.md"), *ROOT.glob("apps/*/docs/DEVELOPMENT.md")]
    failures, checked = [], 0
    for source in paths:
        text = source.read_text()
        text = re.sub(r"```.*?```", "", text, flags=re.S)
        for target in re.findall(r"(?<!!)\[[^\]\n]+\]\(([^)\n]+)\)", text):
            url = urlsplit(target.strip("<>"))
            if url.scheme or target.startswith("//"): continue
            path = (source.parent / unquote(url.path)).resolve() if url.path else source
            checked += 1
            problem = "missing file" if not path.exists() else None
            if not problem and url.fragment and path.suffix == ".md":
                if unquote(url.fragment) not in anchors(path.read_text()): problem = "missing heading anchor"
            if problem: failures.append(f"{source.relative_to(ROOT)}: {target}: {problem}")
    for message in failures: print("FAIL " + message)
    print(f"HANDOFF_LINKS_{'FAILED' if failures else 'OK'} checked={checked} failures={len(failures)}")
    return bool(failures)


if __name__ == "__main__":
    sys.exit(check())
