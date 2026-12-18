#!/usr/bin/env python3
# Copyright The Linux Foundation and each contributor to LFX.
# SPDX-License-Identifier: MIT
"""Sets public_url and published on every article of each changed source.

Intercom's GitHub sync reads these two keys: public_url is the page Fin cites,
published: true makes the article available. The AI step may drop or change them,
so this step sets them itself. public_url always follows sources.json. published is
a person's decision: an article that already exists keeps the value it has in the
last commit (HEAD), whatever the AI wrote; only a new article gets published: true.
Other frontmatter keys are kept as they are.

An article it can't fix (no frontmatter) is listed in the pull request summary for a
person to fix; the run carries on, so the website change still reaches review.

Usage: ensure-frontmatter.py <sources.json> <changed.txt> [summary.md]
"""
import json
import pathlib
import subprocess
import sys



def published_line(lines: list[str]) -> str | None:
    """The `published:` line of a frontmatter block, or None."""
    if not lines or lines[0].strip() != "---":
        return None
    for line in lines[1:]:
        if line.strip() == "---":
            return None
        if line.split(":", 1)[0].strip() == "published":
            return line
    return None


def committed_published(path: pathlib.Path) -> str | None:
    """The `published:` line of this article in HEAD, or None if it's new or had none."""
    shown = subprocess.run(["git", "show", f"HEAD:{path.as_posix()}"], capture_output=True, text=True)
    return published_line(shown.stdout.split("\n")) if shown.returncode == 0 else None


def fix(path: pathlib.Path, page_url: str) -> str | None:
    """Returns None when the file is fine, or a problem for a person to fix."""
    text = path.read_text(encoding="utf-8")
    lines = text.split("\n")
    if lines[0].strip() != "---":
        return "no frontmatter"
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        return "frontmatter is not closed"
    keys = [l.split(":", 1)[0].strip() for l in lines[1:end]]
    published = committed_published(path) or "published: true"
    head = [l for l, k in zip(lines[1:end], keys) if k not in ("public_url", "published")]
    head += [f"public_url: {page_url}", published]
    new = "\n".join([lines[0], *head, *lines[end:]])
    if new != text:
        path.write_text(new, encoding="utf-8")
        print(f"fixed: {path}")
    return None


def main() -> int:
    sources = {s["slug"]: s for s in json.loads(pathlib.Path(sys.argv[1]).read_text())}
    changed = [l.strip() for l in pathlib.Path(sys.argv[2]).read_text().splitlines() if l.strip()]
    problems = []
    for slug in changed:
        src = sources[slug]
        for md in sorted(pathlib.Path(src["docs_dir"]).glob("*.md")):
            problem = fix(md, src["page_url"])
            if problem:
                print(f"::warning file={md}::{problem}")
                problems.append(f"- `{md}`: {problem}. Add `title`, `description`, `public_url` and `published` by hand.")
    if problems and len(sys.argv) > 3:
        with open(sys.argv[3], "a", encoding="utf-8") as out:
            out.write("\n\n## Frontmatter to fix by hand\n\n" + "\n".join(problems) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
