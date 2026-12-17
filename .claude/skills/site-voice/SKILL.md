---
name: site-voice
description: Use when writing or revising reader-facing copy on mnemehq.com (use-case, persona, compare, landing, insight, docs, how-to, concept pages, and their titles, ledes, headings and OG/meta descriptions), when copy "sounds AI-written", "cheesy" or "templated", or before the cluster voice review of a batch of pages.
---

# Mneme site voice and page templates

The reference for how Mneme sounds is Theo's O'Reilly Radar article "When Architecture Decisions
Actually Apply":
https://www.oreilly.com/radar/when-architecture-decisions-actually-apply/. It is the reference for
the voice, not a template for the structure of every page.

The site has three kinds of page and they don't share a narrative template. They share the voice.

Approved by Theo on 2026-12-08, after he read nine rewritten use-case pages and found them "too AI",
with "cheesy" headers, even though they passed every other gate. The patterns that caused that are
listed under "Patterns that make copy read as AI-written".

## The voice

Write as an engineer explaining something they investigated to another engineer.

- **Start with the subject, not a hook.** The article opens with a claim and moves to a concrete
  case ("Here's the story of how one controlled repository…"). There's no question, no
  "Imagine", and no addressing the reader in the first sentence.
- **Connected prose that develops.** Each section adds something the previous one didn't establish.
  Long explanatory sentences are normal. A short sentence is for emphasis after a long one, not the
  default rhythm. Contractions are fine. No em dashes. A colon introduces a definition or an
  explanation.
- **Plain words, precise nouns.** Name the artifact: the ADR, the import line, the path, the pull
  request, the exit code. Prefer "the agent added `import requests` to `src/payments/client.py`"
  over "the agent introduced a prohibited dependency". Define a term once, inline, at first use
  ("I think of this as authority flattening: …").
- **Capabilities as behaviour, limits as properties.** Say what the mechanism does, and let its
  limit follow from it: "The rule matches the text in the ADR, so its behaviour is predictable: a
  different spelling passes." Never promise an outcome and then narrow it with a disclaimer.
- **Hedge judgments, not results.** "I think", "usually" and "in our run" go on interpretations.
  Measured results are stated flatly: "from 6 of 15 runs to 10 of 15". No percentages for small
  samples.
- **No hype.** No superlatives, no "confidence", "velocity", "at scale", "future-proof",
  "agentic software factory", no transformation talk. These are what generic competitor copy is
  made of (see "Competitor benchmark").
- **Second person sparingly.** "Your team", "your reviewers" and "your decisions" in every
  sentence sounds like a salesperson describing an imagined customer. Describing what happens in
  engineering teams is usually more credible.

These are observations about why the article works, not quotas. Don't enforce an average sentence
length or a contraction count; a page that does that will sound generated in a different way.

## Commercial pages are business casual

Owner review, 2026-12-08 (third round): commercial pages written in the article's voice still read
"too AI" and "too wordy". The article's voice is the model for **insights**. **Commercial pages**
(use case, persona, compare, landing) are **business casual**: the same honesty and precision, said
the way a senior engineer explains it to a peer over coffee.

- **Lead with the problem and the outcome.** The hero says what goes wrong and what changes with
  Mneme. The first section expands the problem in the reader's terms (rework, repeated review
  comments, risk) and gives the outcome.
- **Short sentences, one idea each.** Most are under 18 words. Never chain three clauses with commas.
- **Everyday verbs:** catches, flags, fails, blocks, slips through, comes back, banned. Not "passes
  it", "returns a verdict", "evaluates", "is scoped to", "deterministic", "typed rule",
  "applicability".
- **"You" and "your team" are fine in moderation.**
- **No defensive disclaimers.** No apology or self-protection lines: "we have no measured
  savings", "no case study yet", "not a compliance tool", "doesn't detect patient data", "your
  reviewers still check". Claim only what ships, and there is nothing to apologise for.
- **State how the mechanism works once, as a fact:** how matching works (exact text) and what it
  needs to run (agent hook or CI), in at most two short sentences in one place, with a docs link.
  No limits section, no warning-style heading, no "so X gets through" tail.
- **Cut hard.** Say each point once. Exit-code modes, false positives, spelling variants and adapter
  nuances belong in the docs; link there.
- **Plain headings beat clever ones.** "How to set it up" is fine even if another page uses
  something similar. Cryptic headings are worse than repeated plain ones.

| Before (rejected) | After |
|---|---|
| A Mneme rule forbids the retired call's exact text in migrated folders and still passes it in legacy code. | Mneme catches the old call in code you've already migrated, and leaves your legacy code alone. |
| Heading: "The decision sits in an ADR". Body: "Each assistant keeps its instructions in its own file, the copies drift apart as people edit one and forget the others, and none of those files checks what the assistant writes." | Heading: "Why instructions files aren't enough". Body: "Each assistant has its own instructions file. Someone updates one and forgets the others, so they drift. And an instructions file can't check what the assistant actually wrote." |

