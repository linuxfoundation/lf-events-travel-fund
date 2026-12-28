# LF Events Travel Fund Policy

Repository to manage the Events Travel Fund Policy

## Website to Fin sync

A weekly check of the public Travel Fund page on events.linuxfoundation.org. When the page changes, GitHub Copilot
rewrites the affected articles in `docs/` and a bot opens a pull request for a person to review. Nothing reaches
`main`, or Intercom, until someone merges that pull request.

### Files

| File | What it is |
|---|---|
| `sources.json` | The watch list: which website pages to check, and where their articles go |
| `snapshots/<slug>.snapshot`, `snapshots/<slug>.modified` | The last copy of each page (its HTML) and its WordPress `modified` date, as of the last merge |
| `docs/` | The Fin articles, one question per file. The only folder Intercom syncs |
| `scripts/check-sources.sh` | Asks WordPress for each watched page and compares it with `snapshots/` |
| `scripts/ensure-frontmatter.py` | Keeps `public_url` and `published` exactly as they are on `main` (the AI can't add, change or drop them). A new article gets `public_url` if it has none, never `published` |
| `.github/workflows/website-fin-sync.yml` | The weekly run: Mondays 06:00 UTC, or by hand from the Actions tab (with a `force` option) |

### How a run works

1. `check-sources.sh` makes one call per page to the WordPress API (`<api>?_fields=modified,content`): public
   content only, no login. A page counts as changed if its date **or** its content differs from `snapshots/`.
2. Nothing changed: the run stops in about 20 seconds, with no AI.
3. Something changed: Copilot CLI (Claude Sonnet 5.5, billed to the org's Copilot) compares the old and new copy and
   rewrites only the affected articles to the Fin content standard in `linuxfoundation/lfx-skills`. Then
   `ensure-frontmatter.py` puts `public_url` and `published` back as they are on `main`. New articles get the page's
   `public_url` but no `published`: the pull request lists them, and a reviewer adds `published: true` to put one live.
4. A second job opens one pull request from branch `website-fin-sync/update`, as the `lf-travel-fund-docs-sync`
   GitHub App. Its description lists what changed on the page, every article touched, and anything that needs a
   person's decision. If nobody merges it, the next run updates the same pull request, unless a person has added
   commits to it: then runs pause (with a warning in the run log) until that pull request is merged or closed, so
   their edits are never overwritten.
5. A person reviews, edits if needed, and merges. Snapshots only move forward on merge.

If the Copilot step fails, the pull request still opens with the website change and a note that the articles need a
manual update.

### The watch list (`sources.json`)

| Field | Meaning | Example |
|---|---|---|
| `slug` | Short name, used for the snapshot files | `travel-fund-policies` |
| `api` | The page's WordPress API address (page ID) | `https://events.linuxfoundation.org/wp-json/wp/v2/pages/131818` |
| `page_url` | The public page. Becomes `public_url`, the link Fin cites | `https://events.linuxfoundation.org/travel-fund-policies/` |
| `docs_dir` | Folder for its articles. One page per folder: a new article in it gets that page's `public_url` | `docs` (fine while there's one page) |
| `audience` | Note only. The Fin audience is set in Intercom, not here | `LF Events - Travel Fund` |

**To add a page:** add one entry through a pull request, with its own `docs_dir` (for example
`docs/visa-request/`), and move the Travel Fund articles into their own folder at the same time. The next run sees a
page with no snapshot as changed and writes its articles. New articles reach Intercom with Fin off and no audience:
set both in Intercom after the merge.

### Setup it relies on

- GitHub App `lf-travel-fund-docs-sync`, installed on this repo only (Contents and Pull requests write). Its client
  ID is the `APP_CLIENT_ID` variable and its key the `APP_PRIVATE_KEY` secret.
- The org Copilot policy that allows Copilot CLI billed to the organization, with Claude Sonnet 5.5 allowed.

### Security model

- Runs only on its schedule or by hand. No comment, `pull_request_target` or fork-PR triggers.
- The job that reads web content and runs Copilot has a read-only GitHub token (not saved to `.git/config`) that can
  also make Copilot requests. It holds no other credential.
- Copilot gets file tools only: no shell, no web, no GitHub MCP server. It works in a separate folder with copies
  of the articles, snapshots and its inputs, with no `.git` and no scripts. Only article `.md` files and the
  summary are copied back.
- The job that pushes and opens the pull request holds the App token, makes no Copilot requests and runs no AI.
- No `${{ }}` expressions inside `run:` scripts. Actions are pinned to commit SHAs (Dependabot keeps them current).
