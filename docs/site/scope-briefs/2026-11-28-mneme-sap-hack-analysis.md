# Scope brief: Post-Mneme SAP Hack Analysis

Status: **gathered, drafted (not built)**. Revision 2 (2026-11-30): cold read done and fixed; claim audit round 1 FAIL, fixes F1-F4 applied verbatim; re-audit pending.

| Field | Value |
|---|---|
| ChatGPT chat | `Post-Mneme SAP Hack Analysis` |
| Created / last updated (UTC) | 2026-11-28 / 2026-11-28 |
| Shape | 4 user turns, read in full 2026-11-29; two "Show more" expanded, truncation check passed (none remaining). Turn 3 ("Scope content") set the final scope: one flagship insight now; a concept page, use case, guides, comparison and demo are later and not scoped here. |
| Repo check | No existing page mentions SAP (`git grep -i -E "\bSAP\b" -- site/insights`: no hits). Closest theses: `/insights/zero-trust-for-ai-agents-architectural-governance/` (June 2026, verify the diff, not only the agent), `/insights/claude-code-review-trusted-decision-boundary/` (October 2026, a pull request must not rewrite the rules that judge it), `/insights/agentic-infrastructure-attack-surface/` (May 2026, npm and tooling compromises as an attack surface), `/concepts/engineering-decision-governance/`. |

## Build card

| Field | Value |
|---|---|
| Kind | insight |
| Title | SAP's GitHub Security Incident: A Valid Credential Is Not an Approved Change |
| Slug | `sap-github-security-incident-decision-governance` |
| Report-anchored (ADR-015) | yes: entity = "SAP's GitHub Security Incident". The incident is the article's spine. The entity deliberately does not say "token": stolen tokens are reported by one insider, not confirmed by SAP. "GitHub" is supported by SAP's internal letter to staff (reported by dpa). The hook is a general principle, not a claim about what happened. Precedent for a named external event with entity-first title: `claude-code-review-trusted-decision-boundary`, `zero-trust-for-ai-agents-architectural-governance` (both Analysis). |
| Topic hub | architectural-governance |
| Content type (`--type`) | Analysis (primary object is a named incident) |
| OG headline | SAP's GitHub Incident: Credentials Are Not Approval (7 words) |
| Eyebrow | Analysis · Architectural governance · 8 min read |
| Meta description (draft, 150-160 chars, to fit at build) | SAP confirmed a security incident on 26 Nov 2026; insiders report stolen GitHub tokens. A valid credential does not make a change one your decisions allow. |
| Editorial gate | pass: named-source entry point (a breaking, searchable incident) plus new evidence for the decision-governance thesis (a valid credential passes identity and authorization checks and says nothing about whether a change follows recorded decisions). Not a reframe of an announcement: the article states what each control layer covers and what it misses, and names the GitHub settings that protect the decision files. |
| Five questions | Changed: SAP confirmed suspicious activity (26 Nov) that its internal letter placed inside GitHub; insiders report stolen employee tokens used to copy and alter code. Why it matters: a stolen token passes identity and authorization checks. What breaks: hooks on developer machines never run for an attacker; a pull request that edits the decision files can rewrite what CI checks; direct pushes skip CI. What teams should do: list who can change decisions; required code-owner review on ADRs, decision file, CI workflow and CODEOWNERS; require pull requests and the check; restrict bypass; keep verdicts. How governance helps: a required server-side decision check fails a pull request that breaks a recorded, machine-checkable decision, whoever holds the token. |
| Cannibalisation | `find_overlap.py "SAP's GitHub Token Incident: Valid Credentials, Unapproved Changes" --keywords "sap security incident,stolen github tokens,engineering decision governance,source code tampering,decision integrity"`: 66.7 /concepts/engineering-decision-governance/; 39.6 beyond-security-by-design-governance-by-design; 37.2 github-copilot-usage-based-billing-review-economics; 35.7 /open-source-ai-coding-agent-governance/; 34.6 /integrations/github-actions/; 32.4 pr-review-is-becoming-incident-response. Chat-title run (`"When Trusted Credentials Produce Untrusted Code"`): 63.2 concept page; 29.7 reverse-engineering-architectural-decisions-research; 29.6 from-decision-records-to-decision-governance. Body greps: `SAP` 0 hits; `stolen token\|token theft\|stolen credential` 0; `supply chain` 2 (agentic-infrastructure-attack-surface, rise-of-agentic-engineering-education); `shai-hulud\|teampcp\|tj-actions\|codecov\|solarwinds` 0; `trusted-decision-boundary` and `zero-trust-for-ai` linked from 6-8 pages each. Concept page (66.7) read: defines the term; the article links it and does not redefine it. Verdict: **re-angle** against zero-trust-for-ai-agents-architectural-governance (same "permitted actor, unverified change" thesis applied to agents): this article is the incident entry point and adds what that piece does not cover: stolen human credentials, hooks never running on an attacker's machine, protecting the decision files themselves, and a five-layer map. It links both prior pieces and does not restate their arguments. Batch overlap: the sibling drafts in this batch (toolchain vendor risk, governance vendor continuity, low-code, others) do not mention SAP or credentials (`grep -l -i "SAP\b\|stolen token\|credential" */body.html`: none). |
| Cross-links | Out: /concepts/engineering-decision-governance/, zero-trust-for-ai-agents-architectural-governance, claude-code-review-trusted-decision-boundary, /setup/software-factory/, /setup/ci/, /docs/decision-index/, /audit/. Reciprocal in (proposed): zero-trust-for-ai-agents-architectural-governance, claude-code-review-trusted-decision-boundary, agentic-infrastructure-attack-surface. |

