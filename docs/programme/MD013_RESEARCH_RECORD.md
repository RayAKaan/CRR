# MD013 research record — original Laya sources, capability matrix, supply-chain pins, archived benchmark verification

Date of all accesses: **2026-12-10** (Asia/Calcutta). All fetched content is untrusted
data; conclusions below are recorded from it, and nothing inside fetched pages was
followed as an instruction. Anonymous read access was confirmed (github.com,
api.github.com repo endpoints, huggingface.co API all returned 200); GitHub
own-auth `/user` remains 401, so publication stays blocked and local commits +
verified recovery are the delivery path.

## CP04 — original Laya docs studied (source revisions + access date 2026-12-10)

| Source | Revision observed on 2026-12-10 | What was taken from it |
|---|---|---|
| github.com/NandhaKishorM/laya (repo page) | main HEAD `a3f64e75e727179cb1ea330ccc73d1ce7325c174`, "release: 0.6.0…", Dec 9 2026; 16 branches, 86 tags; latest release tag `v0.6.0`; license Apache-2.0 | Repo moves fast (3,188 commits); **current main must NOT be assumed to match the archived benchmarked checkpoint** — pins go in the model registry instead |
| `docs/questions-and-answers.md` | latest commit on file `1478a56f…` (Oct 21, 2026) | The three typed answers: `choice` (label + `probabilities`, `confidence`, `answer_confidence`, `action.act_probability`), `noul` = **probability of true, never a thresholded Boolean** ("There is no `bool` field to mistake for a decision"), `score` = **expected value over an ordinal legend, not the argmax and not a quantity**; probabilities rounded independently to 4 dp need not sum to 1; `labels` can pull answers on the English checkpoint — validate relabelling on own data |
| `docs/structured.md` | latest commit on file `b45be95…` (Nov 27, 2026) | JSON-schema → question mapping: `enum`→choice, `const`→choice, `boolean`→noul (answer = `noul >= 0.5`, projection is the caller's), bounded integer/number→score with `MAX_SCORE_LEVELS=10`; explicit rejection table for unsupported schemas |
| huggingface.co/convaiinnovations/laya (model card + API) | HF revision `ed6524f5ce8961e6b8dbd25004fa9b8ac8e80ec5`; license `apache-2.0`; tags include text-classification, safetensors, commercial-use | Model card describes state + typed questions in one forward pass, calibrated probabilities, `abstain`/`prediction_set`/`unbound`/`route` semantics ("gate on `route`, never on a confidence number"), 0.5 adds images/audio/video + 73k tokens; card also markets continuous learning which is **not** part of the package and is out of scope for CRR |
| huggingface.co/convaiinnovations/laya-multilingual | HF revision `d271d5625fc09acfb6e28398584275fdbec9134f` | safetensors + tokenizer files present; Arabic capability **unverified** by CRR |
| huggingface.co/convaiinnovations/laya-typed-decisions | HF revision `4d97aac55f30519d9a992818523e81cd33eedc94` | typed-decisions checkpoint files present |
| laya/agent.py, finetune.md, evals.md, benchmarks.md, fast-backends.md, LICENSE | present in repo tree at main HEAD (read access confirmed) | Used only as orientation; per-artifact review outstanding before any local inference (CP06) |

Not yet fetched (recorded as outstanding, not assumed): the `vegaml` repo and the
Vega 0.8B/4B HF repos (Vega IDs stay `UNPINNED` in the registry).

## CP05 — capability matrix (A–F)

| Capability | A: Classic EN (`laya`) | B: Classic Multilingual | C: Typed Decisions | D: Vega 0.8B / 4B | E: custom fine-tuned | F: other providers (incl. hosted TypeSafe Jev) |
|---|---|---|---|---|---|---|
| Typed choice/noul/score in one pass | yes (docs) | yes (docs) | yes (typed-decisions) | yes (via reader; **not** attributed to Classic) | inherits base | only if separately qualified |
| Languages | en | 100+ claimed, Arabic unverified | multi | multi | as trained | per provider |
| Verified output spans/citations | **no** (no span support; none invented) | no | no | no | no | only a provider with verified span support |
| Archived synthetic benchmark (CP07) | acc 65.2898% / macroF1 0.411186 | acc 55.8360% / 0.325176 | not in archive | 0.8B 27.1252%/0.151905; 4B 46.3067%/0.287648 | n/a | Kev: failed/skipped (not measured) |
| CRR admission status | PROPOSED (dev candidate, not irrevocable) | PROPOSED | PROPOSED | PROPOSED (UNPINNED) | PROPOSED (needs CP37–41 admission) | PROPOSED; hosted Jev out of scope (GOV-013-SF-01) |
| Supports CRR synthetic tasks | declared for all 8 | declared for all 8 | declared for all 8 | declared, weak archived numbers | via same adapter + compatibility checks | must implement DecisionProvider and declare tasks explicitly |

Vega capabilities are never attributed to Classic checkpoints; Classic's archived
compatibility-task accuracy is 25% (high-risk advisory only).

## CP06 — artifact / supply-chain pins (recorded 2026-12-10)

| Model ID | Source repo | Immutable revision | Weight format | License evidence | Backend/precision | Executable code reviewed |
|---|---|---|---|---|---|---|
| laya-classic-english | huggingface.co/convaiinnovations/laya | `ed6524f5ce8961e6b8dbd25004fa9b8ac8e80ec5` | safetensors | HF card `apache-2.0` (evidence, not a substitute for per-artifact rights review) | unverified-local | **no** |
| laya-classic-multilingual | …/laya-multilingual | `d271d5625fc09acfb6e28398584275fdbec9134f` | safetensors | apache-2.0 declared | unverified | no |
| laya-typed-decisions | …/laya-typed-decisions | `4d97aac55f30519d9a992818523e81cd33eedc94` | safetensors | apache-2.0 declared | unverified | no |
| laya-vega-0.8b / 4b | …/convaiinnovations (vega configs) | UNPINNED | safetensors (expected) | apache-2.0 declared upstream | unverified | no |
| typesafe-jev-hosted | hosted service | n/a | n/a | not reviewed — out of scope | hosted (unapproved) | no |
| custom-finetuned | future CRR artifact | to be pinned at admission | safetensors only | CRR-internal + base license | local | must be reviewed |
| deterministic-fallback | crr:intelligence/adapters/deterministic.py | crr-intelligence-0.1 | n/a (no weights) | CRR-internal | n/a | yes |

Rules enforced in code (`models.py`): safe weight formats only (safetensors/gguf);
no unreviewed remote executable code is loaded (the Laya adapter loads weights via
the pinned revision only after the artifact checks; SDK code review is still
outstanding, so all Laya models remain PROPOSED and no local inference was run in
this phase); per-artifact license check required — the Apache-2.0 declaration is
evidence, not a full resolution; file digests are recorded per artifact at
admission time (the registry stores the revision pin now and digests when the
artifact is actually retrieved under GOV-013-SF-01's approved-retrieval rule).

## CP07 — archived benchmark verification (archived verification ≠ reproduced inference)

The archived check of 2026-12-08 (`docs/programme/JEV_BENCHMARK_EVIDENCE.md`, source
archive `crr_laya_kev_research_v2_results.zip`, SHA-256
`a1087c38646445d203b08510b911f95e71fe3b42d4d895254fc8ab861b761628`, 5,476,822
bytes) was re-read on 2026-12-10 and its figures confirmed against the workspace
record — **no new inference was run and no evidence was overwritten**:

| Model | Mean locked-test accuracy | Mean locked-task macro F1 |
|---|---:|---:|
| Laya Classic English | 65.2898% | 0.411186 |
| Laya Classic Multilingual | 55.8360% | 0.325176 |
| Laya Vega 0.8B | 27.1252% | 0.151905 |
| Laya Vega 4B | 46.3067% | 0.287648 |
| Kev 0.8B/4B | failed before scoring (launcher-interface failures) | — |
| Kev 9B/27B | skipped memory gates | — |
| compatibility task (Classic EN) | 25.0% acc, macro F1 0.1818 | high-risk advisory only |

Interpretation preserved: 495 examples per model across 8 tasks, all marked not
reviewed; the archive check is a verification of reported results against saved
outputs, **not** a reproduced inference run and **not** an independent dataset
validity test; Kev failures were not measured accuracy deficits; synthetic
performance is not field accuracy; the exact previously used artifacts are the
archive's own manifests (not re-downloaded here, and current upstream main is not
assumed to match them).
