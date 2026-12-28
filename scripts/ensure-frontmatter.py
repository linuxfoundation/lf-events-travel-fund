#!/usr/bin/env python3
# Copyright The Linux Foundation and each contributor to LFX.
# SPDX-License-Identifier: MIT
"""Keeps public_url and published as a person set them, after the AI rewrite.

Intercom's GitHub sync reads these two keys: public_url is the page Fin cites
(without it Fin cites no source), published makes the article available. They are
a person's decision, so the AI never sets them:

- An article that already exists keeps both keys exactly as they are in the last
  commit (HEAD), including having no key at all. Whatever the AI added, changed or
  dropped is put back.
- A new article gets public_url from sources.json if it has none, so Fin can cite the
  page. It never gets published: a reviewer adds it when they want the article live.

New articles and anything a person should check are listed in the pull request
summary. An article without frontmatter is listed too; the run carries on.

Usage: ensure-frontmatter.py <sources.json> <changed.txt> [summary.md]
"""
import json
import pathlib
import subprocess
import sys

KEYS = ("public_url", "published")


def split(text: str) -> tuple[list[str], list[str]] | None:
    """(frontmatter lines, rest of the file) or None if there is no closed frontmatter."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        return None
    return lines[1:end], lines[end:]


def key_of(line: str) -> str:
    return line.split(":", 1)[0].strip()


def committed(path: pathlib.Path) -> list[str] | None:
    """The article's frontmatter lines in HEAD, [] if it had none, None if it's new."""
    shown = subprocess.run(["git", "show", f"HEAD:{path.as_posix()}"], capture_output=True, text=True)
    if shown.returncode != 0:
        return None
    parts = split(shown.stdout)
    return parts[0] if parts else []


def fix(path: pathlib.Path, page_url: str, notes: list[str]) -> None:
    text = path.read_text(encoding="utf-8")
    parts = split(text)
    if parts is None:
        notes.append(f"- `{path}`: no frontmatter. Add `title` and `description` by hand.")
        return
    head, rest = parts
    old = committed(path)
    body = [l for l in head if key_of(l) not in KEYS]
    if old is not None:
        # Existing article: exactly the committed public_url and published lines, or none.
        body += [l for l in old if key_of(l) in KEYS]
    else:
        url = next((l for l in head if key_of(l) == "public_url"), None)
        body.append(url or f"public_url: {page_url}")
        notes.append(f"- `{path}` is new. It has no `published` key: add `published: true` when it should go live.")
    new = "\n".join(["---", *body, *rest])
    if new != text:
        path.write_text(new, encoding="utf-8")
        print(f"fixed: {path}")


def main() -> int:
    sources = {s["slug"]: s for s in json.loads(pathlib.Path(sys.argv[1]).read_text())}
    changed = [l.strip() for l in pathlib.Path(sys.argv[2]).read_text().splitlines() if l.strip()]
    notes: list[str] = []
    for slug in changed:
        src = sources[slug]
        for md in sorted(pathlib.Path(src["docs_dir"]).rglob("*.md")):
            fix(md, src["page_url"], notes)
    for n in notes:
        print(n)
    if notes and len(sys.argv) > 3:
        with open(sys.argv[3], "a", encoding="utf-8") as out:
            out.write("\n\n## Frontmatter for the reviewer\n\n" + "\n".join(notes) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
