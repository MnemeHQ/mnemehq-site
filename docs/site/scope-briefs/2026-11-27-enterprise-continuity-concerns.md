# Scope brief: Post-Enterprise Continuity Concerns

Status: **gathered, drafted (2 insights), not built**. Five proposed ideas collapsed to two articles (A, B); three merged into A or dropped. Revision 2 (2026-11-29) applies claim-audit round 1 fixes and cold-read fixes; re-audit pending. Publish order: A first, B the next day.

| Field | Value |
|---|---|
| ChatGPT chat | `Post-Enterprise Continuity Concerns` |
| Created / last updated (UTC) | 2026-11-27 / 2026-11-27 |
| Shape | 3 user turns, 3 assistant turns, read in full on 2026-11-29; truncation check passed (no "Show more" marker remained). Turn 1 assesses vendor-continuity concerns raised in design-partner feedback. Turn 2 ("Scope changes") sets an enterprise trust and continuity scope, including five proposed articles (its "Content opportunity" table). Turn 3 records the scope privately; it changes no site scope. Non-site follow-ups are tracked privately. |
| Repo check | `/insights/models-are-temporary-architectural-intent-is-not/` (May 2026, Perspective: rules must outlive models, agents and IDEs; defines "governance lock-in"); `/concepts/model-independent-governance/`; `/open-source-ai-coding-agent-governance/` (category map of OSS tools by layer); `/insights/what-ctos-measure-before-renewing-ai-coding-tools/` (renewal value evidence); `/enterprise/trust/` (capability posture; continuity section being added under `#continuity`). `git grep -i -E "exit strateg|exit plan|escrow|vendor risk|third-party risk|2022/2554|Digital Operational Resilience" -- site/` finds nothing; "lock-in" appears mainly in the models-are-temporary piece (19 hits) and the model-independent concept (11). "DORA" on the site means the DevOps metrics, so both drafts define the EU regulation at first use and say it is a different thing. |

## Agreed scope

The chat's thesis: an enterprise evaluating an early-stage governance vendor asks two questions, whether the product works and what happens to the team if the vendor stops. The answer should be architectural, not a commercial promise: the customer should depend on the technology, not on the vendor's survival, and the vendor should design for and demonstrate that rather than assume open source provides it. The chat proposed continuity guarantees and a test battery as things to test before advertising; none has been run, and no article claims a result.

Audience: CTOs, VPs of Engineering, heads of platform and the risk or procurement teams they work with, evaluating any governance or agent tooling vendor. Both articles are vendor-neutral in their main argument; Mneme appears only in a short "Where Mneme fits" section near the end.

### Batch verdicts for the five proposed articles

| # | Proposed title (chat) | Chat priority | Verdict | Reason |
|---|---|---|---|---|
| 1 | What Happens When Your AI Governance Vendor Disappears? | P0 | **build as A** (absorbs 3 and part of 5) | Distinct query (vendor stops trading; exit plan for governance tooling). `find_overlap.py` top hit 73.6 is the OSS category map, which matches on "open source" and "governance" only and does not serve this intent. Gate: distinct query, and it supports the trust page and the governance cornerstone through linking. |
| 2 | Why Architectural Decisions Must Outlive Their Tools | P0 | **drop** | Same thesis as `models-are-temporary-architectural-intent-is-not` ("Governance should outlive the model") and `/concepts/model-independent-governance/` (53.6). A links to the former in one sentence instead. |
| 3 | Open Source as an Enterprise Governance Continuity Strategy | P1 | **merge into A** | As a standalone it reads as "buy Mneme because it is open source", which fails the gate, and it competes with `/open-source-ai-coding-agent-governance/` (69.6) and `/pricing/` (47.5). The vendor-neutral part (what an OSS licence does and does not give you) becomes A's section "What an open-source licence gives you". |
| 4 | Evaluating Vendor Risk in Agentic Software Development | P1 | **build as B, re-angled** | Re-angled from a general vendor-risk essay to a dependency map across the agent toolchain (model, agent, governance tool, CI, code host) using DORA's register, due-diligence, substitutability and concentration provisions. Top hit `what-ctos-measure-before-renewing-ai-coding-tools` (68.0) covers renewal value evidence, a different intent; linked, not repeated. |
| 5 | Avoiding Architectural Governance Lock-in | P1 | **merge** (A and B) | "Governance lock-in" is already defined and argued in `models-are-temporary-architectural-intent-is-not`. The vendor-level part (decisions in a proprietary format or vendor database) is A's "Rules in a proprietary format" failure mode and B's section on the supplier that holds your decisions. No standalone page. |

