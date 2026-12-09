---
name: publish-insight
description: End-to-end procedure for turning ChatGPT "Post-" scope chats into published mnemehq.com insight articles. Use when asked to "draft insights", gather scope briefs, build an insight from a brief, or check which scope chats are unprocessed.
---

# Publish an insight

One procedure, five stages. Rules live in `PUBLISHING.md` (Insights articles, OG images,
Conceptual authority) and `docs/site/insight-publishing-contract.md`; this skill is the order of
operations and points back to them. If this file and those disagree, those win; fix this file.

Insights only. Concept pages, landing pages, pricing, roadmap and other page edits follow
`docs/site/concept-publication.md` or their own contracts and go in separate PRs.

## Agent orchestration (default for "draft insights")

The main session is the **orchestrator**: it dispatches subagents with the Agent tool, owns every
user confirmation, and never delegates a write to ChatGPT, the `scheduled-publish` label, or a
merge. Mechanical work goes to Sonnet; judgment and prose go to Opus; every gate is checked by an
agent that did not produce the thing it checks.

| Step | Agent (`model`, `effort`) | Stages | Input → output |
|------|---------------------------|--------|----------------|
| A. Capture | `sonnet`, `medium`, one agent | 1.1–1.5 | ChatGPT project → `transcript.md` per chat + candidate list |
| — | orchestrator | 1.7 | confirm the chat list with the user |
| B. Sources | `sonnet`, `medium`, one agent | 3.1 (fetch) | transcripts → `sources/` (excerpts, PDFs, rendered chart pages, final URLs) |
| C. Brief + draft | `opus`, `medium`, one per chat, in parallel | 2, 3.1 (verify) –3.4.2 | transcript + sources → brief, `body.html`, `faq.json`, slop score, lint result |
| D. Cold read | `sonnet`, `low`, fresh, one per draft | 3.4.3 | `body.html` only → `coldread.md` |
| E. Claim audit | `opus`, `medium`, fresh, one per draft | 5.1–5.2 (`claim-audit` skill) | `body.html` + brief + `sources/` → `audit.md` (every Mneme claim classified, every figure re-checked) |
| — | orchestrator | — | loop C ← D/E findings until both pass; confirm titles, count and dates with the user |
| F. Publish | `sonnet`, `medium`, one agent, articles in sequence | 3.5–4, 5.4 (no label) | approved drafts → page, manifest, registration, OG, validators, one PR per article + the docs PR |
| — | orchestrator | 5.4 | add `scheduled-publish` labels after the user's go-ahead |
| H. Schedule check | orchestrator, or `sonnet`, `low` | 5.5, 5.7 | at the start of every run, and daily while a queue is open → queue state, publisher runs, deploy SHA, index status of the last 14 days' articles |
| G. Close out | `sonnet`, `medium` | 5.5–5.6 | after verified deploys and the user's confirmation of the exact chats → ledger, `***` marks, verification |

Why this split, beyond "cheap model for cheap work":

- **Capture and sources are separate from drafting** so the Opus drafters never touch the browser.
  The browser is the user's single real Chrome: only one agent drives it at a time (A, then B, then
  G), never parallel agents. Drafters work from files and run in parallel.
- **Analysis stays with the drafter.** The editorial gate, cannibalisation verdict and citation
  verification decide what gets written, so the Opus agent that writes the article also writes
  its brief. Sonnet fetches the evidence; Opus judges it.
- **The audit is a second Opus, not the drafter re-reading itself.** The capability-claim errors
  CI missed in past batches were caught by an independent audit. Give E the brief and sources but
  not C's reasoning. D gets only the draft, per the cold-read rule.
- **Publishing runs in sequence** in one agent: `publish_on` dates are consecutive and branch
  switches in a shared worktree have put commits on the wrong branch before.

