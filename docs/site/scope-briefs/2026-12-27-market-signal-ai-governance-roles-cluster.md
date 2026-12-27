# Scope brief: Post-Market Signal Analysis

Status: **first batch approved 2026-12-27 and built, not merged or queued**. See "First batch result".

| Field | Value |
|---|---|
| ChatGPT chat | `Post-Market Signal Analysis` |
| Created / last updated (UTC) | 2026-12-27 / 2026-12-27 |
| Shape | 4 turns (2 user, 2 assistant). The first user turn is an image only. Read in full 2026-12-27: no "Show more" or ellipsis marker in the page text, first and last turns both present. The second assistant turn replaces the first turn's list of six article ideas with the seven pages below. |
| Repo check | Checked against `origin/main` at `975830e73`. No page mentions Randstad, Draup or IAPP, and none of the pages read carries hiring data or a table of who does what. Five of the seven proposals already have a page. |

## Cluster summary

**Thesis.** Employers are hiring for AI agent orchestration and for AI governance at the same time. An engineering team using coding agents has to split the governance work: people decide, own and waive; checks apply the decisions that a program can test.

**Reader.** CTOs, VPs of engineering, architects and platform leads.

**Hub.** The existing `/insights/ai-agent-governance-two-markets/`. It already defines AI agent governance, carries the query in its title, and is linked from the related pages. No new hub page.

**What the evidence does not show.** Job postings do not show demand for Mneme, and no page in this cluster may say or imply that they do.

| # | Page proposed in the chat | Target query | Reader | Page type | Job in the cluster | Verdict |
|---|---|---|---|---|---|---|
| 1 | The AI Governance Talent Gap | Randstad tech talent report 2026 | CTO, VP Engineering | Insight, Report Response | Entry point from a named report | **Build**, retitled |
| 2 | AI Agent Governance: A Practical Framework | ai agent governance | Architect, platform lead | Insight (hub) | Define the topic, link to the rest | **Update** `/insights/ai-agent-governance-two-markets/` |
| 3 | AI Governance Roles and Responsibilities | ai governance roles | VP Engineering, architect | Insight, Guide | Say who owns what | **Build**, narrowed to teams using coding agents |
| 4 | AI Agent Orchestration vs Governance | ai agent orchestration vs governance | Architect | Insight | Separate two jobs that get confused | **Update** `/insights/ai-agent-orchestration-is-not-governance/` |
| 5 | AI Governance in Banking | ai governance in banking | Bank engineering lead | Insight | Industry case | **Merge** into `/insights/ai-coding-agents-financial-services-audit-trail/`, which needs a correction first |
| 6 | AI Coding Agent Guardrails | ai coding agent guardrails | Engineering lead | Insight | Implementation | **Update**, one short section and a link only |
| 7 | Open Source AI Code Governance Tools | ai code governance tools | Platform lead | Landing page | Tool choice | **Update** `/open-source-ai-coding-agent-governance/` |

## Recommended order

**First batch (three pieces of work):**

1. **Correct the financial services article (page 5).** It is live and presents SR 11-7 as current guidance. The Federal Reserve replaced SR 11-7 with SR 26-2 on 2026-04-17, and the new guidance leaves generative and agentic AI out of scope. The page's link to SR 11-7 returns 404. Normal PR, not queued.
2. **Randstad report response (page 1).** The report is from 2026-10-29, so its search interest is likely to fade first.
3. **Roles and responsibilities (page 3).** The clearest gap on the site. Publish after page 1 so that each can link to the other.

**Second batch, after the first is live:** page 4, then page 2, then page 7. All are updates in normal PRs.

**Last:** page 6. It is the cluster's strongest page in search, so change it least.

## Build card: page 1