## Headings

| Element | Case | Form |
|---|---|---|
| Commercial H1 (use case, persona, compare, landing) | Title Case | Plain label or specific engineering subject, with the head term: "ADR Enforcement for AI Coding Agents" |
| Insight H1 | Title Case | States the idea or finding: "When Architecture Decisions Actually Apply" |
| Docs, how-to and concept H1 | Sentence case | Task or concept: "Give agents the decisions that apply" |
| All H2 and H3 | Sentence case | Names what the section is about, 2 to 8 words, no full stop |
| CTA labels, nav | Sentence case | The action: "Request a pilot", "Run the Architecture Audit" |

A heading helps the reader navigate an argument; it doesn't persuade on its own. The article's
H2s: "Retrieval finds; applicability governs", "What scope changed", "Blocking is easier than
guiding", "When judgment becomes authority". Good use-case H2s: "When an agent reads the ADR",
"Guidance and enforcement", "Checking ADR-012", "Configuring the check", "Which decisions to
enforce".

The outcome and benefit the owner asks for go in the lede, not in a formula H1. A statement H1 is
fine when it names a distinctive job in concrete terms (CodeRabbit's "Prioritize PRs by impact, not
arrival order").

## Page templates by purpose

Each page has the elements of its type. The order can change to suit the subject: a migration page
may need scope before the failure, a CI page may start from a pull request.

### Commercial: use case, persona, compare, landing
Reader's question: is this relevant to my engineering organisation?

1. **H1:** the engineering problem or job, with the head term.
   Use-case heroes (owner, 2026-12-16) replace items 1 and 2: the H1 names what can go wrong in
   production in about 8 words; one line gives what it costs (a cited published figure, with a
   linked source) and what Mneme stops. The hero has no button. The hub hero is the exception: it states the benefit of governance, and costs stay on the individual pages.
2. **Lede (2 sentences, about 30 to 40 words):** a concrete situation that goes wrong, and
   where Mneme checks it. The benefit is stated in the reader's terms, not as a slogan. The hero is
   read in one glance: the article's long sentences belong in the body, not here. No inline code in
   the hero; show the file and the line in the body. Nothing under the hero buttons: the pilot or
   Audit explanation goes in the closer or a mid-page band (Theo, 2026-12-08: "too much copy at the
   top"). Style the lede to be read, not skimmed past: body text colour (`--text`, not `--muted`),
   about 1.15rem, line height about 1.65, a measure of about 600px.
3. **What it costs and what changes:** after the problem, say what a broken decision costs in
   review time and rework, and what changes when it is checked, in plain words. End with a text link
   to the break-even calculator (`/tools/governance-roi-calculator/`, `data-cta-intent="roi_calc"`,
   `data-cta-position="mid"`), not a filled button. No figure unless it is measured or labelled as an
   example. Write this heading for the page: no shared wording across pages.
4. **Context:** why existing practice (instructions, review, another model) doesn't cover it.
5. **Evidence:** a real decision, change and observed output, labelled as our test repository
   where it is one.
6. **How it works:** the two-sentence statement of matching and where it runs, in one place.
7. **Implementation:** enough to judge the adoption effort; link to docs for detail.
8. **Close and CTA:** where this approach is useful, and one primary next action chosen for the
   page's main reader (`PUBLISHING.md` "Commercial pages"). The CTA stays out of the technical
   argument.

Tables when a comparison is easier to read as one. Comparison pages compare verified capabilities;
they don't use an invented failure story to make Mneme look better.

### Insight: articles, research, industry analysis
Reader's question: what does this change about how I understand the problem? This is where the
article's voice is kept most closely.

Title states the idea or finding. Which opening applies depends on the piece. A report-anchored
piece (built on a named report, vendor or paper) leads with that entity, as `PUBLISHING.md` [ED]
requires, then moves to the claim. An original or point-of-view piece opens on the substantive claim
itself and keeps its concept-first title. Either way, establish the case, the current understanding,
the new evidence, what it changes and what it leaves open. Separate results from interpretation from
speculation. First person only for work we did and judgments we formed. The conclusion returns to the
argument, now further developed. No product pitch in the body; the CTA is separate and at the end (the
closing "Where Mneme fits" block is that CTA block, not body prose). Process and gates:
`publish-insight`.

### Educational: docs, how-to, concept, reference
Reader's question: how do I understand or do this correctly? Don't manufacture a narrative.

- **How-to:** result, prerequisites, steps, commands, expected output, troubleshooting.
- **Concept:** definition, why it matters, behaviour, example, limits, related concepts.
- **Reference:** exact syntax, parameters, values, exit codes, scope, edge cases.

Rule names, hook behaviour, exit codes and configuration live here. Precision beats elegance.

## Patterns that make copy read as AI-written

Most of these were on the nine use-case pages Theo rejected on 2026-12-08; later rows are dated or
added from his later reviews:

| Pattern | Example that failed | Instead |
|---|---|---|
| One H1 formula across pages | "Catch … Your Team Ruled Out" on 5 of 9 pages; "Make … Hold" | Plain label with the head term; vary by subject |
| Symmetrical drama | "The decision was written down. The agent broke it anyway." | Describe what happened, with the file and the line |
| Manufactured contrast | "An instruction the model reads is not a check on what it writes." | Use a contrast only when the distinction is the technical point, once |
| Evidence as slogan | "One decision, one change, one failed check." | "Checking ADR-012" |
| Repeated stock heading | "What this catches, and what it does not." on every page | A heading specific to the page, such as "Checking ADR-012" |
| Bolted-on disclaimer | "…; other spellings still need review." ending every lede | Cut it; state how matching works once |
| Copywriting closer | "Start with the one [thing] your reviewers keep restating." | Say where the approach is useful, then the CTA |
| Artificial specificity | "one decision", "one import", "one rule" | Name the ADR, the expression, the path, the result |
| Over-signposting | "The takeaway:", "The evidence:" in headings | Let the section's content show its purpose |
| A punchline at every section end | memorable last lines | End when the explanation ends |
| "Ruled out" everywhere | dozens of uses | "forbids", "decided against", or just the rule |
| Long hero lede | 79 to 105 words, sentences of 35 to 44 words (second rewrite, 2026-12-08) | 30 to 40 words; long sentences go in the body |
| Every lede ending on what passes | "…: a renamed import passes." on 7 of 9 pages | End the lede on the outcome |
| Copying this skill's example wording | "which keeps it predictable and narrow" on 4 pages | Write each page's sentence from its own case |
| The same middle on every page | the O'Reilly paragraph, a guidance-versus-check paragraph and a prohibition-versus-sanctioned-path paragraph on 6 to 8 of 8 pages | Cite the experiment in full on one or two pages, and briefly elsewhere only where it adds something; make each page's reframe from its own case |
| A repeated story beat | "since that's the shortest path to working code" on 6 pages | Say what the agent wrote; skip the motive |
| The pilot pitch three times on one page | hero, mid band and closer | Once near the hero and once at the end |
| A tool given a human verb: names | "names the decision" | "provides you with the decision behind it" |
| Defensive disclaimer (owner, 2026-12-16) | "We have no measured savings." "No case study yet." | Leave it out |
| A limits section | "What it won't catch" with a bullet per variant | Two factual sentences and a docs link |
| A tool "failing" or "flagging" code (owner, 2026-12-16) | "Mneme fails banned code" | "Mneme stops prohibited code" |

Watch for these in OG card headlines and meta descriptions too. A rewrite that removes one set of
patterns tends to create a new shared one: the 2026-12-08 second pass swapped "Catch … Ruled Out" for
long ledes ending on what passes, and the cluster review caught it.

## Competitor benchmark (fetched 2026-12-08)

Credible to senior engineers: they name the reader's artifact and a specific behaviour.
- Semgrep Guardian: "Coding agents install malicious packages, hardcode secrets, and write
  vulnerable patterns."
- Endor Labs: H1 "Coding Agent Governance", lede "Coding agents install packages, run commands,
  call tools, and operate with developer-level access."
- Cursor Bugbot: "AI code review that catches real bugs".
- Sourcegraph security: "When a vulnerability lands, can you identify every affected repository?"

Generic, to avoid: "Build with AI. Secure with Snyk.", "Code confidence for the agentic software
factory" (Sonar), "Develop enduring software at scale" (Cursor enterprise), "The next generation of
code review." (Graphite).

## Gates

The voice gates add to, and don't replace, `PUBLISHING.md` "Pre-merge review gates" (stop-slop at
least 35/50, `lint_prose.py`, cold read, claim audit). A page can pass all of those and still read
as templated.

1. **Per page:** the writer checks the page against the patterns table above and lists any it kept,
   with the reason.
2. **Cluster voice review:** whenever a PR changes two or more pages of the same type, a fresh
   agent reads all pages of that type together. Ask it:
   - Does each page have its own subject and argument?
   - Is any heading, sentence shape or closer repeated across pages?
   - Could an experienced engineer plausibly have written each heading?
   - Which paragraphs exist to persuade rather than to inform?

   Record the result in the PR body.
3. Copy changed to fix voice goes back through the claim audit. Plainer wording often drops a
   qualifier, or adds one.
4. **Plain-language review (commercial pages):** ChatGPT reviews the built page, then the claim
   audit and lint run again (`docs/site/chatgpt-copy-review.md`).
