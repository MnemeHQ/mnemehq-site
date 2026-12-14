---
id: ADR-015
title: Frontend code does not depend on left-pad
status: accepted
priority: foundational
date: "2026-10-04"
scope: frontend
---
Use String.prototype.padStart instead of the left-pad package.

## Constraints
- FORBID_DEPENDENCY: left-pad
