# Scope brief: Post-Decision Architecture - Define Our Proposal

Status: **gathered, not built**. Terminology amendment merged (#350, #352). Concept page and the
engineering-decision-governance refresh are on branch `site/decision-engineering-concepts` (not yet
a PR). The flagship insight is drafted outside the repo. Cold read done for both; claim audit
round 1 FAIL on both, every replacement applied; re-audit pending.

| Field | Value |
|---|---|
| ChatGPT chat | `Post-Decision Architecture - Define Our Proposal` |
| Created / last updated (UTC) | 2026-11-26 / 2026-11-28 |
| Shape | 3 user turns, read in full; one "Show more" expanded, no truncation marker left. The later turns carried the owner's decision (keep both terms) and the ChatGPT reviewer's amendments. The "Decision Engineering: The Missing Discipline" idea from the Strategic AI Assessment chat (`2026-11-26-strategic-ai-assessment.md`) is merged into the flagship here. |
| Repo check | No page used "decision engineering" before this work (`git grep -i "decision engineering" -- site` found nothing). Owner of the result term: `/concepts/engineering-decision-governance/` (2026-10-14). Adjacent: `/insights/prompt-engineering-vs-harness-engineering/`, `/insights/harness-engineering-still-needs-governance/`, `/insights/what-is-harness-engineering/`, `/insights/harness-engineering-verification-layer/`, `/insights/from-decision-records-to-decision-governance/`. |

**Authority.** The ADR text wins over this brief and over the chat: ADR-014 §5 and the ADR-001
terminology entry, merged in MnemeHQ/mneme#850 (`6ddcfd6b`). Site rules: `PUBLISHING.md`,
"Terminology amendment, 2026-11-26: Decision Engineering" (#350, first-reference rule #352). Where
the chat's wording differs from the ADR, the ADR's is used. In particular the canonical definition
is the ADR's ("...that AI coding agents must follow..."), not the chat's ("...that govern the
actions of...").

## Build card (flagship insight)

| Field | Value |
|---|---|
| Kind | insight |
| Title | Decision Engineering: Governing Architectural Intent in Agentic Software Development |
| Slug | `decision-engineering-agentic-software-development` |
| Report-anchored (ADR-015) | no |
| Topic hub | architectural-intent |
| Content type (`--type`) | Perspective (Mneme's own argument; no external anchor; the concept page owns the definition) |
| OG headline | Decision Engineering for Agentic Software (5 words) |
| Editorial gate | pass: cornerstone support (the article that argues the discipline, linking down to the two concept pages) and a distinct query ("decision engineering" + agentic software development / AI coding agents) |
| Five questions | changed: coding agents write a growing share of changes; matters: a decision an agent never receives or is never checked against does not constrain it; breaks: runs complete, tests pass, changes merge and cross agreed boundaries; do: give decision work an owner and the five stages (Discover, Formalise, Distribute, Enforce, Verify); governance: the discipline aims at engineering decision governance, decisions that resolve the same way for every agent, person and check |
| Cannibalisation | `find_overlap.py` (title + "decision engineering, decision engineering for agentic software development, harness engineering, context engineering, engineering decisions"): `harness-engineering-still-needs-governance` 69.2, `bcg-four-pillars-agentic-ai-need-architectural-intent` 66.5, `harness-engineering-verification-layer` 63.6, `prompt-engineering-vs-harness-engineering` 63.6, `what-is-harness-engineering` 63.6. Verdict: **re-angle**. The harness pieces argue a layer above the harness and, in `prompt-engineering-vs-harness-engineering`, a climb up the stack ("inputs, then systems, then constraints"). This article argues the opposite shape: four disciplines that are peers acting on one change, with decision work described as the work teams already do by hand. It does not redefine harness engineering and links to the pillar for it. Batch overlap: absorbs the Strategic AI Assessment chat's held "Decision Engineering: The Missing Discipline" idea. |
| Cross-links | to: `what-is-harness-engineering`, `prompt-engineering-vs-harness-engineering`, `/concepts/decision-engineering/`, `/concepts/engineering-decision-governance/`; reciprocal from: `harness-engineering-still-needs-governance`, `from-decision-records-to-decision-governance`, `prompt-engineering-is-not-governance` |

## Draft quality gate (filled at build time)

| Check | Result |
|---|---|
| stop-slop score (/50, pass >= 35) | after round-1 fixes: flagship 38 (directness 8, rhythm 8, trust 7, authenticity 8, density 7); concept page 38 (8, 7, 8, 8, 7). First drafts: 39 and 37. |
| `lint_prose.py` | after fixes: flagship body 0 errors, 0 warnings (1,768 words, Flesch 58). Concept page 0 errors, 2 warnings, both justified: "Leverage" is inside the verbatim title of the Gartner webinar; "IBM" is a company name. |
| Cold read: thesis as restated | done. Concept: "the discipline of discovering, formalising, distributing, enforcing and verifying the engineering decisions AI coding agents must follow; the term has older meanings, and Mneme supports parts of it." Flagship: "teams already do scattered decision work; treating it as a fourth discipline beside prompt, context and harness engineering, with an owner and five stages, stops agents breaking what the team decided." Both match. |
| Cold read: unclear terms, and how resolved | Concept: added "Where to start" (owner, first step without Mneme); glossed effective resolution, precedence semantics, decision continuity, control points and the `FORBID_*` rules; removed the double negative on the first two meanings; explained governance inline; simplified the Enforce and Authority cells. Flagship: defined decision corpus, authority and governable before the central line; plain-words resolver sentence; concrete example of two decisions resolving differently in a hook and in CI; fixed the ambiguous "does"; owner role named (staff engineer or architecture lead); "Where Mneme fits" rewritten as plain sentences, one per stage; circular closing sentence fixed. |
| Claim audit (`claim-audit` skill) | round 1: **FAIL** on both. Concept branch: replacements #2a, #2b, #6, #16, #20, #24, #26, #30, #35, #37, #38 applied verbatim; #28 (em dash in the `<title>` separator) not applied, because all 38 concept pages use " — " (19 literal, 19 `&mdash;`) and a change belongs to the template, site-wide; engineering-decision-governance `dateModified` aligned with its sitemap `lastmod` (2026-11-30). Flagship: L43 replacement (#18/#19) applied verbatim. Re-audit pending. |

## Agreed scope

Owner decision (2026-11-26): keep both terms. **Decision Engineering** is the discipline;
**engineering decision governance** is the result (ADR-031 semantics unchanged). The commercial
category stays the ADR-001 one; neither term is ever the category, and Decision Engineering never
appears on the homepage.

Order of work, as the owner planned it:

1. ADR-001/014 amendment (MnemeHQ/mneme#850, merged).
2. `PUBLISHING.md` amendment: the 2026-10-14 "Not admitted" bullet reversed for "decision
   engineering" only, text kept; a 2026-11-26 entry (discipline vs result, required
   disambiguation, first external reference "Decision Engineering for agentic software
   development", thesis and concept surfaces only). Merged as #350 and #352.
3. Fix `/concepts/engineering-decision-governance/`: it called ADR-031 unreleased and 0.10.0
   current. Now: the DG1 library ships in 0.11.0 but no retrieval or enforcement path consumes it;
   0.11.0 is current; ADR `date` no longer decides precedence.
4. New `/concepts/decision-engineering/` concept page that links down to
   engineering-decision-governance for the result.
5. Flagship insight, argued as the work teams do with the disciplines as peers, not a
   prompt, context, harness, decision succession.

Flagship structure: a composite case (labelled as such) of decision work done by hand in review;
four disciplines acting on one change, each with its own failure mode; the central line
"Harness engineering makes autonomous execution possible. Decision Engineering makes it
governable", with the acknowledgement that a harness hook is often where the check runs and that
harnesses can carry governance controls; the definition and a short disambiguation; the five
stages as practices; what changes when a team gives the work an owner; where Mneme fits.

Title alternatives from the chat: "From Harness Engineering to Decision Engineering: Governing
Autonomous Software Development" (rejected: implies succession); the chosen title was the
reviewer's preference.

## Key facts, figures, sources

| Claim | Source URL | Verified? |
|---|---|---|
| Decision intelligence uses "decision engineering" for modelling decisions and subdecisions (inputs, decision algorithm, outputs), followed by implementation, monitoring and continuous decision improvement | https://www.brighttalk.com/resource/core/365232/oct8rschulte_793834.pdf (Gartner webinar "The Art of Knowing How to Leverage Decision Intelligence", Roy Schulte, 2021, slide 7 "Decision Thinking") | verified 2026-11-30 (PDF text extracted) |
| Gartner's 2026 decision-intelligence platform evaluation | https://www.gartner.com/en/documents/7367030 (Critical Capabilities for Decision Intelligence Platforms, 27 January 2026) | abstract verified live; its public summary says "low-code engineering", not "Decision Engineering". The "Decision Engineering" use-case name appears only in vendor summaries (aeratechnology.com). **Not cited.** |
| Wikipedia "Decision engineering" redirects to "Decision intelligence" | https://en.wikipedia.org/wiki/Decision_engineering | verified 2026-11-30 ("Redirected from Decision engineering") |
| *Decision Engineering* by Grygoriy Gonchar, Manning, early access (MEAP); covers comparing alternatives, building agreement, documenting decisions, following through on implementation; mentions AI-assisted development | https://www.manning.com/books/decision-engineering | verified 2026-11-30 |
| ADkwik: Web 2.0 collaboration system for architectural decision engineering, Schuster, Zimmermann, Pautasso, SEKE 2007 | https://research.ibm.com/publications/adkwik-web-20-collaboration-system-for-architectural-decision-engineering | verified 2026-11-30 (IBM Research page: authors, SEKE 2007) |
| Lorien Pratt's literature uses "decision engineering" (named in ADR-014 §5.2) | no source found that uses the phrase | **unverified; not cited** |
| Decision analysis uses the term for structured decision making (ADR-014 §5.2) | no source checked | **unverified; not cited** |

## Mneme claims and maturity

Checked against mneme-hq 0.11.0 (`docs/releases/v0.11.0.md`, CHANGELOG) and ADR-014 §5.6.

| Claim | Class |
|---|---|
| Architecture Audit finds candidate decisions in Markdown architecture docs; `assess_decision_intent` classifies statement intent only | SHIPPED (candidates, not reconstructed decisions) |
| `mneme adr import`; Decision Index (0.10.0); canonical applicability (0.11.0) | SHIPPED |
| Typed rules `FORBID_LITERAL`, `FORBID_NUMERIC_ABOVE` | SHIPPED; `FORBID_NUMERIC_ABOVE` is Python-only, whole-file `mneme check --source-file` evaluation, not equivalent to `FORBID_LITERAL` edit-gate enforcement |
| Untyped `FORBID_DEPENDENCY` constraint gives WARN; strict mode blocks on WARN | SHIPPED (never write "only typed rules enforce") |
| Claude Code pre-write check for a new `.py` file (G2-1) | implemented in 0.11.0, **not independently validated, no enforcement claim** |
| Decision MCP server, six tools, non-authoritative proposals (0.9.0) | SHIPPED |
| Hooks on supported integrations, `mneme check`, CI gates | SHIPPED |
| `rule_id` and `decision_version_id` in `mneme check --json` (DG1E) | SHIPPED (0.11.0) |
| Human accept / reject of proposed decisions | SHIPPED; identity not authenticated; the Decision Index records no approver |
| Precedence by priority and explicit `supersedes`; ADR date no longer decides (DG1P) | SHIPPED (0.11.0) |
| DG1 library: effective-decision resolver, governance change, canonical evidence identity | SHIPPED as a library; **no retrieval or enforcement consumer** in 0.11.0 |
| Applicability preview | SHIPPED, marked non-authoritative |
| Waivers | merged on core `main`, **unreleased**; no enforcement path acts on them |
| Trusted attestation (ADR-025) | PLANNED (Proposed) |
| Decision reconstruction from code, semantic analysis beyond typed rules, open-architecture research results, decision-quality metrics | not shipped (research or planned); the flagship's team metrics are practices for a team to track, not Mneme features |

## Positioning constraints

- Canonical definition verbatim; disambiguation as a separate statement naming decision
  intelligence and the Manning book; never imply Mneme coined the term.
- First use on a page: "Decision Engineering for agentic software development".
- Peers, not a succession; not a sixth runtime-stack layer; the stage list is a practice, not
  runtime architecture.
- Decision Engineering produces engineering decision governance, never the reverse; never
  synonyms.
- Mneme supports or applies the discipline; never "is" it or "the Decision Engineering platform".
- Never the homepage or the category. No "bottleneck", no em dashes.

## Non-insight site edits requested

- `/concepts/decision-engineering/` (new) and the `/concepts/engineering-decision-governance/`
  refresh: branch `site/decision-engineering-concepts`.
- Found, not fixed: `/concepts/precedence-semantics/` and its `llms-full.txt` line still describe
  a recency (date) tiebreak and 0.10.0, which 0.11.0 removed (DG1P). Needs its own PR, including
  the page's diagram.

## Open questions

- Publish date for the flagship: queue after the last scheduled article once cold read and claim
  audit pass.
- Lorien Pratt and decision analysis stay out of public copy until a source is found.
