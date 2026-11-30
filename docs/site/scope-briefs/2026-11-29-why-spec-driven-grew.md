# Scope brief: Post-Why Spec Driven Grew

Status: **gathered, not built** (Phase 1 page edits and claim-audit fixes committed locally on `site/sdd-decision-evidence`, not pushed; one insight drafted, one held)

| Field | Value |
|---|---|
| ChatGPT chat | `Post-Why Spec Driven Grew` |
| Created / last updated (UTC) | 2026-11-29 / 2026-11-29 |
| Shape | 4 user turns, 4 assistant turns; read in full, no collapsed turns, truncation check passed. Turn 1 explains why SDD grew; turn 2 adds a research item to a private roadmap (tracked privately); turn 3 inventories site coverage; turn 4 scopes three phases. The final scope is turn 4. |
| Repo check | `/concepts/spec-driven-development/`; `spec-driven-development-still-needs-governance` (2026-05-31); `google-spec-driven-development-not-enough` (2026-06-30); `github-spec-kit-who-enforces-architecture` (2026-07-03); `what-is-the-ai-sdlc` (BMAD and Spec Kit in a framework table); `/integrations/kiro/` (write-hook guardrail, not specs); `reverse-engineering-architectural-decisions-research` (2026-10-14). OpenSpec appears only as a name on the concept page and one insight; BMAD only in the AI SDLC table. The 2026-10-24 Architecture-Driven Development brief already ruled: update existing SDD pages, no new SDD pillar. |

## Build card: Phase 2, insight 1 (drafted)

| Field | Value |
|---|---|
| Kind | insight |
| Title | What OpenSpec Reveals About Architectural Decision History |
| Slug | `openspec-architectural-decision-history` |
| Report-anchored (ADR-015) | yes: entity = "OpenSpec" (named tool, leads all six title fields) |
| Topic hub | architectural-intent |
| Content type (`--type`) | Analysis (named external product is the primary object) |
| OG headline | OpenSpec archives intent, not authority |
| Editorial gate | pass: named-source entry point (OpenSpec, 75,985 GitHub stars on 2026-11-30, no page about it) and new evidence for the decision-recovery thesis |
| Five questions | Changed: SDD tools now keep dated archives of each change's proposal and design. Matters: closest thing many teams have to a decision history, with reasons. Breaks: the archive shows completion, not authority, scope or supersession; design files are never merged, so outdated choices stay unmarked. Do: promote standing choices to ADRs at archive time, record supersession, confirm recovered decisions, enforce only confirmed ones. Governance: a decision record with lifecycle (active / superseded) and human acceptance, separate from the spec archive. |
| Cannibalisation | `find_overlap.py "What OpenSpec Reveals About Architectural Decision History" --keywords "openspec,openspec archive,spec change history,architectural decision history"`: `what-anthropic-model-hardware-standard-reveals-about-ai-agent-guardrails` 56.6 (matched only "reveals about"), `spec-driven-development-still-needs-governance` 50.2, `/concepts/spec-driven-development/` 43.2, `google-spec-driven-development-not-enough` 41.9, `github-spec-kit-who-enforces-architecture` 41.5, `anthropic-claude-marketplace-ai-engineering-control-plane` 40.3 (matched "reveals about"). Body grep `openspec`: two passing name-mentions only. All 40+ hits read: none serves "OpenSpec" or "OpenSpec archive" queries. Verdict: **clear**. Batch overlap: shares the specs-as-evidence thesis with insight 2 (below), which is held for that reason. |
| Cross-links | to and from `spec-driven-development-still-needs-governance`, `github-spec-kit-who-enforces-architecture`, `reverse-engineering-architectural-decisions-research` |

## Build card: Phase 2, insight 2 (held)