## Draft quality gate (filled at build time)

| Check | Result |
|---|---|
| stop-slop score (/50, pass >= 35) | Revision 2: 36/50 (directness 8, rhythm 7, trust 7, authenticity 7, density 7); the cold-read definitions and the early disclaimer add some hand-holding and length, and the meta opener "Two terms first" was cut. Revision 1: 37/50 (directness 8, rhythm 7, trust 7, authenticity 7, density 8). Fixes during scoring: removed meta lines ("The point fits in one sentence", "The principle behind all four is short"), two "actually", an unsupported "most teams have not yet made it machine-checkable" (replaced with "no public report says anything about the decision governance layer at SAP"), and "see every change" (direct pushes skip CI). |
| `lint_prose.py` | Revision 2: errors: 0; 1,476 prose words (about 2,190 including tables and FAQ), avg 15.1 words/sentence, 5% over 30, Flesch 57; same two justified warnings (SAP, HQ). Revision 1: errors: 0. 1,233 prose words (about 1,940 including tables and FAQ), avg 14.0 words/sentence, 3% over 30, Flesch 58. Two warnings, justified: "SAP" is a company name, "HQ" is part of the publisher's proper name "Mneme HQ". ADR, CI, SAST, SCA, JSON (code term) and dpa (glossed as the German news agency) are expanded or glossed at first use. |
| Cold read: thesis as restated | Round 1: "A stolen but valid GitHub token passes identity and authorization checks, so teams also need a separate check that each change follows their recorded engineering decisions, with the decision files protected by code-owner review and branch rules, though no tool covers everything." Matches the brief. Cold reader found no implication that Mneme would have stopped the incident, but noted the disclaimer came only at the end. |
| Cold read: unclear terms, and how resolved | Round 1 fixes in revision 2: Mneme disclaimer (not a security product; nothing suggests it would have prevented, detected or contained the incident) moved up to right after the incident section, and the Mneme section now refers back to it; "decision check" and "decision file" defined before the CODEOWNERS bullets; "typed rule" glossed at first use (scenario intro); `FORBID_NUMERIC_ABOVE` sentence cut; "whose" antecedent fixed (Decision Index is a section of the memory file); the two quietly failing rows named (direct push; PR that edits the decision file); scenario cell "Not applicable" changed to "Outside its scope"; step 1 added: rotate, scope and revoke tokens (GitHub fine-grained tokens limited to chosen repositories); step 4 given a Celery example; step 5 says upload output as CI artifacts and set retention (GitHub default 90 days); abstract principle sentence rewritten concretely. Not changed: Decision Index, mneme-hq 0.11.0, Project Granite and the Audit CTA are linked or quoted and left as is; "bypass" overstatement handled by F3. |
| Claim audit | Round 1 (2026-11-30): **FAIL**, four flags, fixes applied verbatim in revision 2: F1 (constraint-only `FORBID_DEPENDENCY` decisions are checked: WARN, and strict CI fails on WARN), F2 (decision version named for typed rules only), F3 ("no account can push past" replaced; admins bypass branch protection by default unless "Do not allow bypassing the above settings" is enabled), F4 ("did not answer detailed questions" attributed to Cybersecurity News). Signing-key row attribution kept as "Handelsblatt, as summarised by SecurityWeek". Re-audit pending. |

