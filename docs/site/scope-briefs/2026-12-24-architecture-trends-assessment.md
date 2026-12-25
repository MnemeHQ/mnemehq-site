# Scope brief: Post-Architecture Trends Assessment

Status: **built** (PR #520, merged 2026-12-25)

| Field | Value |
|---|---|
| ChatGPT chat | `Post-Architecture Trends Assessment` |
| Created / last updated (UTC) | read in full 2026-12-25; ChatGPT shows Dec 24 in local time |
| Shape | 3 user turns, read in full; no "Show more" marker remained. Turn 2 sets the article scope. Turn 3 asks for the chat's figures to be included as editable charts. |
| Repo check | No existing page targets "software architecture trends". Supporting pages exist for harness engineering, Architecture as Code, software factories and spec-driven development. |

## Build card

| Field | Value |
|---|---|
| Kind | insight |
| Title | Software Architecture Trends 2027: How AI Agents Are Changing Software Architecture |
| Slug | `software-architecture-trends-2027` |
| Report-anchored (ADR-015) | no. The query leads; InfoQ's 2026 report is the main named source. |
| Topic hub | architectural-governance |
| Content type (`--type`) | Analysis (named external anchor, InfoQ's report, in the lede) |
| OG headline | Ten Software Architecture Trends for 2027 |
| Editorial gate | pass: distinct query, and supports cornerstones through internal links |
| Five questions | Changed: InfoQ's 2026 report puts agent topics at the front of architecture. Matters: agents act on what they can read. Breaks: recorded decisions do not affect a change. Do: the six priorities. Governance: check the decisions that matter most. |
| Cannibalisation | `find_overlap.py`: software-factory-governance-layer 87.7, setup/software-factory 77.0, what-is-harness-engineering 74.4, harness-engineering-verification-layer 67.1. All rank on supporting terms, none on the trends query. Verdict: **clear**; link to them. No overlap in intent with the Forrester Wave article (#502) or the developer survey article (#503). |
| Cross-links | what-is-harness-engineering, spec-driven-development-still-needs-governance, /concepts/architecture-as-code/, /concepts/engineering-decision-governance/ |

## Draft quality gate

| Check | Result |
|---|---|
| stop-slop score (/50, pass >= 35) | 40 |
| `lint_prose.py` | errors: 0; warnings: 0 |
| Cold read: thesis as restated | As AI agents write more code, architects must turn more of their decisions into forms software can read, and automatically check the most important ones. |
| Cold read: unclear terms, and how resolved | Adoption stages, decision authority, architectural drift and the Figure 3 stage names are now defined in the text. |
| Claim audit | Two full independent audits and one check of later edits. All findings fixed with the auditors' text. |

## Agreed scope

Answer the broad question first: ten trends, a summary table, what architects should do, then FAQ. Separate 2026 observations from 2027 opinion. Treat InfoQ's adoption stages as editorial judgment. Include established practices. Do not claim Mneme is the only product in this area. Introduce Mneme near the end. Three original figures: the changing role of architecture, the agentic delivery architecture, and the maturity comparison.

Changes from the chat: about 2,000 words instead of 2,500 to 3,200, because insight readers rarely finish long pages; one title in all fields, per house rules; keyword-volume data left out, because it is not about the reader's topic.

## Key facts, figures, sources

| Claim | Source URL | Verified? |
|---|---|---|
| Report date, adoption stages for each trend, ADRs and OpenTelemetry in late majority, modular monolith in early majority, Bryant's two kinds of harness parts, factory definition, sovereignty scope, duplicate-effect warning | https://www.infoq.com/articles/architecture-trends-2026/ | verified 2026-12-25, full text read |
| CALM is FINOS Graduated | https://github.com/finos/architecture-as-code (README badge) | verified 2026-12-25 |
| Morgan Stanley: over 110 APIs in production; deployment gates | https://www.infoq.com/presentations/mcp-calm-api-architecture/ (transcript) | verified 2026-12-25; company's own account |
| Undeclared database connections are not caught natively by CALM | https://www.infoq.com/articles/architecture-as-code-finos-calm/ (limitations section) | verified 2026-12-25 |
| Strands Factory: sandbox with narrower credentials, experimental, maintainer approves merges | strands-factory/README.md in strands-agents/devtools | verified 2026-12-25 |
| Does not prevent prompt injection; wake-ups replay stored person and role for up to 14 days without re-checking | strands-factory/docs/security.md, "Boundaries" | verified 2026-12-25 |
| Spec Kit process and per-project constitution | https://github.com/github/spec-kit (README) | verified 2026-12-25 |
| Spotify: evaluations not attached to merge builds, cost, nightly and on demand, judge detects and does not prevent | https://www.infoq.com/presentations/spotify-multi-agent-ai-architecture/ (transcript) | verified 2026-12-25 |
| Uber: over 800 MCP servers, over 5,000 tools, disabled by default, owner enables; quoted phrase | https://www.uber.com/blog/designing-mcp-gateway/ | verified 2026-12-25 |
| Brex: same logic on Temporal in production and in-process for evaluations | https://www.infoq.com/articles/ai-workflow-pattern/ | verified 2026-12-25 |

Dropped: CALM contributor counts and graduation month (not confirmed at source).

## Mneme claims and maturity

| Claim | Class |
|---|---|
| Checks code changes against decisions written as rules; a rule can forbid text in files under a path | SHIPPED |
| Runs in CI as a required check; the result provides the decision behind a block | SHIPPED |
| Exact text match; decisions without a rule are not checked | SHIPPED (limit) |
| Engineering decision governance as a stage of architecture | CONCEPTUAL |

## Positioning constraints

No claim that Mneme is alone in the category. The tenth trend is labelled as our addition, and InfoQ is not presented as endorsing it.

## Non-insight site edits requested

None.

## Open questions

None.
