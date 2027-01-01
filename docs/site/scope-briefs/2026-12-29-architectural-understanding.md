# Scope brief: Post-architectural understanding

Status: **built**, queued for 2027-01-07 ([#548](https://github.com/MnemeHQ/mnemehq-site/pull/548), not yet labelled). Claim audits: rounds 1 to 3 FAIL on one blocker each, all applied; a narrow round-4 check FAIL on one sentence, fixed with the auditor's text; final check PASS (2026-12-31, against mneme-hq 0.12.1). Three cold reads; the last matched the thesis.

| Field | Value |
|---|---|
| ChatGPT chat | `Post-architectural understanding` |
| Created / last updated (UTC) | 2026-12-29 / 2026-12-29 |
| Shape | 2 turns (one scope request, one scope answer). Read in full through the conversation API; truncation check passed (no collapsed or cut-off turn). The scope did not change between turns. |
| Repo check | `ai-code-comprehension-gap` (2026-11-16, "When AI Builds Faster Than Engineers Can Understand": per-change comprehension, review coverage, "Measuring the gap" indicator table); `reverse-engineering-architectural-decisions-research` (2026-10-15: Li et al. 2022 erosion definition and knowledge vaporization 11 of 73 studies); `future-of-software-engineering-after-vibe-coding` (2026-06, "The apprenticeship was the governance": mentoring as intent renewal); `gartner-architectural-technical-debt-ai-coding-agents` (2026-08); `concepts/decision-continuity`; `productivity-paradox-perception-vs-measurement` (METR 19%); `forward-deployed-architects-need-a-decision-layer` (tacit knowledge to a decision layer); `how-ai-coding-agents-use-adrs` (Nygard template). |

## Build card

| Field | Value |
|---|---|
| Kind | insight |
| Title | When AI Writes the Code, Architectural Knowledge Has to Be Built on Purpose |
| Slug | `architectural-knowledge-ai-coding-agents` |
| Report-anchored (ADR-015) | no (original argument; the studies are supporting evidence) |
| Topic hub | `architectural-intent` |
| Content type (`--type`) | Perspective (Mneme's argument; no cited study is the primary object) |
| OG headline | "Architectural knowledge stops accumulating by itself" (6 words) |
| Eyebrow | Perspective · Architectural intent · 8 min read |
| Editorial gate | pass: distinct query ("architectural knowledge", "architectural knowledge management" have no page on the site) and new evidence for the intent thesis (Jansen and Bosch 2005, Kruchten, Lago and van Vliet 2006, Ernst et al. 2015, Shen and Tamkin 2026 and Oertel et al. 2026 appear on no existing page). Also supports the comprehension-gap and decision-continuity pages by linking. |
| Five questions | Changed: agents now do much of the implementation work that used to teach engineers why a system is built as it is, and keep nothing afterwards. Matters: architectural decisions are the top source of technical debt (Ernst et al.) and their knowledge was already mostly tacit. Breaks: rationale leaks through turnover and sessions, and later engineers reconstruct decisions the team already made. Do: keep decisions in the repository, capture them during agent work with human acceptance, supersede instead of delete, use turnover as the test. Governance: a versioned decision record that agents consult, propose to and that keeps superseded decisions readable. |
| Cannibalisation | See below. Verdict: **re-angle**. |
| Cross-links | Out: `ai-code-comprehension-gap` (twice, incl. `#measuring-the-gap`), `reverse-engineering-architectural-decisions-research`, `concepts/decision-continuity`, `/docs/decision-index/`, `/docs/decision-proposals/`, `/integrations/`. Reciprocal in: `reverse-engineering-architectural-decisions-research`, `future-of-software-engineering-after-vibe-coding` (`ai-code-comprehension-gap` has no related-links slot, so it gets no reciprocal link). |

### Cannibalisation check

`find_overlap.py`, scope title "AI Accelerates Code. Can Architectural Understanding Keep Up?" with keywords architectural understanding, architectural knowledge management, AI software architecture, knowledge vaporization, architectural decision records: `how-ai-coding-agents-use-adrs` 56.0, `from-decision-records-to-decision-governance` 53.6, `iec-62304-ai-assisted-software-engineering` 46.8, `ai-accelerating-cybersecurity-migration-problem` 46.2, `agentic-change-management-needs-a-decision-layer` 40.9, `claude-code-skills-organizational-knowledge` 40.6, `generative-ai-software-engineering-stack` 40.2, `open-knowledge-format-vs-governance` 40.0. Final title with keywords "architectural knowledge, knowledge vaporization" only: `claude-code-skills-organizational-knowledge` 40.6, `open-knowledge-format-vs-governance` 38.6, nothing else above 23. With the broad keywords "AI coding agents" and "architecture decision records" added, `how-ai-coding-agents-use-adrs` reaches 100.7 on the ADR keyword alone; its intent is "what is an ADR", a different query.

The script does not score `ai-code-comprehension-gap` (its metadata uses different words), but body reading shows it is the closest page: same "AI outpaces understanding" premise, and its "Measuring the gap" table already contains the chat's proposed metrics (decision coverage, traceability, recovery time). Body greps: "vaporiz" only on the reverse-engineering page; Jansen, Kruchten, Ernst, Shen and Tamkin, Oertel: no hits; "knowledge debt": no hits; Nygard on `how-ai-coding-agents-use-adrs` only.

Reading of every page at 40 or more: the ADR, decision-records and change-management pages are about decision mechanics; the Skills and OKF pages are about product-specific knowledge formats; IEC 62304 and the cybersecurity page match on generic words. None serves a searcher for "architectural knowledge" under AI.

**Verdict: re-angle.** Separating sentence: *The comprehension-gap article asks whether the people approving today's change understand it; this article asks whether an organization's knowledge of why its system is built as it is grows or leaks over years, through turnover and across agents that keep nothing between sessions, and what makes it compound.* To hold that line the draft:

- does not repeat the 802-developer study, review-coverage figures, the indicator table or the data-access-layer example; it links `#measuring-the-gap` for measurement;
- links the reverse-engineering page for the Li et al. 2022 figures instead of restating them;
- does not restate the apprenticeship argument; its example (a superseded locking decision and a migration engineer reconstructing it) differs from every existing example;
- drops the chat's working title, which reads as a synonym of the comprehension-gap H1 ("AI Accelerates Code. Can Architectural Understanding Keep Up?" against "When AI Builds Faster Than Engineers Can Understand"), and targets the unclaimed head term "architectural knowledge".

Batch overlap: none with the agent-organisations or time-to-evidence briefs.

## Draft quality gate (filled at build time)

| Check | Result |
|---|---|
| stop-slop score (/50, pass >= 35) | Round 2: 40/50 (directness 8, rhythm 8, trust 8, authenticity 8, density 8). Round 1: 40/50. First draft: 38/50. Round 2 cut the slogan lines ("More context does not produce that outcome on its own", "A record grows in value..."), "It handles the record side of this article", "is the expensive path", and merged the hedges into one sentence. |
| `lint_prose.py` | Round 3: 0 errors, 0 warnings, 1,507 words, 8% of sentences over 30, Flesch 54 (round 3 changed only the sentences listed in the handoff draft-report, plus one paragraph break). Round 2: 0 errors, 0 warnings. 1,502 words, average 17.3 words per sentence, 6% over 30, Flesch 55. The METR warning is gone with the productivity paragraph. Re-run on the built page. |
| Cold read: thesis as restated | Round 1: "When agents write more of the code, engineers no longer pick up the reasons behind the architecture as a side effect, so teams must record decisions, consult them before changes and supersede them, or lose them." Matches the brief. |
| Cold read: unclear terms, and how resolved | Round 1: erosion, technical debt, decision recovery time defined; throughput, typed rule, re-import, hashes, MCP and CLI commands dropped; one skill figure; table header fixed; example moved to the opening. Round 2: advisory lock, Redis and failover glossed; decision continuity defined where linked; decision recovery time defined at first use; Decision Index described in a clause; shell writes explained as commands the agent runs in a terminal; a bullet added for consulting decisions before every change; the compounding section's opening rewritten; the acceptance-record sentence given a lead-in; the agent list reduced to two named agents plus a link to the enforcement docs; the METR/DORA paragraph cut. |

## Agreed scope

Chat thesis: AI accelerates code production; engineering organizations must ensure architectural understanding compounds rather than deteriorates. Audience: CTOs, VPs of Engineering, architects, platform leaders. The chat proposed a 2,500 to 3,500 word flagship, a six-step lifecycle, a seven-metric framework, six follow-up articles and the coined term "architectural knowledge debt".

Owner decisions (2026-12-31, chat): an insight now; do not coin "architectural knowledge debt"; proposed measures are proposals, not metrics; publish 2027-01-07. Applied here: the term is not used at all; the metric framework is not rebuilt (the comprehension-gap page already holds it; one indicator is linked); the six-step lifecycle is not used (the site's locked Decision Engineering stages are Discover, Formalise, Distribute, Enforce, Verify, and a second list would compete); length is 1,400 to 1,900 words. The chat's follow-up cluster and portfolio mapping are not site work.

Structure as revised (round 2): Writing code used to teach the system (opens on the scheduling example) · What changes when an agent writes the change (two learning studies, example continues; no productivity detour) · How architectural knowledge compounds (example resolved, table; no pull quote) · What engineering leaders can do (five actions) · Where Mneme fits · FAQ (3).

Title alternatives offered to the owner: "When AI Writes the Code, Architectural Knowledge Has to Be Built on Purpose" (chosen); "Architectural Knowledge Management When AI Writes the Code"; "AI Writes the Code. Where Does the Architectural Knowledge Go?".

## Key facts, figures, sources

All checked against the live source or a fetched copy on 2026-12-31.

| Claim | Source URL (no `?utm_source`) | Verified? |
|---|---|---|
| Design decisions are embedded implicitly in the architecture with no first-class representation; "knowledge vaporization" | Jansen and Bosch, WICSA 2005, https://doi.org/10.1109/WICSA.2005.61 (text from https://pure.rug.nl/ws/portalfiles/portal/2724655/c4.pdf) | verified, PDF p.2 (printed p.79), reprint text |
| Most architectural knowledge "remains hidden, tacit in the heads of the architects" (quote; "usually" kept outside the quote) | Kruchten, Lago, van Vliet, QoSA 2006, https://doi.org/10.1007/11921998_8 | verified, abstract |
| Survey of 1,831 practitioners at three large organizations; architectural decisions the most important source of technical debt; architectural issues hard because often caused years earlier | Ernst, Bellomo, Ozkaya, Nord, Gorton, ESEC/FSE 2015, https://www.sei.cmu.edu/documents/1461/2015_021_001_453259.pdf | verified, abstract p.1, finding 4 pp.7-8; SEI affiliation p.1 |
| Knowledge vaporization is the most frequently mentioned non-technical cause of erosion (figures left to the linked page) | Li, Liang, Soliman, Avgeriou 2022, https://arxiv.org/abs/2112.10934 | verified, p.32 |
| 52 participants learning Trio; AI group scored 15.4% lower on the quiz, no significant speedup; full delegation gained speed at the cost of learning | Shen and Tamkin, https://arxiv.org/abs/2601.20245 | verified, paper pp.1-2, 7, 9 (v3). Round 1: only the paper's 15.4% is used; Anthropic's 17% and the grade-point figure are dropped. Pilot-study figures not used. |
| 35 participants; high reliance on LLM chat with low engagement significantly decreased comprehension | Oertel, Klünder, Hebig, https://arxiv.org/abs/2611.24216 | verified, abstract (preprint) |
| Nygard 2011: motivation behind decisions hard to track; ADRs kept in the project repository; blind acceptance or blind reversal (paraphrased) | https://www.cognitect.com/blog/2011/11/15/documenting-architecture-decisions | verified, Context section |
| No study measures organization-level architectural understanding under AI adoption | sources search, 2026-12-31 | stated in the draft as a gap; the thesis is presented as argument |

Checked, not used (round 2 cut the productivity paragraph as off-thesis): METR's 2025 randomized trial (https://arxiv.org/abs/2507.09089, 19% longer, verified p.1) with its February 2026 update (https://metr.org/blog/2026-02-24-uplift-update/); DORA 2024 (printed pp.39-40, Fig. 10) with DORA 2025 (https://dora.dev/insights/balancing-ai-tensions/). Also not used: ISO/IEC/IEEE 42010 and 42020 (they add nothing to the argument, and 42010 does not govern decisions); Peng et al. 2023; Qiao et al.; Kruchten, Nord, Ozkaya 2012 and the SEI book (bodies not read); Li et al. ICPC 2021.

## Mneme claims and maturity

Anchored to mneme-hq 0.12.x (`scripts/core_version.json` minimum 0.12.0), checked against `/docs/decision-index/`, `/docs/decision-proposals/`, `/docs/mcp/`, `/docs/how-to/give-agents-applicable-decisions/` and the batch fact sheet.

| Claim | Class |
|---|---|
| Mneme is an open-source decision and control layer for agentic software development | SHIPPED (category line per ADR-001) |
| The Decision Index, a versioned record inside Mneme's project file in the repository, keeps every version of a decision with its reason and, where known, its source | SHIPPED (since 0.10.0) |
| A changed ADR, re-imported, gets a new version and the earlier version is kept | SHIPPED |
| A superseded decision stays in the index, marked superseded and not enforced; the MCP read tools still return it, labeled | SHIPPED |
| Agents can ask which decisions apply to the file they are editing (MCP server or `/mneme:context`; on request, not injected automatically; body does not name the mechanism) | SHIPPED |
| An agent can propose a decision through the MCP server; it stays a proposal until a person runs `mneme decision accept` or `mneme decision reject` | SHIPPED |
| Mneme records when a draft was accepted but not by whom; teams needing a named approver keep it in pull request reviews | SHIPPED (stated limit; no approver field) |
| Decisions in force (active) only: a rule forbidding exact text in the jobs directories fails a change that adds it in CI (round 3: "in force" defined as accepted and not since superseded or retired) | SHIPPED (FORBID_LITERAL with include_paths; active decisions only, audit B1) |
| Several coding agents, including Claude Code and Codex CLI, check the agent's file edits before the file is saved; terminal commands are checked at the end of the turn in those two, and otherwise in CI. Claude Code and Codex CLI check terminal commands at the end of the agent's turn; elsewhere CI catches them. Full list linked (`/integrations/`: also Google Antigravity and Kiro CLI 3.0, native write tools only) | SHIPPED (pre-write adapters, native write tools only; round 1 B1) |
| The Architecture Audit shows which decisions a repository documents and which a typed rule enforces (end CTA) | SHIPPED |
| Measuring organizational architectural understanding; the "use turnover as the test" check | CONCEPTUAL (a working test for teams, not a Mneme feature and not a validated metric) |

Not claimed: Knowledge Graph, Data Engine, Decision Authority, Enterprise or organization-wide policy, reconstruction of undocumented decisions, any risk or understanding score.

## Positioning constraints

- "Architectural knowledge debt" does not appear anywhere (terminology lock, owner decision 2026-12-31). "Architectural knowledge" and "knowledge vaporization" are research terms with attribution, not new site terms.
- No new lifecycle or stage list; Decision Engineering's locked stages are not restated or altered.
- American spelling. No "bottleneck", no em dashes, no "nobody", no "names the decision".
- The repository is public: the chat's portfolio, roadmap and research-programme mapping is not reproduced here and is tracked privately.

## Non-insight site edits requested

None in this chat. The chat's six follow-up articles and roadmap additions are out of scope for this build.

## Open questions

1. Owner to confirm the re-angled title over the chat's working title, which competes with `ai-code-comprehension-gap` for the same reader.
2. The publisher should add the reciprocal links to the three host pages listed above (via the manifest).
