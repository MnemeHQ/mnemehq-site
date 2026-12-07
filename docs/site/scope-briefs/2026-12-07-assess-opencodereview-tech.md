# Scope brief: Post-Assess OpenCodeReview Tech

Status: **built, queued 2026-12-13 (#406)**. Claim audit: 3 rounds, all findings applied, no blockers outstanding; cold read PASS; owner approved.

| Field | Value |
|---|---|
| ChatGPT chat | `Post-Assess OpenCodeReview Tech` |
| Created / last updated (UTC) | 2026-12-07 / 2026-12-07 |
| Shape | 13 turns (step A capture). Turn 1 was a technology assessment; "add to roadmap" and "scope changes to content" followed; the content-scope turn is the agreed scope (one new research article plus updates to existing pages). The final "comment on post" turn is a social comment, out of scope for the site. |
| Repo check | No page mentions OpenCodeReview, Alibaba, AACR-Bench or arXiv 2608.09290 (`git grep -i -E "opencodereview|open-code-review|aacr|alibaba|2608\.09290|SEM-F1" -- site/` returned nothing). Closest: `what-is-harness-engineering` (2026-05-30), `ai-code-review-does-not-scale-linearly` (2026-05-07), `why-code-review-cannot-scale-with-ai-output` (2026-05-05), `claude-code-review-trusted-decision-boundary` (2026-10-25), `review-is-not-governance` (2026-05-07). |

## Build card

| Field | Value |
|---|---|
| Kind | insight |
| Title | OpenCodeReview: Why the AI Code Review Harness Matters (54 chars) |
| Slug | `opencodereview-ai-code-review-harness` |
| Report-anchored (ADR-015) | yes: entity = "OpenCodeReview" (named paper and open-source system); leads title, H1, OG headline and meta description |
| Topic hub | ai-coding-agents (same hub as the two review-scaling Perspectives) |
| Content type (`--type`) | Research (primary object is an academic paper and its benchmark) |
| OG headline | OpenCodeReview: same model, better harness (5 words) |
| Editorial gate | pass: named-source entry point (arXiv 2608.09290, OpenCodeReview, AACR-Bench; no existing page) and new evidence for a Mneme thesis (a same-model measurement of harness effect on review cost and precision, and the line between deterministic dispatch and a deterministic verdict). Not a reframed announcement: the article reports the recall tradeoff and the benchmark's limits. |
| Five questions | Changed: Alibaba published a same-model comparison showing its review harness beats Claude Code's /code-review on SEM-F1 (up to 2.17x) at 5-15x fewer tokens, with lower recall. Matters: harness design, not only the model, sets AI review cost and precision. Breaks: teams that write decisions into review rules get deterministic dispatch but still a probabilistic verdict; best config matched 20% of expert-annotated issues. Do: compare harnesses with the model fixed, measure precision and recall separately, count comments per PR, test on own PRs, split review criteria from decisions that must hold. Governance: decisions that must hold become deterministic required CI checks; Mneme enforces encoded rules there. |
| Cannibalisation | `find_overlap.py "OpenCodeReview: Why the AI Code Review Harness Matters" --keywords "opencodereview,ai code review,harness engineering,code review benchmark,aacr-bench,alibaba"`: 65.9 `what-is-harness-engineering`; 64.6 `harness-engineering-verification-layer`; 64.6 `prompt-engineering-vs-harness-engineering`; 64.2 `harness-engineering-still-needs-governance`; 60.8 `ai-code-review-does-not-scale-linearly`; 54.3 `github-copilot-usage-based-billing-review-economics`; 50.2 `why-code-review-cannot-scale-with-ai-output`; 47.1 `claude-code-review-trusted-decision-boundary`; 41.9 `loop-engineering-ai-coding-agents`. All read at description/H2 level. The harness pages are conceptual (what a harness is, governance gap) with no measured data; the review-scaling pages argue human reviewer attention does not scale; the Claude Code review page owns "review rules come from the base branch". None covers OpenCodeReview, AACR-Bench or a same-model harness measurement. Body grep found no shared figures. **Verdict: clear** (new named-paper entry point), with re-angle discipline: the article links to the harness definition, the review-scaling argument and the trust-boundary argument rather than restating them. Queued PRs checked (`gh pr list --label scheduled-publish`): #362 Decision Engineering flagship, #361 OpenSpec, #358 low-code, #357 SAP, #356 vendor risk, #355 governance vendor, #347 IBM CAIO, #343 IEC 62304, #341 fitness functions; none covers AI code review harnesses. The article links the live `/concepts/decision-engineering/` page, not #362. Overlap with other briefs in this batch: not visible to this drafter; orchestrator to compare. |
| Cross-links | Out: `/insights/what-is-harness-engineering/`, `/insights/ai-code-review-does-not-scale-linearly/`, `/insights/claude-code-review-trusted-decision-boundary/`, `/concepts/decision-engineering/`, `/setup/ci/`. Reciprocal suggestions in `meta.json`: the same three insights. |

## Draft quality gate (filled at build time)

| Check | Result |
|---|---|
| stop-slop score (/50, pass >= 35) | 37/50 after audit round 1 (directness 8, rhythm 7, trust 8, authenticity 7, density 7; unchanged from round 0). One revision pass: removed "the part engineering leaders should read", "Read the recall row before you read the headline", "That is the trade", "Look at where the determinism sits", "That is a sound design", "That has real value", and a "different property ... the difference matters" contrast; replaced an unsupported sentence characterising older site articles as treating AI review cost as fixed. |
| `lint_prose.py` | errors: 0; warnings: 3, justified. 1,805 words, avg 13.5 words/sentence, 1% over 30, Flesch 63 (after audit round 1). (0) `GPT` not expanded: part of the model name GPT-5.5, a product name. (1) `AACR` not expanded: it is the benchmark's proper name; neither the OpenCodeReview paper nor the AACR-Bench arXiv title gives an expansion, so none is invented. (2) `SEM` not expanded: the text reads "semantic F1 (SEM-F1)"; the linter's pattern does not recognise a hyphenated acronym in parentheses. |
| Cold read: thesis as restated | "With the model held fixed, the harness changes AI review cost and precision a great deal, but with lower recall and a model-judged verdict, so decisions that must hold need deterministic required CI checks." Matches. COLDREAD: PASS. |
| Cold read: unclear terms, and how resolved | Mneme used before being introduced: now defined in place ("the open-source decision-checking tool described in the next section"). Decision Engineering closing sentence made concrete (harness = which files it sees, which tools it calls; decisions illustrated with the shared-client example), and the point now comes before the disambiguation. "Deterministic dispatch, probabilistic verdict" sentence unpacked into two plain sentences. AACR-Bench, sub-agent and model names left as is (reader judged them harmless). Defined at first use in the draft: PR, LLM, harness, AACR-Bench, precision, recall, SEM-F1, ADR, CI, required check, memory file, Decision Engineering (with disambiguation). |

Audit round 1 (fresh Opus, VERDICT: FIX; 0 Mneme claims flagged): B1 removed "Alibaba" from "tens of thousands of developers" (README does not say Alibaba developers); B2 corrected backend counts (OpenCodeReview six, Claude Code five, all but GPT-5.5, Codex GPT-5.5 only; Table 3 shows five Claude Code rows despite Sec 4.1.2 saying six); S1 cut "one of the few published comparisons"; S2 scoped "smaller but consistent" to the four other Claude Code pairings (vs Codex it is 2.5x); S3 noted 17.90% is OCR's score on both DeepSeek-V4-Pro and Claude Opus 4.8; S4 FAQ (body and faq.json) now "headline figure of up to 2.17 times"; S5 added that an exact-text rule does not catch `from requests import get` without a second rule. Optional lede fix taken in meta.json ("Alibaba-led researchers ran the same models through their own review harness and through Claude Code"). Cold-read fixes as in the table above. Re-audit by a fresh agent pending.

Audit round 2 (fresh Opus, `audit-final.md`, VERDICT: FIX; 0 blockers, 3 should-fix, all applied verbatim): F1 cut the Lorien Pratt attribution (not on the vetted concept page, unverified link to the term); F2 qualified "each changed file gets its own sub-agent" (the paper filters binary, generated and oversized files first); F3 disambiguated "best configuration matched one in five" (top-scoring config 20.00% recall; highest-recall config 28.90%). Note for the orchestrator: PUBLISHING.md's 2026-11-26 amendment says disambiguation should name decision intelligence via "Gartner's research and the literature associated with Lorien Pratt"; F1 removes Pratt, so confirm which rule wins. Lint after round 2: 0 errors, 3 justified warnings (GPT, AACR, SEM).

## Agreed scope

Thesis: Alibaba's same-model benchmark shows that harness design changes AI code review cost and precision a long way (up to 2.17x SEM-F1, 5-15x fewer tokens versus Claude Code), at lower recall. OpenCodeReview makes dispatch deterministic (which files, which criteria); the verdict stays a model judgment. A decision that must hold on every change belongs in a deterministic required check, not only in a review rule. Complementary to AI review, educational rather than promotional, no claim that Alibaba validates Mneme.

Audience: engineering leaders choosing or tuning AI code review.

Structure (follows the chat's six-part outline): what Alibaba published; same model, different harness (Table 3, Opus 4.6 row); the recall tradeoff and benchmark limits; what the harness makes deterministic; a hypothetical functionally correct change that breaks an architecture decision; where Mneme fits; what to measure.

Title: the chat's "OpenCodeReview: Why the AI Code Review Harness Matters", kept verbatim (entity first, 54 chars).

Figure handling per step B: the chat card's "14.7x lower token usage" is a derived ratio for Claude Opus 4.6 only and is not used; the article uses the paper's own "5 to 15 times fewer tokens" and the raw per-PR figures (385K vs 5,664K). "2.17x" is presented as the paper's "up to" best case and as SEM-F1, not plain F1. Recall (20.00% vs 28.90%) is shown in the table and discussed in its own section.

Other follow-ups from the chat are tracked privately and are not recorded in this public repository.

## Key facts, figures, sources

All checked 2026-12-07 against `sources/ocr-paper.pdf` text (arXiv 2608.09290v2) and the GitHub README fetched by step B. Table 3 is a text table (not a chart), so text extraction is reliable; the claim auditor may still render p.8 (zero-based page 8) to confirm.

| Claim | Source URL | Verified? |
|---|---|---|
| Title "OpenCodeReview: Determinism over Non-Determinism for Cost-Effective Agent-Based Code Review"; authors from Alibaba Group, Nanjing University, Peking University; v1 10 Aug 2026, v2 11 Aug 2026 | https://arxiv.org/abs/2608.09290 | verified (title page, author affiliations, arXiv stamp "v2 [cs.SE] 11 Aug 2026") |
| Open-sourced at github.com/alibaba/open-code-review; CLI; Apache 2.0 | https://github.com/alibaba/open-code-review | verified (README "an AI-powered code review CLI tool"; license Apache-2.0) |
| "Over the past two years, it has served tens of thousands of developers" (attributed to the project's GitHub page; not "Alibaba developers") | https://github.com/alibaba/open-code-review | verified (README) |
| README says its recall is lower than general-purpose agents | https://github.com/alibaba/open-code-review | verified (README "its Recall is lower than general-purpose agents") |
| Systems compared: OpenCodeReview v1.3.1, Claude Code v2.1.169 `/code-review`, Codex v0.140.0 `/review`; OCR six backends, Claude Code five (all but GPT-5.5), Codex GPT-5.5 only; same LLM configuration | arXiv 2608.09290 | verified (Sec 4.1.2; Table 3 lists five Claude Code rows, while Sec 4.1.2 text says "six models, excluding GPT-5.5"; the article follows the table) |
| AACR-Bench: 200 real PRs, 50 open-source repositories, 10 languages, 1,505 review comments, three rounds of cross-validation by over 80 senior engineers | arXiv 2608.09290 | verified (Sec 4.1.1; abstract) |
| LLM judge decides semantic match at same location; precision, recall, SEM-F1 (harmonic mean) definitions; judge Qwen3-235B-A22B-Instruct, run five times, mean reported | arXiv 2608.09290 | verified (Sec 4.1.1 p.7; Sec 6 internal validity) |
| Claude Opus 4.6 row: OCR SEM-F1 25.10%, precision 33.90% (301/889), recall 20.00% (301/1505), 385K tokens, 1m23s; Claude Code 11.57%, 7.23% (435/5980), 28.90% (435/1505), 5,664K, 13m06s | arXiv 2608.09290 | verified (Table 3, p.8). Paper labels the model "Claude-4.6-Opus"; the article writes "Claude Opus 4.6". |
| "up to 2.17x higher SEM-F1" | arXiv 2608.09290 | verified (abstract; Sec 4.2; Sec 7) |
| OCR highest SEM-F1 on all six backends; weakest OCR 17.90% (Deepseek-V4-Pro) beats strongest Claude Code 14.13% (Claude-4.8-Opus) | arXiv 2608.09290 | verified (Sec 4.2; Table 3) |
| "5-15x fewer tokens than Claude Code while achieving 1.3-2.2x higher SEM-F1" | arXiv 2608.09290 | verified (Sec 4.3) |
| Derived: Claude Code matched 134 more issues (435-301); about 30 vs about 4 comments per PR (5,980/200, 889/200); about 1 in 3 vs 1 in 14 comments matched | Table 3 | verified arithmetic. Note: Sec 4.2 text says Claude Code generated "4,580" comments, which conflicts with Table 3's 5,980 for Opus 4.6; the article uses the table only. |
| Hallucinated comments impose "a vetting cost" | arXiv 2608.09290 | verified (Introduction, third challenge) |
| AACR-Bench author list includes five of the OCR paper's authors (Lei Zhang, Zhengqi Zhuang, Guoping Rong, Zhengfeng Li, Boge Wang) | arXiv 2608.09290 reference [30] (arXiv 2601.19494) | verified against the reference entry in the OCR paper |
| Construct validity: a useful comment not in ground truth counts as a false positive; actionability, clarity and severity not measured | arXiv 2608.09290 | verified (Sec 6) |
| Rule-Guided Dispatch: rule = natural-language checklist for a class of files, glob path patterns; four tiers (ad-hoc, project-level in repo, user-global, built-in) in priority order; quote "the same PR always yields the same file and criterion assignment" | arXiv 2608.09290 | verified (Sec 1 contribution (1); Sec 3.2.1-3.2.2; Table 1) |
| Grounded File Review: one SubAgent per file in parallel; six tools with bounded output; file_read max 500 lines per call | arXiv 2608.09290 | verified (Fig. 2 caption; Table 2) |
| Independent Reflection: same LLM, sees only the diff, removes comments directly contradicted by the diff, filter only, fails open (keeps all comments) if response cannot be parsed | arXiv 2608.09290 | verified (Sec 3.4.1-3.4.3; Sec 5 (2)) |
| The paper does not measure detection of violations of a team's own decisions | arXiv 2608.09290 | verified by reading Sec 4-6: metrics are matches against AACR-Bench ground truth only |
| Decision Engineering definition, peer framing, disambiguation (decision intelligence: Gartner, Lorien Pratt; Gonchar's Manning book) | `/concepts/decision-engineering/`; PUBLISHING.md 2026-11-26 amendment | verified (repo) |

Cut or not used: "14.7x lower token usage" (derived, Opus 4.6 only); "93.2% lower tokens" and "89.4% shorter review" (derived; raw figures used instead); GitHub star and fork counts (volatile, not needed); MCP and JSON output (not needed); the chat's strategic scores and competitive assessments (opinion, private); the Reddit discussion mentioned in the chat (no URL, not needed).

## Mneme claims and maturity

Checked against `/setup/ci/` ("Tested with mneme-hq 0.11.0"), `scripts/core_version.json` (0.11.0), and the verified claim set in `2026-11-23-claude-ship.md`.

| Claim | Class |
|---|---|
| Mneme is an open-source tool that enforces a team's architecture decisions on code changes, once each decision is written as a rule | SHIPPED |
| Compiles ADRs into one file in the repository, `.mneme/project_memory.json`, the memory file | SHIPPED |
| Enforces only decisions with an active machine-checkable rule; a decision without one blocks nothing | SHIPPED |
| Example rule type: exact text that must not appear, optionally limited to paths (FORBID_LITERAL with optional path selector) | SHIPPED |
| CI job runs `mneme check` on every text file a PR adds or modifies, fails the PR on a broken active rule; verdict names the decision | SHIPPED |
| Blocks a merge only where made a required check | SHIPPED (GitHub behaviour, stated on /setup/ci/) |
| Hypothetical: a rule forbidding `import requests` under `services/` fails that PR on every run, whoever wrote it | SHIPPED behaviour, scenario labelled hypothetical |
| Mneme does not look for bugs or judge code quality; enforces encoded rules, not whole-system architectural conformance | SHIPPED (stated limitation) |
| Mneme has not been run alongside OpenCodeReview; no integration exists; running both is configuration, not a tested combination | statement of fact (no interoperability claim) |
| Decision Engineering named as a discipline (peer of prompt, context, harness engineering); Mneme not claimed to be it | CONCEPTUAL |

Not claimed anywhere: an OpenCodeReview integration or plan for one, Mneme supplying context to a reviewer, measured results, MCP server, Decision Index, the effective-decision resolver.

## Positioning constraints

Educational, not promotional. Alibaba's results are not presented as validating Mneme. Complementary to AI review: review finds unlisted problems; deterministic checks hold listed decisions. No competitive claims about any review vendor. Decision Engineering used per the 2026-11-26 terminology amendment (full form with scope qualifier at first use, disambiguation, peer framing, link to the concept page).

## Non-insight site edits requested

Recorded as separate follow-ups, not made in this build. Each needs its own PR and its own claim audit and comprehension filter:

1. `/concepts/decision-engineering/`: add OpenCodeReview as external evidence for harness engineering and explain its relation to Decision Engineering (without implying Alibaba validates Mneme).
2. `/insights/review-is-not-governance/`: sharpen the distinction between review, enforcement and decision authority.
3. `/insights/why-code-review-cannot-scale-with-ai-output/`: qualify assumptions about review cost in light of specialised harnesses.
4. `/insights/ai-code-review-does-not-scale-linearly/`: add the evidence that AI review efficiency depends on harness design (and, per this drafter, note its meta description uses "bottleneck" if the page is substantially edited).
5. `/concepts/deterministic-enforcement/`: distinguish deterministic review orchestration from deterministic verification.
6. `/concepts/agent-verification/`: clarify that LLM reflection is not independent proof of conformance.
7. `/compare/coderabbit/`: add supporting links only; no speculative competitive claims.

Conditional content (only after a working integration or published experiment): an integration guide, a comparative benchmark article, an Open Architecture profile, a tutorial. Other follow-ups from the chat are tracked privately.

## Open questions

- Batch overlap with other briefs drafted 2026-12-07 is for the orchestrator to check.
- The `ai-code-review-does-not-scale-linearly` reciprocal link adds a card/desc to a page that predates `lint_prose.py`; registration only, so the content gates do not apply to that host.
