# Scope brief: Post-Assess paper AI Coordination

Status: **built, queued 2026-12-16 (#409)**. Re-angled from the chat scope (see Cannibalisation). Claim audit: 3 passes ending VERDICT: PASS; owner approved.

| Field | Value |
|---|---|
| ChatGPT chat | `Post-Assess paper AI Coordination` |
| Created / last updated (UTC) | 2026-12-06 / 2026-12-06 |
| Shape | 3 user turns ("Assess", "Add to roadmap", "Scope article"); the third turn's article scope is the agreed scope. The roadmap turn is internal and not recorded here. |
| Repo check | No page cites the paper, its authors, "Coasean ceiling" or the 41-87% figure (`git grep -n -i -E "organizing intelligence\|deepmind\|coasean\|imas\|shane legg\|17\.2\|cemri\|41.87" -- site/insights`: one unrelated DeepMind hackathon mention). Close pages: `coordination-governance-multi-agent-systems` (2026-05-28), `multi-agent-coding-shared-context` (2026-10-14), `databricks-ai-index-architectural-conformance` (2026-11-29), `/concepts/multi-agent-architectural-drift/`. |

## Build card

| Field | Value |
|---|---|
| Kind | insight |
| Title | Organizing Intelligence: Coordination Is Not Authority (54 chars; retitled at audit round 1, S1; was "Organizing Intelligence Is Not Enough: Who Governs Agentic Engineering?") |
| Slug | `organizing-intelligence-coordination-authority` (changed with the title at round 1) |
| Report-anchored (ADR-015) | yes: entity = "Organizing Intelligence" (named paper); leads title, H1, OG headline, description |
| Topic hub | ai-coding-agents (switched from engineering-performance at audit round 2) |
| Content type (`--type`) | Research (primary object is an academic working paper) |
| OG headline | Organizing Intelligence: coordination is not authority (6 words) |
| Editorial gate | pass: named-source entry point (Google DeepMind paper, arXiv 2611.05417, no existing page) and distinct query ("Organizing Intelligence DeepMind", "Coasean ceiling AI", "AI competence vs coordination"). Fails if run as the chat's "cost per verified compliant task" piece (see below). |
| Five questions | Changed: a DeepMind model treats AI coordination, not competence, as what lets AI-heavy firms scale. Matters: engineering orgs will add agents on that logic. Breaks: agents that coordinate well can still jointly break a decision neither owns (two-agent dependency cycle, labelled hypothetical). Do: record cross-boundary decisions, make each checkable per change, keep the check outside the agents as a required CI check, protect decision files, measure accepted work per agent before scaling. Governance: a recorded decision removes a negotiation from the agents and lets each branch be checked alone, with a verdict that names the decision. |
| Cannibalisation | `find_overlap.py "Organizing Intelligence Is Not Enough: Who Governs Agentic Engineering?" --keywords "organizing intelligence,deepmind,ai coordination,multi-agent coordination,agentic engineering,verified compliant task"`: 59.7 `coordination-governance-multi-agent-systems`; 56.4 `rise-of-agentic-engineering-education`; 55.5 `/concepts/multi-agent-continuity/`; 55.5 `multi-agent-coding-shared-context`; 52.2 `agentic-workforce-visibility-crisis`; 51.0 `databricks-ai-index-architectural-conformance`; 50.5 `/concepts/multi-agent-architectural-drift/`; 45.6 `block-builderbot-coordination-governance`; 45.6 `/use-cases/multi-agent-workflow-governance/`; 41.0 `google-spec-driven-development-not-enough`. Read at H2/section level. Findings: (1) the chat's "distinctive contribution", cost per verified compliant task, already ships as "cost per compliant completed task" in `databricks-ai-index-architectural-conformance` (2026-11-29): the draft links to it and does not re-propose it; (2) "coordination between agents does not produce decisions" is the closing argument of `multi-agent-coding-shared-context` (runtime agreements vs architectural decisions): the draft links to it in one sentence and does not restate it; (3) "locally reasonable changes that together weaken the architecture" is `/concepts/multi-agent-architectural-drift/`: linked in the related panel; (4) "coordination needs governance" is `coordination-governance-multi-agent-systems`: not restated. **Verdict: re-angle, taken.** New angle the evidence supports: the paper models coordination (including "understanding of norms") as a capability each agent carries; for engineering, the binding norms should sit outside the agents, and a recorded per-change rule removes a negotiation agents would otherwise have to coordinate on (the paper's "communication costs"), plus the paper's own call to measure how output scales with agent copies, answered with accepted work rather than produced work. Queued PRs: #362 Decision Engineering flagship (H2s: four disciplines, five stages, discipline adoption) has no coordination/paper content; the draft does not use the term "Decision Engineering", so no disambiguation duty. #361, #358, #357, #356, #355, #347, #343, #341: titles unrelated. |
| Cross-links | Body: `multi-agent-coding-shared-context`, `databricks-ai-index-architectural-conformance`, `/docs/how-to/adr-to-enforceable-decision/`, `/setup/ci/`. Related panel: `/concepts/multi-agent-architectural-drift/`, `/concepts/deterministic-enforcement/`, `/concepts/engineering-decision-governance/`. Reciprocal suggestions in `meta.json` (shared-context, Databricks, coordination-governance). |

