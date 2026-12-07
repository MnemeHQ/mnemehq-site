# Scope brief: Post-Fintech cluster

Status: **built, queued 2026-12-14 (#407)** (one article; the cluster and roadmap items are not site work). Claim audit: 3 passes ending VERDICT: PASS; owner approved.

| Field | Value |
|---|---|
| ChatGPT chat | `Post-Fintech cluster` |
| Created / last updated (UTC) | 2026-12-04 / 2026-12-04 |
| Shape | 8 turns (step A transcript). Turn 2 scoped one flagship article; turns 3-8 moved to a financial-services content cluster and a roadmap item. The cluster and roadmap are not site work; this brief covers the one article. Other follow-ups from the chat are tracked privately. |
| Repo check | No page mentions AP2, x402, Agentic Commerce Protocol, Trusted Agent Protocol, agent commerce, payee or the paper (`git grep` over `site/insights`, `site/concepts`, `site/use-cases`). Adjacent: `architectural-constraint-survival-long-running-coding-agents` (decisions lost at agent hand-offs, coding only), `agent-economy-needs-decision-infrastructure` (thesis), `ai-coding-agents-financial-services-audit-trail` (fintech, audit trail), concept `decision-continuity`. |

## Build card

| Field | Value |
|---|---|
| Kind | insight |
| Title | SoK: Trust Boundaries Between Agent Commerce Protocols and Crypto Wallets: Payee Unbound (88 chars, auditor's recommendation). Owner choice: `title_alt` = "Agent Commerce Protocols and Crypto Wallets: The Payee Goes Unbound" (67 chars, entity-first but not the verbatim paper title) |
| Slug | `agent-commerce-protocols-crypto-wallets-trust-boundaries` |
| Report-anchored (ADR-015) | yes: entity = "SoK: Trust Boundaries Between Agent Commerce Protocols and Crypto Wallets" (verbatim paper title, arXiv 2612.03456). Title is 100 chars; `seo_check.py` warns above 70. The entity alone is 72, so any anchored title exceeds 70; precedent exists (Palantir article, 107). Orchestrator call (see open questions). |
| Topic hub | agent-infrastructure |
| Content type (`--type`) | Research (primary object is an academic paper) |
| OG headline | "SoK: no examined route binds the payee" (7 words; audit S1: the earlier headline generalised to all agent payments) |
| Editorial gate | pass: named-source entry point (a new arXiv paper with no existing page) and new evidence for the deterministic-enforcement thesis (exact comparison vs model judges, measured). Five questions answered below. |
| Five questions | Changed: a Notre Dame SoK (2 Dec 2026) traced agent payment approvals to wallet signatures across AP2, ACP, Visa TAP and x402. Matters: in the examined combinations only 4 of 29 fact classifications are bound and no route carrying a payee address binds it. Breaks: each artifact is validly signed, yet the approved payee can be lost at the hand-off; small model judges missed some substitutions even with the payee supplied. Do: name the anchor, give the gate the record not the summary, compare deterministically, check late and record the decision version. Governance: the same seam exists between an ADR and an agent's change; Mneme enforces typed rules read from the repository file, not the agent's context, at the hook and in CI. |
| Cannibalisation | `find_overlap.py "Agent payment protocols lose the approved payee: authority preservation in agentic systems" --keywords "agentic payments,agent commerce protocols,ap2,x402,authority preservation,ai agent authorisation,delegated authority"`: 51.0 `microsoft-agentic-transformation-playbook-ai-agent-governance`; 38.4 `atlassian-agentic-pivot-engineering-system-of-record`; 32.5 `agentic-resource-discovery-agent-governance`; 32.1 `emerging-ai-agent-infrastructure-stack`; 32.0 `teleport-beams-agent-runtime-architectural-decisions`. Final title: 42.5 `zero-trust-for-ai-agents-architectural-governance`; 37.4 `github-ai-agent-validation-trust-layer` (generic word matches only). Read the one page over 40 at title/description level: Microsoft playbook is a report response on agent governance, no payments, no hand-off binding. Body grep found nothing on the paper or protocols. Queued PRs checked (`gh pr list --label scheduled-publish`): #357 "SAP's GitHub Security Incident: A Valid Credential Is Not an Approved Change" uses the "valid X is not approved Y" frame the chat proposed as this article's title ("A Valid Transaction Is Not Necessarily an Authorised Transaction"); that title was rejected to avoid two near-identical headline frames in one week. No other queued PR (#362, #361, #358, #356, #355, #347, #343, #341) overlaps. **Verdict: clear** (named-paper entry point). |
| Cross-links | Body: `/docs/how-enforcement-works/`, `/setup/claude-code/`, `/setup/ci/`, `/audit/`, concepts `deterministic-enforcement`, `decision-continuity`, `engineering-decision-governance`. Reciprocal (meta.json): `architectural-constraint-survival-long-running-coding-agents`, `agent-economy-needs-decision-infrastructure`, `ai-agent-swarms-deterministic-guardrails`. |

## Draft quality gate (filled at build time)

| Check | Result |
|---|---|
| stop-slop score (/50, pass >= 35) | 38/50 (directness 8, rhythm 7, trust 8, authenticity 7, density 8). One revision pass: cut "travel well beyond payments", "Regulators are asking the same question in plainer terms", "Here is a hypothetical", "in ways that matter", and a "worth asking" closer. |
| `lint_prose.py` | errors: 0; warnings: 0 (1,547 words, avg 14.7 words/sentence, 5% over 30, Flesch 60). Earlier warnings fixed: two paragraphs over 120 words split; USDC removed (token named as "Circle's dollar stablecoin"). `voice-ok` markers on the verbatim paper title and the one verbatim quote. |
| Audit round 1 | FIX, no blockers. Applied S1 (OG headline and alt), S2 (41 = distinct files; the paper's file table lists one x402 file twice, 42 rows; this corrects step B's "40 distinct" note), S3 ("A failing verdict names the decision"), S4 (title, 88 chars, plus `title_alt` for the owner). Entity length is 73 chars, not 72. |
| Round 2 rescore | stop-slop 36/50 (directness 8, rhythm 7, trust 7, authenticity 7, density 7; added definitions cost some density). lint_prose: 0 errors, 0 warnings (1,794 words, avg 15.2, 8% over 30, Flesch 61). |
| Cold read: thesis as restated | "An approval only constrains an outcome if the approved value itself reaches the last check before the effect and is compared exactly." Matches. |
| Cold read: unclear terms, and how resolved | COLDREAD FIX applied: one-line descriptions of AP2, ACP, TAP, x402 at first mention (paper Sec 2.1); "combination" defined as an end-to-end route, with the AP2-through-x402 example, six modelled; 29 explained as facts tracked across the routes, with the paper's split 4 bound / 14 unbound / 4 unobserved / 4 stale / 3 unwitnessed (Sec 5); recipient gate defined before the table; mock signer, credential provider and independent witness defined; judge models fixed (Qwen3.5 4B and Mistral in the first tests, Mistral and Llama 3.2 in the replication, per Sec 9.2); compacted, idempotency (removed), required check and fail open explained; "the current release" added to mneme-hq 0.11.0. Not changed: memory file path (named as a file in the repository), eleven-check profile (named only as a source of the four requirements). |

## Agreed scope

Thesis: an approval only constrains an outcome if the approved value reaches the last check before the effect, and that check compares it exactly. The Notre Dame paper shows this failing for agent payments in the combinations it examined; agentic software development has the same seam between an accepted decision and the code an agent writes. Audience: engineering leaders, architects, AI platform owners; secondary financial-services engineering. Structure: what the paper found (figures with qualifiers); a valid signature does not prove two records agree (deterministic gate vs small local model judges; FCA good/poor practice as context); the same seam in software (mapping table, labelled hypothetical); four requirements leaders can set; where Mneme fits and where it does not.

Deviations from the chat's scope, with reasons:
- Title changed from "A Valid Transaction Is Not Necessarily an Authorised Transaction..." to the report-anchored paper title (ADR-015; spine is the paper) and to avoid the queued #357 frame.
- "Authority preservation", the five named principles and the four-domain (application/infrastructure/runtime/payments) model were not introduced as terms: the terminology lock (PUBLISHING.md) requires an amendment for new terminology. The article uses the paper's own term "bound" with attribution and plain language otherwise.
- Decision Engineering not used: it would require the full-form qualifier plus disambiguation; the article does not need it.
- The chat's 2,000-2,500 words trimmed to ~1,550 (density).
- Infrastructure and runtime governance, OPA, admission controllers dropped: no shipped Mneme capability; PUBLISHING (2026-11-30 amendment) forbids implying runtime enforcement of agent tool authority.
- "Mneme AgentRuntime experiment" not cited: the only AgentRuntime item in the repo is the Open Architecture profile `/open-architecture/agentruntime/`, an "exploratory, not validated" decision profile of a third-party library (II Agent Runtime). It is not an experiment on authority or binding and supports no claim here.
- TrueLayer / Papa John's / Lloyds / NatWest pilot dropped: only a secondary source (TNW) was fetched, the NatWest role varies by outlet, and the article does not need it.
- Mastercard, Visa-BioCatch, Black Friday, business AI usage items out (unsourced, per orchestrator).

Title alternatives considered: the chat's "A Valid Transaction Is Not Necessarily an Authorised Transaction: The Governance Gap in Agentic Systems"; "When AI Agents Lose the Original Authorisation"; "SoK: ...Crypto Wallets: Authority Lost in Handoffs".

## Key facts, figures, sources

All checked 2026-12-07 against the saved PDF text (`sources/sok-trust-boundaries.txt`, arXiv 2612.03456v1) and the step B extracts.

| Claim | Source URL | Verified? |
|---|---|---|
| Title verbatim; authors You, Joshi, Kuehlkamp, Nabrzyski; University of Notre Dame; arXiv cs.CR v1, 2 Dec 2026; preprint | https://arxiv.org/abs/2612.03456 | verified (title page; arXiv stamp) |
| Protocols: Google AP2, ACP, Visa TAP, Coinbase x402; approval names merchant and price, wallet signs stablecoin transfer naming address and amount; question whether any party checks they match | same | verified (Abstract) |
| Definition of bound (authority states it, each hand-off preserves or checks it, cannot change before transfer; audit record needs independent witness) | same | verified (Abstract) |
| 6 protocol combinations (end-to-end routes; Sec 4 "A composition is one end-to-end route"); 29 facts split 4/14/4/4/3 (Sec 5 intro); 41 specification and code files at exact versions, 4 of 29 fact classifications bound, none of the four combinations carrying a payee address binds it | same | verified (Abstract; Sec 1 contributions). "None of 4" is the paper's wording, not "0/4". |
| 41 files from 9 official repositories; one x402 file listed twice (two schemes) | same | verified (Sec 4; Appendix A file table has 42 rows, one x402 file twice, so 41 distinct, per audit round 1) |
| AP2 x402 sample: SDK drops merchant's address when building the payment-method record; two synthetic cases stopped before signing; selected provider code prepared a configured address and 12.50 units of USDC; no funds moved | same | verified (Abstract; Sec 1 running example: "The check ended before signing or moving funds") |
| "A signature authenticates one record. Agreement between records requires a separate check." | same | verified (Sec 1, p.1), verbatim |
| Signature-only verifier accepted all six cases; deterministic comparison matched all 4,096 generated gate decisions; mock signer | same | verified (Sec 9.1: "signature-only verifier accepted all six cases"; "X6 also matched all 4096 generated gate decisions"; "The mock signer only recorded a call") |
| Judges were small local models: Qwen3.5 4B, Mistral, Llama 3.2 | same | verified (Sec 9.2 Ollama tags `qwen3.5:4b`, `mistral:latest`; X6 Mistral and Llama 3.2; Acknowledgments) |
| Exploratory X5b: substituted address only, no approved payee in prompt: both models (Qwen, Mistral) approved all 12 under P1 and P2; with payee (P3) flagged all 12 | same | verified (Sec 9.2, "A demonstration") |
| X6 replication: with payee in P3, Mistral 117/144, Llama 129/144, below frozen 90% threshold | same | verified (Sec 9.2 X6; Appendix C table) |
| Lessons: give the gate the approved payee, compare deterministically; supplying anchor improves but does not make model judgments reliable enough to replace equality checking; verification is advisory until execution | same | verified (Sec 11.1 lessons 2 and 3) |
| Candidate profile of eleven checks | same | verified (Abstract; Sec 10) |
| FCA published good and poor practice examples for personal AI agents, 30 Nov 2026; improvement areas include agents entering transactions without appropriate consumer approval and firms letting an agent instruct payments without considering consent | https://www.fca.org.uk/publications/good-and-poor-practice/personal-ai-agents | verified (step B fetch; page date 30/11/2026; paraphrased) |

Cut as unverified or out of scope: TrueLayer pilot and NatWest role; Mastercard, Visa-BioCatch, Black Friday, usage patterns; "Google AP2 addresses authorisation through cryptographically verifiable mandates" (verified on ap2-protocol.org but not needed); any claim about large hosted models, card or bank rails.

## Mneme claims and maturity

Checked against `/docs/how-enforcement-works/`, `/setup/claude-code/` and `/setup/ci/` ("Tested with mneme-hq 0.11.0"; `scripts/core_version.json` = 0.11.0).

| Claim | Class |
|---|---|
| Mneme applies the pattern to one class of decision: architecture decisions in a repository, checked against changes by agents and people | SHIPPED (scope statement) |
| Does not check payments, wallets or runtime agent actions | statement of limitation |
| Compiles ADRs into `.mneme/project_memory.json` | SHIPPED |
| Enforced only with an active typed rule (exact text, optional paths); a decision without one blocks nothing | SHIPPED |
| Refund example: an exact-text rule forbidding the provider SDK's import name in the orders service would catch the change | SHIPPED (FORBID_LITERAL with include_paths; hypothetical scenario labelled) |
| Rule read from the file, not the agent's context; exact-text rules apply regardless of retrieval, so a never-retrieved decision can still block | SHIPPED (how-enforcement-works: "literal rules operate corpus-wide regardless of retrieval score"; "A decision that was never retrieved can still block") |
| Claude Code hook refuses Edit/Write/MultiEdit that breaks an active rule before the file changes; most shell writes checked at end of turn; fails open by default | SHIPPED |
| CI runs `mneme check` on every text file a PR adds or modifies, fails on a broken rule, where made a required check | SHIPPED |
| Verdict names the decision; `mneme check --json` records the rule and decision version (`rule_id`, `decision_version_id`) | SHIPPED (0.11.0; shown in /setup/ci/ expected output) |
| Mneme enforces encoded rules, not whole-system architectural conformance; a decision must be written as a rule first | SHIPPED (limitation) |
| Four requirements (name the anchor, give the gate the record, compare deterministically, check late and keep evidence) | CONCEPTUAL (advice, not product claims) |

Not claimed: payments capability, runtime enforcement, OPA or infrastructure enforcement, resolver use in enforcement, approver identity, any tested integration with the paper's protocols.

## Positioning constraints

Paper described as a preprint; findings limited to examined combinations and versions, crypto-wallet settlement, synthetic local tests, small local models. Analogy to coding labelled as analogy, not a finding. No claim that Mneme governs financial transactions. No new terminology.

## Non-insight site edits requested

None. (The chat's cluster, use-case refresh and roadmap items are tracked privately.)

## Open questions

- Title length: the report-anchored title is 100 chars (entity alone 72), above the `seo_check.py` 70-char warning. Alternative if the orchestrator prefers not anchoring: "Agent Payment Protocols Leave the Payee Unbound: Lessons for Coding Agents" (Research, not report-anchored).
- Not run: `new_article.py` (writes into the repo), register/OG scripts.
