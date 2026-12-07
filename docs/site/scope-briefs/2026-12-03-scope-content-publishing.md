# Scope brief: Post-Scope content publishing

Status: **hold** (evidence not ready; the conceptual thesis is already served on the site). Not drafted.

| Field | Value |
|---|---|
| ChatGPT chat | `Post-Scope content publishing` |
| Created / last updated (UTC) | 2026-12-03 / 2026-12-03 |
| Shape | 4 turns. Turn 2 set the insight scope (strategic article plus two `/research/` reports). Turn 4 added a separate DEV.to article. Neither later turn changed the evidence. The chat says it "used the experimental results you supplied without independently inspecting the underlying artifacts". |
| Repo check | `/use-cases/infrastructure-decision-governance/` (score 77.1), `/insights/policy-as-code-engineering-decisions/` (Oct 2026, 70.9), `/concepts/engineering-decision-governance/` (63.2), `/supported-languages/terraform-governance/` (55.1), `/concepts/policy-as-code/` (53.7), `/integrations/open-policy-agent/` (42.9, research status). Homepage domains section, `/roadmap/` and `/concepts/decision-engineering/#decision-domains` (PR #395, 2026-12-04) already describe the INF-E1 experiment in one sentence each. No queued `scheduled-publish` PR (#341-#362) covers Terraform, OpenTofu or infrastructure. |

## Build card

| Field | Value |
|---|---|
| Kind | insight: **hold** |
| Title | (proposed) Engineering Decisions Beyond Application Code: From Terraform to OpenTofu |
| Slug | not assigned |
| Report-anchored (ADR-015) | no |
| Topic hub | would be architectural-governance |
| Content type | would be Research |
| OG headline | n/a |
| Editorial gate | **fail for now.** The only distinct value would be new evidence, and the evidence the scope relies on is not final or not public (see below). The conceptual thesis (decision authority separate from the enforcement engine) is already the thesis of `policy-as-code-engineering-decisions`. |
| Five questions | What changed: nothing final; Phase 0 has a development matrix only, and there is no OpenTofu result. The other four questions all depend on a result that does not exist yet. |
| Cannibalisation | Top hits above. The thesis is covered by `/insights/policy-as-code-engineering-decisions/` (OPA Terraform plan checks, Sentinel overrides, "evaluating a rule is not governing its source"). The infrastructure use case is covered by `/use-cases/infrastructure-decision-governance/` and `/supported-languages/terraform-governance/`. Verdict: **hold the research article; do not publish a thesis-only piece**. If one is wanted before evidence lands, it should be an *update* to `policy-as-code-engineering-decisions` rather than a new page. |
| Cross-links | (on resume) `policy-as-code-engineering-decisions`, `/use-cases/infrastructure-decision-governance/`, `/concepts/decision-engineering/#decision-domains` |

## Draft quality gate

Not run. No body was drafted.

## Agreed scope (from the chat)

A "technical research update, not a new infrastructure governance capability announcement". Thesis: engineering decision authority can remain independent of the technology that evaluates and enforces it. Planned structure: 10 sections, 2,000-2,500 words, with Terraform Phase 0 "23/23 validation cases" and an OpenTofu "single-plan feasibility" result with a "conditional evidence verdict" as the evidence sections. Plus two `/research/` report pages (Terraform, OpenTofu) and an off-site DEV.to article, "Your Infrastructure Policies Should Outlive Your Infrastructure Tools".

## Key facts, figures, sources

All from Mneme's own public repo, `MnemeHQ/mneme`, read from the local clone at `origin/main` on 2026-12-07.

| Claim (as scoped) | Source | Verified? |
|---|---|---|
| Terraform Phase 0: 23/23 validation cases, publishable | https://github.com/MnemeHQ/mneme/tree/main/validation/inf-e1/phase0 , `IMPLEMENTATION.md` "Development and regression results" | **Mismatch.** The repo says "23/23 development rows match". These are rows that match expected classifications: 10 BLOCK, 8 UNEVALUATED, 4 NO_VERIFIED_PASS, 1 REJECT_EVIDENCE. They are not 23 passes. `phase0_pass` is `false` and `final_eligible` is `false`. `README.md` says the final matrix is "pending an external owner approval". No final-matrix artifact exists under `phase0/` on `main`. |
| Phase 0 scope: three synthetic decisions (INF-001..003), AWS security-group plan JSON, pinned OPA, offline; no apply, CI or production | `validation/inf-e1/phase0/README.md` | verified |
| Phase 0 "closure", "approved implementation revision 446e1995", "Phase 0 proved one half of the hypothesis" | https://github.com/MnemeHQ/mneme/blob/main/docs/plans/2026-12-01-inf-e1-1-0-host-enforcement-charter.md | **Conflicts with the Phase 0 README.** Commit `446e19955c0a` exists locally but is on no remote branch. The approval it relies on is in a private repo, which cannot be verified publicly. |
| Same canonical decisions and OPA policy reused across Terraform and OpenTofu | unmerged branch `origin/feat/ot21-opentofu-adapter`, `validation/inf-e1/opentofu/README.md` | design only (SHA-256 pins in `experiment.lock.json`); no executed cross-producer result |
| OpenTofu single-plan feasibility, conditional evidence verdict | same branch README: "No genuine OpenTofu plan generation, OPA evaluation, acceptance matrix or full regression execution is authorized. The experiment stops at H2." | **not found** |
| Unchanged decision versions, policies, binding identities between experiments | `experiment.lock.json` on the unmerged branch | design intent only, not a result |
| Competitor/category table (OPA, scanners, AI code review) | none | unsourced; would be cut |

## Mneme claims and maturity

| Claim | Classification |
|---|---|
| Mneme checks Terraform/Kubernetes files by exact text match in named paths; does not parse HCL or YAML | SHIPPED (per `/use-cases/infrastructure-decision-governance/`) |
| Offline evaluation of Terraform plan JSON against synthetic firewall decisions via pinned OPA | EXPERIMENT IN PROGRESS: development matrix only, `phase0_pass=false` on public `main`; not in the released package |
| Reuse of decisions/policy across Terraform and OpenTofu plan producers | PLANNED (design on unmerged branch) |
| OpenTofu compatibility of any kind | PLANNED / not evaluated |
| Production infrastructure enforcement, apply blocking, plan provenance, Kubernetes governance | CONCEPTUAL / future research |
| Mneme-to-OPA adapter or exporter | not shipped ("No adapter or exporter exists", `/integrations/open-policy-agent/`) |

## Positioning constraints

- Homepage (PR #395): "Infrastructure and runtime decisions are research directions, not shipped features." Any piece must keep that framing.
- No "23/23 passed" wording anywhere. If cited at all, the figure is "23 of 23 development rows matched their expected classification", with the four outcome counts beside it.
- No OpenTofu result may be described until one is committed publicly.

## Non-insight site edits requested

The chat proposes `/research/terraform-decision-governance/` and `/research/opentofu-decision-governance/`. These are not built; they would follow the publish-page skill, and they are blocked on the same evidence. The DEV.to article is off-site. It is noted only and was not drafted. It inherits the same hold, because its evidence sections use the same claims.

## Resume conditions

1. Phase 0 final matrix committed publicly on `MnemeHQ/mneme` `main` with `phase0_pass: true` (or the README updated to record the approved revision), so the public record is consistent.
2. For any OpenTofu section: an executed, committed OpenTofu evaluation result on `main`. Until then, the article covers Terraform only.
3. Then re-run the gate as a Research piece about the method and its limits, which `policy-as-code-engineering-decisions` does not cover. Leave the thesis to that article and link to it.

## Open questions

- **Live-site claim to check (outside this brief's scope):** `/roadmap/` and `/concepts/decision-engineering/#decision-domains` (PR #395) say the experiment's "first phase passed, on fixed test plans only". The public Phase 0 README and IMPLEMENTATION.md on `main` say `phase0_pass` is `false`, pending external owner approval. The Phase 1.0 charter says Phase 0 is closed and approved, but cites a revision that is not on any public branch. The owner should confirm which statement is true. Then either the Phase 0 README gets updated or the two site sentences get softened, for example to "its first offline phase matched expected results on fixed test plans; final evidence is pending approval".