| Field | Value |
|---|---|
| Kind | insight |
| Title | Randstad Tech Talent Report 2026: Governance Skills Demand Outgrows Supply |
| Slug | `randstad-tech-talent-report-2026-governance-skills` |
| Report-anchored (ADR-015) | yes: entity = "Randstad Tech Talent Report 2026". The report's page is titled "Tech talent in transition: building the AI-ready workforce"; give that name in the first paragraph. |
| Topic hub | engineering-performance |
| Content type (`--type`) | Report Response |
| OG headline | Randstad 2026: Governance Demand Outgrows Supply |
| Editorial gate | pass: named-source entry point and new evidence. No page on the site covers hiring data. |
| Five questions | Changed: demand for risk governance skills grew 108% while supply grew 69%. Matters: teams adding agents compete for people who can oversee them. Breaks: oversight that depends on a few people reading every change. Do: decide which responsibilities need a person, and automate the checks that do not. Governance helps: recorded decisions with checks take repeat work off reviewers. |
| Cannibalisation | Chat title: agent-skills-vs-architectural-governance 49.2, anthropic-research-system-coordination-infrastructure 47.3, claude-code-skills-organizational-knowledge 44.0. Final title: ibm-2026-tech-leader-study-agent-governance 107.7, cursor-developer-habits-report-governance-infrastructure 73.8, agent-skills 49.2, claude-code-skills 48.6, stanford-ai-index-2026-engineering-governance 45.4. All read. The high scores come from "report", "2026" and "governance". Verdict: **clear**. |
| Cross-links | ibm-2026-caio-study-decision-rights, ibm-2026-tech-leader-study-agent-governance, page 3 |

Keep it to about 1,200 to 1,500 words, not the chat's 1,800 to 2,200, because insight readers rarely finish long pages. One chart: demand growth against supply growth. Leave the detailed role table to page 3.

## Build card: page 3

| Field | Value |
|---|---|
| Kind | insight |
| Title | AI Governance Roles and Responsibilities for Teams Using Coding Agents |
| Slug | `ai-governance-roles-responsibilities-coding-agents` |
| Report-anchored (ADR-015) | no |
| Topic hub | architectural-governance |
| Content type (`--type`) | Guide |
| OG headline | Who Owns AI Governance Decisions? |
| Editorial gate | pass: distinct query, and supports the hub |
| Five questions | Changed: agents now write and submit code, so approval duties land on roles that never held them. Matters: IBM's CAIO study found 61% say AI decision rights are clearly defined. Breaks: an exception is granted and no record shows who was allowed to grant it. Do: name one owner per duty. Governance helps: checks apply accepted decisions, and people keep the right to change them. |
| Cannibalisation | Chat title: agent-skills 57.8, gartner-ai-governance-engineering-governance 56.4, claude-code-skills 45.7, morph-reflexes 43.6, ai-agent-orchestration-is-not-governance 40.1. All read. Final title: nothing at 40 or above (top hit ai-coding-agents-life-sciences-governance 39.2). Closest in substance, both read: platform-engineering-enterprise-architecture-decisions (accept, revise and waive for one decision) and ibm-2026-caio-study-decision-rights. Verdict: **re-angle**. Those pages cover one decision or one executive role; this one maps every governance duty across the delivery lifecycle to a role. |
| Cross-links | platform-engineering-enterprise-architecture-decisions, ibm-2026-caio-study-decision-rights, what-is-the-ai-sdlc, page 1 |

The core is one responsibility table: duty, who is accountable, who does the work, what a check can do, what stays with a person. Answer the general question first (which AI governance roles exist, citing IAPP), then narrow to coding agents. Do not present "engineering governance engineer" as an established job title; the chat coined it. Searches for "ai governance roles" also come from job seekers, so expect some traffic that does not convert.

## Update cards

| Page | Change | Overlap evidence | Keep unchanged |
|---|---|---|---|
| 5. `ai-coding-agents-financial-services-audit-trail` | Replace the SR 11-7 section and its FAQ answer: say SR 26-2 replaced it, that agentic AI is out of scope, and that the comparison is the article's own. Recheck "Where Mneme Fits" (see the claims table). Optional: one paragraph on the Draup bank hiring data. | 99.8 for the banking title. Also read: decision-engineering-agentic-software-development 90.0, concepts/agentic-development 50.6, use-cases/financial-services-security-architecture 48.9, gartner 48.5, forrester-wave 47.3, dora-metrics 46.5, agentic-ai-governance-closer-to-execution 46.2, about 41.3, and ai-governance-for-regulated-industries. A new banking page would repeat this one. | URL, title |
| 4. `ai-agent-orchestration-is-not-governance` | Add what an agent orchestrator does (CNBC, Draup), a worked example with several coding agents, and links to pages 1 and 3. Widen the existing comparison table. | 79.5. Also read: two-markets 51.7, google-gemini-deep-research 50.6, microsoft-agentic-transformation-playbook 46.6. At about 700 words it has room. | URL, title |
| 2. `ai-agent-governance-two-markets` | Add a short framework: decision authority, which decisions apply, enforcement, verification, exceptions, evidence. Add a checklist and links to every page here. | Read: palantir 76.0, microsoft 73.7, what-is-the-ai-sdlc 53.9, two-markets 51.7, gartner 46.9, closer-to-execution 46.8, governance-control-plane 46.2, agent-formation 45.5, google-gemini 44.1, agentic-resource-discovery 43.9, orchestration 43.7, bcg-four-pillars 42.8. Two-markets already answers "What is AI agent governance?" in its opening and its FAQ. | URL; any title change needs its own decision |
| 7. `open-source-ai-coding-agent-governance` | Add an evaluation checklist: decision authority, where enforcement happens, agent independence, verification, deployment. Recheck every listed project, because the page was last reviewed 2026-08-30. | 121.0. No page read has a checklist for choosing a governance tool. The nearest is architectural-governance-across-heterogeneous-ai-coding-agents (four properties). `/use-cases/` also appears for this query, at a better position. | URL, neutral tone |
| 6. `ai-coding-agent-guardrails` | One short section on which decisions stay with people, linking to page 3. | 103.4. The other 22 pages at 40 or above were read; none is a reason for a new page. | URL, title, H1, first section |