## Agreed scope

Thesis (from turn 3): a valid credential does not guarantee that a change conforms to approved engineering decisions. Authentication establishes who may make a change; decision governance establishes, separately, whether the change is allowed. Corollary: the identity allowed to implement a decision should not, by that fact alone, be allowed to change it.

Audience: engineering leaders (CTO, VP Eng, heads of platform and security engineering).

Structure as drafted: what SAP has confirmed vs reported vs unknown (table with sources and dates) → a valid credential answers one question → the agent question does not change the control (hooks run on the agent's machine; an attacker's machine runs none) → what if the attacker can edit the rules (software-factory guide; CODEOWNERS + required code-owner review + required PRs and checks + restricted bypass; link, not restate, the trusted-decision-boundary piece) → five layers, five questions (identity, authorization, decision governance, application security, release integrity) → one stolen token, six changes (illustrative table, labelled not a reconstruction) → what to do now → where Mneme fits (with explicit non-claims) → CTA (Architecture Protection Audit) → FAQ (4).

Title alternatives considered: the chat's "When Trusted Credentials Produce Untrusted Code" (not entity-first; ADR-015 applies because the incident is the spine); "SAP's GitHub Token Incident: ..." (states a reported fact as the entity; rejected); "SAP's GitHub Security Incident: Valid Credentials, Unapproved Changes" (implies changes were made and unapproved, which is reported only). Chat slug `engineering-decision-integrity` not used: "engineering decision integrity" is not an admitted term (terminology lock), so the article uses plain English and links the admitted "engineering decision governance".

Later pillar items from the chat (concept page "Engineering Decision Integrity", DevSecOps use case, guides, comparison, demo) are not scoped here; a new concept term would need a terminology amendment first. Off-site and outreach follow-ups are tracked privately.

## Key facts, figures, sources

Checked 2026-11-29/30 against the live pages. Reuters and BleepingComputer, which the chat cited, were not found on 2026-11-29; the claim audit (2026-11-30) found both now carry the story (BleepingComputer, 27 Nov: same SAP quote, spokesperson declined to share more). Neither adds a confirmed fact, so neither is cited in the body. No newer SAP statement found as of 2026-11-30 (SAPinsider 28 Nov, CSA note 29 Nov). The orchestrator's "confirmed 27 Nov" is the date of the main English coverage; SAP's statement came on the evening of Thursday 26 November (dpa timestamp 23:02, 26 Nov; Handelsblatt and TNW say "Thursday evening"). The article says 26 November for the statement and 27 November for SecurityWeek.

