# Fork notes — yabdi/google-workspace-mcp

Fork-local state that is **not** part of upstream
([`aaronsb/google-workspace-mcp`](https://github.com/aaronsb/google-workspace-mcp)).
Files at the repo root that upstream does not have (this file, `AGENTS.md`,
`scripts/sync-upstream.sh`, …) are fork-local: they never come from upstream
and never go back in an upstream sync.

## Merged upstream pull requests

All five PRs opened from this fork were merged upstream (2026-08-21/22 and
2026-10-01) and are now live on this fork's `main` via the audit-gated sync
(merges `3912bc9`, `1f54153`).

| PR | Head branch | What it added | Merged |
|----|-------------|---------------|--------|
| [aaronsb/google-workspace-mcp#187](https://github.com/aaronsb/google-workspace-mcp/pull/187) | `security-audit-fixes` | Dependency security audit: `npm audit` 17 → 0 (fast-uri, ip-address, hono, body-parser, @hono/node-server via `@modelcontextprotocol/sdk`; postcss, nanoid via `sanitize-html`), dev `@typescript-eslint` 6 → 7, pin `typescript@^5.9.3`, `src/version.ts` stamp sync | 2026-08-22 |
| [aaronsb/google-workspace-mcp#188](https://github.com/aaronsb/google-workspace-mcp/pull/188) | `feat/all-day-calendar-events` | All-day calendar events: `allDay: true` on create/update, inclusive→exclusive end conversion, timed ↔ all-day conversion, all-day display, scratchpad `calendar_event` support | 2026-08-22 |
| [aaronsb/google-workspace-mcp#189](https://github.com/aaronsb/google-workspace-mcp/pull/189) | `feat/drive-folders` | Drive folders: `createFolder`, `listFolder`, `tree`, `trash`, `setRole` (exposes `files.create` and `permissions.update`) | 2026-08-22 |
| [aaronsb/google-workspace-mcp#190](https://github.com/aaronsb/google-workspace-mcp/pull/190) | `feat/gmail-archive` | `manage_email archive`: save headers + plain-text body to a workspace markdown file | 2026-08-22 |
| [aaronsb/google-workspace-mcp#194](https://github.com/aaronsb/google-workspace-mcp/pull/194) | `feat/gmail-delete-drafts` | `manage_email` drafts: `listDrafts` (draft ids `r…`, hydrated with recipient/subject/date) and `deleteDraft` (by draft id, not message id) | 2026-10-01 |

Upstream layered **post-merge hardening** over these after merging (calendar
all-day conversion now derives the missing side / sends `dateTime: null` to clear
the old shape; drive `listChildren` pages to exhaustion and escapes query values;
`tree` caps depth and de-dups revisited folders; `setRole` requires an explicit
`role` instead of defaulting to reader). This fork's sync adopted all of that
hardening while keeping the two local deviations below.

The PR head branches (`security-audit-fixes`, `feat/all-day-calendar-events`,
`feat/drive-folders`, `feat/gmail-archive`) are deleted locally and remotely.

## Conflict resolution policy

When an audit-gated sync aborts on a merge conflict (`git merge --no-commit
--no-ff upstream/main`), resolve each conflicted file by these rules, in order:

1. **A documented local deviation always wins.** (`drive share` notify-by-default
   + `emailMessage`, `calendar sendUpdates`.) Keep the fork's side — the deviation
   is deliberate and upstream was not asked to adopt it.
2. **Upstream's post-merge hardening of our own merged PRs is adopted.** It is
   upstream's improvement to code we originated — take their version (e.g.
   `setRole` requiring an explicit `role`, calendar `dateTime: null` to clear the
   old shape, drive paging/escaping/dedup).
3. **Net-new upstream changes are adopted wholesale.**

When a deviation and upstream hardening collide in the *same* hunk, keep the
deviation and re-apply the hardening's intent by hand. After resolving, run
`make check` — it is the ground truth that the merge is coherent — then finish
the audit gates and push (see `AGENTS.md` "Merge conflicts are normal").

The first four PRs (#187–#190) all merged as reworked/squashed commits plus
post-merge hardening, so the "already carries the identical change, merges
cleanly" expectation was wrong; conflicts here are the norm, not a failure.

## Local deviations from upstream

Deliberate behavior changes this fork carries that upstream does not — and
that upstream should **not** be asked to adopt without discussion. If a future
audit-gated sync ever conflicts with one, the deviation wins; resolve the
conflict by hand and keep this note updated.

- **Drive `share` notifies by email by default.** Upstream v4.10.0 added a
  `notify` param with default `false`, so the "X shared a document with you"
  email never goes out unless asked and the invitee is never told. This fork
  keeps Google's default (send), with an explicit `sendNotificationEmail:
  false` (or `notify: false`) opt-out and an `emailMessage` param. `notify` is
  accepted as an alias for `sendNotificationEmail`; `sendNotificationEmail`
  wins when both are supplied. Under the draft-only-email safety policy an
  omitted notification is downgraded to `false`, and an explicit `true` is
  refused. Motivated by a real miss: Hamza was granted `writer` on a doc and
  never received the link.

## Former local enhancements (now upstream)

These were ported from `~/code/gdrive-tools/scripts/gdrive.py` and opened as
PRs #189/#190, now merged upstream and adopted in this fork via the sync
(merge `3912bc9`). No longer fork-local — they track upstream:

- `createFolder`, `listFolder`, `tree`, `trash`, `setRole` (drive) — now upstream,
  with upstream's post-merge hardening (paging, query escaping, depth cap, dedup,
  `setRole` requires an explicit `role`).
- `manage_email archive` — now upstream (PR #190).
- `share` `emailMessage` — merged into the local `share` deviation below (upstream
  did not adopt the `emailMessage` param or the notify-by-default behavior).

## Calendar `sendUpdates` — now upstream

Upstream v4.10.0 added `sendUpdates` on calendar writes (PR #230), so the
v4.11.0 sync adopted upstream's implementation (`sendUpdatesParam`, default
`all`, draft-only-email handling). The fork now keeps only the extra
`**Invites:** …` line in the `create` response; the parameter itself is no
longer a local deviation.

## Local feature (static access token, no upstream PR)

`GOOGLE_ACCESS_TOKEN`, when set, puts the server in **static access-token mode**:
`getAccessToken` returns that token for every account and never reads `accounts.json` or
the per-account refresh-token files (and never calls Google's token endpoint), and the
`account-access` safety policy is skipped — there is no per-account consent to enforce,
and Google still refuses insufficient scopes at the API itself. Added for Fiirso-Lite
per-user Google: the gateway child is spawned with the caller's device-held access token
injected and no operator credential on disk. Fork-local; deliberately not opened upstream.

## Merged upstream PR (drafts list/delete) — [aaronsb/google-workspace-mcp#194](https://github.com/aaronsb/google-workspace-mcp/pull/194)

Opened 2026-09-03 from head branch `yabdi:feat/gmail-delete-drafts`; **merged
upstream 2026-10-01** as `8cbd026` plus review fix `21653e0` (deleteDraft is
blocked when the no-delete safety policy is on). The v4.9.1 sync (`1f54153`)
adopted upstream's reworked version wholesale: hydration moved to
`src/services/gmail/hydrate.ts`, `listDrafts` pages like every other list, and
the hand-rolled local `hydrateMessages` is gone.

`manage_email` can discard drafts: `listDrafts` (users.drafts.list, hydrated
with each draft's recipient/subject/date) and `deleteDraft` (users.drafts.delete
by **draft id** — drafts are a separate Gmail resource, so a message id from
`search in:drafts` cannot be deleted). Live-verified 2026-09-03 (create → list →
delete round-trip on yusuf.abdi@gmail.com).

## Never open an upstream PR for the fork-local sync workflow

Commit `92ce327 chore: audit-gated upstream sync workflow` — `AGENTS.md`,
`FORK-NOTES.md`, `scripts/audit-upstream.sh`, `scripts/sync-upstream.sh`,
`scripts/README.md` — is **fork-local tooling, never upstream material**.

**Rule: never open an upstream PR that includes those files or that commit.**
They reference Yusuf's machine (ntfy via the gmail-inbox-watcher config,
`~/.local/share/google-workspace-mcp/sync.log`, the npm-cache workaround for
this box's read-only `~/.npm`) and describe this fork's maintenance process —
none of it is something `aaronsb/google-workspace-mcp` would adopt. If
upstream ever wants an audit-gated sync, it must be written fresh for
upstream, not this fork's scripts.

`scripts/google-mcp-bridge.py` and `scripts/google-mcp-bridge.md` are also
fork-local migration tooling. They target this machine's OAuth credential file
and Google's hosted MCP servers; never open an upstream PR for them.

## Sync log

| Date | Upstream | Fork merge | Result |
|------|----------|-----------|--------|
| 2026-08-22 | v4.5.0 — PRs #187–#190 plus post-merge hardening | `3912bc9` | gates passed |
| 2026-11-12 | v4.5.1 → v4.9.1 (86 commits) | `1f54153`, then `133651c` (lockfile) | gates passed; 6 conflicts resolved per policy; upstream's lockfile audited 8 high/1 critical against today's advisories, `npm audit fix` → 0/0 |
| 2026-12-15 | v4.9.1 → v4.11.0 (125 commits) | `1acb6bf` | gates passed; 5 conflicts resolved per policy (calendar `sendUpdates` now upstream; drive `share` default-notify deviation kept; `notify` alias accepted; drive draft-only-email policy adapted). Pre-merge audit false positives for test-fixture credentials handled in `5eaee4f`. |
