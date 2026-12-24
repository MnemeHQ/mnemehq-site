---
name: core-release-bump
description: Use when MnemeHQ/mneme (the mneme-hq package) has shipped a new release, when a `core-release-drift` issue is open, when the agent-discovery or MCP tool catalog check fails on a version mismatch, or when asked to "bump the site to mneme-hq X", "document the new core version" or "update install commands".
---

# Bump the site after a mneme core release

No core release step updates the site. The daily `external-trust` job in
`.github/workflows/agent-discovery-check.yml` compares `scripts/core_version.json` with PyPI, the
core `server.json` and the MCP Registry, and opens one issue labelled `core-release-drift`.
That issue is the start signal. A bump is never only a version string: the release may change
behaviour the docs describe. One PR covers it all.

Reference: the 0.11.0 bump, `git show --stat 5028eb50`, for the file spread.

## 1. Detect and scope

```bash
gh issue list --label core-release-drift --state open
python scripts/check_agent_discovery.py --online   # Registry fetch flakes; re-run before trusting a failure
python scripts/sync_core_version.py --check
python scripts/check_mneme_version_parity.py       # audit backend floor; needs audit/backend reqs installed
```

Read the core CHANGELOG entry for the new version (`gh release list -R MnemeHQ/mneme`, then
`gh release view <tag> -R MnemeHQ/mneme`)
and list every behaviour change. Only released entries count; "Unreleased" is not shipped.

Make a scratch venv with the **new** version (`claim-audit` skill, step 2, with `v=<new>`;
`core_version.json` still names the old one until step 2 below). Never use the global `mneme`:
it is core `main`.

`check_mneme_version_parity.py` checks that the audit backend floor is satisfiable; it keeps
passing when the floor is left at the old version, so it is a sanity check, not a bump signal.
If no drift issue exists yet (the daily job has not run), work without one and say so in the PR.

## 2. Update versions and generated artifacts

On a `site/` branch (for example `site/mneme-hq-<new>`), in this order. The builders in step 9
read templates, the version manifest, the chooser assets and the card manifest, so update those
first.

1. `python scripts/sync_core_version.py <new>`: manifest, every active install command in site
   HTML (including `&quot;`-quoted ones) and `README.md`, and the roadmap's "current release"
   label. Re-read the roadmap's shipped list against the release too. Historical release notes are left
   alone on purpose. It does not touch `templates/`, `tests/` or any non-HTML file
   under `site/`. Its edits to how-to and setup pages are overwritten by the next build unless
   the same pins change in `templates/`.
2. Hard-coded versions the sync misses:
   `git grep -n -E "<old-version>|mneme-hq(\[mcp\])?==" -- site templates tests README.md`.
   Expect hits in `site/docs/`, `site/integrations/`, `site/demo/`, `site/compare/`, `site/qa-glossary/`,
   `site/llms.txt`, `site/llms-full.txt`, `templates/howto/`, `templates/setup/` and fixtures
   (including the workflow pins under `tests/howto/` and `tests/setup/`). Change "current
   version" statements; keep "added in <old>" history. Steps 4 to 8 cover the files that need
   more than an edit.
3. MCP catalog, from the venv: `python scripts/export_mcp_tool_catalog.py`, then `--check`.
4. Agent skill: hand-edit pins in `site/.well-known/agent-skills/mneme-decision-mcp/SKILL.md`,
   one by one. **Do not replace the version across the whole file**: it also says when features
   arrived ("new in <old>"), and a blanket replace turns that into "new in <new>". Check with
   `git grep -n -i -E "(new|added) in <new>|since <new>" -- site templates`. Then recompute
   `digest` in `site/.well-known/agent-skills/index.json`:
   `python -c "import hashlib,pathlib;print('sha256:'+hashlib.sha256(pathlib.Path('site/.well-known/agent-skills/mneme-decision-mcp/SKILL.md').read_bytes()).hexdigest())"`.
