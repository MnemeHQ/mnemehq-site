# Scope brief: Post-Scope SEO Articles (Boris Cherny item)

Status: **built, not queued** (PR #524; the owner approved the angle on 2026-12-26, publishing not yet approved)

| Field | Value |
|---|---|
| ChatGPT chats | `Post-Scope SEO Articles` lists the article. `Mneme Engineering Governance Assessment` (no `Post-` prefix) holds the full Boris Cherny scope. |
| Created / last updated (UTC) | 2026-12-25 / 2026-12-25 (both) |
| Shape | `Post-Scope SEO Articles`: 1 user turn, 1 reply. `Mneme Engineering Governance Assessment`: 3 user turns, 3 replies; its one collapsed turn was expanded. No "Show more" marker remained in either. In the second chat, turn 1 proposed two articles, turn 2 checked sources and retitled both, and turn 3 is about internal workflow, not site content. |
| Who "Boris" is | Boris Cherny, who created Claude Code at Anthropic. The source is his X thread of 2026-12-23, compared with his thread of 2026-01-02. |
| Repo check | Only `loop-engineering-is-not-new` (2026-06-13) mentions him, in passing. No page cites either thread, Claude Code Projects or cloud threads. |

## Build card

| Field | Value |
|---|---|
| Kind | insight |
| Title | Boris Cherny's Claude Code Workflow: What Changed and What Projects Don't Load |
| Slug | `boris-cherny-claude-code-workflow` |
| Report-anchored (ADR-015) | no. The source is an untitled X thread, so the title leads with the author and topic people search for. |
| Topic hub | ai-coding-agents |
| Content type (`--type`) | Analysis |
| OG headline | Project Cloud Threads Skip Your Repo Hooks (7 words; changed after the audit, because threads run on your own computer do use hooks) |
| Editorial gate | **pass after re-angle**: named-source entry point, plus a practical detail that the recaps we checked skip or mention only in passing. A plain list of the 12 tips would fail (see Cannibalisation). |
| Five questions | Changed: Cherny moved from parallel terminal sessions to Projects running in the cloud. Matters: teams will copy the workflow. Breaks: cloud threads in a project load `CLAUDE.md` but not the hooks or permission rules in `.claude/settings.json`. Do: list the rules that depend on those settings, then move the ones that must hold to a required CI check. Governance: a check on the pull request applies wherever the agent ran. |
| Cannibalisation | See below. Verdict: **re-angle** |
| Cross-links | `claude-code-review-trusted-decision-boundary`, `claude-code-self-hosted-environments-architectural-governance`, `loop-engineering-is-not-new`; also `/setup/claude-code/` |
| Publish date | 2026-12-27 in the manifest. PR #503 is still queued ahead of it, and only one insight publishes per day. |

### Cannibalisation

`find_overlap.py` with the proposed title: `/integrations/claude-code/` 69.3, `/compare/claude-code-memory/` 52.8, `claude-code-skills-organizational-knowledge` 50.8, `/setup/claude-code/` 49.7, `/compare/claude-md/` 48.9, `claude-code-self-hosted-environments-architectural-governance` 47.3, `claude-code-review-trusted-decision-boundary` 43.0, `/integrations/claude-agent-sdk/` 42.4. The matches come from shared words such as "Claude Code" and "hook".

- None of these pages covers the thread, and none says which repository settings reach a cloud thread.
- `cloud-agents-need-architectural-governance` (June 2026) already argues that unattended agents need governance. This article must not repeat that argument. It stays on what loads, what doesn't, and what to do.
- `claude-ship-architecture-ai-approved-code` and `claude-code-review-trusted-decision-boundary` already cover automated review and approvals. Link to them for tip 9 instead of explaining it again.
- No overlap in intent with `software-architecture-trends-2027`, the Forrester Wave article (#502) or the developer survey article (#503). The survey article covers approving agent actions, so keep the auto mode section short and link to it once it is live.
- Outside the site, at least eight pages already recap the 12 tips. A text search of those eight found one that mentions the hooks gap, in one sentence (https://mariluukkainen.com/blog/boris-cherny-claude-code-tips). None explains what loads or what to do about it. The article must not claim to be first.

## Draft quality gate (filled at build time)

| Check | Result |
|---|---|
| stop-slop score (/50, pass >= 35) | 41 |
| `lint_prose.py` | errors: 0; body warnings: 0. The built page has one, for "CLAUDE" in the file name `CLAUDE.md`, which is not an acronym. |
| Cold read: thesis as restated | Claude Code Projects runs work in cloud threads that skip your repository's hooks and permission rules, so rules that must hold belong in a required CI check, not only in instructions. |
| Cold read: unclear terms, and how resolved | Projects, Remote Control, permission rules, ordinary cloud session and active rule are now explained in the text. |
| Claim audit | Three independent passes. Nine wording fixes, then one wrong attribution, then one typo and no factual findings. All applied. |

## Agreed scope

The chat proposed "Boris Cherny's 12 Claude Code Tips: December 2026 vs January Setup". This brief recommends a narrower angle, which the owner approved on 2026-12-26.

**Thesis:** Cherny's new workflow moves the work to cloud Projects. If you copy it, the hooks and permission rules in your repository's `.claude/settings.json` don't come with you, so rules that must hold need a check on the pull request.

**Audience:** engineering leads whose team already has Claude Code hooks or shared permission rules.

**Structure** (about 1,200 to 1,500 words):

1. The short answer: what changed between January and December, in one table.
2. What a project's cloud thread loads from your repository, and what it doesn't (table from Anthropic's docs).
3. Why it matters: his January setup shared permission rules through `.claude/settings.json` and used a formatting hook. A team that relies on the same file loses those controls in cloud threads.
4. What to do: list your hooks and rules; keep guidance in `CLAUDE.md`; make the rules that must hold a required CI check; run a thread on your own computer when it needs your hooks.
5. Where Mneme fits (short), then FAQ.

**Visual:** one table of settings by place (local session, single-repository cloud session, project cloud thread). No screenshots of the thread.

**Title alternatives**

- Boris Cherny's 12 Claude Code Tips: December 2026 vs January (the chat's version; closer to the recaps that already exist)
- Claude Code Projects Don't Run Your Repo Hooks: What to Check First (clearer finding, loses the name people search for)

## Key facts, figures, sources

"Verified" means read at the source on 2026-12-26. Recheck the docs on build day, because Projects is in public beta.

| Claim | Source URL | Verified? |
|---|---|---|
| December thread: posted 2026-12-23, 12 numbered tips | https://x.com/bcherny/status/2135821781680509089 | verified on X |
| 95% of his work is in Projects and 5% in Tag (Slack). This is his own estimate, and it is **not** a cloud percentage. | same thread, tip 1 | verified on X |
| He runs everything in the cloud except local-only tasks, and switched about six months ago | same thread, tip 2 | verified on X |
| Auto mode for everything; a "verify" skill; weekly maintenance routines | same thread, tips 3 to 5 | verified on X |
| Product, design and security principles in `docs/PRODUCT.md`, `docs/DESIGN.md`, `docs/SECURITY.md`; he says he has "started experimenting" with this | same thread, tip 8 | verified on X |
| Claude does most code review, stewarding and PR approvals at Anthropic; he runs his reviews in CI | same thread, tip 9 | verified on X; company's own account |
| Quote for the article, the only one: "keeping you in the loop on key architectural decisions" | same thread, tip 12 | verified on X |
| January thread: posted 2026-01-02, 13 numbered tips; 5 terminal sessions | https://x.com/bcherny/status/2007179832300581177 | verified on X |
| 5 to 10 web sessions; most sessions start in plan mode | same thread, tips 2 and 6 | verified on X |
| PostToolUse formatting hook; most pre-allowed commands checked into `.claude/settings.json` | same thread, tips 9 and 10 | verified on X |
| "2-3x" quality from verification | same thread, tip 13 | verified on X; his opinion, not a measurement. Leave out or say so. |
| Cloud threads in a project load `CLAUDE.md`, but hooks in `.claude/settings.json` are not run and its permission rules are not applied | https://code.claude.com/docs/en/claude-projects ("What threads pick up from your repositories") | verified; also stated on the settings and cloud-environments pages |
| A thread run on your own computer through Remote Control uses that machine's hooks and permission rules | same page | verified |
| Projects is in public beta | same page | verified |
| Other cloud sessions do read the repository's hooks if they started with one repository and none was added; Claude Tag and some other sessions are exceptions | https://code.claude.com/docs/en/cloud-environments ("What carries over from your setup") | verified |
| An organization's server-managed settings reach cloud sessions, with listed exceptions | same page | verified for cloud sessions; **unverified** for project threads specifically |
| `CLAUDE.md` is context, not enforced configuration; use a PreToolUse hook to block an action | https://code.claude.com/docs/en/memory | verified |
| Auto mode does not guarantee safety and does not replace review on sensitive operations | https://code.claude.com/docs/en/permission-modes | verified |
| Scheduled tasks (formerly routines) are in research preview in Claude Code and start from a fresh clone | https://code.claude.com/docs/en/routines | verified |

Corrected from the chat: turn 1 said about 95% of his tasks run in the cloud, and linked the January thread as the December one. Turn 2 fixed both.

Unverified, leave out: view and like counts, and any claim about whether Cherny's own project threads run hooks. He doesn't say.

## Mneme claims and maturity

| Claim | Class |
|---|---|
| Mneme's Claude Code hook checks Edit, Write and MultiEdit calls in a local session and refuses one that breaks an active rule | SHIPPED (hook fails open by default) |
| `mneme check`, set up as a required CI check, fails a pull request whose added or modified files break an active rule, wherever the agent ran | SHIPPED (rules match exact text; the check must be made required) |
| Mneme's plugin runs in a project's cloud threads | **Not tested. Do not claim.** Anthropic says threads load plugins enabled on the claude.ai account, but the plugin also needs the `mneme` command installed, and checks nothing without it. |
| One set of approved decisions applied across every agent and place it runs | CONCEPTUAL |

## Positioning constraints

- Cherny describes a personal workflow. Don't present it as Anthropic policy, an industry trend, or an endorsement of Mneme.
- Don't present the settings gap as a flaw or a secret. Anthropic documents it and offers a workaround.
- Say "cloud threads in a project" each time. "Cloud sessions don't run hooks" is false.

## Non-insight site edits requested

None from the chat. Found while checking: `/integrations/claude-code/` and `/setup/claude-code/` don't say what happens to the Mneme hook in cloud sessions or project threads. That needs a test first and its own PR.

## Held from the same chats

- **Claude Code routines and scheduled tasks guide:** held. It needs a tested answer on whether Mneme works in cloud runs, and it overlaps `cloud-agents-need-architectural-governance` and `/use-cases/autonomous-software-engineering/`.
- **The rest of `Post-Scope SEO Articles`:** a wider list of article ideas, not scoped here. Leave the chat unmarked, or record the remainder in the ledger before marking it.

## Open questions

1. Publish date and go-ahead (owner).
2. Whether Mneme's plugin hook runs in cloud threads is being scoped as a separate test. The article makes no claim about it.
