# Insights scope ledger

Tracks ChatGPT scope chats (project: "Mneme Growth and GTM") against what actually
shipped, so we stop re-crawling the whole chat list on every "draft insights" run.
The publish-insight skill (`.claude/skills/publish-insight/SKILL.md`) describes the pipeline this supports.

**How to update:** follow Stage 5 of the `publish-insight` skill
(`.claude/skills/publish-insight/SKILL.md`): once a scope chat's article is deployed, add/update
its row here with the PR # and merged date, then mark the chat with the `***` prefix in ChatGPT.
Marking is a required step, not optional. Any `*` in a `Post-` title means processed.
Only chats that produced (or were meant to produce) a published insight belong here —
not every chat in the project.

## Published

| Scope chat (ChatGPT title) | Scoped | Shipped as | PR | Merged |
|---|---|---|---|---|
| ***Post-Architecture Trends Assessment | 2026-12-24 | `software-architecture-trends-2027` | [#520](https://github.com/MnemeHQ/mnemehq-site/pull/520) | 2026-12-25 |
| ***Post-MCP Agentic SDLC Scope | 2026-09-17 | `agentic-change-management-needs-a-decision-layer` | [#136](https://github.com/MnemeHQ/mnemehq-site/pull/136) | 2026-09-17 |
| ***Post-FDE Decision Layer Article | 2026-09-15 | `forward-deployed-architects-need-a-decision-layer` + FDE supporting cluster (4 pages) | [#132](https://github.com/MnemeHQ/mnemehq-site/pull/132) | 2026-09-15 |
| ***Post-FDE ICP Content Cluster | 2026-09-15 | `most-valuable-ai-dataset-decisions-already-made`, `agent-economy-needs-decision-infrastructure`, + FDE cluster pages | [#129](https://github.com/MnemeHQ/mnemehq-site/pull/129) | 2026-09-15 |
| ***Post-Mneme Decision Data | 2026-09-15 | folded into #129 (decision-dataset article) — **not independently verified, confirm before trusting** | [#129](https://github.com/MnemeHQ/mnemehq-site/pull/129)? | 2026-09-15 |
| ***Post-Positioning strategy analysis | 2026-09-15 | not independently verified — likely folded into #129's "decision-layer thesis" | unknown | unknown |
| ***Post-Writing ROI Content (marked 2026-11-13, verified by re-listing the project) | 2026-09-08/10 | `ai-engineering-roi`, `ai-throughput-is-not-engineering-throughput` (#135); scorecard update (#255); `hidden-cost-ai-generated-rework` (#258), `what-ctos-measure-before-renewing-ai-coding-tools` (#259), `ai-time-savings-senior-engineer-workload` (#260) | [#135](https://github.com/MnemeHQ/mnemehq-site/pull/135), [#258](https://github.com/MnemeHQ/mnemehq-site/pull/258)-[#260](https://github.com/MnemeHQ/mnemehq-site/pull/260) | 2026-09-15 / 2026-11-13 |
| ***Post-software factories + ***Post-Scope software factories | 2026-09-19 | `software-factory-governance-layer` | [#139](https://github.com/MnemeHQ/mnemehq-site/pull/139) | 2026-09-19 |
| ***Post-Conway's Law Relevance | 2026-09-18 | `conways-law-ai-coding-agents` | [#139](https://github.com/MnemeHQ/mnemehq-site/pull/139) | 2026-09-19 |
| ***Post-Brooks Law Relevance | 2026-09-18 | `brooks-law-ai-coding-agents` | [#139](https://github.com/MnemeHQ/mnemehq-site/pull/139) | 2026-09-19 |
| ***Post-Strategic Signal local infra | 2026-09-16 | `private-ai-infrastructure-governance` | [#139](https://github.com/MnemeHQ/mnemehq-site/pull/139) | 2026-09-19 |
| ***Architecture Support Rules | 2026-09-19 | Netflix Conductor 4.0 case study added to `software-factory-governance-layer` | [#141](https://github.com/MnemeHQ/mnemehq-site/pull/141) | 2026-09-19 |
| ***Post - Microsoft Assess Mneme Thesis | 2026-09-22 | `microsoft-ai-decision-brief-architectural-intent` | [#150](https://github.com/MnemeHQ/mnemehq-site/pull/150) | 2026-09-25 |
| ***Post-Atlassian Mneme Comparison | 2026-09-19 | `atlassian-agentic-pivot-engineering-system-of-record` | [#150](https://github.com/MnemeHQ/mnemehq-site/pull/150) | 2026-09-25 |
| ***Post-Package hallucinations explainer | 2026-09-14 | `package-hallucinations-pre-action-governance` | [#150](https://github.com/MnemeHQ/mnemehq-site/pull/150) | 2026-09-25 |
| ***Post-Assess EY Report | 2026-10-07 | `ey-beyond-the-code-ai-software-development` | [#216](https://github.com/MnemeHQ/mnemehq-site/pull/216) | 2026-10-14 |
| ***Post- Cohesion And Reddit Thread | 2026-10-04 | `return-of-the-silo-engineer` (insight 1); insights 2 and 3 became `/concepts/engineering-coherence/` and a section of `/concepts/engineering-decision-governance/` | [#216](https://github.com/MnemeHQ/mnemehq-site/pull/216), [#214](https://github.com/MnemeHQ/mnemehq-site/pull/214) | 2026-10-14 |
| ***Post-AI Silo Breakdown Content | 2026-09-12 | folded into `return-of-the-silo-engineer` as one section | [#216](https://github.com/MnemeHQ/mnemehq-site/pull/216) | 2026-10-14 |
| ***Post-Scope pre action governance | 2026-09-08 | `pre-action-enforcement-agent-governance` | [#216](https://github.com/MnemeHQ/mnemehq-site/pull/216) | 2026-10-14 |
| ***Post-Assess paper relevance | 2026-10-07 | `multi-agent-coding-shared-context` | [#221](https://github.com/MnemeHQ/mnemehq-site/pull/221) | 2026-10-15 |
| ***post-reverse engineer decisions | 2026-10-12 | `reverse-engineering-architectural-decisions-research` | [#221](https://github.com/MnemeHQ/mnemehq-site/pull/221) | 2026-10-15 |
| ***Post-Business Type Comparison and decision governance | 2026-10-07 | `from-decision-records-to-decision-governance` (#221), concept page (#214), software-factory section in `software-factory-governance-layer` (#224) | [#221](https://github.com/MnemeHQ/mnemehq-site/pull/221), [#224](https://github.com/MnemeHQ/mnemehq-site/pull/224) | 2026-10-15 |
| ***Post-claude frontier academy Assess program relevance | 2026-10-07 | `claude-frontier-academy-frontier-deployed-engineers` (#221), frontier section in `forward-deployed-engineers-enterprise-ai` (#224); other cluster items merged or dropped 2026-10-15 | [#221](https://github.com/MnemeHQ/mnemehq-site/pull/221), [#224](https://github.com/MnemeHQ/mnemehq-site/pull/224) | 2026-10-15 |
| ***Post- OpenShell Assess NVIDIA Interview | 2026-10-21 | `nvidia-openshell-reference-architecture-agent-policy`; integration pages `/integrations/nvidia-openshell/`, `/integrations/open-policy-agent/`, `/integrations/nvidia-sentry/` (#246); "Who Governs the AI Factory?" dropped | [#238](https://github.com/MnemeHQ/mnemehq-site/pull/238), [#246](https://github.com/MnemeHQ/mnemehq-site/pull/246) | 2026-10-22 / 2026-10-23 |
| ***Post-Scope infra governance content | 2026-10-18 | `policy-as-code-engineering-decisions` (published by the scheduler); `kubernetes-scaling-database-connection-budget` queued 10-24 | [#239](https://github.com/MnemeHQ/mnemehq-site/pull/239), [#240](https://github.com/MnemeHQ/mnemehq-site/pull/240) | 2026-10-23 / 2026-10-24 |
| ***Post-Anthropic code review | 2026-10-17 | `claude-code-review-trusted-decision-boundary` queued 10-25 | [#241](https://github.com/MnemeHQ/mnemehq-site/pull/241) | 2026-10-25 |
| ***Post-Assess OpenAI Modernization Announcement | 2026-10-20 | `openai-cobol-migration-benchmark-behavioral-parity` queued 10-26, `ai-legacy-modernization-what-must-survive` queued 10-27 | [#242](https://github.com/MnemeHQ/mnemehq-site/pull/242), [#243](https://github.com/MnemeHQ/mnemehq-site/pull/243) | 2026-10-27 |
| ***Post-Research migration strategies | 2026-10-13 | `nodejs-to-go-migration-architectural-decisions` queued 10-28 | [#244](https://github.com/MnemeHQ/mnemehq-site/pull/244) | 2026-10-28 |
| ***Post-Agent orchestrators and factories | 2026-10-20 | Integrations hub regrouped by function (#246) | [#246](https://github.com/MnemeHQ/mnemehq-site/pull/246) | 2026-10-23 |
| ***Post-Scope Atlassian AI SEO Response | 2026-11-18 | `atlassian-ai-sdlc-index-code-governance` | [#320](https://github.com/MnemeHQ/mnemehq-site/pull/320) | 2026-11-23 |
| ***Post-Research assessment | 2026-11-13 | `teleport-beams-agent-runtime-architectural-decisions` queued 11-25, `ibm-winning-agentic-frontier-enterprise-decision-rights` queued 11-26 | [#322](https://github.com/MnemeHQ/mnemehq-site/pull/322), [#325](https://github.com/MnemeHQ/mnemehq-site/pull/325) | 2026-11-26 |
| ***Post-Enterprise Architecture Pillar | 2026-11-18 | `will-ai-replace-enterprise-architects` queued 11-27, `architecture-principles-to-enforceable-decisions` queued 11-28 | [#323](https://github.com/MnemeHQ/mnemehq-site/pull/323), [#324](https://github.com/MnemeHQ/mnemehq-site/pull/324) | 2026-11-28 |
| ***Post-Databricks AI Assessment | 2026-11-16 | `databricks-ai-index-architectural-conformance` queued 11-29 | [#321](https://github.com/MnemeHQ/mnemehq-site/pull/321) | 2026-11-29 |
| ***Post-Assess Claude Feature | 2026-11-23 | `claude-ship-architecture-ai-approved-code` queued 11-24 | [#334](https://github.com/MnemeHQ/mnemehq-site/pull/334) | 2026-11-24 |
| ***Post-Setup Pages Recommendation | 2026-11-22 | `/setup/` section: hub, setup chooser and six setup guides | [#328](https://github.com/MnemeHQ/mnemehq-site/pull/328) | 2026-11-23 |
| ***Post-Rust Migration Assessment | 2026-11-25 | `anthropic-rust-migration-ai-verification` queued 11-30 | [#338](https://github.com/MnemeHQ/mnemehq-site/pull/338) | 2026-12-01 |
| ***Post-Assess Healthcare AI Report | 2026-11-26 | `menlo-state-of-ai-in-healthcare-2026-code-governance` queued 12-01, `preventing-patient-data-boundary-violations-ai-generated-code` queued 12-02, `architectural-fitness-functions-medical-device-software` queued 12-03, `governing-fhir-integrations-ai-assisted-development` queued 12-04, `iec-62304-ai-assisted-software-engineering` queued 12-05 | [#339](https://github.com/MnemeHQ/mnemehq-site/pull/339), [#340](https://github.com/MnemeHQ/mnemehq-site/pull/340), [#341](https://github.com/MnemeHQ/mnemehq-site/pull/341), [#342](https://github.com/MnemeHQ/mnemehq-site/pull/342), [#343](https://github.com/MnemeHQ/mnemehq-site/pull/343) | 2026-12-09 |
| ***Post-Strategic AI Assessment | 2026-11-26 | `ibm-2026-caio-study-decision-rights` queued 12-06 | [#347](https://github.com/MnemeHQ/mnemehq-site/pull/347) | 2026-12-10 |
| ***Post-Assess Low Code Shift | 2026-11-26 | `beyond-low-code-architectural-governance` queued 12-10 | [#358](https://github.com/MnemeHQ/mnemehq-site/pull/358) | 2026-12-13 |
| ***Post-Decision Architecture - Define Our Proposal | 2026-11-26 | `decision-engineering-agentic-software-development` queued 12-12; concept page `/concepts/decision-engineering/` | [#362](https://github.com/MnemeHQ/mnemehq-site/pull/362) | 2026-12-16 |
| ***Post-Enterprise Continuity Concerns | 2026-11-27 | `when-your-governance-vendor-disappears` queued 12-08, `ai-coding-toolchain-vendor-risk` queued 12-09 | [#355](https://github.com/MnemeHQ/mnemehq-site/pull/355), [#356](https://github.com/MnemeHQ/mnemehq-site/pull/356) | 2026-12-15 |
| ***Post-Assess Migration Insights | 2026-11-27 | dated update to `behavioral-equivalence-architectural-compliance-migration` | [#410](https://github.com/MnemeHQ/mnemehq-site/pull/410) | 2026-12-07 |
| ***Post-Mneme SAP Hack Analysis | 2026-11-28 | `sap-github-security-incident-decision-governance` queued 12-07 | [#357](https://github.com/MnemeHQ/mnemehq-site/pull/357) | 2026-12-11 |
| ***Post-Why Spec Driven Grew | 2026-11-29 | `openspec-architectural-decision-history` queued 12-11; one further insight held (see brief) | [#361](https://github.com/MnemeHQ/mnemehq-site/pull/361) | 2026-12-14 |
| ***Post-Homepage Cybersecurity Content | 2026-12-03 | `post-quantum-cryptography-migration-ai-coding-agents` queued 12-15 (re-angled) | [#408](https://github.com/MnemeHQ/mnemehq-site/pull/408) | 2026-12-16 |
| ***Post-Fintech cluster | 2026-12-04 | `agent-commerce-protocols-crypto-wallets-trust-boundaries` queued 12-14 | [#407](https://github.com/MnemeHQ/mnemehq-site/pull/407) | 2026-12-16 |
| ***Post-Assess paper AI Coordination | 2026-12-06 | `organizing-intelligence-coordination-authority` queued 12-16 (re-angled) | [#409](https://github.com/MnemeHQ/mnemehq-site/pull/409) | 2026-12-17 |
| ***Post-Assess OpenCodeReview Tech | 2026-12-07 | `opencodereview-ai-code-review-harness` queued 12-13 | [#406](https://github.com/MnemeHQ/mnemehq-site/pull/406) | 2026-12-16 |
| ***Post-Article scope governance | 2026-12-19 | `developers-supervising-ai-coding-agents-action-approval` queued 12-25 | [#503](https://github.com/MnemeHQ/mnemehq-site/pull/503) | 2026-12-26 |
| ***Post-he Forrester Wave™: Agentic Development Platforms, Q4 2026, | 2026-12-23 | `forrester-wave-agentic-development-platforms-2026` queued 12-24 | [#502](https://github.com/MnemeHQ/mnemehq-site/pull/502) | 2026-12-24 |
| Post-Scope SEO Articles; Mneme Engineering Governance Assessment (both unmarked, see Partially processed) | 2026-12-25 | `boris-cherny-claude-code-workflow` (re-angled) | [#524](https://github.com/MnemeHQ/mnemehq-site/pull/524) | 2026-12-27 |

Notes for batches 4 and 5 (2026-10-22/23): from this batch on, insights publish one per day at 13:07 UTC through the scheduled publisher (#236, #237, #245, #247; PUBLISHING.md, "Scheduled publishing"). The briefs are in #234. OpenShell was published by hand on 2026-10-22 (deploy verified at `c6c1ed46`). The integrations restructure deployed at `71d1f9b9`, and Policy as Code was the publisher's first real merge (deploy verified at `014f8476`). Pre-merge Opus audits found 4 blockers and 11 should-fix items in batch 4, and 2 blockers and 3 should-fix items in batch 5, all fixed. All six chats were renamed with the `***` marker on 2026-10-23 and verified by re-listing the project. By owner decision (2026-10-22), chats are marked once their batch ships even if later phases are open. Their remaining items are listed under "Partially processed" below, and articles still queued are tracked by their PRs.

Notes carried over: the software-factory pillar is one article refined across two chats (the 2nd adds the Bob Bemer/1968 historical framing) — it's the pillar of a planned 5-article cluster, only the pillar is scoped/shipped so far. Conway and Brooks are cross-linked as a pair. The private AI piece's Latham facts were verified against Bloomberg Law and Legal IT Insider; the FT citation named in the original scope chat could not be located and was dropped.

All five ChatGPT chats were renamed with the `***` marker on 2026-09-19 after this PR went live.

`***Architecture Support Rules` (a mixed chat covering EDA roadmap discussion plus the Netflix Conductor scope) was renamed with the `***` marker on 2026-09-19 after PR #141 shipped its one content-publishing item, the Conductor case study. The EDA roadmap discussion in that same chat was not acted on here, since it's internal roadmap sequencing, not a content ask.

Notes for #150: only the insight article from each chat shipped. The Microsoft chat also scoped non-insight site edits that are **not** done here and need their own PRs (different contracts): a homepage "Why now" section, an "agent governance vs architectural governance" section on `/concepts/architectural-governance/`, a control-plane stack on `/platforms/`, a new `/concepts/decision-index/` page, and an Authority → Index → Applicability → Enforcement → Evidence block on `/docs/how-enforcement-works/`. The Atlassian chat's LinkedIn comment/repost/long-form drafts are social, not site, work.

Sources verified 2026-09-25 against primary documents: Microsoft AI Decision Brief PDF (pp. 22, 28, 34, 35, 38); Atlassian Agentic Pivot PDF (all 21 pages, OCR); USENIX Security 2025 (Spracklen et al.); arXiv 2605.17062 (not peer reviewed, labelled as such); Trend Micro June 2025; Orygn July 2026. The Atlassian PDF prints the system-of-record figure as 84% in one lifecycle table and 88% in the overview and conclusion; the article uses 88% and notes the discrepancy.

All three chats were renamed with the `***` marker on 2026-09-25 after #150 deployed (deploy verified at `f30fd2d`, `site-deployed` tag matched, all three URLs 200).

**Other unmarked `Post-` chats found 2026-09-25, not yet assessed:** Post-AI Silo Breakdown Content (09-13), Post-Scope pre action governance (09-08), Post-Competing with CodeRabbit (09-08), Post-OKF architecture article scope (09-01), plus ~119 unmarked `Post-` chats from 2026-08-11 to 08-29 that predate this ledger.


Notes for the 2026-11-13 catch-up: the scheduled publisher merged nothing from 2026-10-30 to 11-12. Each publish edits the archive, hubs and sitemap, so the queued PRs went conflicting, GitHub ran no checks on them, and the "Require green checks" step labelled all seven `publish-blocked`. #298 fixed the gate (a conflicting PR with no failing checks is validated on the composed result plus its provenance block), added a `catch_up` dispatch input, and made `register_insight.py` card Research and Report Response articles on `/insights/research/`. The seven branches were rebuilt on main (contextual CTA swept per #274, shared nav and footer re-synced, no prose changed) and published by seven catch-up dispatches on 2026-11-13: #250 (`platform-engineering-enterprise-architecture-decisions`), #251 (`strangler-vs-big-bang-migration`), #252 (`ai-code-translation-go-source-language-patterns`), #253 (`when-not-to-rewrite-migration-economics`), #258, #259, #260. Deploy verified: every deploy run succeeded and `site-deployed` = `main` = `e1c0ca0c`; all seven URLs return 200. Batch 6 (#293 to #296, briefs in #297) is queued 2026-11-14 to 11-17.

Notes for the 2026-11-22/23 batch: the briefs are in #326 and #335. The Atlassian insight published on 2026-11-23 through a manual publisher run after the scheduled run did not fire (deploy verified at `2967f81f`). It went live with a stale nav, because the publisher copied the page as queued; #336 re-syncs each article's nav at publish time and fixed the page (deploy verified at `f360baff`). The Claude Ship insight took the 11-24 slot and the Databricks insight moved to 11-29. The `/setup/` section shipped in #328 to #333. All six chats were renamed with the `***` marker on 2026-11-23 at the owner's request, before the queued articles publish, and verified by re-listing the project. Articles still queued are tracked by their PRs; open items are under "Partially processed".

Notes for the 2026-11-26 batch: the briefs are in #344 and #348. Seven articles are queued one per day from 2026-11-30 to 2026-12-06 (#338 to #343, #347), each after a claim audit PASS (three to four rounds per article). Follow-ups shipped alongside: #345 (the mid-article CTA band stamper) and #346 (FORBID_NUMERIC_ABOVE on the enforcement docs), deployed at `3d4e4c5c`. Decision Engineering was admitted as a discipline term by ADR-014 §5 and ADR-001 (MnemeHQ/mneme#850) and in PUBLISHING.md (#350). The Rust, Healthcare and Strategic AI chats were renamed with the `***` marker on 2026-11-29 at the owner's request, before the queued articles publish, and verified by re-listing the project. Post-Decision Architecture and Post-Assess GR00T 2 stay unmarked. Open items are under "Partially processed".

Notes for the 2026-12-07 batch: the briefs and this ledger update are in the docs PR for the batch; seven chats were read. Four insights are queued one per day from 2026-12-13 to 12-16 (#406 to #409), each after a claim audit that ended in a PASS or with every finding applied and no blocker outstanding (three rounds per article). One chat became a dated update to an existing article instead of a new page (#410, normal PR, not queued). Terraform and OpenTofu is held until the public Phase 0 record is consistent, and Governance Moat was dropped. Open question for the owner: the `/roadmap/` and `/concepts/decision-engineering/#decision-domains` sentences say the first phase passed on fixed test plans, while the public Phase 0 README on `main` says `phase0_pass` is false pending approval. On 2026-12-07, at the owner's request and before the queued articles publish, ten chats were renamed with the `***` marker and verified by re-listing the project: the five from this batch with scheduled or shipped work, plus Low Code Shift, Decision Architecture, Enterprise Continuity Concerns, SAP Hack Analysis and Why Spec Driven Grew, whose articles are queued (#355 to #358, #361, #362). The three blocked queue PRs (#341, #343, #347) were rebuilt on main the same day and unblocked, so the queue dates now slip by about four days; the publisher takes the oldest due article first. Other follow-ups from these chats are tracked privately.

Notes for the 2026-12-23 batch: five chats were read and two became insights, queued for 2026-12-24 and 12-25 (#502, #503) after a claim audit PASS on each (two full rounds plus a check of the last changes). The briefs are in #504. At the owner's request, and before the articles published, both chats were renamed with the `***` marker on 2026-12-24 (UTC) and verified by re-listing the project. The scheduled publisher merged #502 on 2026-12-24 and #503 on 2026-12-26, one day after its planned date (deploys verified at `569ccffa` and `975830e7`; both pages live). The merge dates of earlier rows still reading "queued" were corrected from GitHub and checked again on 2026-12-28.

Notes for the 2026-12-24 and 12-25 chats: #520 merged on 2026-12-25 and #524 on 2026-12-27 (deploys verified at `f80e2bd7` and `0bc8e753`; both pages live). The architecture trends chat was confirmed as marked `***` by re-listing the project on 2026-12-28.

## In review (drafted, not merged, not yet marked `***`)

| Scope chat (ChatGPT title) | Scoped | Slug | PR | publish_on |
|---|---|---|---|---|
| Post-Agent Governance Signal | 2026-12-29 | `ai-agent-rule-proliferation-decision-authority` | [#549](https://github.com/MnemeHQ/mnemehq-site/pull/549), not labelled | 2027-01-05 |
| Post-Governance Evidence Metric | 2026-12-30 | `time-to-evidence-agentic-software-development` | [#550](https://github.com/MnemeHQ/mnemehq-site/pull/550), not labelled | 2027-01-06 |
| Post-architectural understanding | 2026-12-29 | `architectural-knowledge-ai-coding-agents` (re-angled from `ai-code-comprehension-gap`) | [#548](https://github.com/MnemeHQ/mnemehq-site/pull/548), not labelled | 2027-01-07 |

Notes for the 2026-12-31 batch: the three chats were read in full through the conversation API. Owner decisions (2026-12-31): the agent-organizations piece is a standalone insight, not merged into the Organizing Intelligence scope; "Time to Governance Evidence" may appear as a proposed metric (terminology amendment added to PUBLISHING.md in the batch docs PR); the architectural-understanding piece ships without coining a new term. Every article passed a fresh claim audit against mneme-hq 0.12.1 after three to five rounds. Other follow-ups from these chats are tracked privately. Mark the three chats `***` only after each deploy is verified and the exact list is confirmed.

## Partially processed — do not mark done

**2026-12-25 batch (one insight published, both chats unmarked on 2026-12-28):**

- **Post-Scope SEO Articles:** the Boris Cherny insight is published (#524). The rest of the chat is a wider list of article ideas that has not been scoped.
- **Mneme Engineering Governance Assessment:** holds the full scope of the same insight. Its Claude Code routines and scheduled tasks guide is held until Mneme has been tested in cloud runs. The brief is in #523.

**2026-12-23 batch (read, unmarked):**

- **Engineering Decisions Article Addition:** a small addition to `models-are-temporary-architectural-intent-is-not` on switching coding agents. Not started; needs the owner's go-ahead.
- **Post-Audit Use Cases, Post-Analyze CodeRabbit Reddit community:** read 2026-12-23, not insight scopes.

**2026-12-07 batch (held or dropped chats, unmarked):**

- **Post-Create ROI Calculator, Post-Simplify website analysis, Post-Mention In Hopemap, Post-Coining Decision Driven Development, Post-Assess AI Trust Risks:** read 2026-12-07, not insight scopes (tool page, site plan, homepage edit, terminology decision, editorial strategy); unmarked.

- **Post-Scope content publishing** (Terraform and OpenTofu): held until Phase 0 passes. Resume conditions are in the brief: the final matrix committed publicly with `phase0_pass: true` (or the README updated to match), and for any OpenTofu section an executed, committed result. The two `/research/` pages and the off-site article inherit the hold.
- **Post-Governance Moat Comparison:** dropped (the convergence thesis is already served by the Decision Engineering concept page and its flagship insight). One possible separate scope noted in the brief: a code change risk analysis article anchored on the AWS Ops Agent, which needs a primary AWS source before it could pass citation verification.

**2026-11-26 batch (Rust, Healthcare and Strategic AI chats marked `***` on 2026-11-29 with these items open; Decision Architecture marked 2026-12-07; GR00T 2 unmarked):**

- **Post-Assess Healthcare AI Report:**
  - HC-A02, the healthcare use-case page `/use-cases/healthcare-software-governance/`: a separate page-contract PR (`.claude/skills/publish-page/SKILL.md`), not an insight.
  - HC-A05, HC-A06 and HC-A10: deferred pending re-angle.
  - HC-A09: dropped, covered by `/use-cases/data-platform-governance/`.
  - The proposed healthcare topic hub is not created; it needs its own PR and an owner decision.
- **Post-Decision Architecture** (Decision Engineering, marked `***` on 2026-12-07): flagship queued (#362); concept page shipped. Still open: fix `/concepts/engineering-decision-governance/` (stale 0.10.0 maturity).
- **Post-Assess GR00T 2:** roadmap-only, no article.
- **Post-Strategic AI Assessment:** CAIO article built (#347). The other five ideas are held as listed in the brief: one off-site, one merged into the Decision Engineering flagship (amendment merged in MnemeHQ/mneme#850), one needing a terminology decision, and two waiting on evidence.
- **Site docs drift:** fixed in #346 (FORBID_NUMERIC_ABOVE on the enforcement and governance docs).

**Marked `***` on 2026-11-23 with open items (owner decision; full scope in the briefs):**

- **Post-Enterprise Architecture Pillar:** pillar page `/enterprise-architecture/` (separate page contract, not an insight); Phase 2 articles "TOGAF, ArchiMate and ADRs" and "Governing Legacy Modernisation When AI Agents Rewrite Applications", held until Search Console data on the cluster.
- **Post-Research assessment:** article C, `ai-agent-pilot-production-readiness-checklist`, held until a reproducible worked example exists.
- **Post-Databricks AI Assessment:** optional version-pinned cross-model run, so a later update can add real numbers.
- **Post-Assess Claude Feature:** a "Using Claude Approvals?" section in `/setup/ci/`, after the owner's Claude Ship integration tests; and an update to the article if the tests produce results worth publishing.

**Marked `***` on 2026-10-23 with open items (owner decision; full scope in the briefs):**

- **Post-Assess OpenAI Modernization Announcement:**
  - Phase 2: "Behavioral Equivalence Is Not Architectural Compliance", which absorbs the migration chat's "Why Compiling Is Not Enough".
  - Evidence-gated: the COBOL-to-Java cutover checklist and the controlled migration experiment.
  - Site edit: a "before the migration" section on `/use-cases/ai-assisted-software-migrations/`.
- **Post-Research migration strategies:** three phase 2 articles: Go translation idioms, strangler vs big-bang, and when not to rewrite.
- **Post-Scope infra governance content:**
  - Phase 2: "The Missing Link Between Platform Engineering and Enterprise Architecture".
  - Evidence-gated: the decision-to-infrastructure-guardrail reference architecture.
  - Owner decision: the Infrastructure Governance concept page, which needs a terminology amendment first.
- **Post-Agent orchestrators and factories:** `/use-cases/software-factory-governance/` and the how-to guides wait on experiment evidence (#231).

**Post-Writing ROI Content** (located 2026-09-19) scoped a full pillar + ~10 supporting-article cluster for AI Engineering ROI. Only the pillar and one deferred spoke shipped, in PR #135 ("pillar + AI Throughput Is Not Engineering Throughput only, hold the rest for a follow-up round"). The five *other* articles named in that PR's description as "already-published spokes" (`ai-roi-problem-is-about-systems-not-models`, `ai-coding-agent-verification-tax`, `dora-metrics-insufficient-for-agentic-development`, `acceleration-whiplash-governance-gap`, `ai-coding-productivity-gains-rework`) predate this chat's scoping and are unrelated to its backlog.

**Backlog resolved 2026-10-23** (overlap recheck against shipped pages; every verdict below is recorded in the recheck and the PRs):

| Item | Outcome |
|---|---|
| How to Measure AI Coding ROI Without Counting Lines of Code (P0) | Built as an update to `ai-engineering-roi` instead (overlap 82.4): a five-stage scorecard section, merged in [#255](https://github.com/MnemeHQ/mnemehq-site/pull/255) on 2026-10-24 |
| The Hidden Cost of AI-Generated Rework (P0) | Re-angled to unattributed-hour accounting; queued for 2026-11-03 ([#258](https://github.com/MnemeHQ/mnemehq-site/pull/258)) |
| What CTOs Should Measure Before Renewing Their AI Coding Tools (P1) | Re-angled to a procurement guide; absorbs "You Bought the AI Agents"; queued for 2026-11-04 ([#259](https://github.com/MnemeHQ/mnemehq-site/pull/259)) |
| When AI Saves Developer Time but Creates More Work for Senior Engineers (P0) | Built only after a primary source passed: Xu et al., arXiv 2510.10165 (Faros "senior engineer tax" did not qualify); queued for 2026-11-05 ([#260](https://github.com/MnemeHQ/mnemehq-site/pull/260)) |
| Architectural Drift Is an AI ROI Leak (P1) | Dropped: covered by the pillar's "Where the value leaks", the throughput article and the systems essay |
| The Economics of Preventing an Incompatible Change Before It Is Written (P2) | Dropped for now: no pilot data, and the qualitative case already exists. Revisit when pilot data exists |
| From AI Adoption to AI Value: A Maturity Model (P2) | Dropped: `ai-adoption-maturity-model-engineering-analysis` owns the query (overlap 164.1) |
| 28x More AI Spend ("Include stats" turn) | Dropped: the pillar leads with the same figures |
| AI Can Write 3x More Code ("Include stats" turn) | Dropped: same finding as `ai-throughput-is-not-engineering-throughput` |
| 240% / 30% NBER ("Include stats" turn) | Already shipped (#135) |

Close-out: #258 to #260 published 2026-11-13 (catch-up, below), and the chat was renamed with `***` the same day (owner decision 2026-10-22: mark once the batch ships; confirm the exact rename first). The cluster is written at about 80% neutral economics, with one governance paragraph per piece and no Mneme ROI figures.


**Last insight-article PR before this ledger was created:** [#136](https://github.com/MnemeHQ/mnemehq-site/pull/136),
merged 2026-09-17T13:37:05Z — "Position Mneme's Decision Index against post-MCP
agentic change management."

Notes for #216 (batch 1, 2026-10-14): deployed at `93d47012` (deploy run 38632284531; `site-deployed` = `main`). The Reddit thread from the Cohesion chat was dropped as unverifiable (reddit.com is blocked in both browsers). The pre-merge Opus audit caught one blocker, the EY chart's code-review and test-generation figures swapped by text extraction. All four chats were renamed with the `***` marker on 2026-10-14 after the deploy, and the new titles were verified by re-listing the project.

Notes for #221 (batch 2, 2026-10-15): deployed at `88d8edd9` (deploy run 38718979840; `site-deployed` = `main`). The pre-merge Opus audit caught five blockers: a misattributed definition of knowledge vaporization in the erosion study, and four Mneme enforcement overclaims (all decisions path-scoped and enforced before every write; accepted proposals enforced). The two fully shipped chats (AECP and reverse engineer decisions) were renamed with the `***` marker on 2026-10-15 and verified by re-listing the project; the Business Type and Frontier Academy chats stay unmarked (see "Partially processed").

Notes for #224 (batch 3, 2026-10-15): deployed at `7dfed00a` together with the install-and-activate how-to (#225); deploy runs 38800394435 and 38800444133 succeeded and `site-deployed` = `main`. It closed the last open items of the Business Type and Frontier Academy chats (the Frontier cluster verdicts were decided by TheoV823 on 2026-10-15). Both chats were renamed with the `***` marker on 2026-10-15 and verified by re-listing the project.