Lanes between A and B: A owns the exit scenario and the exit test for one governance tool, citing DORA Article 28(8). B owns the pre-contract dependency map across the whole toolchain, citing Articles 28(3), 28(4) and 29. A publishes first and does not link to B (body or FAQ). B links to A in its body, and B's manifest lists A as a `reciprocal` host, so the publisher adds the link from A to B when B goes live. Neither repeats the other's DORA provisions beyond a one-line definition.

## Positioning constraints

- Vendor-neutral main argument; no competitor named. Mneme only in "Where Mneme fits", with SHIPPED facts only.
- Never claim Mneme was tested to keep working without Mneme HQ. The exit test in A is presented as something the reader runs; both articles say Mneme HQ has not run or published it.
- Never promise Mneme HQ will exist, or imply an SLA, support contract, escrow, SOC 2, ISO 27001, pen test or DPA.
- No regulatory or legal advice: whether a tool supports a "critical or important function" under DORA is for the reader's risk team (both drafts say so).
- "Decision continuity" is a concept term on this site (`/concepts/decision-continuity/`) with a different meaning; the drafts use "vendor continuity" / "exit plan" and do not redefine it.
- Terminology lock: decision corpus, enforcement, drift, Decision Index (defined at first use). No "bottleneck", no em dashes. Lead copy uses "architectural guardrails"; "governance" is the query term in A's title.
- Privacy: no prospect, company, design partner, roadmap issue, ABM field, pricing or fundraising detail. Neither draft mentions design-partner feedback (removed from A in revision 2).

## Non-insight site edits requested

- **Continuity section on `/enterprise/trust/`** under the anchor `#continuity` (in progress, separate PR by the orchestrator). Both articles link `/enterprise/trust/#continuity` in body and end CTA, so that section must be on `main` before either article publishes, or the links land on the page top.
- The chat's wider trust/procurement scope (a fuller trust section, a procurement pack, a low-risk pilot framework, continuity tests) is tracked privately and is not an insight.

## Open questions

