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
- Dependency management (Renovate + manual `.tgz` workflow)
- ZAC repository conventions

For `charts/podiumd/bin/`:

@.claude/memory/reuse-existing-logic.md

@.claude/memory/release-tooling-rules.md

## Branching strategy

See [`README.md`](README.md#branching-strategy). Summary: forward-cascade from `main` → `feature/podiumd-<X.Y.0>` → `feature/podiumd-<X.Y.0>-*` feature branches and `feature/<env>-podiumd-<X.Y.0>` environment branches.

## Pre-commit checklist

Always run before committing changes to `charts/podiumd/`:

```
/helm-precommit
```

This runs BOM check + duplicate key detection + helm lint + `verify-podiumd` without the CVE steps in one step. Run the full `/verify-podiumd`, CVE steps included, before a PR is reported ready and before a release.

## Markdown

Run `/markdown-lint` after creating or editing any `*.md` file, before committing. The rule itself is in [`.github/copilot-instructions.md` § Markdown](.github/copilot-instructions.md#markdown).

## Where CVE numbers may appear

Partners read Jira and this repository. A CVE number, and anything that
contains one, stays out of Jira, commit messages, PR titles and bodies,
docs, release notes and Slack.

- Allowed: the image-scanner's issues, scan results and knowledge base, the
  files of the private PodiumD-Known-Issues repository (inside the file), and
  the SSC ticket.
- A change for a security mitigation gives the functional reason only and
  names neither the CVE nor the vulnerable component version.
- Security findings appear here only as counts per severity; name no known
  issue. In Jira, refer to a known issue by its component number
  (`open-zaak-27`, `keycloak-1`), never by a `cve-…` file name.
- In Jira, refer to an advisory by its Jira key (for example IN-3991) or its
  known-issue number, and describe it by product and date ("the Open Zaak
  advisory of 2026-12-18").
- Jira keeps old versions of a description in the issue history: a CVE number
  that was ever saved there stays readable. Check the text before saving.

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

## Available skills

| Skill | Purpose |
|---|---|
| `/podiumd-check-updates` | Check available updates for all PodiumD components |
| `/podiumd-configure-component` | Generate environment-specific component config + Keycloak client |
