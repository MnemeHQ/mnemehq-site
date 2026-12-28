---
id: ADR-013
title: Background jobs run on Pub/Sub
status: accepted
priority: foundational
date: "2026-10-02"
scope: jobs
---
Workers publish to Pub/Sub. We do not run a separate task queue.

## Constraints
- FORBID_DEPENDENCY: celery