5. How-to and setup commands, with the venv first on PATH:
   - How-to: `python scripts/run_howto_fixtures.py --update`, then review every changed
     `expected/` file.
   - Setup: `tests/setup/` has no replay runner. Replay each guide's commands by hand in a
     scratch git repository seeded from `tests/setup/docs/` and `tests/setup/inputs/` (hook
     events are in `tests/setup/events/`; `write_codex_hooks.py` and `mcp_probe.py` cover the
     Codex and MCP steps) and compare with `tests/setup/expected/`.

   Then change the pins and "Tested versions" sentences in `templates/howto/` and
   `templates/setup/`, and `modified` in each changed template's meta header.
   `build_setup_page.py` stamps "Tested with mneme-hq <version>" from `scripts/core_version.json`
   whether or not anyone replayed, so never build the setup pages before the replay.
6. Setup chooser: `site/assets/js/setup-chooser-data-v*.js` (`release` and "not in <old>"
   statements) and `setup-chooser-v*.js` (install commands) carry the version. A changed file
   ships under a new filename: copy the highest-numbered one to the next number, edit the copy,
   and repoint every reference (`git grep -n "setup-chooser" -- scripts templates docs`),
   including `DATA_JS` and the script tags in `scripts/build_setup_page.py` and `DATA_JS` in
   `scripts/check_setup_chooser.py`. A "not in <new>" statement is a capability claim: verify it
   against the release.
7. OG cards: `git grep -n "<old-version>" -- site/og/cards.yaml`. For each record that changes,
   set `card:` to the next free `og-vN.png` and render only that page:
   `python scripts/render_og.py --strict --only <page-dir>/ --out site`. The how-to and setup
   builders read the card name from the manifest. For any other page, run
   `python scripts/sync_og_meta.py`, update the JSON-LD `image`, and revert unrelated pages.
8. Audit backend floor in `audit/backend/requirements.txt` only if the owner wants the Audit on
   the new engine; its production lock and Cloud Run deploy are a separate, owner-approved step.
9. Rebuild. Run these again if section 3 below changes a template:

   ```bash
   python scripts/build_howto_page.py    # every how-to page and the hub
   python scripts/sync_docs_nav.py       # required: without it the pages lose the page switcher
   python scripts/check_howto.py
   python scripts/build_setup_page.py    # every setup page and the hub
   python scripts/check_setup_chooser.py
   ```

## 3. Rewrite changed behaviour

For each CHANGELOG change, find the prose that describes the old behaviour (`git grep` the
command, flag, rule type or error) across `site/docs`, `site/integrations`, `site/qa-glossary`
and how-to templates. Rewrite it from the venv's real output, not from the CHANGELOG wording.
Update capability and status statements that the release moves (an integration from
experimental to shipped changes its `/integrations/` pill and `llms.txt` line too).
`check_stale_mcp_claims.py` guards the 0.10.0 MCP storage change; add a pattern there if this
release retires another phrase.

## 4. Validate and gate

```bash
python scripts/sync_core_version.py --check
python scripts/check_install_command.py
python scripts/check_stale_mcp_claims.py
python scripts/check_agent_discovery.py
python scripts/export_mcp_tool_catalog.py --check
python scripts/check_howto.py
python scripts/check_setup_chooser.py
python scripts/render_og.py --strict --dry-run
python scripts/check_og_coverage.py
python scripts/lint_og_voice.py
python scripts/check_og_render_unique.py
python scripts/check_nav_footer.py
python scripts/check_line_endings.py
python scripts/check_encoding.py site scripts
```

Then the gates: `claim-audit` on every changed claim (fresh agent, the new version's venv);
rewritten paragraphs also get `stop-slop` >= 35, `lint_prose.py` zero errors, and a cold read
(`PUBLISHING.md`, "Pre-merge review gates").

## 5. Ship

One PR, purpose-prefixed branch, Execution provenance block, `Closes #<drift issue>` when one
exists. Merge on
the user's go-ahead (squash), then deployment evidence and live check exactly as in
`publish-page` step 6. The drift issue closes only when the next `external-trust` run passes.