**Handoff directory.** Everything between agents lives in the session scratchpad at
`<scratchpad>/insights-<yyyy-mm-dd>/<chat-slug>/` (`transcript.md`, `sources/`, `body.html`,
`faq.json`, `coldread.md`, `audit.md`). Transcripts and source dumps never enter the repo: it is
public, and only the privacy-filtered brief is committed (see Stage 1). Pass absolute paths in
every prompt.

**Briefing subagents.** Each prompt names its stage numbers in this file and tells the agent to
read this file and the rules it points to; the agent has no other context. Every prompt also says:
do not ask the user anything, do not rename, message or delete ChatGPT chats, do not add labels,
merge or push to `main`; stop and report instead. A and G must state the truncation check and the
exact chats to mark, respectively. If a subagent has no `mcp__claude-in-chrome__*` tools, the
orchestrator runs that step itself.

**Single article or a resumed batch.** Skip steps whose outputs already exist (a brief marked
ready, a draft with a passing audit). The orchestrator may run a step inline when it is a handful
of tool calls; the gates (D, E) are always separate agents.

## Stage 1: Intake (read-only)

1. Read `docs/site/insights-scope-ledger.md` and `docs/site/scope-briefs/README.md`.
2. Open ChatGPT in the user's real Chrome (`mcp__claude-in-chrome__*`), project
   **Mneme Growth and GTM**. Use the project page's list,
   not search.
3. Match the `Post-` prefix case-insensitively (`post-reverse engineer decisions` counts). A
   `Post-` chat whose title contains `*` is processed (shipped, merged into a shipped article, or dropped). Unmarked chats are candidates, but the
   test of "shipped" is the repo: `git log origin/main` and `ls site/insights/`. Renaming re-sorts
   chats, so list position means nothing.
4. Skip `Post-tv-` chats: they belong to theovalmis.com and never enter `site/`.
5. Read every candidate chat **in full**: expand "Show more", read every turn. The last turns often
   reverse earlier ones; the final agreed scope is what counts. **Prove completeness before
   briefing:** `get_page_text` returns collapsed turns cut off at "…Show more", and a long scope
   answer can hide its middle behind one (the 2026-10-20 batch missed this on two chats). For each
   chat, click every in-chat "Show more" (`find "Show more"`, then click; the project sidebar has
   its own, ignore those), re-run `get_page_text`, and confirm no "…Show more" marker remains in
   the turn text. A chat is not read until the page text shows no truncation marker. Briefs list
   each chat's turn count and note that the check passed.
6. Never rename, delete or message a chat in this stage (marking happens only at close-out, Stage 5).
7. Confirm the list of chats and titles with the user before writing anything.

Tip: `get_page_text` reads a whole chat. Inline citations render only as labels ("Reuters +2");
pull their real URLs from the `<a href>` elements in `main`, and strip `?utm_source=chatgpt.com`.

Reddit is unreachable: reddit.com is blocked by safety policy in both Claude in Chrome and the
in-app browser, and scripted requests get a 403. If a chat cites a Reddit thread, flag it in the
brief's source list up front: the user pastes the content, or the citation is dropped.

**This repository is public.** Briefs and every other file here are world-readable. Never copy
into them: investor or fundraising details, sales-pipeline or customer-conversation facts, names
of prospects, design partners or private contacts, internal competitive threat or valuation
assessments, or go-to-market targeting. Summarise what the site needs and note that other
follow-ups are tracked privately.

## Stage 2: Brief

Write one brief per chat at `docs/site/scope-briefs/<yyyy-mm-dd>-<kebab-title>.md` from
`docs/site/scope-briefs/TEMPLATE.md`, and add it to the README index. Date = chat creation date
(UTC). The **Build card** must be complete before Stage 3:

- slug, title, report-anchored or not (ADR-015), topic hub, OG headline (4-7 words), eyebrow
- editorial-gate verdict (below)
- cannibalisation check (below)
- every source with a verified / unverified flag
- every Mneme claim with its maturity class

### Editorial gate