## Draft quality gate (filled at build time)

| Check | Result |
|---|---|
| stop-slop score (/50, pass >= 35) | 37/50 (directness 8, rhythm 7, trust 8, authenticity 7, density 7). One revision pass: replaced a rhetorical "verified against what?" setup with a direct statement; rewrote the "not how much X, it is how much Y" closer as a plain claim; removed "quickly". |
| `lint_prose.py` | body.html: errors 0, warnings 0 (1,605 words incl. FAQ, avg 15.1 words/sentence, 7% over 30, Flesch 56). Lede linted separately: 0/0 (avg 18.0, Flesch 59). One `voice-ok` marker on the verbatim definition quote (not needed by lint; kept for the audit). |
| Cold read: thesis as restated | Run by the orchestrator: COLDREAD: FIX, all findings applied (see Audit round 1 row) |
| Audit round 1 | Claim audit VERDICT: FIX, no blockers, 3 should-fix applied: S1 retitle (title, slug, OG headline, description, lede, og_alt updated); S2 "To borrow one of the paper's terms..."; S3 FAQ "Not directly..." in body and faq.json. Cold read COLDREAD: FIX, all applied: defined decision files, active typed rule, hook, fails open, merge queue and CI at first use; CTA now says what the Architecture Audit does (per /audit/: finds recorded architectural decisions, shows which a deterministic rule enforces); rewrote the merged-result vs per-branch CI paragraphs; unpacked the "verified state" paragraph; split two Mneme paragraphs. Re-lint: 0 errors, 0 warnings (1,694 words incl. FAQ, avg 15.0, 5% over 30, Flesch 58); lede 0/0. stop-slop rescored 37/50 (directness 8, rhythm 7, trust 8, authenticity 7, density 7). |
| Audit round 2 | Re-audit VERDICT: FIX; S1-S3 confirmed resolved; 3 new should-fix applied verbatim: R7 (only accepted ADRs become active on import), R8 (hook is a command run before file edits and at end of turn), R10 (CTA: Audit shows protected vs not yet protected). Hub switched to ai-coding-agents per audit hub view. Re-lint 0 errors, 0 warnings; stop-slop 37/50 unchanged. |
| Cold read: unclear terms, and how resolved | Defined at first use in the draft: LLM, ADR, CI, Coasean ceiling, agency frictions, active typed rule. |

## Agreed scope

Chat thesis: as execution capacity grows, can organizations preserve and verify engineering decisions at the same scale; research response, 1,100-1,400 words, CTOs/architects/platform leaders; example of two agents creating a dependency cycle (illustrative), acknowledging conventional CI can catch it; minimal product promotion; closing on "how much of that work the organization can confidently accept". Title alternatives: "Organizing Intelligence Is Not Enough: Governing Agentic Engineering"; "When AI Agents Work Together, Who Decides What They Can Change?". The scope's title is kept (entity-first, ADR-015).

Step B constraints applied: the paper's definition of coordination is quoted verbatim ("norms, reduced communication costs, reduced agency frictions"), never "conflicts between agents"; the paper never uses "governance", and the article says the governance argument is ours (body and FAQ).

Departures from the chat scope: "cost per verified compliant task" is not presented as new (exists on the Databricks page; linked instead); the "100-agent scenario" questions and the strategic-relevance scores are internal and omitted; the example now shows why a recorded direction rule differs from a cycle check, and says an import linter can enforce the same rule.

Other follow-ups from the chat are tracked privately and are not recorded in this public repository.

## Key facts, figures, sources

Checked 2026-12-07 against the PDF text saved by step B (`sources/organizing-intelligence.txt`, 108 pp.). Page numbers are the paper's printed numbers.