| Field | Value |
|---|---|
| Kind | insight (held) |
| Title | From BMAD Architecture Documents to Governed Engineering Decisions (proposed) |
| Slug | `bmad-architectural-decision-governance` (proposed) |
| Report-anchored (ADR-015) | would be yes: entity = "BMAD Method" |
| Topic hub | architectural-intent |
| Content type (`--type`) | Analysis |
| OG headline | not set |
| Editorial gate | **re-angle, hold**. Named-source entry point exists (55,901 stars on 2026-11-30), but as scoped its thesis (method artifacts could feed a decision lifecycle) is the same as insight 1, and two briefs with one thesis become one article. BMAD v7.0.0 was released 2026-11-29 and rewrote the docs; facts verified today may move. Narrower angle for a later build: BMAD v7's shared architecture document gives each decision a stable ID that epics and stories cite; what happens to those IDs when a decision changes. Revisit after insight 1 ships and v7 docs settle. |
| Five questions | not written while held |
| Cannibalisation | `find_overlap.py "From BMAD Architecture Documents to Governed Engineering Decisions" --keywords "bmad method,bmad architecture,bmad architect agent,architecture document"`: `will-ai-replace-enterprise-architects` 53.9, `forward-deployed-architects-need-a-decision-layer` 49.8, `/concepts/engineering-decision-governance/` 38.4, `platform-engineering-enterprise-architecture-decisions` 33.2, `reverse-engineering-architectural-decisions-research` 31.7. Body grep `bmad`: one table row in `what-is-the-ai-sdlc`. No page serves the BMAD query; the hold is about the batch overlap and source churn, not cannibalisation. |
| Cross-links | n/a while held |

## Draft quality gate (insight 1)

| Check | Result |
|---|---|
| stop-slop score (/50, pass >= 35) | 38 after the cold-read revision (directness 8, rhythm 7, trust 9, authenticity 7, density 7; scored by hand on the five rubric dimensions) |
| `lint_prose.py` | errors: 0; warnings: 0 (1,255 words, avg 14.3 words/sentence, Flesch 60) |
| Cold read: thesis as restated | done 2026-11-30: "OpenSpec's dated archive is good evidence of past intent, but it does not record which design choices are standing decisions, so teams should promote, link and human-confirm decisions before anything enforces them." Matches the brief. |
| Cold read: unclear terms, and how resolved | Mneme introduced in one plain clause before the last section; Decision Index, the Decision MCP server's purpose, the four lifecycle states (deprecated vs inactive), delta specs, brownfield-first (defined before use) and `openspec/specs/` defined at first use; "enforced" explained (a check in supported agents and CI); "a guess with a veto" and "different in kind" rewritten; dark-mode example introduced before use; the two studies distinguished (Karan et al.: small, 30 decisions, preprint; Agarwal et al.: 21 interviews and 73,030 repositories, preprint); actor named (tech lead or area owner); step 4 made concrete; star count given a stated purpose; Mneme section retitled "What you can do with Mneme today". FAQ regenerated. |
| Claim audit | round 1: FIX (4 replacements, all applied verbatim, star count rounded to about 76,000). Re-audit pending. |

## Agreed scope

Thesis (chat, turn 1 and 4): specs define what agents should build; engineering decisions define the boundaries within which they build it. SDD artifacts already record architectural choices, so they are evidence for decisions, but they do not establish decision authority. The site should stop publishing generic SDD articles that compete for the same keywords and extend into the specs-as-decision-evidence intersection.

- Phase 1 (P1): extend four existing pages (below).
- Phase 2: two new insights, each gated by an overlap check: OpenSpec (P1, drafted) and BMAD (P2, held).
- Phase 3, **held until validated**: integration pages for Spec Kit, OpenSpec and BMAD, and a spec-to-decision demo. Nothing is built; no integration is claimed.
- A diagram (SDD tools, spec artifacts, decision discovery as research, human authority, Decision Index, enforcement) was proposed. Not built: no canonical primitive in `diagrams-v2.css` fits a pipeline whose middle stage is unshipped research, and the prose carries the point.
- Measurement: an SDD Search Console segment, internal only.

## Key facts, figures, sources