Publish only if the piece does at least one of: targets a distinct query; adds new evidence to a
Mneme thesis; creates an entry point from a named report, vendor or paper; supports a cornerstone
through internal linking. Not because an announcement can be reframed as "this also needs
governance". It must answer: what changed, why it matters, what breaks, what teams should do, how
governance helps. Fail the gate → record "drop" or "re-angle" in the brief and stop.

### Cannibalisation check

Run for every proposed page, with its title and target keywords:

```bash
python scripts/find_overlap.py "<proposed title>" --keywords "<kw1>,<kw2>"
```

It ranks existing pages (insights, concepts, compare, docs, use-cases) by rarity-weighted overlap
of title, H1, description, lede, OG image alt text and slug. It does not read article bodies, so
also search them for the proposal's key figures, entities and source names, e.g.
`git grep -n -i -E "240%|national bureau|nber" -- site/insights` (the 2026-10-12 miss: a
scoped "new" NBER article already existed as `ai-throughput-is-not-engineering-throughput`). It is a screen, not a verdict: read every page scoring 40 or
more and judge whether a searcher for the target query would be served by it. Record the top hits
and scores in the brief, then one verdict:

- **clear**: distinct query or named-source entry point; link to the top hits.
- **re-angle**: same topic, different intent; state the narrower angle that separates them.
- **update instead**: same entity or query as an existing page (e.g. a new version of a spec
  already covered); extend that page, do not publish a new one.
- **merge or drop**: same thesis as an existing page.

Also compare the candidates in the batch with each other (the script only sees published pages):
two briefs scoping the same thesis become one article. New category terms proposed in the same
batch compete too; settle them together under the terminology lock before building any of them.

## Stage 3: Build

1. **Verify every citation against the live source** before writing a sentence that depends on it.
   Never ship a fabricated ID, report title or statistic. Record the check in the brief.
   - **Chart figures need a rendered page.** Text extraction misreads charts: pdf.js and
     `pdftotext -layout` both misordered the EY "Most common SDLC bottlenecks" bar chart and put
     code review's 32% on test generation; only the Opus audit caught it (batch 1, #216). Render
     the page with PyMuPDF and read the image:
     `python -c "import fitz; fitz.open('r.pdf')[N].get_pixmap(dpi=150).save('pN.png')"`
     (`N` is zero-based).
   - **PDFs that download instead of rendering** (in either browser): open a page on the report's
     own domain, `fetch()` the PDF from there, and parse it with pdf.js loaded from cdnjs.
2. Write the body following PUBLISHING.md: News → Problem → Governance; for engineering leaders;
   concrete and declarative; never "bottleneck"; no em dashes as connective tissue; domain is
   `mnemehq.com`; terminology lock ("decision corpus", "enforcement", "drift"...); "decision
   layer" thesis framing only per the 2026-09-11 amendment.
3. Report-anchored pieces: verbatim entity first in all six title fields; meta description leads
   with source + figure verified against the body.
4. **Comprehension and slop filter (gate before the final write-up).** The draft does not become a
   page until it passes all three:
   1. **Slop pass:** apply the `stop-slop` skill to the draft and score it on its 50-point rubric.
      Below 35, revise and rescore. Record the final score in the brief. (`stop-slop` is a
      user-level skill; if it is not installed, score the same five dimensions by hand:
      directness, rhythm, trust, authenticity, density, each out of 10.)
   2. **Voice:** the insight template and patterns table in `.claude/skills/site-voice/SKILL.md`.
      The O'Reilly article it names is the reference voice.
   3. **Lint:** `python scripts/lint_prose.py <body.html>`. Zero errors (house voice: no
      "bottleneck", no em dash). A block that quotes an external source verbatim (a report title
      or a quotation) may carry `<!-- voice-ok: reason -->` before it; that exempts only that
      block, never house prose. Fix every warning or justify it in the brief: slop phrases, sentences averaging
      over 22 words, more than 15% over 30 words, Flesch under 30, paragraphs over 120 words,
      acronyms not expanded on first use.
   4. **Cold read:** a reviewer with no context (a fresh subagent given only the draft, never the
      brief or the chat) answers: what is the thesis in one sentence; who should act and what
      should they do; which terms were unclear. Pass only if the thesis matches the brief's, the
      action is concrete, and every unclear term gets defined at first use. Internal names (ADR
      numbers, O1, DG1, codenames) must be defined or removed. "Decision Index" is a product term with its own docs page; define it at first use.
