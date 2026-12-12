# CRR — Master Directive 017: Authoritative Version 1 Scope (GOV-017-SF-01)

Date: 2026-12-10 (Asia/Calcutta). Branch `release/crr-v1-candidate`.
Production activation: NOT AUTHORIZED. Actual industrial operations: NOT AUTHORIZED.
Commercial discovery: separate parallel workstream. No automatic MD018.

## Capability groups and disposition

| Group | Capability | Implementation | Assurance | Classification |
|---|---|---|---|---|
| A | Canonical resource infrastructure (orgs, actors, locations, resources, states, demands, capabilities, transformations, knowledge refs) | `src/crr/models.py`, `*_model.py`, `api.py`, `demand_api.py`, `capability_api.py` | 487 tests + CP73 stages 4–6 (real POST intake + persisted verification) | VERIFIED (synthetic scope) |
| B | Computational opportunity infrastructure (forward/inverse assessment, direct/1-step/2-step routing, constraint evaluation, completeness disclosure, exact quantities, economics, bounded optimization, counterfactuals) | `src/crr/domain/routing.py`, `assessment.py`, `economics.py`, `optimization.py`, `assessment_api.py` | CP73 stages 10–20 hardened; oracle tests | VERIFIED within declared bounds |
| C | Commercial coordination (opportunities, offers, agreements, reservations, transactions, lifecycle, exceptions/corrections) | `opportunity_api.py`, `offer_api.py`, `agreement_api.py`, `execution_api.py` | CP73 stages 21–26, 29 | VERIFIED (synthetic) |
| D | Physical execution and evidence (planning, reporting, claim evidence, verification, corrections, reconciliation) | `execution_api.py`, `verification_api.py`, `verification_service.py` | CP73 stages 25–30 | VERIFIED (synthetic reviewer boundary preserved) |
| E | Bounded transformed workflow extension | design only | CP28–CP37 decision package required | BLOCKED_DECISION (P3-N01 held; founder approval required) |
| F | Jev intelligence (provider-independent registry, adapters, deterministic fallback, kill switch, per-task qualification) | `src/crr/intelligence/` | MD013 24/24; CP73 stages 9, 31–34; real Laya inference BLOCKED on ~2 GB host | PARTIAL — real inference BLOCKED_EXTERNAL (D3–D5) |
| G | Workspace (authenticated pages) | `src/crr/api.py` workspace routes | CP73 stage 3 login 303 | VERIFIED (dev scope) |
| H | Developer infrastructure (versioned APIs + independent HTTP client) | OpenAPI 72+ paths; `examples/computational_client.py` | CP87 client run: 12/12 steps | VERIFIED |
| I | Network observations (tenant-scoped, evidence-aware) | `src/crr/intelligence/network.py` | CP73 stage 31 (cross-tenant refused) | VERIFIED (synthetic) |
| J | Production engineering foundations (PG 18.6, alembic, security, reproducible install, staging, backup/restore, observability, performance, recovery) | `alembic/`, `scripts/demo_md016_38.py`, `scripts/demo_seed.py` | CP73 stages 1–3, 35–38; gates 487/0/0 | VERIFIED (dev/disposable scope) |

## Explicit exclusions (permanent extension register)

Unrestricted transformation depth; universal industrial optimization; arbitrary multi-input/multi-output execution; global material knowledge; universal regulatory coverage; unapproved production certification; real-world verification authority; payment settlement; custody of funds; unauthorized cross-tenant analytics; unreviewed hosted inference; uncontrolled self-learning; speculative enterprise integrations; unnecessary microservices/K8s; autonomous industrial operations; real commercial/physical commitments. Each requires evidence + explicit authority before implementation.

## Scope classification rules

VERIFIED / IMPLEMENTED_UNVERIFIED / PARTIAL / MISSING / BLOCKED_EXTERNAL / BLOCKED_DECISION / DEFERRED_BY_DESIGN / NOT_APPLICABLE — per GOV-017-SF-01 §12. No completion objective overrides the engineering principles in Part I §4.
