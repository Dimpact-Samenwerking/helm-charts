# Claude context

## Conventions and architecture

Read [`.github/copilot-instructions.md`](.github/copilot-instructions.md) before making any changes. It is the single source of truth for:
- Repository layout and chart architecture
- Lint/template/deploy commands and their required flags
- Image reference conventions and ACR mirror behaviour
- Resource requests/limits requirements
- AKS-blue cluster rules (read-only; no direct `helm`/`kubectl` mutations)
- Keycloak migration status (Bitnami → Hostzero Operator, active)
- Release process (production, snapshot, images manifest, upgrade notes)
- Dependency management (Renovate + manual `Chart.yaml` bump; `.tgz` and `Chart.lock` are local only)
- ZAC repository conventions

For `charts/podiumd/bin/`:

@.claude/memory/reuse-existing-logic.md

@.claude/memory/release-tooling-rules.md

When a rule, path, check or chart directory changes that the `.github/` review files (Copilot review instructions, PR template, CODEOWNERS) copy or name:

@.claude/memory/github-review-files.md

## Branching strategy

See [`README.md`](README.md#branching-strategy). Summary: forward-cascade from `main` → `feature/podiumd-<X.Y.0>` → `feature/podiumd-<X.Y.0>-*` feature branches and `feature/<env>-podiumd-<X.Y.0>` environment branches.

### Combined branch per working release

Each release in progress (usually one, sometimes two) has a combined branch
`verify/combined-<X.Y.Z>-open-prs`: the release branch
`feature/podiumd-<X.Y.Z>` with the latest head of every open PR into it merged
in, drafts and stacked PRs included. Tests of the release as a whole run from
it.

- Keep it current without being asked: update it in the same turn as any PR
  push, new PR, merge, closed PR (see "A closed PR" below) or release branch
  move.
- Commit its merges and push it as soon as its checks pass, without asking:
  this is the one exception to "ask before every commit and every push" in
  [release-tooling-rules.md](.claude/memory/release-tooling-rules.md). Then
  send the podiumd-tests Claude session a message (SendMessage) with the
  commit and what it contains. Never report it updated while it is only
  local.
- At the start of a session and on every question about a release's status,
  check that each open PR head is in it:
  `git merge-base --is-ancestor <head> <combined>`.
- It is never merged anywhere and never gets its own PR.
- When two releases are in progress, the later one is rebased onto the earlier
  one (for example a minor onto the patch that ships first). So the later
  release's combined branch also contains the earlier release's combined
  branch, merged in. It keeps its own chart version and
  `etc/release-baseline.yaml`; run `fix-helm-doc` and `fix-doc-consistency`
  after that merge. A change to the earlier combined branch updates the later
  one in the same turn.

Conflicts in a combined branch:

- Chart version (`Chart.yaml` `version`, `appVersion`) and
  `etc/release-baseline.yaml`: keep the combined branch's own release.
- `README.md`: never merge by hand; regenerate it with `fix-helm-doc`.
- Generated doc parts (component rows, `# Changes:` items, images manifests,
  `images-baseline.yaml`): regenerate them with `fix-doc-consistency`.
- Hand-written text (upgrade guide rows, checklist clauses, sections): keep
  the lines of both sides. Never resolve a whole file with `-X ours`,
  `-X theirs` or `checkout --ours/--theirs` unless one side already holds both.
- A rebased (force-pushed) PR conflicts with its own earlier merge. Keep the
  side that already has this PR's new version plus the other PRs' changes.
- Code that two PRs both change: apply each PR's change to the merged code
  (for example a helper one PR moves to a shared module and another PR
  calls), so the result runs and has no copies.
- A closed PR: apply its own diff in reverse (the only way to take a PR
  out), resolve as above, then search
  for its leftover text (values, README rows, checklist clauses, docs).
- Afterwards: every open PR head is an ancestor of the combined branch; a
  diff against each PR head shows only other PRs' changes; then the checks
  (`./run_python_checks` when `charts/podiumd/bin/` or `scripts/` changed,
  `verify-podiumd` with at least helm-doc, markdown, doc-consistency,
  helm-lint and full-render).

## PR descriptions

Follow [`.github/pull_request_template.md`](.github/pull_request_template.md). Its Authors section replaces Claude Code's PR footer: never add `🤖 Generated with [Claude Code](…)` at the end.

- One `👤 Name (@handle)` line per commit author of the PR's commits, tools and bots excepted. Get the login per commit with `gh api repos/Dimpact-Samenwerking/helm-charts/commits/<sha> --jq .author.login`. When it is empty, match the author's name against the repo's collaborators and say so to the user. Ask the user who else helped without committing.
- Write the handle as a bare `@handle`: the people listed worked on the PR and are meant to be notified.
- Add `🤖 [Claude Code](https://claude.com/claude-code) assisted` when Claude wrote any of the commits or the description.
- A release PR (`feature/podiumd-<X.Y.0>` into `main`) uses the release layout and has no Authors section.

The squash commit message is the PR description, so Authors also lands in git history. Commit messages keep their `Co-Authored-By:` trailer.

## Pre-commit checklist

Always run before committing changes to `charts/podiumd/`:

```
/helm-precommit
```

This runs BOM check + duplicate key detection + helm lint + `verify-podiumd` without the CVE steps in one step. Run the full `/verify-podiumd`, CVE steps included, before a PR is reported ready and before a release.

## Markdown

Run `/markdown-lint` after creating or editing any `*.md` file, before committing. The rule itself is in [`.github/copilot-instructions.md` § Markdown](.github/copilot-instructions.md#markdown).

## Where CVE numbers may appear

The rule is in [`.github/copilot-instructions.md` § Where CVE numbers may appear](.github/copilot-instructions.md#where-cve-numbers-may-appear).

## Available slash commands

| Command | Purpose |
|---|---|
| `/helm-lint` | Lint the podiumd chart |
| `/helm-render` | Render a single template |
| `/helm-render-all` | Render all templates |
| `/helm-precommit` | BOM check + dup-key check + lint + verify without CVE steps (run before every commit) |
| `/verify-podiumd` | Full `verify-podiumd`, every step, before a push, a PR review report or a release |
| `/sync-pr-branch` | Move a PR onto its rewritten release branch with only its own changes |
| `/markdown-lint` | Lint and fix changed `*.md` files with the `verify-podiumd` markdown rules (run after writing any Markdown) |
| `/helm-deps` | Update Helm dependencies |
| `/helm-repos` | Add all required Helm repositories |
| `/helm-fetch-updates` | Check for upstream component updates |
| `/helm-dupecheck` | Detect duplicate keys in values.yaml |
| `/helm-bomcheck` | Check for UTF-8 BOM in values.yaml |
| `/helm-tgz-inspect` | Inspect vendored .tgz sub-charts |
| `/images-manifest` | Generate the images manifest for a release |
| `/fetch-image-digest` | Fetch the `sha256:` digest for a container image |
| `/verify-image-digests` | Verify/refresh digest pins for current image tags |
| `/check-image-cves` | Scan images for CVE-driven updates |
| `/upgrade-notes` | Scaffold a per-release upgrade guide |
| `/branch-overview` | Show current branch state vs main/upstream |
| `/verify-release-branches` | Audit release branch hygiene |
| `/kc-list-idp` | List configured Keycloak IDPs |
| `/kc-idp-secret` | Manage Keycloak IDP secrets |
| `/helm-docs-check` | Check that a chart's `README.md` matches its `values.yaml` |
| `/helm-scripts-lint` | Lint the podiumd Python helper scripts |
| `/upgrade-guide` | Write or review the upgrade docs of the current hop |

## Available skills

| Skill | Purpose |
|---|---|
| `/release-notes` | Write the release notes and slide deck for a PodiumD release |