5. **Diagrams reuse a primitive.** If the article needs a diagram, use one of the canonical
   primitives in `site/assets/css/diagrams-v2.css` and link that stylesheet. A new inline `<svg>` is
   allowed only as a documented exception in `docs/site/insight-diagram-exceptions.json` (contract
   check 11); `check_insights.py` fails on anything else. The publisher takes only the article
   directory from the queued PR, so an exception lands on `main` in its own docs PR first.
6. Create the page:
   ```bash
   python scripts/new_article.py --slug <slug> --title "<title>" \
     --description "<150-160 chars>" --date <YYYY-MM-DD> --lede "<standfirst>" \
     --body-file <body.html> --type "<canonical type>" --topic <hub> [--read-time ...] [--faq faq.json]
   ```
   It writes the page only. There is no `--register` flag; registration is the next step.

## Stage 4: Register and validate

Registration is scripted. Write the article's manifest at `publish-queue/<slug>.json` (slug,
title, description, type, topic, read_time, og_headline, og_alt, publish_on, and `reciprocal`: a
list of `{host, desc}` for 2-3 related insights), then:

```bash
python scripts/register_insight.py <slug>          # dates the page, adds sitemap, archive and hub
                                                   # cards + hasPart, OG record, reciprocal links,
                                                   # bumps dateModified, runs the catalogue sync
python scripts/render_og.py --strict --out site --only insights/<slug>/   # needs Chromium; local only
```

It covers every step in `docs/site/insight-publishing-contract.md` and is idempotent. The
scheduled publisher re-runs it on `main` at publish time (Stage 5), so registration in the PR only
has to make the PR's own CI pass.

Validate, in order (all must pass):

```bash
python scripts/render_og.py --strict --dry-run
python scripts/check_og_coverage.py
python scripts/lint_og_voice.py
python scripts/check_og_render_unique.py
python scripts/sync_insights_catalog.py --check
python scripts/check_insight_types.py
python scripts/check_insights.py
python scripts/check_encoding.py site scripts
python scripts/lint_prose.py site/insights/<slug>/index.html   # re-run on the built page
```

`lint_prose.py` is not a CI gate: 133 of 179 published articles (as of 2026-10-12) predate it and still use em dashes, and 25 use "bottleneck"
in body prose. Apply it to new and substantially edited articles only.

## Stage 5: Audit, PR, ship, close out

1. **Opus audit before merge** (required). Run the `claim-audit` skill
   (`.claude/skills/claim-audit/SKILL.md`) as step E: fresh agent, every Mneme sentence
   classified, every figure re-checked, `VERDICT: PASS` before the PR opens. Apply its
   replacement text and re-audit until it passes.
2. **Citation verification is mandatory before publication.** Scope briefs may carry unverified
   citations; an article may not. Every source row in the brief must read "verified" (checked
   against the live source, with the page or section) before the PR is opened. Unverifiable
   claims are cut, not softened.