## Internal links

| From | To |
|---|---|
| Page 1 (Randstad) | page 3, page 4, IBM CAIO study |
| Page 3 (roles) | page 1, hub, platform engineering article, AI SDLC article |
| Hub (page 2) | pages 1, 3, 4, 5, 6, 7 |
| Page 4 (orchestration) | hub, pages 1 and 3 |
| Page 5 (financial services) | page 3, financial services use case |
| Page 6 (guardrails) | page 3, hub |
| Page 7 (tools) | hub, page 6 |

## Search evidence

The chat's keyword volumes, difficulty scores and ad prices come from Semrush through ChatGPT. They are **unverified** and were not used to set the order. Search Console, last 90 days, data to 2026-12-25, average position:

| Query | Page | Impressions | Clicks | Position |
|---|---|---|---|---|
| ai coding agent guardrails | page 6 | 166 | 0 | 7.3 |
| coding agent guardrails | page 6 | 58 | 2 | 10.6 |
| ai code governance tools | `/use-cases/` | 15 | 0 | 25.3 |
| ai code governance tools | page 7 | 14 | 0 | 45.9 |
| agent orchestration governance | page 4 | 11 | 0 | 14.1 |

The numbers are small. They support improving pages that already rank over adding pages that compete with them.

No page had an impression for "ai agent governance", "ai agent orchestration" or "ai governance roles" in the last 180 days. The proposed hub is weak today: 46 impressions in 90 days at an average position of 32.6. It is the right page by topic, not yet by traffic. The financial services article had 3 impressions in 90 days, so its correction is about accuracy, not traffic.

## Key facts, figures, sources

Checked 2026-12-27.

| Claim | Source URL | Verified? |
|---|---|---|
| Demand for risk governance skills +108%, supply +69% | https://www.randstad.com/press/2026/randstad-tech-talent-report-2026/ | verified. These are growth rates. They do not measure a shortage or a number of open jobs. |
| Survey: 1,100 decision-makers, 100 in each of 11 markets, first half of August 2026. Secondary data: over 20 million postings, about 100 million profiles | same | verified |
| 86% of organizations growing tech headcount (global); 93% in the US | same, and https://www.randstadusa.com/about/press-room/press-releases/ai-adoption-employers-grow-tech-workforce/ | verified |
| 41% of US leaders rank system architecture and AI orchestration hardest to recruit | the US release above | verified, US only |
| AI agent skills demand +1,300% | https://www.randstad.com/tech-talent-report-2026/ | verified as printed; the page gives no period or region, so do not use it without one |
| The full Randstad report | behind a download form | not read. Page 1 says so and uses only the public releases and report page. |
| Job postings for orchestration and governance roles, 2022 to 2026 (500, 357, 732, 1.6K, 7,954; +391%) | a screenshot in the chat, credited to Randstad through CNBC | **unverified. Do not use.** Not on either Randstad page or in either release. |
| Draup: AI postings at banks +49% to 139,819; agent orchestration +1,721%; responsible AI +657%; AI governance +394%; risk management +359% | https://www.cnbc.com/2026/10/02/ai-redefining-wall-street-jobs.html | verified |
| The +1,721% runs from 108 mentions to 1,967 | https://www.beri.net/article/bank-ai-hiring-agent-orchestration-job-postings-draup-governance-skills-salaries-reskill | verified on a secondary source. Always give the base with the percentage. |
| "Agent orchestrator" is the fastest-growing cluster of agent skills in job posts, per Draup | https://www.cnbc.com/video/2026/11/26/ai-agent-orchestrators-are-in-high-demand-but-what-is-the-job.html | verified from the description; video not watched |
| State Street orchestration engineer posting | named in the chat, no link found | **unverified**, drop |
| IAPP AI Governance Skills Framework (2026-09-30): eight types of work (policy, governance, technical, product, ethics, risk, legal, assurance) | https://iapp.org/resources/article/ai-governance-skills-framework-professional-profiles | verified. Some content is for members only. The pages read do not mention coding agents. |
| SR 26-2 (2026-04-17) supersedes SR 11-7 | https://www.federalreserve.gov/supervisionreg/srletters/SR2602.htm | verified |
| Generative and agentic AI are not within the scope of the revised guidance | https://www.occ.gov/news-issuances/bulletins/2026/bulletin-2026-13.html | verified |
| NIST: AI RMF 1.0 (January 2023) is being updated. A 2.0 draft came out 2026-12-09, renamed the SI Risk Management Framework, with comments due 2027-02-08 | https://www.nist.gov/itl/ai-risk-management-framework | verified. The chat cites only the 2023 version. Name the version and say 2.0 is a draft. |

