# Scope brief: Post-Assess Low Code Shift

Status: **gathered, not built** (flagship drafted 2026-11-29, revised 2026-11-30 after cold read; claim audit pending)

| Field | Value |
|---|---|
| ChatGPT chat | `Post-Assess Low Code Shift` |
| Created / last updated (UTC) | 2026-11-26 / 2026-11-26 |
| Shape | Read 2026-11-29 after scrolling to the top; no "Show more" remained (truncation check passed). The visible thread starts at an intake turn and a targeting turn, both private and not for the site; the third turn scopes the content. An earlier assessment of a Reddit post may precede the visible thread; the chat itself says the Reddit link could not be reopened, so Reddit is unavailable and not cited. |
| Repo check | No page covers low-code: `git grep -i -E "low-code\|low code"` in `site/` finds only unrelated matches ("flow code", "codemod"); `-w retool` and `superblocks` find nothing; "internal tools" and "internal developer platform" find nothing. Related pages: `/insights/software-factory-governance-layer/` (Sept 2026, software factory history and its missing decision layer); `/setup/software-factory/` (setup guide, 0.11.0); `/insights/platform-engineering-enterprise-architecture-decisions/` (Nov 2026, delegation record between architects and platform teams); `/insights/policy-as-code-engineering-decisions/`. |

## Build card

