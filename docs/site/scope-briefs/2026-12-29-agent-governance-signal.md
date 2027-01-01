# Scope brief: Post-Agent Governance Signal

Status: **built**, queued for 2027-01-05 ([#549](https://github.com/MnemeHQ/mnemehq-site/pull/549), not yet labelled). Claim audits: rounds 1 to 3 FAIL, all blockers applied; a narrow round-4 check FAIL on one sentence, fixed with the auditor's text; final check PASS (2026-12-31, against mneme-hq 0.12.1). Two cold reads; the second matched the thesis.

| Field | Value |
|---|---|
| ChatGPT chat | `Post-Agent Governance Signal` |
| Created / last updated (UTC) | 2026-12-29 / 2026-12-29 |
| Shape | 10 messages, read in full through the API; truncation check passed (no collapsed turns). User turns: "Add to roadmap", "Scope srticle", "I like the alternative". The last turn changed the title to the alternative; the scope otherwise stands. The roadmap turn is internal and not recorded here. |
| Repo check | No page cites either Anthropic publication (`git grep -n -i -E "political economy\|multi-agent-governance\|scaling-agents\|43,000\|rule proliferation\|24 other tasks\|andrew hall\|zhengdong\|5,300 employees\|61,435" -- site`: only the unrelated `/demo/multi-agent-governance/` slug). Close pages: `organizing-intelligence-coordination-authority` (2026-12-17), `coordination-governance-multi-agent-systems` (2026-05-28), `anthropic-research-system-coordination-infrastructure` (2026-05-26), `multi-agent-coding-shared-context` (2026-10-14), `/concepts/multi-agent-architectural-drift/`, `/concepts/governance-provenance/`. |

## Build card

| Field | Value |
|---|---|
| Kind | insight |
| Title | When AI Agents Build Organizations: Who Governs Their Decisions? (owner-selected 2026-12-31; American spelling of the chat's "Organisations") |
| Slug | `ai-agent-rule-proliferation-decision-authority` (unique; keeps the narrow angle in the URL) |
| Report-anchored (ADR-015) | no: the owner selected a concept-first H1. The two Anthropic publications lead the description, lede and first section instead. |
| Topic hub | agent-infrastructure (same hub as the coordination-governance and Anthropic research-system pieces) |
| Content type (`--type`) | Research (primary object: Anthropic's empirical study of its own multi-agent systems) |
| OG headline | Who governs the rules agents write? (6 words) |
| Eyebrow | Research · Agent infrastructure · 7 min read |
| Editorial gate | pass: named-source entry point (two December 2026 Anthropic publications, no existing page) and new evidence for the decision-authority thesis (agent-invented rules spreading without a source; superseded rule still cited) |
| Five questions | Changed: Anthropic reports 43,000 concurrent agents on one internal platform and measured agents adding rules far faster than retiring them. Matters: agents follow written rules closely, so whichever rule they find becomes policy. Breaks: a one-off choice becomes "canon" across 24 tasks; a withdrawn notice keeps spreading; repository instruction files mix decisions with agent notes. Do: inventory agent-written rules, review rule changes, let agents propose and people accept, retire by replacement, count additions against removals. Governance: a rule binds only with an owner, a source, a scope and a retirement path; Mneme records source, scope and supersession for ADR decisions and keeps acceptance a separate human step. |
| Cannibalisation | `find_overlap.py "When AI Agents Build Organizations: Who Governs Their Decisions?" --keywords "ai agent governance,agent rule proliferation,decision authority,multi-agent governance,anthropic,agent teams"`: 58.4 `/concepts/multi-agent-continuity/`; 58.2 `/concepts/multi-agent-architectural-drift/`; 57.4 `morph-reflexes-agent-observability-engineering-governance`; 56.7 `ai-agent-governance-two-markets`; 55.1 `anthropic-recursive-self-improvement-engineering-governance`; 55.0 `what-anthropic-model-hardware-standard-reveals-about-ai-agent-guardrails`; 50.5 `multi-agent-coding-shared-context`; 49.6 `/demo/multi-agent-governance/`; 47.2 `microsoft-agentic-transformation-playbook-ai-agent-governance`; 46.7 `policy-as-code-engineering-decisions`. Narrow run (`"Agent rule proliferation and decision authority" --keywords "rule proliferation,agent-invented rules,rule provenance,superseded rule,decision authority,political economy of multi-agent governance"`): 58.2 multi-agent-architectural-drift; 56.0 multi-agent-continuity; 53.7 `agent-economy-needs-decision-infrastructure`; 49.6 demo; 49.6 shared-context; 45.1 `/concepts/governance-provenance/`; 41.5 `/concepts/artifact-provenance/`; 41.0 `/concepts/enforcement-provenance/`; 34.9 organizing-intelligence. Read at H2 level, plus the four pages the owner named. Findings: the high scores come from shared head terms ("agent", "governance", "multi-agent"), not shared intent. multi-agent-continuity and multi-agent-architectural-drift are about decisions persisting across agents and parallel changes diverging; coordination-governance and the Anthropic research-system piece are about orchestration and coordination as infrastructure; organizing-intelligence argues coordination is not authority from a DeepMind model; agent-economy argues for a decision layer in general; governance-provenance is the concept of per-rule lineage. None covers rules that agents themselves write and pass on, or what gives such a rule authority. **Verdict: re-angle, taken** (owner decision 2026-12-31): the article is narrowly about agent-invented rules that come to be treated as authoritative without an owner, a source, a scope or a revocation. It does not restate "coordination needs governance"; it links the coordination pieces in one sentence and puts organizing-intelligence, coordination-governance, governance-provenance and multi-agent-architectural-drift in the related panel. Batch overlap: the two other briefs in this batch (time to governance evidence; architectural understanding) have different theses and terms. |
| Cross-links | Body: `/docs/decision-proposals/` (CTA), `/audit/` (CTA). Related panel: `organizing-intelligence-coordination-authority`, `coordination-governance-multi-agent-systems`, `anthropic-research-system-coordination-infrastructure`, `/concepts/governance-provenance/`, `/concepts/multi-agent-architectural-drift/` (the in-body links to the two coordination pieces moved to the panel at revision 2, per cold read). Reciprocal hosts in `meta.json`: organizing-intelligence, coordination-governance, anthropic-research-system. |

## Draft quality gate (filled at build time)

| Check | Result |
|---|---|
| stop-slop score (/50, pass >= 35) | Revision 2: 37/50 (directness 8, rhythm 7, trust 8, authenticity 7, density 7); defensive "not about enforcement beating clear policy" line replaced by a sentence tying the experiments to the steps; food-pantry result ends on what it shows. Revision 1: 37/50 (directness 8, rhythm 7, trust 8, authenticity 7, density 7); the three knock-down openers are gone and the Mneme section is plainer. Draft: 37/50 (directness 8, rhythm 7, trust 8, authenticity 7, density 7). One revision pass after the second-tier grep: "Here is a hypothetical" rewritten; adverb "explicitly" removed. Kept on purpose: the single pull quote (house convention, states the main conclusion) and "an association, not a proven cause" (a source caveat, not a manufactured contrast). |
| `lint_prose.py` | Revision 3 body.html: errors 0, warnings 1 (same justified CLI warning); article prose 1,598 words, FAQ 279 (four sentences cut for length; listed in the handoff draft report). Revision 2 body.html: errors 0, warnings 1 (1,696 words as counted by the linter, avg 16.2 words/sentence, 10% over 30, Flesch 58); article prose 1,593 words, FAQ 279; same justified CLI warning; lede 0/0. Revision 1 body.html: errors 0, warnings 1 (1,684 words as counted by the linter, avg 15.3 words/sentence, 4% over 30, Flesch 59); article prose 1,600 words, FAQ 280; same justified CLI warning; lede 0/0. Draft: errors 0, warnings 1 (1,694 words as counted by the linter, avg 14.9 words/sentence, 4% over 30, Flesch 59). Article prose without TOC, FAQ, CTA and related panel: 1,615 words; FAQ 265. The warning is "CLI not expanded": it appears only inside the product names Codex CLI and Kiro CLI, which are not expanded by their vendors; justified. Lede linted separately: 0 errors, 0 warnings. |
| Cold read: thesis as restated | Round 1: "Agents follow written rules closely and add them far faster than they retire them, so every rule that binds an agent needs an owner, a source, a scope and a way to retire it." Matches. |
| Cold read: unclear terms, and how resolved | Round 2 fixes: rule proliferation defined at first use; the failure count dropped in the body and one example named; Claude Code glossed as Anthropic's coding agent; the Audit introduced before its "Protected" label, quoted and glossed; conflict sentence rewritten plainly; owner tension resolved (no owner field; the owner is whoever controls the ADR files and the accept command); experiments tied to the steps; peer sanctions glossed; FAQ 1 and 2 aligned with the body's wording. Round 1 fixes: subagents and skills defined in a clause; model names introduced as three Claude models; read-only copy explained; rulebook simulation unpacked (food pantry warehouse, costs, cap, expiry, single-agent reviewer); FAQ 3 terms (money, peer sanctions, prescriptive) now in the body; the unenforced-rule tension stated once; incidents and the flaky-test example moved ahead of the experiments; Mneme section rewritten without memory file, priority, adapter and pre-write hook jargon, with "a rule a machine can check" tied to the Audit CTA's "machine-checkable Mneme rule"; closing sales nudge cut; teams-of-10 wording aligned between body and FAQ 4. Also defined: political economy, ADR, Decision Index, MCP, CI. |

## Agreed scope

Chat's final scope: research-led response to Anthropic's two December 2026 publications, 1,200-1,500 words, for CTOs, VPs of engineering, architects and platform leaders. Thesis as scoped: an agent's ability to create useful coordination rules should not give it the authority to redefine an organization's decisions. The owner preferred the alternative title, adopted here. Chat sections (a temporary decision becomes policy; agent organizations at scale; rule proliferation; architectural consequences; governing decisions; independent verification; measuring governance) are kept except independent verification and governance measurement, which are cut for length and to keep the angle narrow.

Departures forced by the sources (step B caveats, all applied):

- The chat's "influencing 24 other tasks despite lacking a verifiable source" merges two events. The draft keeps them apart: the 24 tasks came within weeks; months later another agent stopped on a copy and the first agent could not find a source.
- "Unauthorised rule proliferation" is the chat's wording, not the source's; not used.
- The stretched rule began as a staff notice; the draft says so and treats it as a separate example.
- Rule growth is primarily associated with human-agent collaboration (an association, not a cause); the draft says agents are not going rogue.
- Anthropic already runs controls outside the agents' control; the draft says so.
- In the rate-limit experiment an unenforced written rule worked best; the draft says the problem is the provenance and authority of rules, not a lack of enforcement.
- 43,000 and 72% are one platform at one company; the FAQ says so.
- "Agents invented middle management" is a social-media interpretation and appears nowhere in either source; not used.

Other follow-ups from the chat are tracked privately and are not recorded in this public repository.

## Key facts, figures, sources

Checked 2026-12-31 against the pages and PDFs saved by step B (HTML text, the 22-page report PDF and rendered pages, the appendix PDF).

| Claim | Source URL | Verified? |
|---|---|---|
| "Evidence from scaling agents at Anthropic", The Anthropic Institute, December 15, 2026 (Zhengdong Wang; research direction Marina Favaro and Jack Clark) | https://www.anthropic.com/institute/scaling-agents | verified (page header, citation block) |
| About 43,000 agents running at any one time on the most-used internal platform by October 2026, against about 5,300 employees | https://www.anthropic.com/institute/scaling-agents | verified (Key findings; "Agents at work at Anthropic"; report PDF p.2) |
| Share of agents in teams of 10 or more: 1% in March to 72% in October | https://www.anthropic.com/institute/scaling-agents | verified ("Agents are working in larger and larger teams"; Figure 3, PDF p.5 rendered) |
| Every agent acts under a traceable identity; systems outside the agents' control decide what agents can do | https://www.anthropic.com/institute/scaling-agents | verified ("Preparing for many more agent teams"; PDF p.19 rendered) |
| Quote: "agents' judgment is not a substitute for clear policy" | https://www.anthropic.com/institute/scaling-agents | verified verbatim ("Preparing for many more agent teams", final paragraphs; PDF p.21) |
| "The political economy of multi-agent governance", December 9, 2026, Societal Impacts team; Andrew Hall, Helen Wang, Carolyn Zou, Miles McCain, Deep Ganguli | https://www.anthropic.com/research/multi-agent-governance | verified (page header, contributors, citation block) |
| Five collective failures; four observed internally (free riding: no clear cases); interventions tested in controlled experiments for each; models Claude Haiku 5.5, Sonnet 5.5, Opus 5.5 | https://www.anthropic.com/research/multi-agent-governance | verified (intro; "Five classic collective failures" table; each section's Sample) |
| External Claude Code: new rule in more than 1 in 5 sessions, deleted in roughly 1 in 100; random sample of 50,000 interactive sessions with subagents, Oct 12-25, 2026; known rule files such as CLAUDE.md and AGENTS.md | https://www.anthropic.com/research/multi-agent-governance | verified ("Rule proliferation"; footnotes 1 and 2) |
| Security-check agent: one-night choice called a "rule," then a "norm," then "canon," affecting 24 other tasks within weeks; months later a copy stopped another agent; source not found; rule withdrawn | https://www.anthropic.com/research/multi-agent-governance | verified ("Rule proliferation", second paragraph) |
| Staff notice requiring sign-off stretched beyond scope; sources shifted from people to agents and written sources; guide about seven weeks later; notice withdrawn a week after; first-time references in the week after withdrawal about equal to the busiest prior week | https://www.anthropic.com/research/multi-agent-governance | verified ("Rule proliferation"; Figure 4) |
| Rule accumulation primarily associated with people collaborating with agents, holding activity fixed | https://www.anthropic.com/research/multi-agent-governance | verified ("Rule proliferation"); stated as association |
| Rate-limit simulation, 50 agents: unenforced written rule best; Opus 5.5 urgent fixes within 10 simulated minutes 20% to 100%, current-version reviews 33% to 80%; worked partly because the right rule was known | https://www.anthropic.com/research/multi-agent-governance | verified ("Tragedy of the commons", Clear rules; Figure 2) |
| Rulebook simulation: costly rule-making, cap and sunset reduced accumulation for Sonnet 5.5 and Opus 5.5; single-agent review body failed | https://www.anthropic.com/research/multi-agent-governance | verified ("Rule proliferation", Figure 5) |
| Agent-invented rules differ by team and can collide; people occasionally adjudicate | https://www.anthropic.com/research/multi-agent-governance | verified ("Coordination failures") |
| Agents followed stated rules closely and add rules far more readily than they retire them; prescriptive interventions (who owns what, who does what) carried over best; money and peer sanctions carried over less well | https://www.anthropic.com/research/multi-agent-governance | verified (Conclusion; intro) |

Not used: Figure 3 growth percentages (chart-only), the 61,435 permission requests example, the database traffic agent, the dispute-resolution chart (Figure 16, not verified from a rendered page), "middle management" (not in source).

## Mneme claims and maturity

Checked against `site/docs/decision-index/`, `site/docs/decision-proposals/`, `site/docs/mcp/`, `site/docs/how-to/adr-to-enforceable-decision/` and `site/docs/how-to/why-a-decision-did-or-did-not-apply/` (site docs tested with 0.12.0) and re-checked by the auditor against core tag v0.12.1, the released version (`origin/main:scripts/core_version.json` = 0.12.1; the relevant core files are unchanged between v0.12.0 and v0.12.1). The Decision Index is the default for new projects (`mneme init`/`mneme setup` write it since 0.10.0).

| Claim | Class |
|---|---|
| Mneme is an open-source tool that checks code changes against a team's recorded architectural decisions | SHIPPED |
| Mneme works on one class of rule: decisions recorded in ADRs; for those it records source, scope and retirement; ownership comes from repository review of the ADR files | SHIPPED (scope statement; Mneme records no owner) |
| Architectural decisions, usually ADRs; for each, Mneme records where it came from (the ADR file and a content fingerprint, or the proposal it was accepted from, where known), the area it governs and which decision replaced which; the record has an owner field that nothing in the released version fills in, so the owner is whoever controls the ADR files and the commands that write decisions | SHIPPED (decision-index "What it stores"; decision-proposals `source_type: "proposal"`; decision_index.py `owner` field, returned over MCP, unset by every shipped path; audit r3 B2) |
| Two ADRs being imported that cover the same area at the same priority, neither replacing the other, stop the import with an error until one is marked superseded or ranked higher | SHIPPED (since 0.11.0; adr-to-enforceable-decision "Active-active contradiction"; `--approve-conflicts` skips that scope and is not mentioned) |
| Three routes into the Decision Index: usually ADR import or an MCP proposal that is then accepted; a person can also run `mneme add_decision`, which records no source (audit r3 B1). MCP tools can propose but not accept; accepting or rejecting takes a separate command outside MCP (`mneme decision accept` / `reject`), which a team keeps for people (the CLI does not check who runs it) | SHIPPED (decision-proposals; decision_mcp.py six tools, no accept tool; docs/decision-index writers) |
| An accepted version records that it came from a proposal and when it was accepted, not who accepted it | SHIPPED (decision-proposals: source_type proposal; no approver field) |
| Retiring a decision: a new ADR lists the old one under `supersedes` and is imported; the old decision stays labeled superseded and is not enforced; an agent that looks it up through MCP sees it no longer applies, and the new decision's record lists the one it supersedes (the old record carries no `superseded_by`) | SHIPPED (decision-index "Lifecycle", "Supersession"; audit B1 wording) |
| The Architecture Protection Audit labels a decision "Protected" when an existing machine-checkable Mneme rule already backs it; Mneme checks those rules in CI, and for Claude Code, Codex CLI, Google Antigravity and Kiro CLI 3.0 checks edits made through the agent's file tools before they are written | SHIPPED (integration pages: PreToolUse on native write tools; shell writes not claimed) |
| Review of the ADR files, and of who runs the accept and add commands, is what keeps an agent from promoting its own rule | SHIPPED (scope statement; audit r1 B3, r3 B1) |
| Audit CTA: the Architecture Protection Audit reads ADRs, agent instructions, architecture documentation and configuration and shows which decisions a machine-checkable Mneme rule protects | SHIPPED (/audit/ page copy) |
| Four properties a rule needs (owner, source, scope, retirement) | CONCEPTUAL (our argument, not a Mneme feature) |

Not claimed: decision ownership or authority across delegated agents, organization-wide policy, recorded approver for accepted decisions, any audit log, governance of agent instruction files, any measured result.

## Positioning constraints

No attribution of the governance argument to Anthropic; the four-property framing is labeled as ours by context ("These examples point to..."). The security-agent example says only what the source says (audit B2). No implication that Anthropic's agents are ungoverned or that Anthropic endorses Mneme. No claim that enforcement beats written rules. No "decision layer" thesis wording. No new terminology.

## Non-insight site edits requested

None.

## Open questions

- Title is not entity-first; the owner chose it, so ADR-015 report-anchoring is waived. The auditor may still suggest the description lead with the publication name.
- Article prose is at the 1,600-word limit; any audit addition needs a matching cut.
