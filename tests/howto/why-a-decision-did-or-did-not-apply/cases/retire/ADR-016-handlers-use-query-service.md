---
id: ADR-016
title: Request handlers call the query service
status: accepted
priority: foundational
date: "2026-11-02"
scope: handlers
supersedes:
  - ADR-012
---
Handlers call app.services.queries, which owns connections and tenancy.
Handlers no longer import repositories directly.

## Constraints
- FORBID_LITERAL:
    value: from app.repositories
    include_paths:
      - "app/handlers/**"
