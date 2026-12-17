# MD020 Scientific Assurance

Internal engineering assurance only. This is not independent scientific review, not real-world
industrial validation, and not authorization.

## Model identity (established before model-dependent experiments)

| Field | Value |
|---|---|
| Model name | `Qwen/Qwen2.5-0.5B-Instruct` |
| Provider | Hugging Face (Qwen / Alibaba) |
| Model revision (pinned) | `7ae557604adf67be50417f59c2c2f167def9a775` |
| Weight identity | cached snapshot `~/.cache/huggingface/hub/models--Qwen--Qwen2.5-0.5B-Instruct/snapshots/7ae557604adf67be50417f59c2c2f167def9a775` (`model.safetensors`) |
| Tokenizer | `Qwen2Tokenizer`, vocab 151643 |
| Inference runtime | transformers 5.27.0, torch 2.15.0+cpu |
| Model config | qwen2, 24 layers, 14 heads, hidden 896, vocab 151936 |
| Quantization | none (float16 on CPU) |
| Hardware | AMD Ryzen 3 3100, 16 GB RAM, CPU only |
| Random seed | deterministic decoding (`do_sample=False`, temperature 0) |
| Generation params | `max_new_tokens` bounded per task; greedy |
| Dataset | `datasets/simulation_population_v1.json` |
| Dataset digest | population digest `94278b7a0f6e0008a133a0c9abafde0160f5cb2033b169ee69c9f0facbd69cb4` (matches the frozen record) |
| Inference endpoint | `http://127.0.0.1:8765` (loopback only, `scripts/inference_server.py`) |

No floating "latest" revision is loaded: the host runs with `HF_HUB_OFFLINE=1` against the pinned
cached snapshot, and provenance records the commit hash. No model was downloaded for this work.

## Experimental integrity

- Scientific question: does CRR's economically directed discovery/assessment machinery make
  better use of the same synthetic industrial population than conventional matching, and how do
  model-backed arms behave compared with deterministic ones?
- Dataset: the frozen synthetic population (200 frozen cases, 484 demands across 100 orgs, 10
  material families). Evaluation data is the frozen population; no tuning was performed against it
  in this session.
- Ground truth: each demand's declared `material_family` (for the generative matching task).
- Baselines: arm A (greedy price matching), arm B (exact Core portfolio oracle).
- Reproducibility: deterministic arms produce byte-stable digests; the frozen suite is verified
  across processes. Model arms are greedy-decoded and checkpointed per case.

## Arm results

Deterministic arms (A, B, E, F, G) execute from `run_benchmark_suite()`; model arms (C, D) run
through the loopback inference server with per-case checkpointing. Exact values are recorded in
`benchmarks/results/p20_scientific_A_G.json` and the per-case log
`benchmarks/results/p20_generative_progress.json`.

| Arm | Configuration | Status |
|---|---|---|
| A | conventional greedy price matching, no investigation | EXECUTED |
| B | exact Core portfolio oracle (top-16) | EXECUTED |
| C | general-purpose AI (Qwen2.5-0.5B-Instruct, pinned) | PARTIAL — 50/495 cases, 28 correct (match rate 0.56), 0 errors, mean 17.8 s/case |
| D | fixed investigation policy + Core; generative layer | PARTIAL — fixed policy EXECUTED; generative layer 10 cases, match rate 0.50 |
| E | full VOI-sequential Genesis (exact Fraction EVSI) | EXECUTED |
| F | qualification reuse with cross-tenant leak checks | EXECUTED |
| G | reviewed learning via permission-gated episodes | EXECUTED |

Arm C's measured match rate (0.56) is well above uniform chance (0.10 over 10 families) but the
sample is bounded; this is a measured observation, not a confirmed hypothesis. Arm D's generative
layer shares the same frozen prompt and population as C, so its sample is smaller by design
(justified reuse).

## Thresholds

The directive defines no numeric pass thresholds for arms A-G; the frozen record's methodology is
the authoritative definition. Concrete invariants that ARE asserted and achieved:

- Frozen suite: 200/200 scale cases + 2 base cases pass, leak-free.
- VOI invariants: exact EVPI (= 20 on the reference model), distributions must sum to exactly 1
  (no renormalization), 0 <= EVSI <= EVPI.
- Industrial economics: exact Decimal results (e.g. conforming output 87.40).
- Qualification reuse: zero cross-tenant leaks (arm F `cross_tenant_leak=0`).

## Limitations

- Model arms run a bounded batch on CPU; the full 495-case population for C/D is not exhausted in
  one session. Checkpoints make the run resumable and the sample size is reported honestly.
- CPU-only inference is slow; per-case latency is recorded but is not a product performance claim.
- Results are synthetic. They do not establish real-world industrial superiority, and no
  hypothesis is reported as fully confirmed.