| Field | Value |
|---|---|
| Kind | insight (flagship only; the rest of the proposed cluster is held, see "Agreed scope") |
| Title | Beyond Low-Code: Why AI-Generated Apps Need Architectural Governance |
| Slug | `beyond-low-code-architectural-governance` (the chat's `/insights/beyond-low-code/` is too thin a slug for the site's descriptive convention) |
| Report-anchored (ADR-015) | no: Retool and Superblocks are supporting evidence, not the article's primary object |
| Topic hub | architectural-governance |
| Content type (`--type`) | Perspective (Mneme's own argument; no named external anchor in the title or lede) |
| OG headline | Beyond Low-Code: Governing AI-Built Apps (6 words) |
| Eyebrow | Perspective · Architectural governance · 8 min read |
| Editorial gate | pass: distinct query (low-code vs AI-generated apps, AI app builders and governance; no existing page targets it) plus cornerstone support (links into the software-factory insight, the setup guide and the engineering decision governance concept page) |
| Five questions | Changed: coding agents generate whole internal apps as ordinary code, and low-code vendors now ship AI generation and Git workflows. Why it matters: low-code's limits did governance work that does not come with generated code. What breaks: each new app re-opens framework, data-access, auth and deployment choices; drift across the estate. What teams should do: list the decisions every app must follow, mark which the platform enforces, which code checks can enforce, which need tests or people; start with one repository. How governance helps: a recorded decision and a pull-request check carry the constraint to apps built off-platform. |
| Cannibalisation | `find_overlap.py "Beyond Low-Code: Why AI-Generated Software Needs Architectural Governance" --keywords "low-code,internal tools,ai app generation,software factory,architectural governance,internal developer platform"`: 88.8 software-factory-governance-layer; 77.3 /setup/software-factory/; 68.6 ey-beyond-the-code-ai-software-development; 65.5 /use-cases/ci-governance-for-ai-generated-code/; 49.8 microsoft-project-solara-post-app-governance. Final title run (`"Beyond Low-Code: Why AI-Generated Apps Need Architectural Governance" --keywords "low-code,ai app builder,internal apps,platform governance,architectural decisions"`): 68.3 ci-governance use case; 50.8 EY; 49.8 Solara; 44.9 microsoft-agent-platform-governance-layer; 42.1 hidden-cost-ai-generated-rework. Pages scoring 40+ read: the software-factory insight is about the factory idea (Bemer, Hitachi, Osmani) and production capacity vs control; the setup page is a how-to; EY matches only on "beyond" and "AI-generated"; the CI use case is PR-level enforcement in general; Solara is about agents replacing apps on devices. Verdict: **re-angle** (relative to the software-factory pair): this article's angle is the low-code trade (speed for platform limits), platform governance vs architectural decision governance, and a build-or-buy test for internal apps. The "emerging software factory" section from the chat is cut to two paragraphs that link to the factory insight and setup guide instead of restating them. Batch overlap: the `ai-coding-toolchain-vendor-risk` and `when-your-governance-vendor-disappears` drafts discuss supplier lock-in and portability of decisions; this article does not argue vendor risk or exit, only where controls apply. No shared thesis. |
| Cross-links | Out: /insights/software-factory-governance-layer/, /setup/software-factory/, /insights/policy-as-code-engineering-decisions/, /concepts/engineering-decision-governance/, /docs/how-to/stop-agent-crossing-architectural-boundary/, /docs/how-enforcement-works/, /roadmap/, /audit/. Reciprocal in (proposed): software-factory-governance-layer, platform-engineering-enterprise-architecture-decisions, policy-as-code-engineering-decisions. |

## Draft quality gate (filled at build time)

| Check | Result |
|---|---|
| stop-slop score (/50, pass >= 35) | Revision 2: 36/50 (directness 8, rhythm 7, trust 7, authenticity 7, density 7); the added definitions cost a point each of trust and density. Revision 1: 38/50 after removing "Nobody had to decide", "rarely got the name", a fragment closer, "So the market is converging", "That split is the useful output", "Scale matters too". |
| `lint_prose.py` | Revision 2: errors: 0; 2,027 words (including FAQ and CTA), avg 15.5 words/sentence, 8% over 30, Flesch 61. One warning, justified: "HQ" not expanded; "Mneme HQ" is the publisher's proper name. SSO, CI, ADR are expanded; PII is written out in full. Revision 1: 1,783 words, Flesch 60. |
| Cold read: thesis as restated | Done (Step D, round 1): "Coding agents remove the limits that low-code platforms used to impose, so organizations that build internal apps with agents must record their architectural decisions in the repository and check them on every pull request, because platform governance (access, logging) does not cover design choices." Matches the brief. |
| Cold read: unclear terms, and how resolved | Done; fixed in revision 2: Mneme introduced in one plain clause in the platform-vs-decision section (before first use); FORBID_NUMERIC_ABOVE paragraph cut (with "pre-write hooks", "unevaluated", "whole-file audit" and the 0.11.0 version mention); "accepted/active/typed rule" replaced by "a decision applies once the team marks it accepted" plus the two ways a decision stops a change; path selectors explained as a list of file patterns with an example; Claude Code tool names replaced with "a file edit", Claude Code defined; "software composition tool" cut; "decision files" defined (ADRs and the memory file); software factory defined in one clause; hook defined; Architecture Protection Audit explained in the CTA; architectural vs engineering decision governance stated as narrower case; "shared record" replaced by one agreed set copied into each repository, with keeping copies in step named as the team's job; "directly vs in part" rewritten (database row closest to full enforcement, others stop named alternatives only); step 3 links /setup/ci/; build-or-buy now ends in an explicit decision rule; "restate elsewhere" and the dangling "Then" fixed; React 19 fact dropped; Clark beta dated to the May 2025 announcement. |
| Claim audit | pending |

## Agreed scope

Thesis (as scoped in the chat): as AI lowers the cost of building software, the advantage moves to controlling what gets built, how it evolves and which architectural decisions stay enforceable. Not "low-code is dying": low-code vendors are adding AI app generation, Git workflows and platform governance.

Audience: CTOs, enterprise architects, platform engineering and internal tools teams.

Structure as drafted: low-code sold speed inside fixed limits → coding agents remove the limits along with the cost → low-code platforms are adding AI generation and Git (Retool, Superblocks, from their own docs) → platform governance vs decision governance (table; platform-centric vs decision-centric model, described in prose, no diagram) → fifty internal apps, six decisions (illustrative, labelled; enforceability table) → the software factory (short, links out) → build-or-buy test that counts governance and maintenance → where Mneme fits → what to do. CTA: Architecture Protection Audit (end) plus the template's mid band.

Title alternatives: the chat's "Beyond Low-Code: Why AI-Generated Software Needs Architectural Governance" (75 characters, truncates in results; "Apps" is shorter and matches the internal-apps audience).

Held, not built in this batch (per the chat, not prerequisites): the other cluster pieces, a use-case page for internal applications (separate contract), and a research experiment. Other follow-ups from the chat are tracked privately.

## Key facts, figures, sources

All checked live on 2026-11-29 against the vendors' own pages. No figures from charts.

| Claim | Source URL (no `?utm_source`) | Verified? |
|---|---|---|
| Retool app builder: Chat tab for natural-language changes; "Retool uses an AI agent to plan and execute the changes you requested"; apps run on React 19 | https://docs.retool.com/build/apps/concepts/app-builder | verified (page "App builder") |
| Retool Source Control lets organizations "manage changes to apps, workflows, resources, and themes using pull requests"; providers such as GitHub, GitLab, AWS CodeCommit, Bitbucket, Azure Repos | https://docs.retool.com/source-control/ | verified (page "Source Control documentation") |
| Retool governance: role-based access control; protected apps not modified until changes are reviewed and merged; resource environments for sensitive and nonsensitive data; audit logs; SSO via identity provider | https://docs.retool.com/org-users/concepts/governance | verified (page "Governance in Retool") |
| Retool protected apps: branches in Change History, Open pull request, publish checklist | https://docs.retool.com/build/apps/guides/source-control/edit-publish | verified (page "Edit and publish protected apps"); background only, not cited in the body |
| Superblocks homepage headline "One Governed Path to Production" | https://www.superblocks.com/ | verified (homepage headline) |
| Superblocks Clark (announced May 27, 2025): AI agent to build internal enterprise apps; security agent enforces org-wide security policies incl. PII masking, audit logging; then in private beta | https://www.superblocks.com/blog/announcing-clark-ai | verified (announcement post) |
| Superblocks Git: edits on `superblocks/live`; pull request to promote; CI/CD pipeline syncs merged commit back | https://docs.superblocks.com/development-lifecycle/version-control/connect-to-git | verified (page "Connect to Git") |
| CUT: Retool "Assist" and the "enterprise AppGen" post (Oct 2025) | https://retool.com/blog/introducing-enterprise-appgen; https://docs.retool.com/changelog/assist | Retool's changelog says Assist's beta ended and it is leaving the classic builder; the current app builder page is used instead |
| CUT: Retool Source Control requires an Enterprise licence | Retool lab page only | not on the Source Control overview; not used |
| CUT: Superblocks Clark code sync to Git "upcoming" (release notes) | docs.superblocks.com release notes (search summary only) | not read directly; not used |
| CUT: Reddit post that triggered the chat | n/a | unreachable; not cited |
| Engineering decision governance definition quoted | /concepts/engineering-decision-governance/ | verified (site concept page, verbatim) |

## Mneme claims and maturity

Checked against `MnemeHQ/mneme` tag `v0.11.0` (CHANGELOG, released 2026-11-07; `scripts/core_version.json` minimum 0.11.0), `site/docs/how-enforcement-works/`, `site/docs/how-to/stop-agent-crossing-architectural-boundary/`, `site/setup/software-factory/`, `site/roadmap/`, `site/pricing/`.

| Claim | SHIPPED / VALIDATED EXPERIMENT / PLANNED / CONCEPTUAL |
|---|---|
| Mneme is an open-source tool, maintained by Mneme HQ, that stores decisions in the repository | SHIPPED |
| `FORBID_LITERAL`: exact, case-sensitive text that must not appear in the files the rule covers; `include_paths` / `exclude_paths` set which files | SHIPPED (ADR-020 path applicability) |
| Database client import forbidden in handler paths | SHIPPED (matches the boundary how-to) |
| Unapproved framework name in `package.json`, second component library import, retired local auth library import, privileged flag in deploy files: each forbidden by exact text | SHIPPED mechanism (FORBID_LITERAL on any text file); the article marks each as partial: deny list only, other spellings not caught |
| No Mneme rule can require a call to be present (audit logging not enforceable) | SHIPPED limitation (FORBID_LITERAL and FORBID_DEPENDENCY are both forbid checks) |
| CUT in revision 2: `FORBID_NUMERIC_ABOVE` paragraph (tangent; cold read) | n/a |
| A decision applies once marked accepted; it stops a change only when the check finds something it names: a `FORBID_LITERAL` exact-text rule (FAIL) or a constraint term such as `FORBID_DEPENDENCY` (WARN); strict mode, the default for `mneme check` and the Claude Code hook, blocks on WARN as well as FAIL. Revision 1's "enforced only when it carries a typed rule" was stale on 0.11.0 and is corrected. | SHIPPED (v0.11.0 `docs/integrations/adr-import.md` enforcement table: `FORBID_DEPENDENCY` "triggers WARN"; `docs/integrations/claude-code.md` modes table: strict default "Block on a trusted, complete WARN or FAIL verdict"; `docs/qa-glossary.md`: WARN exits 1 in strict) |
| Claude Code hook blocks a file edit that breaks a decision before the file changes | SHIPPED (Edit/Write/MultiEdit; tool names removed from the body) |
| GitHub Actions gate fails a pull request that breaks a rule | SHIPPED |
| `FORBID_DEPENDENCY`: term match without regard to case, skipped when negating words surround it, not path-scoped (path applicability is FORBID_LITERAL only) | SHIPPED (v0.11.0 `mneme/conflict_detector.py` header: substring, case-insensitive, 10-word negation window; adr-import.md "Path applicability is implemented only for typed FORBID_LITERAL rules") |
| Framework and auth rows: an unapproved name can also be a dependency constraint (deny list, WARN, blocks in strict) | SHIPPED; rows updated in revision 2 |
| Hooks and the check run locally and make no call to Mneme HQ; the only network read is the opt-in availability setting, confirmed against the repository's own `origin` remote | SHIPPED (0.11.0 ADR-033 opt-in fail-closed availability; claude-code.md: authorization event on the live default branch of `origin`; "no network calls" for scoring) |
| Hook fails open by default when the check cannot run | SHIPPED (documented default; opt-in fail-closed exists in 0.11.0, not claimed) |
| Mneme runs per repository; managing decisions across repositories from one place is not built; cross-repository policy deferred | SHIPPED limitation; roadmap "Deferred" and pricing "Enterprise direction, not built" |
| Software factory guide: required CI check on every factory pull request, plus a hook in each agent that has one; decision files and CI workflow behind human review | SHIPPED guidance (setup page, tested with 0.11.0) |
| Decision governance does not replace hosting, runtime security or access management; platform-centric vs decision-centric model | CONCEPTUAL (framework, stated as such) |
| Not claimed: identity, hosting or runtime security; allow lists; cross-repo sync; any Retool or Superblocks integration | n/a |

## Positioning constraints

- No "Decision Engineering" (owner instruction for this batch). No "bottleneck", no em dashes.
- Vendor-neutral and factual: Retool and Superblocks are described only from their own docs and pages, with no comparison or criticism. The body says platform governance is strong and should be used.
- The fifty-app example is labelled illustrative, "not a customer". No account or company from private targeting work is named.
- "Engineering decision governance" links to its concept page and is not redefined.
- Never claim compliance.

## Non-insight site edits requested

None for now. A use-case page for internal applications is held for a later batch (separate contract).

## Open questions

- Cold read (step D) done and applied in revision 2; claim audit (step E) pending.
- The batch's Decision Engineering amendment (`MnemeHQ/mneme` #850) does not affect this article; the term is kept out by instruction.
