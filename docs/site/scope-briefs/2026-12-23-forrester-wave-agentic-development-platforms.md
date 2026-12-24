# Scope brief: Forrester Wave, Agentic Development Platforms

Status: **built, planned for 2026-12-24** (PR #502; not published until it is labelled and merged)

| Field | Value |
|---|---|
| ChatGPT chat | `Post-he Forrester Wave™: Agentic Development Platforms, Q4 2026,` |
| Created / last updated (UTC) | read 2026-12-23; exact dates to be recorded at close-out |
| Shape | 2 user and 2 assistant turns, capture check passed. The chat scoped an 11-vendor market analysis. Owner decision 2026-12-23 replaced it with a buyer's guide built on the lead analyst's public post. |
| Repo check | No page covers this report (`git grep -n -i -E "forrester\|lo giudice\|agentic development platform\|spacexsi" -- site`). The only Forrester mentions are unrelated: a citation on `/use-cases/data-platform-governance/` and one line in `kodekloud-definitive-guide-ai-for-devops`. |

## Build card

| Field | Value |
|---|---|
| Kind | insight |
| Title | The Forrester Wave: Agentic Development Platforms, Q4 2026, and Why the Harness Matters |
| Slug | `forrester-wave-agentic-development-platforms-2026` |
| Meta description (160 chars) | The Forrester Wave on agentic development platforms evaluates 11 vendors on the harness, not just the model. What to ask vendors, and what to test on your code. |
| Lede | Forrester's new Wave evaluates 11 vendors of agentic development platforms. Its lead analyst says it focused on the harness, the software around the coding model. We have not read the paid report. This guide uses his public post to set out what to ask a platform vendor, and what to test before you buy. |
| Report-anchored (ADR-015) | yes: entity = "The Forrester Wave: Agentic Development Platforms, Q4 2026" (trademark sign omitted in title fields, shown at first body mention) |
| Topic hub | ai-coding-agents |
| Content type (`--type`) | Guide. The article's primary object is the buyer's task of evaluating a platform. "Report Response" was rejected because we have not read the report. |
| Read time | 7 min read |
| Publish date | 2026-12-24 |
| OG headline | Forrester Wave: judge platforms by the harness (7 words) |
| og_alt | The Forrester Wave: Agentic Development Platforms, Q4 2026: judge platforms by the harness around the model |
| Editorial gate | pass: named-source entry point (no existing page on this report or on choosing an agentic development platform) |
| Five questions | Changed: Forrester published a Wave on agentic development platforms that focuses on the harness. Matters: platforms on the same model can behave differently, so a model comparison does not settle a purchase. Breaks: a change can pass its tests and still break a recorded architecture decision. Do: ask for specific evidence, then run closed tickets from your own repositories and compare cost per accepted change. Governance: keep decisions in the repository, and put those that must hold in a required check. |
| Cannibalisation | `find_overlap.py` with the final title and keywords "forrester wave,agentic development platforms,agentic development platform": 65.6 `/concepts/agentic-development/`; 64.7 `dora-metrics-insufficient-for-agentic-development`; 63.8 `opencodereview-ai-code-review-harness`; next 39.3. The three above 40 were read. The concept page defines the paradigm; the DORA essay argues for governance metrics; the OpenCodeReview article reports one code review benchmark. None helps a buyer evaluate platforms. `microsoft-agent-platform-governance-layer` (34.3) covers one vendor's control plane. `what-ai-coding-agents-really-cost` owns cost per accepted change, so this article links to it and does not restate its formula. **Verdict: clear.** |
| Cross-links out | `/insights/what-is-harness-engineering/`, `/insights/opencodereview-ai-code-review-harness/`, `/insights/what-ai-coding-agents-really-cost/`, `/setup/ci/`, `/audit/` |

Reciprocal links:

| Host | Description |
|---|---|
| `microsoft-agent-platform-governance-layer` | What to ask an agentic development platform vendor, and what to test on your own code. |
| `what-is-harness-engineering` | A buyer's guide to judging a platform by its harness, starting from Forrester's evaluation. |
| `models-are-temporary-architectural-intent-is-not` | A trial plan for comparing agent platforms, including whether they keep to your architecture decisions. |

## Draft quality gate

| Check | Result |
|---|---|
| stop-slop score (/50, pass >= 35) | 38/50 on the final text (directness 8, rhythm 7, trust 8, authenticity 7, density 8) |
| `lint_prose.py` | 0 errors on the built page; 1 warning, justified (IBM is a company name) |
| Cold read: thesis as restated | PASS (second read): judge the harness, not only the model, and confirm it by testing on your own code |
| Cold read: unclear terms, and how resolved | none left undefined; harness, Forrester Wave, skill, replica, ADR and CI are defined at first use |
| Claim audit | PASS after two full rounds and a final check of the changed sentences |

## Agreed scope

Thesis: buy an agentic development platform on its harness, and prove it on your own code, including whether it keeps to your architecture decisions.

Audience: engineering leaders choosing a platform.

Structure: what the Wave evaluates; what a harness does; questions for vendors with evidence to request; a trial plan; where architecture decisions fit; where Mneme fits; how to use the Wave in the decision; FAQ.

## Key facts, figures, sources

Checked 2026-12-23 against saved copies of the public pages. The two Forrester URLs also returned 200 that day.

| Claim | Source URL | Verified? |
|---|---|---|
| Report title, publication date Dec 11, 2026, price $2,995 | https://www.forrester.com/report/the-forrester-wave-tm-agentic-development-platforms-q4-2026/RES205604 | verified (public landing page) |
| Lead analyst Diego Lo Giudice; post dated Dec 14, 2026 | https://www.forrester.com/blogs/a-great-coding-model-doesnt-yet-make-a-great-agentic-development-platform/ | verified (byline; the landing page lists him first, with three contributors) |
| The 11 vendor names and their order | same post | verified (second paragraph) |
| The evaluation focuses on the harness, and not only on the model | same post | verified (second paragraph) |
| Quote, 9 words: "resist turning platform selection into a coding-model beauty contest" (the only Forrester quote; initial capital lowered) | same post | verified (section on evaluating the harness) |
| Themes raised: shared context, verification, human control, customer additions, architecture and standards compliance | same post | verified (paraphrased) |
| Category unfinished; a few leading clients add custom parts, including architecture guidance and policy checks; a buying consideration; do not rebuild everything | same post | verified (paraphrased) |
| An instruction file differs from governing organizational knowledge | same post | verified (paraphrased) |
| Buyers should require proof with their own repositories, acceptance criteria and quality checks, and look at rework, review effort, recovery and cost per accepted task | same post | verified (paraphrased and credited) |
| Forrester's post does not mention Mneme | same post | verified (full text searched) |
| Against one other tool on the same models, the Alibaba-led authors' own review harness used 5 to 15 times fewer tokens, found fewer known issues and scored higher on the study's main measure | https://arxiv.org/abs/2608.09290 | verified against the full paper (section 4, Table 3) |
| Cost comparison: (120 + 16 x 100) / 16 = 107.50; (60 + 18 x 100) / 12 = 155; 155 / 107.50 = 1.44 | none; labelled as invented in the text | arithmetic verified |

The vendor questions, the evidence column, the trial plan, the API example and the orders database example are ours. The text says so, or presents them as hypothetical.

Not used: any vendor's position, category, score or strengths; the Wave graphic; vendor announcements about the report; criteria counts.

## Mneme claims and maturity

Checked against mneme-hq 0.12.1 (`scripts/core_version.json`).

| Claim | Class | Support |
|---|---|---|
| Mneme is not an agentic development platform | statement of fact | `site/docs/how-enforcement-works/index.html` |
| Open-source tool that checks code changes against architecture decisions written as rules | SHIPPED | `site/docs/how-enforcement-works/index.html` |
| Rules are compiled from ADRs into a file in the repository | SHIPPED | `site/setup/ci/index.html` |
| A rule can forbid exact text in files under a path | SHIPPED | `site/docs/how-enforcement-works/index.html` (FORBID_LITERAL with path selectors) |
| Run in CI as a required check, it stops a pull request that adds the forbidden text from merging, whoever or whatever wrote it | SHIPPED | `site/setup/ci/index.html` |
| The result provides the decision behind the block | SHIPPED | `site/setup/ci/index.html` (verdict carries decision id and text) |
| Exact-text matching: a different variable name passes | SHIPPED (stated limit) | `site/docs/how-enforcement-works/index.html` |
| A decision without an active rule blocks nothing | SHIPPED (stated limit) | `site/setup/ci/index.html` |
| CTA band: install, add one decision, run one check; no signup, no telemetry, MIT licensed, five minutes | SHIPPED | standard site component, heading and first words adapted |
| Audit CTA: shows which recorded decisions a rule can protect today | SHIPPED | `site/setup/ci/index.html` (Audit description) |

No PLANNED or CONCEPTUAL claim is made.

## Positioning constraints

No implication that Forrester evaluated, mentioned or endorses Mneme or its category. The article discloses that we make Mneme and have an interest. No claim of integration with any listed vendor.

## Non-insight site edits requested

None.

## Open questions

- Report-anchored titles normally lead the meta description with the source and a figure; this one leads with the Wave and "11 vendors".
- If the report is read later, check the article against it and remove the "not read" statement.
