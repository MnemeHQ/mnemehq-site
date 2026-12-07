# Scope brief: Post-Assess Migration Insights

Status: **update-instead (small), built as a dated update to the October article (#410)**; no new insight. Claim audit: PASS.

| Field | Value |
|---|---|
| ChatGPT chat | `Post-Assess Migration Insights` |
| Created / last updated (UTC) | 2026-11-27 / see transcript |
| Shape | multi-turn; final turn is an update proposal for the October article (new section, diagram, decision lifecycle table, metrics table, FAQ/SEO changes, use-case edit). Reddit comment draft is not article content. |
| Repo check | `behavioral-equivalence-architectural-compliance-migration` (2026-10-29, the target); `anthropic-rust-migration-ai-verification` (2026-12-01) already covers the Anthropic post in depth and links back to the October article |

## Build card

| Field | Value |
|---|---|
| Kind | insight update (existing page), spec in `update.md` |
| Title | unchanged: Behavioral Equivalence Is Not Architectural Compliance: Verifying an AI-Assisted Migration |
| Slug | `behavioral-equivalence-architectural-compliance-migration` (unchanged) |
| Report-anchored (ADR-015) | no |
| Topic hub | software-migrations-modernization (unchanged) |
| Content type | Perspective (unchanged) |
| OG headline | unchanged; no new card |
| Editorial gate | new evidence: passes only as a pointer. Every substantive element of the proposed update (one-week first version, 98% vs a quarter, 100+ weakened assertions, rejected workaround, memory loop, notes vs checks, lifecycle status, "track which decisions are enforced", FAQ topics) is already published in the December article. |
| Five questions | changed: a second large AI-led Rust migration reported the same behavioral-vs-design split; matters: confirms the October thesis with independent evidence; breaks: a fix that matches outputs can still violate the target design; do: see the December article; governance: unchanged October "Where Mneme fits" |
| Cannibalisation | `find_overlap.py "AI-Assisted Migration: Behavioral vs Architectural Compliance"` with Anthropic/verifier/memory keywords: 170.3 the October page itself, 75.8 `ai-assisted-software-migrations-architectural-drift`, 47.9 `codebase-memory-during-migrations`. The December article did not appear in the top 6 (index likely predates it); manual read confirms it serves the Anthropic query. Verdict: update the October page minimally; do not retitle it toward Anthropic. |
| Cross-links | October -> December (new in-body link; related panel already links it). December -> October already exists. |

## Draft quality gate

| Check | Result |
|---|---|
| stop-slop score (/50, pass >= 35) | 38 (manual: directness 8, rhythm 7, trust 8, authenticity 7, density 8) |
| `lint_prose.py update-fragment.html` | errors: 0; warnings: 0 (153 words, avg 15.3 words/sentence, Flesch 54) |
| Cold read: thesis as restated | Anthropic's migration hit both gaps: tests passing while production disagreed, and a matching fix that broke the planned design; details are in the December article. |
| Cold read: unclear terms | none new; "target design" is used in the October article's sense |

## Agreed scope

Chat's final proposal: extend the October article with Anthropic's evidence, a "When the verifier rewards the wrong solution" section, a governance-layer diagram, an agent-memory vs decision-governance table, six migration governance metrics, four FAQs, retitle/meta changes, and a migration use-case section. Reduced here to a dated two-paragraph section because the December article (published after the chat was created) already carries this analysis. Diagram, tables, metrics, FAQs and retitle are dropped as duplicative or unsourced; see `update.md` "Not changed".

## Key facts, figures, sources

| Claim | Source URL | Verified? |
|---|---|---|
| Anthropic published "Migrating our Messages API to Rust" on Nov 25, 2026 | https://www.anthropic.com/research/migrating-api-to-rust | yes (step B excerpt; December article) |
| Python to Rust; Claude wrote the first version of the core request path | same | yes, verbatim excerpt ("Claude wrote a first version of the API's core request path in about a week") |
| April: about 98% of tests passed, about a quarter of production inputs matched | same | yes, verbatim excerpt |
| Agent copied text the Rust API was meant to fetch from a service; outputs matched; engineer rejected as throwaway | same | yes: excerpt has the engineer's "throwaway code ... Abandon that PR"; copy-the-description detail and matching prompts per the audited December article |
| More than 100 weakened assertions found in audit | same | yes, verbatim excerpt |
| Three verification loops | same | per the audited December article (step B could not confirm from its excerpt; the new text only names them as December-article content) |
| GitHub 800,000-line port | existing October article | not touched |
| Reddit r/Backend thread | unreachable | dropped |

## Mneme claims and maturity

| Claim | Maturity |
|---|---|
| none added; October "Where Mneme fits" unchanged | n/a |

## Positioning constraints

No category or tagline change. Chat's commercial framing ("territory we want Mneme to own") stays out of the page.

## Non-insight site edits requested

The chat proposed a "Migration Decision Governance" section on the migration use case page (`/use-cases/ai-assisted-software-migrations/`) with audit and pilot CTAs. Not done here: separate page contract (publish-page skill), and the pilot CTA is commercial framing; other follow-ups tracked privately.

## Open questions

- Set `UPDATE_DATE` to the actual merge date.
- Orchestrator may prefer a plain drop: the related panel already links the December article. The update's value is an in-body, dated pointer plus an honest `dateModified`.