| Claim | Source URL | Verified? |
|---|---|---|
| Working paper "Organizing Intelligence", Alex Imas, Andrew Koh, Shane Legg, Google DeepMind, dated October 29, 2026 | https://storage.googleapis.com/deepmind-media/papers/organizing-intelligence.pdf (title page); https://arxiv.org/abs/2611.05417 | verified (title page; arXiv per step B, submitted 31 Oct 2026) |
| Scenarios "are not empirical forecasts but outcomes based on the model's assumptions"; "As we take pains to emphasize throughout the paper" | PDF p.1, footnote 1 | verified |
| Not corporate forecasts or product roadmaps | PDF title page footnote | verified |
| Competence shifts productivity levels; coordination governs how productivity scales with size | PDF abstract; p.2 | verified |
| Competence can "decrease firm size"; firms "might first shrink as human managers can do more with AI agents" | PDF abstract; p.1 | verified (quoted text verbatim) |
| Coasean ceiling; "past a coordination threshold, AI can break the Coasean ceiling and trigger a sudden phase transition"; "large, concentrated AI-heavy firms" | PDF abstract; p.1 | verified |
| Human limits: information degrades across handoffs, scarce attention; Coase's question | PDF p.4 | verified |
| "AIs may not face the same limits for coordination as humans" | PDF abstract | verified |
| Current models "still fairly poor at coordinating" | PDF p.2 | verified |
| Multi-agent LLM systems fail on 41-87% of tasks across benchmark workflows, due to inter-agent misalignment, lost context across handoffs, broken verification | PDF p.9 (citing Cemri et al., 2025); repeated p.52 | verified in the paper; attributed in the body as research the authors cite. The 17.2x figure is not used. |
| Coordination "captures capabilities that allow agents to work better with each other. This might comprise a better understanding of norms, reduced communication costs, reduced agency frictions, and so on." | PDF p.2 | verified verbatim |
| Worked example: each worker has coordination capability y*; firm uses average coordination | PDF pp.3-5 (Sec 2.1) | verified (body says "in the paper's worked example") |
| Software-team illustration (two people hold the design; twenty in subteams: meetings, lost meaning, drift to own goals) | PDF p.4 | verified (paraphrased) |
| Copies "can pass complete working state, entire codebases ... without lossy translation"; "thousands of parallel instances can explore distinct branches simultaneously while sharing verified state in real time" | PDF pp.5-6 | verified |
| Copies of AI models "overlap in their jaggedness" | PDF p.1 | verified (paraphrased as "share the same uneven strengths and weaknesses"; "likely to share blind spots" is labelled our inference) |
| Conclusion: benchmarks track individual task competence; should measure how output scales with the number of identical AI copies at fixed compute per copy | PDF p.53 (Sec 8) | verified |
| Paper does not use "governance" | full-text grep, 0 hits | verified (absence) |
| Cost per compliant completed task definition | /insights/databricks-ai-index-architectural-conformance/ | verified (site page, our prior proposal) |

Cut: 17.2x error amplification, the July 2026 agent incident the paper reports (secondary, not independently verified), mixed human-AI team result (not needed).

## Mneme claims and maturity

Checked against `site/setup/ci/`, `site/setup/claude-code/` (both "Tested with mneme-hq 0.11.0"), `site/docs/how-to/adr-to-enforceable-decision/`, `site/docs/governance-violations/`; `scripts/core_version.json` = 0.11.0.

| Claim | Class |
|---|---|
| Mneme is an open-source tool that checks code changes against a team's recorded architecture decisions | SHIPPED |
| A decision is enforced only when it has an active typed rule | SHIPPED |
| Direction decision expressed as a rule forbidding the exact `orders` import text in files under the `billing` path (FORBID_LITERAL with include_paths) | SHIPPED (rule type and path applicability per adr-to-enforceable-decision; scenario labelled hypothetical) |
| Exact, case-sensitive text; one rule per import form, or an import linter alongside | SHIPPED (stated limitation, adr-to-enforceable-decision) |
| Mneme does not analyse the dependency graph or detect cycles | SHIPPED (limitation; governance-violations lists structural analysis as roadmap) |
| CI runs on each text file a PR adds or modifies, fails on a broken active rule, verdict names the decision; blocks only where required | SHIPPED (/setup/ci/) |
| Claude Code hook refuses built-in file-tool edits that break an active rule before the file changes; other writes checked at end of turn; fails open by default | SHIPPED (/setup/claude-code/) |
| An agent that can edit the rules can change what the check enforces (protect with owner review) | SHIPPED (limitation, /setup/ci/ "The check can be weakened") |
| We have not measured how this changes as the number of agents grows | statement of fact; no result claimed |

Not claimed: cycle detection, exception/waiver handling (unreleased in 0.11.0), Decision Index, multi-agent orchestration, any benchmark or measured result, "Decision Engineering".

## Positioning constraints

No attribution of governance claims to the paper or its authors; the article says the governance argument is Mneme's. No implication that DeepMind endorses or discusses Mneme. Conventional CI and import linters acknowledged as able to catch or enforce the example.

## Non-insight site edits requested

None.

## Open questions

- Research type puts the article on `/insights/research/` as well.
