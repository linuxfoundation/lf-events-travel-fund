#!/usr/bin/env bash
# Copyright The Linux Foundation and each contributor to LFX.
# SPDX-License-Identifier: MIT
# Checks each WordPress page in sources.json against its saved snapshot.
# Writes changed slugs to $RUNNER_TEMP/changed.txt and sets the "changed" step output.
# FORCE=true marks every source as changed (for demos and first runs).
set -euo pipefail

changed_file="${RUNNER_TEMP:-/tmp}/changed.txt"
: > "$changed_file"

while read -r src; do
  slug=$(jq -r .slug <<<"$src")
  api=$(jq -r .api <<<"$src")

  page=$(curl -fsS -A "website-fin-sync" "$api?_fields=modified,content")
  modified=$(jq -r .modified <<<"$page")
  jq -r .content.rendered <<<"$page" > "snapshots/$slug.new.snapshot"

  old_modified=$(cat "snapshots/$slug.modified" 2>/dev/null || echo none)
  if [[ "${FORCE:-false}" == "true" ]] \
     || [[ "$modified" != "$old_modified" ]] \
     || ! cmp -s "snapshots/$slug.new.snapshot" "snapshots/$slug.snapshot"; then
    echo "changed: $slug (modified $old_modified -> $modified)"
    # Keep the previous snapshot so the rewrite step can see what changed.
    [[ -f "snapshots/$slug.snapshot" ]] && cp "snapshots/$slug.snapshot" "snapshots/$slug.old.snapshot"
    mv "snapshots/$slug.new.snapshot" "snapshots/$slug.snapshot"
    echo "$modified" > "snapshots/$slug.modified"
    echo "$slug" >> "$changed_file"
  else
    echo "unchanged: $slug"
    rm "snapshots/$slug.new.snapshot"
  fi
done < <(jq -c '.[]' sources.json)

if [[ -s "$changed_file" ]]; then
  echo "changed=true" >> "${GITHUB_OUTPUT:-/dev/null}"
else
  echo "changed=false" >> "${GITHUB_OUTPUT:-/dev/null}"
fi