- Owner decision (2026-11-29): two articles; A publishes first, B the next day. A carries no link to B; the reciprocal link from A to B is added by `register_insight.py` from B's manifest when B publishes.
- Owner: A's title uses "Governance Vendor"; messaging guidance prefers "guardrails" in lead copy. Kept "governance" because the chat's query is "governance vendor disappears"; alternative "What Happens When Your Architecture Guardrails Vendor Disappears?" is too long for title truncation.
- E (claim audit) round 1, FAIL on both drafts: "the hooks make no network call" is false as an absolute (the opt-in fail-closed mode for Claude Code, `.mneme/availability.json`, runs `git ls-remote` against the repository's own HTTPS `origin`); fixed with the auditor's replacement text (A #16, B #12). Also applied A #9 (OSD criterion 2 wording) and B #7 (a CI rule is independent of the agent vendor only when the CI platform is too). Calibration: on 0.11.0 an untyped FORBID_DEPENDENCY constraint yields WARN, which strict mode blocks, so neither draft says only typed rules enforce (checked: no such wording). The trust-page branch `site/enterprise-trust-continuity` repeats the hooks absolute in its `#continuity` table; correct it there before that PR merges.

## Mneme claims and maturity (both articles)

Checked against the orchestrator's verified list (MnemeHQ/mneme `origin/main` 39ab6a59 and mnemehq.com pages, 2026-11-29), `git show origin/main:LICENSE` and `pyproject.toml` (version 0.11.0) in MnemeHQ/mneme, `site/setup/ci/`, `site/enterprise/trust/` and `scripts/core_version.json` (0.11.0).

| Claim (as worded in the bodies) | Class |
|---|---|
| Mneme is an open-source tool that stores a team's architectural decisions in its repository and checks code changes against them; Mneme HQ publishes this site and maintains Mneme | SHIPPED |
| Decisions live in the repository: ADR files (e.g. `docs/adr/`) and `.mneme/project_memory.json`; its `decision_index` section is the Decision Index, the authoritative, versioned record; plain JSON, versioned in git | SHIPPED (0.10.0+) |
| Engine is the `mneme-hq` package on PyPI, version 0.11.0, MIT License | SHIPPED |
| Runs on your machines: CLI, supported agent hooks, CI | SHIPPED |
| `mneme check` makes no network call, and neither do the hooks in their default configuration; the opt-in fail-closed mode for Claude Code reads the repository's own `origin` over HTTPS; nothing in the check or the hooks contacts Mneme HQ | SHIPPED (round-1 audit runtime trace of 0.11.0; `/integrations/claude-code/` documents the opt-in mode) |
| The CI gate (/setup/ci/) installs a pinned version from PyPI and runs `mneme check` in your pipeline; it needs nothing from Mneme HQ at run time; a package mirror you control can stand in for PyPI | SHIPPED (workflow on /setup/ci/); the mirror is generic pip practice, not a Mneme feature |
| The hosted Architecture Protection Audit runs on Mneme HQ's servers and would stop if Mneme HQ stopped; so would the opt-in pairing step `mneme setup --audit-ref` | SHIPPED (statement of a limit) |
| No SLA, no support contract, no escrow, no SOC 2 report, no ISO 27001 certification; community support plus guided pilots | SHIPPED (stated limit; /enterprise/trust/, /pilot/) |
| Mneme HQ has not run or published the exit test / a continuity test of Mneme | SHIPPED (statement of fact; the chat's test battery is proposed, not run) |
| Not claimed: that Mneme keeps working without Mneme HQ (untested), any continuity guarantee, escrow, contractual commitments, release-support policy, compliance | n/a (explicitly excluded) |

## Sources (shared)

| Claim | Source URL (no `?utm_source`) | Verified? |
|---|---|---|
| DORA is Regulation (EU) 2022/2554 of 14 December 2022 on digital operational resilience for the financial sector | https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32022R2554 | verified 2026-11-29 (OJ L 333, 27.12.2022, title block) |
| Applies from 17 January 2025 | same | verified (Article 64, "It shall apply from 17 January 2025") |
| Art. 28(8): exit strategies for ICT services supporting critical or important functions; take into account "a possible failure on their part", deterioration of quality, termination; exit without disruption to business, limiting compliance, or detriment to clients; exit plans "comprehensive, documented" and "sufficiently tested and reviewed periodically"; transition plans to remove services and data to alternative providers or in-house | same | verified (Article 28(8), read in full) |
| Art. 28(3): register of information on all contractual arrangements for ICT services from ICT third-party service providers | same | verified (Article 28(3)) |
| Art. 28(4): before contracting, identify and assess relevant risks incl. ICT concentration risk (point c) and undertake due diligence (point d) | same | verified (Article 28(4)) |
| Art. 29: preliminary assessment of ICT concentration risk; provider "not easily substitutable"; multiple arrangements with the same or closely connected providers for critical or important functions | same | verified (Article 29(1)) |
| "ICT services" and "critical or important function" definitions | same | verified (Article 3(21), 3(22)); used only implicitly |
| Open Source Definition requires free redistribution, source code, and allowing modifications and derived works | https://opensource.org/osd | verified 2026-11-29 (criteria 1-3; OSD version 1.9) |
| MIT License grants use, copy, modify, merge, publish, distribute, sublicense, sell; software provided "as is", without warranty of any kind | https://opensource.org/license/mit ; also `LICENSE` in MnemeHQ/mneme | verified (OSI page; repo LICENSE text read in full) |
| CUT: EBA Guidelines on outsourcing arrangements (EBA/GL/2019/02), section 15 exit strategies | https://www.eba.europa.eu/ | not used: the PDF did not download (HTML interstitial); a search result says the 2019 guidelines are being replaced, unconfirmed. DORA is binding law and covers the point. |
| CUT: NIST SP 800-161r1 (C-SCRM), software escrow | n/a | not fetched; not needed for either argument |

No statistic appears in either article.

---

## A: What Happens When Your Governance Vendor Disappears?

### Build card

| Field | Value |
|---|---|
| Kind | insight |
| Title | What Happens When Your Governance Vendor Disappears? (51 chars; verbatim in all six title fields) |
| Slug | `when-your-governance-vendor-disappears` |
| Report-anchored (ADR-015) | no (DORA is supporting evidence, not the article's primary object) |
| Topic hub | architectural-governance |
| Content type (`--type`) | Guide (primary object is a task: plan and test an exit from a governance tool) |
| OG headline | When Your Governance Vendor Disappears (5 words) |
| Eyebrow | Guide · Architectural governance · 8 min read |
| Description | If your governance vendor stops trading, what keeps enforcing your architectural decisions? An exit test for AI coding guardrails, built on DORA Article 28(8). (159 chars) |
| Lede | A governance tool sits between your coding agents and the main branch. Before you depend on one from a young vendor, find out which parts keep enforcing your architectural decisions if the vendor is gone, and test that before you sign. |
| Editorial gate | pass: distinct query (governance vendor stops / exit plan for governance tooling; no site page covers exit planning) and cornerstone support (links /enterprise/trust/#continuity, models-are-temporary, B) |
| Five questions | Changed: teams now put a governance tool on the merge path of agent-written code, often from young vendors. Why it matters: that tool holds decisions, enforcement and evidence. What breaks: decisions locked in a vendor database, checks that call the vendor and fail open or closed, evidence in a hosted dashboard, rules in a proprietary format. What teams should do: run a six-step exit test in staging and ask six vendor questions. How governance helps: decisions in the repository and checks on your own runners keep enforcing without the vendor; open-source licences give the right to keep running, not maintenance. |
| Cannibalisation | `find_overlap.py "What Happens When Your Governance Vendor Disappears?" --keywords "governance vendor,exit strategy,exit plan,vendor continuity,open source licence"`: 69.6 /open-source-ai-coding-agent-governance/; 43.6 /concepts/decision-continuity/; 43.1 /concepts/multi-agent-continuity/; 39.6 governance-control-plane-after-agent-frameworks; 35.8 /pricing/. The OSS map matches on "open source" and "governance" (a category map of tools by layer); the two continuity concepts use "continuity" for decisions across agents and sessions. None serves a search about a vendor stopping. **Verdict: clear.** Batch: merges ideas 3 and 5 (see verdict table); lane split with B as above. |
| Cross-links | Out: /insights/models-are-temporary-architectural-intent-is-not/, /docs/decision-index/, /setup/ci/, /audit/, /enterprise/trust/#continuity. No link to B (B publishes a day later; the publisher adds B's reciprocal link into A then). Reciprocal in (manifest): models-are-temporary-architectural-intent-is-not, what-ctos-measure-before-renewing-ai-coding-tools, ai-coding-agents-financial-services-audit-trail. (`/open-source-ai-coding-agent-governance/` is a landing page, not an insight, so it is not a manifest host; a link from it is a separate page edit.) |

### Draft quality gate

| Check | Result |
|---|---|
| stop-slop score (/50, pass >= 35) | Revision 2: 36/50 (directness 8, rhythm 8, trust 7, authenticity 7, density 6); the cold-read glosses (governance tool vs GRC, fails closed, licence server, package mirror, verdicts, drift, pairing step, escrow, guided pilots, the Audit, `project_memory.json`) cost a point of density. Revision 1: 37/50. First pass cut an unsupported generalisation about buyers, a meta closer and an over-promising heading. |
| `lint_prose.py` | Revision 2: errors 0. 1,800 words, avg 14.2 words/sentence, 5% over 30, Flesch 65. Warnings justified: "HQ" (part of the publisher's proper name), "SOC" and "ISO" (SOC 2 and ISO 27001 are names of attestation standards; the sentence explains what they are). |
| Cold read: thesis as restated | Done (Step D): "Before depending on a young governance-tool vendor, test which parts of the tool (decisions, checks, evidence) keep working without the vendor, rather than asking whether the vendor will survive." Matches the brief. Action read as concrete (six-step exit test, six vendor questions). |
| Cold read: unclear terms, and how resolved | Fixed in revision 2: "design-partner feedback" removed; "governance tool" glossed at first use as software that checks code changes against architectural decisions, not GRC software; "continuity question" named before use; "fails closed" defined next to "fails open"; "licence server", "package mirror", "verdicts", "drift", "pairing step", "source-code escrow" and "guided pilots" defined at first use; the Architecture Protection Audit explained in one clause; `.mneme/project_memory.json` glossed as the file Mneme compiles decisions and rules into. Rewritten: the ambiguous "keep running without it", the "document, not a control" sentence, the title-as-subject lock-in sentence, step 2's pass condition, the March/September closer, the "the answers" back-reference. Added an owner (the platform team that owns CI, with risk-owner sign-off) and what to do when a step fails (fix it, get a written vendor commitment, or record an acceptance). FAQ 1 no longer says hosted features always stop. Not changed: version 0.11.0 is stated as fact; "supported agent hooks" kept, with links to /setup/ci/ and the Decision Index. |
| Claim audit | Round 1: FAIL (#16 hooks network-call absolute; #9 OSD wording); both replacements applied verbatim. Re-audit pending. |

**Thesis (for the cold-read comparison):** No vendor can promise to exist, so before depending on a governance tool, find out where its decisions, checks and evidence live and test that enforcement keeps running with the vendor gone; an open-source licence gives the right to keep running the code, not anyone's obligation to maintain it.

Structure: the second question an enterprise asks → DORA Art. 28(8) as the template → four things a governance tool holds → how each fails when the vendor stops → what an open-source licence gives you → six-step exit test → six vendor questions → Where Mneme fits → Audit CTA (end; mid-band stamped by `new_article.py`) → 5 FAQs.

Draft: `<scratchpad>/insights-2026-11-29/when-your-governance-vendor-disappears/body.html` and `faq.json` (session scratchpad; not committed).

---

## B: How to Assess Vendor Risk Across Your AI Coding Toolchain

### Build card

| Field | Value |
|---|---|
| Kind | insight |
| Title | How to Assess Vendor Risk Across Your AI Coding Toolchain (57 chars; verbatim in all six title fields) |
| Slug | `ai-coding-toolchain-vendor-risk` |
| Report-anchored (ADR-015) | no |
| Topic hub | ai-coding-agents |
| Content type (`--type`) | Guide (primary object is a task: assess supplier risk across the toolchain) |
| OG headline | Vendor Risk Across the AI Coding Toolchain (7 words) |
| Eyebrow | Guide · AI coding agents · 6 min read |
| Description | A change written by a coding agent passes up to five suppliers: model, agent, guardrails, CI, code host. A vendor risk map for engineering leaders, using DORA. (159 chars) |
| Lede | A change written by a coding agent can pass through up to five suppliers before it merges. Procurement reviews them one at a time. The risk sits in which one holds your decisions, which one can block a merge, and which ones are the same company. |
| Editorial gate | pass: distinct query (vendor / third-party risk for AI coding tools; no page covers it) and new evidence for the repo-native thesis (DORA's substitutability and concentration provisions applied to the toolchain, including that a checker from the agent's own vendor is not independent) |
| Five questions | Changed: one agent-written change now crosses up to five suppliers. Why it matters: procurement reviews them separately; the risk is in how they combine. What breaks: the supplier holding your decisions is the costly one to replace; a guardrail from the agent's own vendor is not independent of it. What teams should do: build a per-layer register (holds / stops / substitute needs), ask five groups of supplier questions, judge small vendors by what stops rather than headcount, then run A's exit test. How governance helps: decisions in the repository and a required CI check independent of the agent vendor keep the control substitutable. |
| Cannibalisation | `find_overlap.py "How to Assess Vendor Risk Across Your AI Coding Toolchain" --keywords "vendor risk,third-party risk,ai coding tools,concentration risk,dependency map"`: 68.0 what-ctos-measure-before-renewing-ai-coding-tools; 47.4 architectural-governance-across-heterogeneous-ai-coding-agents; 46.0 /open-source-ai-coding-agent-governance/; 42.5 /demo/dependency-policy/; 37.3 ai-coding-agents-financial-services-audit-trail. The renewal piece is about value evidence at renewal (baseline, use vs value, usage billing), not supplier risk; the heterogeneous-agents piece is about per-tool memory failing across agents; the demo is about package dependencies. **Verdict: re-angle** (from the chat's general "vendor risk in agentic development" to a supplier dependency map with DORA's register/substitutability/concentration tests); links the renewal and heterogeneous-agent pieces, does not repeat them. Batch: lane split with A as above. |
| Cross-links | Out: /insights/models-are-temporary-architectural-intent-is-not/, /insights/when-your-governance-vendor-disappears/ (A, live a day earlier), /insights/what-ctos-measure-before-renewing-ai-coding-tools/, /docs/decision-index/, /setup/ci/, /audit/, /enterprise/trust/#continuity. Reciprocal in (manifest): **when-your-governance-vendor-disappears** (A; the publisher adds the link from A to B when B goes live), what-ctos-measure-before-renewing-ai-coding-tools, architectural-governance-across-heterogeneous-ai-coding-agents. |

### Draft quality gate

| Check | Result |
|---|---|
| stop-slop score (/50, pass >= 35) | Revision 2: 36/50 (directness 8, rhythm 7, trust 7, authenticity 8, density 6); added definitions (governance tool, merge path, instruction files, verdicts, the Audit, pairing step, guided pilots) cost density. Revision 1: 37/50. |
| `lint_prose.py` | Revision 2: errors 0. 1,509 words of linted prose (the table is skipped), avg 15.1 words/sentence, 9% over 30, Flesch 62. Two long-paragraph warnings in "Where Mneme fits" fixed by splitting. One warning justified: "HQ" (publisher's proper name). |
| Cold read: thesis as restated | Done (Step D): "Vendor risk for AI coding tools should be assessed across the whole chain of up to five suppliers (model, agent, governance tool, CI, code host) using a dependency map, because the real exposure is who holds your decisions, who can block a merge, and which suppliers are the same company." Matches the brief. |
| Cold read: unclear terms, and how resolved | Fixed in revision 2: "up to five suppliers" used throughout (heading, body, FAQ), with a note that one company can fill several roles; "governance tool" glossed at first use (not GRC software); "the merge path", "instruction files" and "verdicts" defined; the Audit explained in one clause; pairing step and guided pilots defined; `.mneme/project_memory.json` glossed; "Ask the three questions either way" replaced with the three tests stated as questions; "how they combine" replaced with three explicit questions; "record the decisions as held by the vendor" now says what to do (mark the row vendor-held, schedule an export, or move the authoritative copy into the repository); the migration claim now says why rules go unenforced; "that test" in the CI sentence made explicit (audit #7); the exit test summarised in one sentence before the link to A; owner and timing added (platform team; review at each renewal and when a supplier joins); a merge-path note added to the fail open/closed question. Not glossed: "closely connected providers" (DORA's own term, used as the regulation uses it). |
| Claim audit | Round 1: FAIL (#12 hooks network-call absolute; #7 CI-independence overclaim); both replacements applied verbatim. Re-audit pending. |

**Thesis (for the cold-read comparison):** Assess agent-tooling vendors as one toolchain, not one contract at a time: map what each supplier holds and what stops without it, treat the supplier that holds your decisions as the hardest to replace, keep at least one required check independent of the agent vendor, and judge small vendors by what stops rather than by size.

Structure: one pull request, five suppliers → what DORA Arts. 28(3), 28(4) and 29 ask → dependency map table → the supplier that holds your decisions → concentration includes the checker → questions for every supplier → judge a small vendor by what stops (links A) → Where Mneme fits → Audit CTA → 4 FAQs.

Draft: `<scratchpad>/insights-2026-11-29/ai-coding-toolchain-vendor-risk/body.html` and `faq.json` (session scratchpad; not committed).

Publish order (owner, 2026-11-29): A first, B the next day. A has no link to B. B links to A in its body, and B's manifest lists `when-your-governance-vendor-disappears` as a `reciprocal` host, so `register_insight.py` adds the link from A to B when B publishes.
