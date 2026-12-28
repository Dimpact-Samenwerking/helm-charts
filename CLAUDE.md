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