| Claim | Source URL (no `?utm_source`) | Verified? |
|---|---|---|
| SAP identified suspicious activity, took measures to protect customers; "found no evidence of unauthorized access to customer business data" (quoted, 12 words); SAP gave no attack details | https://www.securityweek.com/sap-confirms-cyberattack-source-code-reportedly-compromised/ (Eduard Kovacs, 27 Nov 2026) | verified |
| SAP statement on Thursday evening, 26 Nov; Spiegel reported first; SAP gave no details on attack path or perpetrators | https://www.handelsblatt.com/technik/ki/sap-it-sicherheitsvorfall-kunden-fordern-lueckenlose-aufklaerung/100273138.html (27 Nov 2026) | verified |
| SAP internal letter placed activity "innerhalb unserer Plattform für Entwicklerproduktivität und Softwarebereitstellung GitHub"; staff asked to check whether to change access credentials; dpa article 26 Nov 23:02 | https://www.sueddeutsche.de/wirtschaft/softwarekonzern-sap-haben-verdaechtige-aktivitaeten-identifiziert-dpa.urn-newsml-dpa-com-20090101-261126-930-57534 | verified |
| Insider (Der Spiegel, 26 Nov): employees' authentication tokens obtained and used to copy and alter source code on GitHub | Der Spiegel https://www.spiegel.de/netzwelt/sap-wird-opfer-von-hackerangriff-a-6648b5ce-5d74-48dc-86ea-9469705bb91d returned HTTP 471 (paywall/bot block); claim verified via SecurityWeek, Handelsblatt and https://thenextweb.com/news/sap-security-incident-github-breach (27 Nov) | verified as reported (secondary); Spiegel original not read |
| Possible agentic AI use (Spiegel internal sources), unconfirmed | SecurityWeek; TNW; https://cybersecuritynews.com/sap-security-incident/ (27 Nov) | verified as reported; unconfirmed by SAP |
| Detected the week before; internal name "Project Granite"; emergency measures affected many teams (company sources) | Handelsblatt (above) | verified |
| Replaced signing keys, limited GitHub access, suspended automated development operations | SecurityWeek, attributing to Handelsblatt | verified in SecurityWeek; **not found in the Handelsblatt text accessible on 2026-11-29** (may be paywalled or in a later version). Article attributes it as "Handelsblatt, as summarised by SecurityWeek". Claim audit to recheck. |
| SAP declined detailed questions | cybersecuritynews.com (above) | verified |
| Unknowns: how tokens were obtained; which repositories; public or proprietary code; what was changed; whether altered code reached a build or customers (no report says it did); start of access; actor; AI role | SecurityWeek, Cybersecurity News, dpa, CSA research note https://labs.cloudsecurityalliance.org/research/csa-research-note-sap-source-code-token-compromise-20261129/ | verified as unknown as of 2026-11-29 |
| GitHub fine-grained personal access tokens can be limited to specific repositories ("Each token can be further limited to only access specific repositories") | https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens | verified 2026-11-30 |
| GitHub stores build logs and artifacts for 90 days by default, configurable | https://docs.github.com/en/actions/how-tos/manage-workflow-runs/remove-workflow-artifacts | verified 2026-11-30 |
| Repository admins bypass branch protection rules unless "Do not allow bypassing the above settings" is enabled (claim audit F3) | https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches | verified in claim audit |
| "SAP did not answer detailed questions" (attributed in body, F4) | https://cybersecuritynews.com/sap-security-incident/ | verified |
| CODEOWNERS automatically requests review; requiring approval needs "Require review from Code Owners" in branch protection; define an owner for the CODEOWNERS file itself | https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners | verified |
| CUT: Nov 19 detection date | one secondary outlet only (via search summary) | not used |
| CUT: Gentlemen ransomware leak-site listing (late Oct) and April 2026 SAP npm package compromise ("Mini Shai-Hulud", TeamPCP) | SecurityWeek; CSA note | separate episodes with no reported link; cut to avoid conflation |
| CUT: SAP considering 10,000 job cuts; BSI warning on AI attack tools | TNW | off-scope |

Still unconfirmed about the incident (as of 2026-11-30): token theft, copying and alteration of code, AI or agentic AI involvement, the signing-key / GitHub-access / build-pause measures, the detection date, repositories affected, whether non-public code was reached, and whether any altered code shipped. Recheck SAP and the press before publication; update the table if SAP publishes details.

## Mneme claims and maturity

Checked against mneme-hq 0.11.0 (`scripts/core_version.json`; tag `v0.11.0` in MnemeHQ/mneme, CHANGELOG), `site/setup/software-factory/`, `site/setup/ci/`, `site/setup/claude-code/`, `site/docs/decision-index/`, `site/docs/how-enforcement-works/`, `site/docs/how-to/fail-pull-request-that-breaks-adr/`.

