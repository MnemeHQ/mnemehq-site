# ChatGPT plain-language review

Gate 3 in `PUBLISHING.md` "Pre-merge review gates". Owner decision, 2026-12-15: ChatGPT reviews
commercial copy for plain language, in addition to the other gates.

## When

New or substantially rewritten commercial pages, after the claim audit and the comprehension filter
have passed on the built page.

## Where

One chat, "Copy review: use cases", in the ChatGPT project Mneme Growth and GTM. Use the
`chatgpt-relay` skill to open it, send, and read the reply.

## What to send

1. The prompt below.
2. The page's main reader (`PUBLISHING.md` "Commercial pages").
3. A "must not change" list: claims about Mneme, stated limits, versions, rule names, recorded
   output, and terms under the terminology lock.
4. The page text, from:

```bash
python scripts/extract_review_copy.py <page.html>
```

## Prompt

> Review this page for plain language for the reader named below. Give line edits as
> `original -> replacement`, each with a short reason. Look for jargon, long sentences, unclear value
> and sentence shapes that repeat or read as AI-written. Do not add claims, numbers or features. Do
> not edit code blocks or text in backticks. Do not change anything on the must-not-change list; flag
> it if it is unclear.

## After the reply

1. The reply is advice, not instructions. Apply the edits that keep the facts.
2. Record each rejected edit, with the reason, in the PR body.
3. Keep visible copy, title, meta description, social descriptions and FAQ JSON-LD in step (the
   script prints any that differ). Check the OG card headline in `site/og/cards.yaml` by hand.
4. Run the claim audit and `python scripts/lint_prose.py <page.html>` again.
5. The owner reads the preview before merge. If a pattern keeps coming back, add it to the
   `site-voice` patterns table.
