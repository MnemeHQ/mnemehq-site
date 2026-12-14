---
id: ADR-018
title: Reporting queries read from the replica
status: accepted
priority: normal
date: "2026-10-01"
scope: reporting
---
Monthly and ad-hoc reports run against the read replica so long queries
don't hold locks on the primary database.