| Claim | SHIPPED / VALIDATED EXPERIMENT / PLANNED / CONCEPTUAL |
|---|---|
| Mneme HQ publishes the site and maintains Mneme, an open-source tool that stores architectural decisions in the repository and checks code changes against them | SHIPPED |
| Not a security product; does not detect or stop token theft or code copying; does not catch a harmful change that breaks no recorded decision; nothing suggests it would have prevented the SAP incident | explicit non-claim |
| ADR decisions compiled into `.mneme/project_memory.json`; its Decision Index is a versioned record of each decision | SHIPPED (0.10.0+) |
| A decision can carry a typed rule such as `FORBID_LITERAL` (exact text that must not appear in the files the rule covers); a decision with neither a typed rule nor a `FORBID_DEPENDENCY` constraint is not checked; a `FORBID_DEPENDENCY` constraint alone gives a warning, and CI's default strict mode fails the job on a warning (claim audit F1, v0.11.0 `adr_compiler.py`, `enforcer.check_prompt`, `cli.py`) | SHIPPED |
| CUT in revision 2 (cold read): `FORBID_NUMERIC_ABOVE` sentence | n/a |
| CI check runs on every text file a PR adds or modifies, whoever wrote it, fails the job on a violation; blocks merge only where required | SHIPPED (`/setup/ci/`) |
| CI does not cover pushes that skip pull requests, or branches where the check is not required | SHIPPED limitation (`/setup/ci/`) |
| For typed rules, the JSON verdict names the decision and decision version (`decision_id`, `decision_version_id`); constraint (WARN) violations carry `decision_id` only (claim audit F2); documented workflow uploads every verdict as an artifact | SHIPPED (`/setup/ci/` recorded output and workflow) |
| An agent (or account) that can edit an ADR, the memory file or the CI workflow can change what the check enforces; protect with code owners, required review, restricted bypass | SHIPPED docs statement (`/setup/software-factory/` step 4; `/setup/ci/`) |
| Hooks run in the agent's own session; an attacker's machine runs none of the team's hooks | general fact about client-side hooks; no Mneme claim beyond "hooks run where the agent runs" |
| Decision Index does not record who approved a decision; approvals belong in code-owner review, which Mneme does not provide | SHIPPED limitation (`/docs/decision-index/`) |
| Architecture Protection Audit shows which documented decisions a check protects | SHIPPED |
| Not claimed: `mneme-trusted-gate.yml` (pull_request_target, decision memory from the base commit) in MnemeHQ/mneme is the core repo's own shadow CI rollout, not a shipped customer feature; signed decision records, tamper-evident evidence and "decision governance integrity" roadmap items (private, proposed); fail-closed availability; compliance | n/a (excluded) |

## Positioning constraints

- Never claim or imply Mneme would have prevented, detected or contained the SAP incident. The article says so explicitly in "Where Mneme fits" and in the FAQ.
- Do not reposition Mneme as a security product; decision governance is framed as one layer among five.
- Keep confirmed / reported / unknown separate, with dates, in the body table and the FAQ.
- No "Decision Engineering", no "engineering decision integrity" as a defined term, no "bottleneck", no em dashes.
- "Engineering decision governance" linked to its concept page, not redefined.
- No roadmap issue numbers, private names or outreach targets.

## Non-insight site edits requested

None now. The chat's later pillar items (concept page, DevSecOps use case, guides, comparison, demo) are out of scope for this brief.

## Open questions

- Recheck the incident immediately before publication: SAP may publish details that move rows from reported to confirmed or refute them. Consider a dated "Updated" line if facts change after publishing.
- Handelsblatt signing-key / build-pause detail: confirm in the Handelsblatt original or keep the SecurityWeek attribution (claim audit).
- Der Spiegel original was not readable (HTTP 471); claims rest on reputable secondary reports that attribute them to Spiegel.

## Revision log

- 2026-11-30 rev 2: claim audit round 1 FAIL fixes F1-F4 applied verbatim; cold-read fixes applied (see quality gate); new GitHub facts verified (fine-grained token scoping, 90-day artifact retention). 1,476 prose words, slop 36, lint 0 errors. Re-audit pending.
- 2026-11-30 rev 1: first draft (1,233 prose words, slop 37, lint 0 errors). Calibration applied before handoff: removed "only decisions written with a typed rule are enforced" and "the rule that the hooks and CI enforce is FORBID_LITERAL" (untyped FORBID_DEPENDENCY yields WARN on 0.11.0).
