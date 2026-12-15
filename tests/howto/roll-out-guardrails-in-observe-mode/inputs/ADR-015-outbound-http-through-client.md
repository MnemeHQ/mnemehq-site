---
id: ADR-015
title: Outbound HTTP goes through the shared client
status: accepted
priority: foundational
date: "2026-10-01"
scope: outbound_http
---
Application code calls other services through app/clients/http.py, which
sets timeouts and retries in one place. Importing requests anywhere else
skips both.

## Constraints
- FORBID_LITERAL:
    value: import requests
    include_paths:
      - "app/**"
    exclude_paths:
      - "app/clients/**"