| Claim | Source URL (no `?utm_source`) | Verified? |
|---|---|---|
| github/spec-kit: 152,912 stars, MIT | https://github.com/github/spec-kit (GitHub API, read 2026-11-30 00:40 UTC, HEAD f2010547) | verified |
| Fission-AI/OpenSpec: 75,985 stars, MIT | https://github.com/Fission-AI/OpenSpec (GitHub API, read 2026-11-30 00:40 UTC, HEAD bf31e0b5) | verified |
| bmad-code-org/BMAD-METHOD: 55,901 stars; README says MIT; v7.0.0 released 2026-11-29 | https://github.com/bmad-code-org/BMAD-METHOD (GitHub API, read 2026-11-30, HEAD 43f13e1f; API license field reads NOASSERTION) | verified |
| Spec Kit constitution at `.specify/memory/constitution.md`; template carries version, ratified and last-amended dates and a Governance section | `templates/constitution-template.md`, `templates/commands/constitution.md` in github/spec-kit | verified |
| Spec Kit plan: Constitution Check gate before research, re-checked after design; unjustified violations error; `research.md` records Decision / Rationale / Alternatives considered; plan template has a Structure Decision | `templates/commands/plan.md`, `templates/plan-template.md` in github/spec-kit | verified |
| Spec Kit current command syntax is `/speckit-constitution` etc. for Copilot skills, other agents use their own invocation syntax | github/spec-kit README | verified (the Spec Kit insight now uses the hyphenated form and notes the dotted reference spelling; claim-audit fix #25) |
| OpenSpec: specs/ = source of truth; changes/ folders with proposal.md, design.md, tasks.md, delta specs (ADDED / MODIFIED / REMOVED); archive merges deltas and moves folder to changes/archive/ with date prefix; "audit trail"; documented design.md example has "Architecture Decisions" (Context over Redux) | https://github.com/Fission-AI/OpenSpec/blob/main/docs/concepts.md | verified |
| OpenSpec is brownfield-first | same, "Brownfield-first" principle; README | verified |
| Kiro spec files: requirements.md (or bugfix.md), design.md (architecture), tasks.md | https://kiro.dev/docs/specs/ | verified |
| Kiro steering in `.kiro/steering/`; default structure.md covers file organization, naming, import patterns and architectural decisions | https://kiro.dev/docs/steering/ | verified |
| BMAD architect agent writes a short shared architecture document of incompatible-choice decisions, each with a stable decision ID that epics and stories cite; helps write short ADRs | https://github.com/bmad-code-org/BMAD-METHOD/blob/main/docs/plan/design-ux-and-architecture.md, `docs/agents/winston-architect.md` | verified (v7 docs) |
| BMAD = Breakthrough Method for Agile AI-Driven Development | BMAD-METHOD repository description and README | verified |
| Kiro: over 100,000 developers in the first five days after launch | https://kiro.dev/blog/waitlist-is-over/ (2025-10-16) | verified; not used on the site |
| Agarwal, Singhal, Macvean, Vasilescu, Breaux, "Spec-Driven Development as Prescribed and as Practiced": 470,795 spec files from 73,030 public GitHub repos; 21 practitioner interviews; checks mainly at change completion, not over time; implementation detail may make specs prone to decay | https://arxiv.org/abs/2608.25202 (v5, 2026-11-16) | verified against the abstract page |
| "130k+ Spec Kit stars per September 2026 documentation" | chat figure | **cut**: superseded by the live count above |
| "38 Spec Kit integrations" | chat figure | **cut**: not checked, not needed |
| AWS Kiro launch July 2025, Spec Kit September 2025 | chat figures | **cut**: not used |

## Mneme claims and maturity

Anchored to mneme-hq 0.11.0 (`scripts/core_version.json`) and the published site docs.

| Claim | SHIPPED / VALIDATED EXPERIMENT / PLANNED / CONCEPTUAL |
|---|---|
| Decision Index records versioned decisions with lifecycle states active, superseded, deprecated, inactive; only active decisions are enforced | SHIPPED (0.10.0+; `/roadmap/`, core CHANGELOG) |
| ADR import from repository files | SHIPPED (`/roadmap/`) |
| Agents propose decisions through the local Decision MCP server; proposals carry no authority; a person accepts or rejects on the command line | SHIPPED (0.9.0+ / 0.10.0; `/roadmap/`, `/docs/decision-proposals/`) |
| Machine-checkable constraints such as a forbidden dependency are checked deterministically in supported agents and CI | SHIPPED (FORBID_DEPENDENCY in 0.11.0; untyped constraints give WARN and strict mode blocks on WARN, so no "only typed rules enforce" wording is used) |
| Architecture Audit reads canonical ADRs, supported loose ADR formats, agent instruction files (CLAUDE.md, AGENTS.md) and selected project and configuration evidence; spec artifacts are not among its sources | SHIPPED (`/audit/methodology/`) |
| Mneme does not read spec artifacts (Spec Kit, OpenSpec, Kiro, BMAD) as decision sources | SHIPPED (statement of absence) |
| `mneme check --input <file>` can be run by hand on a Spec Kit plan file; no Spec Kit hook runs it | SHIPPED (core README; claim-audit fix #12) |
| Active decisions with a `FORBID_LITERAL` rule are enforced in supported agents and CI; a forbidden-dependency constraint gives WARN, which the Claude Code hook's default strict mode blocks | SHIPPED (claim-audit fixes #8, #13) |
| Recovering decisions from spec artifacts | CONCEPTUAL: an open research question with no results. The site roadmap does not list it, so the pages say "open research question", never "planned" |
| Converting a Spec Kit constitution principle into a candidate decision | CONCEPTUAL (worked example labelled as such; Mneme does not do it automatically) |
| Spec Kit, OpenSpec or BMAD integration | not claimed (Phase 3 held) |

## Positioning constraints

- Do not use "Decision Engineering" on these pages or in these insights (owner instruction for this batch, although the term was admitted on 2026-11-26).
- No claim of shipped SDD ingestion, validated reconstruction or native SDD integrations.
- Complement SDD; never set governance against it.
- "Decision evidence" is used descriptively, not as a defined term (still not admitted as a named discipline).

## Non-insight site edits requested

Committed locally on branch `site/sdd-decision-evidence` (worktree `.worktrees/site-sdd-decision-evidence`), not pushed. Each needs the cold read and claim audit before a PR.

| Page | Verdict | Edit |
|---|---|---|
| `/concepts/spec-driven-development/` | go | New sections "A specification is not an architectural decision" (scope, lifetime, authority, agent use) and "Specs as decision evidence" (where Spec Kit, OpenSpec, Kiro and BMAD record choices; evidence is not authority; Agarwal et al.; recovery as open research; what Mneme ships). One FAQ added to JSON-LD, research article added to the essays panel, read time 8 to 11 min. The page carries no dateModified. |
| `spec-driven-development-still-needs-governance` | go | New section "Specs can supply evidence for decisions" (discovery, approval, enforcement kept apart; Mneme proposal and acceptance boundary). TOC entry, one FAQ (visible and JSON-LD), dateModified and visible "Updated" to 2026-11-29, read time 10 to 12 min. |
| `github-spec-kit-who-enforces-architecture` | go | New section "Where Decisions Already Appear in Spec Kit Artifacts" (constitution, Constitution Check, research.md, structure decision) with a worked conceptual example turning a constitution principle into a candidate decision. TOC entry, read time 10 to 12 min. The page carries no dateModified. |
| `reverse-engineering-architectural-decisions-research` | go | New section "Spec artifacts are another evidence source"; one sentence added to "The open question". TOC entry, dateModified to 2026-11-29, read time 6 to 8 min. |

Validators run on the branch: `check_concepts.py` (exit 2, SVG-omission warnings only, same as `origin/main`), `check_concepts_schema.py`, `check_insights.py`, `check_insight_types.py`, `sync_insights_catalog.py --check`, `render_og.py --strict --dry-run`, `check_og_coverage.py`, `lint_og_voice.py`, `check_og_render_unique.py`, `check_nav_footer.py`, `check_sticky_nav.py`, `check_install_command.py`, `check_stale_mcp_claims.py`, `sync_core_version.py --check`, `check_agent_discovery.py`, `check_line_endings.py`, `check_encoding.py site scripts`: all pass. `lint_prose.py`: 0 errors in added text; the remaining errors on three pages are pre-existing em dashes outside the edits.

## Claim audit, SDD page edits

Round 1 (2026-11-30): FIX. All ten replacements applied verbatim on `site/sdd-decision-evidence` after rebasing onto `origin/main`, including the three pre-existing items (Spec Kit command spelling, the plan-check overclaim, the typed-rule sentence). Strict-mode wording uses the qualified form ("which the Claude Code hook's default strict mode blocks") because neither page states the default. Re-audit pending. Cold read of the edited pages pending.

## Open questions

- BMAD insight: rebuild on the narrower angle after insight 1 ships and BMAD v7 docs settle, or drop.
