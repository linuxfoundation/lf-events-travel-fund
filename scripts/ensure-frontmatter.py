#!/usr/bin/env python3
# Copyright The Linux Foundation and each contributor to LFX.
# SPDX-License-Identifier: MIT
"""Sets public_url, and published if missing, on every article of each changed source.

Intercom's GitHub sync reads these two keys: public_url is the page Fin cites,
published: true makes the article available. The AI step may drop or forget them,
so this step sets them itself. public_url always follows sources.json. An existing
published value is kept, so a person can unpublish an article on purpose. Other
frontmatter keys are kept as they are.

An article it can't fix (no frontmatter) is listed in the pull request summary for a
person to fix; the run carries on, so the website change still reaches review.

Usage: ensure-frontmatter.py <sources.json> <changed.txt> [summary.md]
"""
import json
import pathlib
import sys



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
    published = next((l for l in lines[1:end] if l.split(":", 1)[0].strip() == "published"), "published: true")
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