3. Category or tagline changes need ADR-001/013/014 amendments in `MnemeHQ/mneme` first.
4. **One PR per article, queued for a date.** Insights publish one per day through
   `.github/workflows/scheduled-publish.yml` (PUBLISHING.md, "Scheduled publishing"). The crons
   say 13:07 UTC, but GitHub fires them hours late: in 2026-11-18 to 11-21 the five daily slots ran
   between 20:00 and 23:30 UTC. Treat the publish date as reliable and the hour as not.
   Do not bypass the cadence with `catch_up` or hand merges to clear a backlog: of the seven
   articles merged together on 2026-11-13, three had no search impressions a week later, while
   every daily-published article from 11-14 to 11-16 showed impressions within four days. Give each
   article its own `site/` branch and PR containing the article directory (with its rendered
   `og-v2.png`), its manifest and its registration, labelled `scheduled-publish`. Set `publish_on`
   to consecutive days after the last date already queued (`python scripts/publish_queue.py list`).
   Briefs and other docs go in a separate docs PR, merged normally. Right before each commit,
   confirm `git branch --show-current` (or run `scripts/check_worktree_context.py`). In a reused or
   shared worktree another session can switch the branch mid-run; in batch 1 a commit landed on
   the wrong branch that way. Fill the Execution provenance block (`AGENTS.md`). Confirm titles,
   count and dates with the user before adding the label: the label is the go-ahead, and the
   publisher squash-merges with no further review.
5. Deployed means: a successful "Deploy site to mnemehq.com" run for the exact `main` SHA, and
   `site-deployed` resolving to it. Merge alone is not deployment. The publisher dispatches the
   deploy itself; check the run for each day's merge SHA. A failed publish labels the PR
   `publish-blocked` and comments the run link; fix it and remove the label.
6. Close out, in this order, once deployment is verified:
   1. Add the chat to the ledger's Published table (PR, merge date) and set the brief's status to
      "built" (or "dropped" / "merged", with the reason).
   2. **Mark the chat in ChatGPT (required):** rename it to `***<original title>` in the user's
      real Chrome, in the Mneme Growth and GTM project. Mark every chat whose batch has shipped,
      even if later phases are still open (owner decision, 2026-10-22): record each remaining item
      in the ledger's "Partially processed" section so the marker does not hide it. The briefs
      carry the full phased scope.
      Marking is a required step, but this file is not a standing authorisation: list the exact
      chats you will rename and get the user's confirmation in chat first. It is the only write
      to ChatGPT in this procedure. Never rename a chat for any other reason, never edit or delete
      messages, never mark a `Post-tv-` chat.
   3. Verify each mark: re-list the project's conversations and confirm the new titles start with
      `***`. Report the marked chats, and any that stayed unmarked with why, in the close-out
      message.
7. **Schedule and index check (Step H).** Run it at the start of every "draft insights" run, so a
   new batch is queued behind the right date, and again each day while a queue is open:
   1. Queue: `python scripts/publish_queue.py list` and
      `gh pr list --label scheduled-publish --state open`. Flag any PR labelled `publish-blocked`
      or showing CONFLICTING. GitHub runs no checks on a conflicting head, so the publisher blocks
      it. Never push a fix onto a queued branch: rebuild it from current `main` (article directory
      and manifest from the old head, `register_insight.py <slug>`, validators, force-push with
      lease).
   2. Publisher: `gh run list --workflow scheduled-publish.yml -L 10`. If a day with a due
      article has no successful run that merged it, `gh workflow run scheduled-publish.yml` is safe
      (the one-per-day guard holds).
   3. Deploy: for each publish merge SHA, a successful "Deploy site to mnemehq.com" run, and
      `git ls-remote --tags origin site-deployed` at or after it. Use `ls-remote`: a local
      `site-deployed` tag is not refreshed by a plain `git fetch` and goes stale.
   4. Index: Search Console impressions per article from BigQuery
      (`mneme-hq-prod.searchconsole.searchdata_url_impression`, `url LIKE '%/insights/<slug>/%'`;
      check `MAX(data_date)` first, the export lags about two days). For any article with no
      impressions seven or more days after publishing, confirm the page returns 200, carries
      `index, follow`, a self canonical, and appears in `sitemap.xml`, then ask the user to run
      URL Inspection → Request indexing in Search Console. That needs their sign-in and is theirs
      to do. Zero impressions is not proof of "not indexed", only the signal to inspect.
   Report the four results in one short table before starting Step A.
