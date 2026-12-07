# Scope brief: Post-Governance Moat Comparison

Status: **dropped (merge or drop: the convergence thesis is already served by the Decision Engineering concept page, the queued Decision Engineering flagship PR #362, the homepage and roadmap decision-domains lines from PR #395, and `/concepts/runtime-governance/`)**

| Field | Value |
|---|---|
| ChatGPT chat | `Post-Governance Moat Comparison` |
| Created / last updated (UTC) | 2026-12-03 / 2026-12-03 |
| Shape | 7 user turns (18 messages). Turns 1-3 and 5-6 are product and roadmap strategy (other follow-ups tracked privately). Turn 4 asks whether engineering disciplines converge with agentic development. Turn 7 asks where the diagrams belong; the answer's section 5 proposes a strategic article "The Convergence of Engineering in the Agentic Era" at `/insights/convergence-of-agentic-engineering/`. No later turn narrows that article. |
| Repo check | `/concepts/decision-engineering/` (section "Beyond application architecture", three decision domains, added in PR #395, merged 2026-12-05); `site/index.html` three-domain line (PR #395); `/roadmap/` infrastructure and runtime rows (PR #395); `/concepts/runtime-governance/`; `/concepts/engineering-decision-governance/`; queued PR #362 "Decision Engineering: Governing Architectural Intent in Agentic Software Development" (scheduled-publish, open); `/insights/agentic-convergence-trap-architectural-governance/` (June 2026, same word "convergence", different meaning); `/insights/future-of-software-engineering-after-vibe-coding/`. No site page mentions AWS Ops Agent / DevOps Agent, OpenChoreo, Crossplane or the Google SRE paper. |

## Build card

| Field | Value |
|---|---|
| Kind | insight proposal; **not built** |
| Title | (proposed) The Convergence of Engineering in the Agentic Era |
| Slug | (proposed) `convergence-of-agentic-engineering` |
| Report-anchored (ADR-015) | no |
| Topic hub | would be architectural-intent |
| Content type (`--type`) | would be Perspective |
| OG headline | n/a (not built) |
| Editorial gate | **fail -> drop.** No criterion holds. Distinct query: no (see cannibalisation). New evidence: no; the chat's industry signals are either mis-dated (AWS), mis-quoted (Google SRE), dated (Kosli, May 2026), or transcript paraphrase (OpenChoreo "consistent platform governance", OPA/Sentinel/LeanIX positioning, no source). Named-source entry point: none; the proposal is a market thesis citing five vendors as colour, which is the "announcement reframed as this also needs governance" pattern the gate rejects. Cornerstone support: the cornerstone (PR #362 plus the concept page) already states the thesis. |
| Five questions | changed: agents increasingly act across code, infrastructure and operations (partly evidenced); why it matters / what breaks / what teams should do / how governance helps: each answer restates the concept page's "Beyond application architecture" section and PR #362's "four disciplines" argument. The forward-looking parts (infrastructure, runtime) are EXPERIMENT and research only, so a vision article would mostly describe unshipped scope. |
| Cannibalisation | `find_overlap.py "The Convergence of Engineering in the Agentic Era"`: `agentic-convergence-trap-architectural-governance` 70.7, `agent-runtime-governance` 63.2, `rise-of-agentic-engineering-education` 56.1, `/concepts/runtime-governance/` 55.3, `/concepts/engineering-decision-governance/` 44.7, `bcg-ai-era-operating-models-governance` 44.4, `/concepts/decision-engineering/` 42.2. Alternate title "Why engineering disciplines converge under agentic development": `future-of-software-engineering-after-vibe-coding` 86.6, `/concepts/agentic-development/` 71.9, `dora-metrics-insufficient-for-agentic-development` 69.1. Body read: `/concepts/decision-engineering/` "Beyond application architecture" already says Decision Engineering applies to three domains (application shipped, infrastructure an experiment, runtime a research direction) with the result in each being engineering decision governance; that is this article's thesis. PR #362 already argues Decision Engineering is a peer discipline to prompt, context and harness engineering with its own owner. `/concepts/runtime-governance/` already covers agents acting on infrastructure APIs, deployment and remediation surfaces. A searcher for "future of engineering" or "convergence agentic engineering" is served by these plus `future-of-software-engineering-after-vibe-coding`, and a new page would split the Decision Engineering cluster the day after its flagship ships. **Verdict: merge or drop.** Batch overlap: the `scope-content-publishing` brief in this batch ("Engineering Decisions Beyond Application Code: From Terraform to OpenTofu") carries the infrastructure-domain argument with concrete evidence; if any part of the convergence thesis is wanted in an article, it belongs there (one paragraph framing application, infrastructure, runtime), not in a separate page. |
| Cross-links | n/a |

## Draft quality gate (filled at build time)

| Check | Result |
|---|---|
| stop-slop score (/50, pass >= 35) | not run: no draft |
| `lint_prose.py` | not run: no draft |
| Cold read: thesis as restated | n/a |
| Cold read: unclear terms, and how resolved | n/a |

## Agreed scope

As proposed in the chat (turn 7, section 5): a strategic article owning "the broader market thesis": application, infrastructure and operational workflows converging; engineering judgement gaining importance as implementation becomes autonomous; policy engines and developer platforms covering only parts of the problem; engineering decisions needing portable authority; Decision Engineering emerging as a horizontal discipline. Citing AWS, Google SRE, Kubernetes, OpenHands, Crossplane "with independently verified sources". Audience: engineering leaders. No title alternatives agreed. The rest of the chat (positioning, page edits, commercial and roadmap matters): other follow-ups tracked privately.

## Key facts, figures, sources

| Claim | Source URL (no `?utm_source`) | Verified? |
|---|---|---|
| AWS Ops Agent (formerly AWS DevOps Agent) reviews code changes before deployment, checks whether IAM or resource policies would block a change, triages incidents | https://aws.amazon.com/ops-agent/ (product page, undated) | verified (capabilities). Chat's "announced December 1, 2026" is **wrong**: the rename is dated December 2, 2026 during re:Invent, in a secondary source only (https://dev.to/aws-builders/aws-illustrated-guide-to-whats-changed-in-ops-agent-organizing-the-renaming-code-change-risk-49in). No primary AWS announcement fetched. |
| AWS Ops Agent uses allowlisted tools from customer MCP servers during investigations; AWS recommends read-only tools | https://docs.aws.amazon.com/devopsagent/latest/userguide/configuring-integrations-and-knowledge-connecting-mcp-servers.html | verified |
| MCP tools cannot participate in mitigation plans | same doc | **not found**; cut |
| Google SRE: staged autonomy toward autonomous remediation of routine incidents; MCP; topology; SREs become "architects of AI safety" | https://sre.google/resources/practices-and-processes/ai-engineering-reliable-operations/ | verified in part. Chat's "architectural governance" and "historical operational knowledge" wording **not on the page**; publication date not shown. |
| OpenChoreo: CNCF Sandbox developer platform for Kubernetes that lets developers and AI agents build, deploy and operate apps | https://github.com/openchoreo/openchoreo | verified in part; "consistent platform governance" is chat wording; Kubernetes-only |
| OpenHands SDK: tools and workspaces; incident-triage use case | https://github.com/OpenHands/software-agent-sdk ; https://docs.openhands.dev/openhands/usage/use-cases/incident-triage | verified in part (use-case page search-level only); events and security policies not confirmed; no dated announcement |
| Crossplane: API-first infrastructure for agents | https://www.cncf.io/blog/2026/03/20/crossplane-and-ai-the-case-for-api-first-infrastructure/ | search-summary level only, not opened |
| Kosli Control Center for AI-assisted delivery governance | https://www.kosli.com/press/kosli_launches_governance_infrastructure_for_ai_assisted_software_delivery/ | launched 2026-05-15, **not recent**; "build, release and runtime controls" phrase not on page |
| OPA/Gatekeeper, HashiCorp Sentinel, SAP LeanIX cover "only parts of the problem" | none | **no source**; cut |
| Convergence likelihood scores, era table, "what becomes scarce" table | transcript opinion | not source claims; cut |

## Mneme claims and maturity

Checked against `/concepts/decision-engineering/`, `/concepts/runtime-governance/`, `/roadmap/` (PR #395 text) and `scripts/core_version.json`.

| Claim | SHIPPED / VALIDATED EXPERIMENT / PLANNED / CONCEPTUAL |
|---|---|
| Mneme checks architectural decisions in application code changes (mneme check, hooks, CI) | SHIPPED |
| Checking saved Terraform plans against test firewall decisions | VALIDATED EXPERIMENT (offline, first phase passed on fixed test plans only; not in the released package) |
| Governing what running agents may do (runtime) | CONCEPTUAL (research direction, no scheduled work) |
| Mneme as "the independent decision governance layer" across applications, infrastructure and runtime | CONCEPTUAL (chat's long-term vision; must not be published as capability) |
| Integrations with OpenChoreo, OpenHands, Crossplane, AWS Ops Agent | not on the public roadmap as shipped or planned; private strategy, excluded |

## Positioning constraints

- "Decision Engineering is the discipline. Decision Governance is the outcome. Mneme is the enabling technology." is already the concept page's framing; no new category term proposed.
- Infrastructure and runtime must always carry experiment / research status labels (PR #395 convention).
- The chat's commercial, partnership and competitive content stays out of the repo.

## Non-insight site edits requested

Homepage, Decision Engineering concept page, architecture page and pricing diagrams: the homepage and concept-page domain diagrams shipped in PR #395 (merged 2026-12-05). Remaining items: other follow-ups tracked privately.

## Open questions

1. Optional separate candidate, not drafted: AWS Ops Agent's code change risk analysis (reviews code changes before deployment) is a named-vendor entry point with no site coverage. It is a different article from this chat's scope and needs a primary AWS source for the December 2 rename and the GA status (currently secondary-only) before it could pass Stage 3.1. Orchestrator to decide whether to open a scope for it.
2. Whether the `scope-content-publishing` Terraform/OpenTofu article should carry one framing paragraph on the three decision domains (linking the concept page) in place of this piece.
