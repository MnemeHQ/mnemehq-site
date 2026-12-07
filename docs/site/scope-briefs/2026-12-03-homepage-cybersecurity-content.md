# Scope brief: Post-Homepage Cybersecurity Content

Status: **built (re-angled), queued 2026-12-15 (#408)**. Claim audit: 3 passes ending VERDICT: PASS; cold read PASS after 2 rounds; owner approved.

| Field | Value |
|---|---|
| ChatGPT chat | `Post-Homepage Cybersecurity Content` |
| Created / last updated (UTC) | 2026-12-03 / 2026-12-03 |
| Shape | 1 user turn, 3 assistant turns; the third repeats sections 2-11 of the second, no scope change. Captured complete by step A (transcript.md, 4 turns). |
| Repo check | Closest pages: `ai-accelerating-cybersecurity-migration-problem` (2026-08-30, generic "AI accelerates cyber; fixing debt means migrations; agents run them", anchored on the Aug 27 collective-defense letter); `migration-guardrails-for-ai-coding-agents` (FORBID_LITERAL migration patterns, incl. "deprecated APIs do not appear in new code"); `why-ai-coding-agents-copy-legacy-architecture`; `zero-trust-for-ai-agents-architectural-governance` (mentions "cryptographic identity" only). `git grep -il "post-quantum\|cryptograph\|ML-KEM\|PQC"` over `site/insights site/use-cases site/concepts site/docs`: only the zero-trust article (incidental). No page covers post-quantum cryptography. Queued PRs (#362, #361, #358, #357, #356, #355, #347, #343, #341): none on cryptography; #357 (SAP GitHub security incident) is security but about credentials vs approved change, no overlap. |

## Verdict: re-angle (premise of the proposed article was partly wrong)

The chat's article, "When AI Finds Vulnerabilities Faster Than Organisations Can Govern Their Fixes", rests on "the December 2 joint industry announcement" of "cyber security flaws". Step B and this step found:

1. The Dec 2 industry item is the "Joint statement on transition to post-quantum cryptography": support for US government guidance to move to the NIST PQC standards. It announces no flaw.
2. Signatories: nine on the Anthropic and OpenAI pages (Amazon, Anthropic, Apple, Cloudflare, Google, Meta, Microsoft, OpenAI, Oracle); CNBC lists eight (no Meta). The article uses the primary-page list.
3. The Dec 5 Anthropic/OpenAI statement says the weaknesses behind the Dec 2 government statement are unrelated to Anthropic's Nov 30 lattice papers. The chat treated them as one story. The article keeps the three items separate and says so.
4. The generic thesis ("AI accelerates vulnerability discovery; organisations must enforce the fixes") is already served by `ai-accelerating-cybersecurity-migration-problem`. Publishing it again would cannibalise.

Supported re-angle, taken: a post-quantum cryptography migration is a multi-year engineering decision; mid-migration, AI coding agents copy the classical (RSA) code they see most; scanners have nothing to flag; the decision must be written, scoped, phased and its exact parts enforced where agents write and in CI. This is the chat's own item 5 ("risk of AI agents reintroducing deprecated patterns") and its "Governing cryptographic migrations with AI coding agents" pillar entry, narrowed to the one supported news hook.

Out of scope here (separate page work, not an insight): the homepage mention ("Security decisions must hold at AI speed") and the update of `/use-cases/security-compliance-guardrails/`. Note: the chat's homepage copy and the use-case critique predate the 2026-11-30 "Architectural Security Governance" amendment and the rewritten use-case page (now titled "Architectural Security Governance for AI Code"); re-check before any homepage work. The proposed crypto-regression experiment, outreach, ABM and competitive items are tracked privately.

## Build card

| Field | Value |
|---|---|
| Kind | insight |
| Title | Post-Quantum Cryptography: The Migration AI Coding Agents Can Undo |
| Slug | `post-quantum-cryptography-migration-ai-coding-agents` |
| Report-anchored (ADR-015) | no (topic-first title; the Dec 2 joint statement is the news hook, not the spine). Entity "Post-Quantum Cryptography" still leads all title fields. |
| Topic hub | software-migrations-modernization |
| Content type (`--type`) | Analysis |
| OG headline | Post-quantum migration needs enforced decisions (5 words) |
| Editorial gate | pass: distinct query ("post-quantum cryptography migration AI coding agents"; no PQC page exists) and named-source entry point (Dec 2 joint statement, Dec 2 NSA/CISA/ONCD statement, Dec 5 Anthropic/OpenAI statement); supports the migration cluster through internal links. |
| Five questions | Changed: US government and nine companies urged faster migration to NIST PQC standards; Anthropic and OpenAI moved their own to H1 2027. Matters: the migration runs for quarters to years with classical and PQC code side by side. Breaks: agents copy the majority RSA pattern into new code; tests pass, scanners have nothing to flag; the inventory regrows. Do: write the decision with scope, phase end conditions, turn exact parts into rules, check at agent write and in required CI, protect decision files, recount per phase. Governance: a path-scoped exact-text rule fails new classical key-generation calls outside the not-yet-migrated modules; limits stated. |
| Cannibalisation | `find_overlap.py "Post-Quantum Cryptography Migration: The Decision AI Coding Agents Must Not Regress" --keywords "post-quantum cryptography,PQC migration,ML-KEM,AI coding agents,cryptographic migration,deprecated algorithms"`: 83.5 `migration-guardrails-for-ai-coding-agents`; 59.7 `why-ai-coding-agents-copy-legacy-architecture`; 56.7 `ai-coding-agent-guardrails`; 56.0 `loop-engineering-ai-coding-agents`; 55.2 `ai-coding-agents-financial-services-audit-trail`. Original title run: 70.2 `agentic-resource-discovery-agent-governance`; 52.6 `ai-accelerating-cybersecurity-migration-problem`; 46.8 `/use-cases/financial-services-security-architecture/` and `/use-cases/healthcare-security-architecture/`. Read the two top migration hits and the cyber-migration article in full: none mentions cryptography; matches are on generic "AI coding agent / migration" terms. **Verdict: re-angle** (PQC-specific: named Dec 2026 statements, ML-KEM/ML-DSA, RSA call sites, phase-scoped exclusion), linking to the general pieces rather than restating them. Original thesis: **drop** (served by `ai-accelerating-cybersecurity-migration-problem`). |
| Cross-links | Body links `why-ai-coding-agents-copy-legacy-architecture`; reciprocal suggestions from `ai-accelerating-cybersecurity-migration-problem`, `migration-guardrails-for-ai-coding-agents`, `why-ai-coding-agents-copy-legacy-architecture` (in meta.json). CTAs to `/audit/`, `/setup/ci/`. |

## Draft quality gate (filled at build time)

| Check | Result |
|---|---|
| Audit round 1 | Claim audit VERDICT: FIX (B1 alias import showed python-rsa; B2 unsourced scanner claim; B3 agent copying stated as fact; S1-S4). All applied with the auditor's replacement text: B1 uses the run fixture's `from cryptography.hazmat.primitives.asymmetric import rsa as r` (PASS reproduced on 0.11.0); B2/S1 cite NIST IR 8547 (https://csrc.nist.gov/pubs/ir/8547/final, deprecate 2030 / disallow 2035); B3 hedged in lede, H2, body and FAQ 3; S2 papers 'led by' a quantum-algorithm paper; S3 'all three statements'; S4 hook fails open by default. Cold read FIX applied: heading now 'Four ... announcements'; Mneme defined in the mid CTA; CI expanded; CODEOWNERS and required check glossed; Claude Code, hook and Edit/Write/MultiEdit introduced; 'excluded' explained. Awaiting re-audit and re-read. |
| Audit round 2 (fresh) | `audit-final.md` VERDICT: FIX (B1: only the Dec 2 statement names NIST standards as destination; S1 RSA-2048 acceptable through 2030, disallowed after 2035; S2 'recent advances' x2; S3 press-coverage claim cut; S4 FAQ 3 reasoning frame in body and faq.json; S5 required code-owner review). All applied verbatim; log in changes-round3.md. 16 Mneme claims SHIPPED/CONCEPTUAL, none overclaimed; behaviour reproduced on 0.11.0. |
| stop-slop score (/50, pass >= 35) | 36/50 after round 1 (was 37);  (directness 8, rhythm 7, trust 8, authenticity 7, density 7). One revision: cut "it helps to keep them apart", a negative-opener sentence, and a pull-quote closer ("finish instead of refilling itself"). |
| `lint_prose.py` | errors: 0; warnings: 1 after round 1 (1,613 words, avg 15.2 words/sentence, 5% over 30, Flesch 56). Justified: `ML` flagged because the linter reads "ML-KEM"/"ML-DSA" as acronym "ML"; both full names are expanded at first use as hyphenated standard names. |
| Cold read: thesis as restated | Restated by the second cold read (`coldread-2.md`); COLDREAD: PASS after 2 rounds |
| Cold read: unclear terms, and how resolved | Resolved across two cold-read rounds. Defined at first use: NSA, CISA, ONCD, PQC, NIST, ML-KEM, ML-DSA, RSA, SAST, ADR, TLS, FORBID_LITERAL. |

## Agreed scope

Final chat scope: flagship article on the Dec 2 announcement, AI vulnerability discovery, propagating security decisions, agents reintroducing deprecated patterns, independent enforcement, Decision Engineering. Re-angled as above. Decision Engineering is not used in the draft (not needed; avoids the disambiguation load). Audience: engineering leaders and security architects running or planning a PQC migration. Structure: three announcements kept apart; migration as a long-lived decision; what breaks (labelled hypothetical); six actions; where Mneme fits with limits; short close; FAQ (4).

Title alternatives considered: the chat's title (premise wrong, cannibalises); "Post-Quantum Cryptography Migration: The Decision AI Coding Agents Must Not Regress" ("regress" is a locked-terminology risk vs "drift"); chosen 66 chars, entity first.

## Key facts, figures, sources

Checked 2026-12-07 (step B excerpts; Anthropic Dec 2 and Dec 5 pages, CISA statement, NIST and cryptography.io re-fetched with WebFetch by this step).

| Claim | Source URL | Verified? |
|---|---|---|
| Nov 30: Anthropic released four papers and a Lean formalisation on (quantum algorithms for) lattice problems | https://github.com/anthropics/formal-math/tree/main/lattices | verified (step B, repo README and file list; date Nov 30 per CNBC/CoinDesk in sources) |
| README: "The results are asymptotic, and the algorithms are not practical for the parameter sets of ML-KEM and ML-DSA." | same | verified (step B, README verbatim) |
| Dec 2 NSA/CISA/ONCD joint statement: "discoveries that impact the security of some cryptography currently in use"; "do not present an immediate and widespread threat to that cryptography" | https://www.cisa.gov/news-events/news/joint-statement-recent-advances-cryptographic-and-cybersecurity-capabilities | verified (re-fetched; dated December 02, 2026; issuers ONCD, NSA, CISA). Note: the statement's term is "SI" (Super Intelligence) companies; the article says "companies" and avoids the term. |
| Dec 2 joint statement on transition to post-quantum cryptography; nine signatories; supports US guidance to move to NIST PQC standards and "accelerate the migration as soon as possible"; announces no flaw | https://www.anthropic.com/news/joint-statement-post-quantum-cryptography (also https://openai.com/index/joint-statement-post-quantum-cryptography/) | verified (re-fetched; nine signatories incl. Meta; CNBC's eight-company list not used) |
| Dec 5 Anthropic+OpenAI: weaknesses found separately while testing unreleased models, in underlying mathematics of some widely used cryptography; unrelated to lattice papers; do not affect NIST PQC standards; own migration moved "from several years out to the first half of 2027" | https://www.anthropic.com/news/joint-statement-cryptography | verified (re-fetched) |
| NIST finalised first PQC standards Aug 2024; ML-KEM = Module-Lattice-Based Key-Encapsulation Mechanism (general encryption/key establishment), ML-DSA = Module-Lattice-Based Digital Signature Algorithm (signatures) | https://www.nist.gov/news-events/news/2024/08/nist-releases-first-3-finalized-post-quantum-encryption-standards | verified (fetched; Aug 13, 2024; FIPS 203/204) |
| RSA and elliptic-curve algorithms are quantum-vulnerable; NIST deprecates them after 2030 and disallows after 2035; 2048-bit RSA allowed until 2030 | https://csrc.nist.gov/pubs/ir/8547/final | verified by claim audit round 1 (NIST IR 8547 final, §2.1.1, §4.1.1-4.1.2, Table 2) |
| pyca/cryptography RSA import and `rsa.generate_private_key(` call form | https://cryptography.io/en/latest/hazmat/primitives/asymmetric/rsa/ | verified (fetched) |

Cut: NSA press release and CSA PDF (403; not cited); Cloudflare X post; AWS Continuum (not needed); CIRG assessment (not needed); CNBC signatory count.

## Mneme claims and maturity

Checked against `/docs/how-enforcement-works/`, `/setup/claude-code/`, `/setup/ci/` (both "Tested with mneme-hq 0.11.0"), `scripts/core_version.json` = 0.11.0, and reproduced in a clean venv (`mneme-hq==0.11.0`, scratchpad fixture `pqc-fixture/`, 2026-12-07).

| Claim | Class |
|---|---|
| Open-source tool that enforces architecture decisions on code changes once written as a rule | SHIPPED |
| A decision is enforced only when it has an active rule a machine can check | SHIPPED |
| FORBID_LITERAL: exact, case-sensitive text, optional include/exclude paths | SHIPPED (how-enforcement-works) |
| Rule `rsa.generate_private_key(` with include `services/**`, exclude `services/legacy_auth/**`: FAIL in `services/payments/`, verdict names ADR; EXCLUDED and PASS in `services/legacy_auth/` | SHIPPED, reproduced 0.11.0 (FAIL exit 2; PATH EXCLUDED, PASS exit 0) |
| Alias `from cryptography.hazmat.primitives.asymmetric import rsa as r` / `r.generate_private_key(` passes | SHIPPED limitation, reproduced 0.11.0 (PASS) |
| Claude Code hook refuses Edit/Write/MultiEdit before the file changes; most other shell writes checked at end of turn, agent sent back | SHIPPED (/setup/claude-code/) |
| CI runs `mneme check` on every text file a PR adds or modifies, fails PR on broken rule; blocks merge only as required check | SHIPPED (/setup/ci/) |
| Does not understand cryptography: no algorithm negotiation, key size, or PQC correctness checks; no replacement for inventory, scanner or cryptographer | SHIPPED (stated limitation) |
| Not run on a real post-quantum migration | statement of fact |

Not claimed: SAST/SCA replacement, semantic detection, infrastructure/runtime enforcement, Decision Index, supersession mechanics, tested integration with any crypto tool.

## Positioning constraints

No "Mneme is a cybersecurity product". "Architectural Security Governance" pillar name not used (not needed). Security claims kept literal (rule kind and what it matches), per the 2026-11-30 amendment.

## Non-insight site edits requested

Homepage cybersecurity mention and security use-case update: out of scope for this insight; separate page work under `publish-page` if pursued.

## Open questions

- Confirm the re-angle and title with the owner (the chat asked for a broader cybersecurity flagship).
