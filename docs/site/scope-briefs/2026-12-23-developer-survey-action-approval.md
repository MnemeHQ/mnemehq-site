# Scope brief: From Delegation to Action Approval (developer survey)

Status: **built, planned for 2026-12-25** (PR #503; not published until it is labelled and merged)

| Field | Value |
|---|---|
| ChatGPT chat | `Post-Article scope governance` |
| Created / last updated (UTC) | read 2026-12-23; exact dates to be recorded at close-out |
| Shape | 2 user turns, capture check passed. The second turn moved the scope from a category essay toward search intent. The owner then set the title, date and angle (2026-12-23), which replace both chat versions. |
| Repo check | No page cites arXiv 2611.10058, its authors or its figures. Nearest pages are listed under Cannibalisation. |

## Build card

| Field | Value |
|---|---|
| Kind | insight |
| Title | From Delegation to Action Approval: What 203 Developers Reveal About Supervising AI Coding Agents |
| Slug | `developers-supervising-ai-coding-agents-action-approval` |
| Meta description (152 chars) | A survey of 203 developers finds 61% of careful code reviewers still often approve some AI agent actions without close review. What teams should decide. |
| Lede | In a survey of 203 developers who use AI coding agents, many who review the code carefully still often approve some of the agent's actions without looking closely. Some of those actions never show up in the code. Teams need to decide in advance which ones an agent may take, and how anyone would know. |
| Publish date | 2026-12-25 |
| Report-anchored (ADR-015) | yes: entity = "From Delegation to Action Approval" |
| Topic hub | ai-coding-agents |
| Content type (`--type`) | Research (the primary object is an academic preprint) |
| Read time | 6 min read |
| About terms | AI coding agent supervision, action approval, AI coding agent permissions, code review |
| OG headline | From Delegation to Action Approval (5 words) |
| og_alt | From Delegation to Action Approval: what a survey of 203 developers shows about supervising AI coding agents |
| Editorial gate | pass: named-source entry point (no page covers this paper) and a distinct query (approving and supervising agent actions) |
| Five questions | Changed: a survey of 203 agent users measured code review and action approval in the same people. Matters: 61% of careful code reviewers still often approve some action type without close review. Breaks: a pull request cannot show a secret that was read or data that was sent. Do: agree limits as a team, block what cannot be undone, log what the diff misses, keep prompts for the few that remain. Governance: limits set in advance do not depend on one person's attention at a prompt; Mneme covers only the recorded architecture decisions in code changes. |
| Cannibalisation | Verdict: **clear**. See below. |
| Cross-links | Body: `ai-coding-agent-guardrails`, `what-ai-coding-agents-really-cost`, `pre-action-enforcement-agent-governance`, `/setup/ci/`, `/setup/claude-code/`. Related panel: `/concepts/runtime-governance/`, `/concepts/reliable-delegation/`, `/concepts/execution-surfaces/`. |

Reciprocal links (manifest `reciprocal`):

| Host | Description |
|---|---|
| `pre-action-enforcement-agent-governance` | A survey of 203 developers on how closely they check agent actions before approving them. |
| `ai-coding-agent-guardrails` | Survey evidence that careful code review does not always carry over to agent action approval. |
| `cursor-developer-habits-report-governance-infrastructure` | What developers say about reviewing agent code and approving agent actions. |

### Cannibalisation detail

`find_overlap.py "<title>" --keywords "ai coding agent approval,supervising ai coding agents,ai coding agent permissions,action approval"`. The high scores come from the shared words "AI coding agents" and "reveal", not from the topic. A `git grep` for `2611.10058`, "action approval", "approval fatigue", "without close review", "203 developers" and "permission prompt" found one page: `claude-code-self-hosted-environments-architectural-governance`, which cites an Anthropic figure on permission prompts.

| Score | Page | Why it does not compete |
|---|---|---|
| 66.0 | `what-anthropic-model-hardware-standard-reveals-about-ai-agent-guardrails` | lab hardware limits |
| 56.8 | `palantir-agentic-governance-engineering-governance` | a vendor paper; agent and engineering governance as two planes |
| 56.4 | `loop-engineering-ai-coding-agents` | agent loops |
| 54.0 | `ai-coding-agent-guardrails` | taxonomy of controls; linked, not repeated |
| 54.0 | `ai-coding-agents-financial-services-audit-trail`, `ai-coding-agents-life-sciences-governance`, `post-quantum-cryptography-migration-ai-coding-agents` | industry or migration subjects |
| 53.4 | `cursor-developer-habits-report-governance-infrastructure` | Cursor usage data on diff acceptance, not action approval; reciprocal host |
| 51.9 | `ai-coding-agent-verification-tax` | time cost of checking output |
| 51.6 | `what-ai-coding-agents-really-cost` | cost lines; linked |
| 51.3 | `/concepts/reliable-delegation/` | definition page; related panel |
| 40 to 52 | 14 further pages (Conway's Law, Brooks's Law, agent architecture, ADR use, smart routing, OpenSpec, IEC 62304 and others) | checked by description and headings; none covers approvals or permissions |
| 37.6 | `pre-action-enforcement-agent-governance` | closest in substance: where a technical check can act. This article is about what people do at the prompt; linked |
| 30.5 | `ai-time-savings-senior-engineer-workload` | review load moving to senior engineers |
| 7.3 | `hidden-cost-ai-generated-rework` | costing rework |

## Draft quality gate

| Check | Result |
|---|---|
| stop-slop score (/50, pass >= 35) | 36/50 on the final text (directness 8, rhythm 7, trust 7, authenticity 7, density 7) |
| `lint_prose.py` | 0 errors on the built page; 1 warning, justified (CLI appears only in the product name Codex CLI and an install line) |
| Voice table check | One contrast kept because it is the paper's own finding (reviewing code, approving actions). H2s are plain labels. |
| Cold read: thesis as restated | PASS (second read): careful code review does not mean careful approval of agent actions, so teams must decide limits in advance |
| Cold read: unclear terms, and how resolved | none left undefined |
| Claim audit | PASS after two full rounds and a final check of the changed sentences |

## Agreed scope

Thesis: developers who review an agent's code carefully do not necessarily check its actions carefully, and some actions leave no trace in the diff, so teams should decide in advance which actions are blocked, logged or easy to undo, and not rely on attention at each prompt.

Audience: engineering leaders. Vendor-neutral argument, with Mneme confined to one short closing section.

Left out from the chat: the "engineering decision governance" category argument, the architecture diagram, and any hypothesis about Mneme lowering supervision cost. Other follow-ups are tracked privately.

## Key facts, figures, sources

Source for every row: https://arxiv.org/abs/2611.10058 (v1, preprint, 6 November 2026; the abstract page was opened live on 2026-12-23 and lists v1 only). All rows checked against the PDF text; Figures 3 and 4 were read from rendered pages.

| Claim | PDF page | Verified? |
|---|---|---|
| Exploratory survey; 203 respondents, all current agent users; fielded August and September 2026; not a representative sample | 6, 7, 19 | verified |
| 105 of 202 (52%) carefully review most or all generated code | 11 | verified |
| 64 of 105 (61%) careful reviewers often approve at least one of seven action types without close review; 65 of 97 (67%) of others; p = .383 | 11 | verified |
| 103 of 147 (70%) aware of an incident or concerning practice against 20 of 46 (43%) reporting none; association held after adjusting for frequency and length of use and recruitment channel | 12 | verified |
| Shares by action type: 36% of 199, 29% of 198, 27% of 193, 26% of 196, 22% of 187, 21% of 194, 21% of 198 ("Often" plus "Very often") | 12, Figure 3 | verified on rendered page |
| 41 of 203 (20%) log or audit agent actions | 11 | verified |
| Approving without close review can be reasonable; allowlists not asked about | 18 | verified |
| 83% reduced workload; 72% more enjoyable coding (the paper gives no denominator for these two) | 13 | verified |
| Respondents who inspect diffs approved four action types without close review less often | 11; explanation offered on 16 | verified |
| 128 of 203 (63%) rated at least five of ten supervision activities very or extremely demanding | 13 | verified |
| Approval requests and other interruptions: 51% of 200 very or extremely demanding | 13, Figure 4; full wording on 14 | verified on rendered page |
| 175 coded answers on autonomy: reliable 115 (66%); at least one of bounded, observable, reversible 104 (59%) | 14; Table 1, 15 | verified |
| Quote, 12 words, participant P149: "decide exactly what the agent can access, modify, delete, or deploy" | Table 1, 15 | verified verbatim |
| Autonomy varied far more between developers than between activities (27.6% against 2.1% of variance; 70.3% unexplained; figures not printed in the article) | 9 | verified |
| Team agreement on permissions and counting supervision as work are the authors' recommendations | 17 | verified |
| Number of prompts and closeness of review is an open hypothesis (H3); "approval fatigue" does not appear in the paper; it cites earlier work on repeated warnings | 17; 3, 16; full-text search | verified |

Our own reading, labelled as such in the article: the "What the diff shows afterwards" column, and sorting actions by whether they can be undone. The paper suggests matching permissions to risk (page 17, D2) but tested none of its suggestions.

## Mneme claims and maturity

Checked against the docs for mneme-hq 0.12.1 (`scripts/core_version.json`).

| Claim | Class | Support |
|---|---|---|
| Open-source tool that checks code changes against recorded architecture decisions | SHIPPED | `site/docs/how-enforcement-works/index.html` |
| Checks a decision once it has an active rule | SHIPPED | `site/setup/claude-code/index.html` |
| In CI, checks the text files a pull request adds or modifies; as a required check, a violation stops the merge | SHIPPED | `site/setup/ci/index.html` |
| Claude Code plugin refuses a file edit that breaks an active rule before the file changes | SHIPPED (strict mode, the default) | `site/setup/claude-code/index.html` |
| If the check can't run, the edit goes through by default | SHIPPED (limit) | `site/setup/claude-code/index.html` |
| In Claude Code and Codex CLI, checks the files shell commands change, mostly at the end of the turn; with other agents, usually only CI sees those changes | SHIPPED (limit) | `site/integrations/index.html`, `site/setup/claude-code/index.html` |
| Does not decide whether an agent may run a command, read a file or reach the network, and does not log agent actions | SHIPPED (limit) | `site/concepts/runtime-governance/index.html`; no such feature in `site/docs/` |
| Architecture Audit finds recorded decisions and shows which are protected | SHIPPED | `site/audit/index.html`; same wording as the live `organizing-intelligence-coordination-authority` page |

Not claimed: any effect on approval effort, supervision cost or approval quality. No PLANNED or CONCEPTUAL claims.

## Positioning constraints

- Never shorten the 61% to "61% of developers".
- Associations only; no causal wording.
- Do not credit "approval fatigue" to the paper.
- One direct quote from the paper in the whole article, already used.

## Non-insight site edits requested

None.

## Open questions

None that block the build.