## Mneme claims and maturity

Classed from published pages, not from a new product test. Check each against the current release at build time.

| Claim | Class |
|---|---|
| Mneme keeps decisions in a versioned Decision Index in the repository | SHIPPED |
| A typed rule, such as exact text that must not appear in certain paths, is checked in CI and in supported agents' hooks | SHIPPED, exact-text limits apply |
| The output provides you with the decision behind a violation | SHIPPED |
| Agents can propose decisions but cannot accept them through the MCP server | SHIPPED |
| Mneme records who approved a decision | Not shipped; do not claim it. Use code-owner review. |
| Mneme records waivers | Shipped (0.12.x): `mneme decision waive` stores requester, approver, reason and dates. The names are unverified claims, and `mneme check` still fails after a waiver. Corrected 2026-12-27; this row first said "not shipped". |
| Mneme enforces segregation of duties or approval gates (implied on the live financial services page) | Not supported by the pages read; correct it in the page 5 update |
| Mneme reduces the governance workload or the need to hire | CONCEPTUAL, no evidence; do not claim it |
| Linking one decision version to controls across several platforms | CONCEPTUAL |

## Positioning constraints

- No category or tagline change is needed, so no ADR amendment in `MnemeHQ/mneme`. Mneme stays "the decision and control layer for agentic software development". The pages must not call Mneme an AI governance platform or an orchestration tool. Making "AI agent governance" the product category would need the amendment first.
- Say plainly that general AI governance (model risk, privacy, regulation) is wider than this cluster.
- No regulatory advice. Mneme does not make an organization compliant.
- Titles and headings stay plain, and follow the owner's banned-word list.

## Non-insight site edits requested

None beyond page 7, which follows `.claude/skills/publish-page/SKILL.md` (landing page: metadata, JSON-LD, claim audit, plain-language review). The chat's non-site follow-ups are not recorded here.

## Open questions

1. ~~Approve the first batch?~~ Approved 2026-12-27.
2. Page 2: update the existing hub, as recommended, or build a separate framework page as the chat proposed? A separate page would compete with the hub for the same query.
3. The chat's five-year job-postings chart stays out unless its source is found. Is there a link to the original clip?

## First batch result (2026-12-27)

| Page | Branch | Slop score | Cold read | Claim audit |
|---|---|---|---|---|
| Financial services correction | `fix/financial-services-model-risk-guidance` | 36/50 after a rewrite (24 before) | pass | last blocker fixed with the auditor's text |
| Randstad report response | `site/randstad-tech-talent-report-2026` | 36/50 | pass | last blocker (FAQ missing from the page) fixed |
| AI governance roles guide | `site/ai-governance-roles-coding-agents` | 37/50 | pass | last blocker (FAQ missing from the page) fixed |

- The July 2025 to July 2026 period for the 108% and 69% figures comes from IO+, not from Randstad's own pages.
- Page 1 has no chart: the comparison is two numbers, and the text gives both.
- The IBM chief AI officer article has no related-links slot, so neither page is linked from it.
- Follow-up: `platform-engineering-enterprise-architecture-decisions` still says Mneme has no waiver record, which 0.12.x made untrue. `ai-governance-for-regulated-industries` and `ai-coding-agents-life-sciences-governance` overstate what decision memory and enforcement cover.
