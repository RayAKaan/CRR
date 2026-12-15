# MD016 CP89 — Consolidated Founder Action Package (GOV-016-SF-01)

One package, all remaining founder-side actions. Date: 2026-12-10 (Asia/Calcutta).
Branch `release/crr-rc1-integration`, HEAD `a8336c02fecc35f016f14ca83e691a9392128f24`,
tree `8ea9b8049f2caba31e8fdba42c97571d75ecee9e`, clean, **39 unpublished commits** over
remote main `2a782b1ac4b81b076b277e165e7bbfd5af172ba8`. MD015 closure candidate (unchanged):
`release/crr-rc1` @ `5af0d6c431325450e6e20aca9beee8c2ea9b612c`, tree
`869cb1eda9ec787b90a74c3dcfd691aa5ec6db25`, 37 unpublished commits, gates 487/0/0.

## A. Take possession of the complete history (D1)
1. Download/transfer `/home/user/mvp15-recovery/` (bundle + patch + `SHA256SUMS` 5/5 OK +
   `DELIVERY.txt`, reflects MD015 HEAD `5af0d6c...`) through a founder-controlled channel —
   this workspace cannot hand off files by itself; classification: **prepared-but-inaccessible**.
2. Verify: `sha256sum -c SHA256SUMS` → 5/5 OK; import into a disposable PG and re-run gates.
3. The integration branch (`release/crr-rc1-integration`, 39 unpublished commits incl.
   `4cb4cd4` CP73 demo driver + `a8336c0` CP73 matrix / CP87 register) is local-only until A2.

## B. Authorize GitHub publication (D2)
1. Provide a classic PAT with `repo` scope **outside this chat** (never paste credentials into
   chat — standing rule). `api.github.com/user` currently 403 unauthenticated; no further
   unauthenticated attempts will be made.
2. Then, from a founder machine: `git push -u origin release/crr-rc1 release/crr-rc1-integration`.
   No force-push, no branch-protection bypass (MD016 hard rule).
3. Classification today: **blocked** (publication not possible from this workspace).

## C. Real Laya inference (D3/D4/D5 — stages 8/33 stay BLOCKED here)
1. On a founder-controlled or CI host with ≥8 GB recommended (host here: ~1,982 MB, OOM on every
   config — do not retry, do not lower thresholds):
   `python scripts/laya_rc_verification.py` (full mode; artifacts-only mode already all_ok).
2. Record measured RSS and latency per MD016; only then may stages 8/33 be re-classified.
3. Artifact provenance already verified: model.safetensors 842,609,210 B sha256
   `891102d372688fc2a094dac56a384bc537b87c63f21f9f3dac0be2b7cbc8d86c`; tokenizer.json
   3,583,228 B sha256 `6c8aaa9a542084f2457eab775d4eeb51f92a70c0fd9de28d5edb0ddec3c08d30`;
   HF rev `55cf4c4ebb4ebe31b2550e8bdf3bd21b99753851`; PyPI laya 0.6.0 wheel sha256
   `0ecfd1cd273f2bb7945d806f8a66c48623ca68270d433b07f0677b83697d480c`.

## D. What is already done and verified (no founder action needed)
- CP73 authoritative 38-stage demo: **36 PASS / 0 FAIL / 2 BLOCKED** (stages 8, 33 blocked by
  host RAM) against real PG 18.6 — see `docs/programme/MD016_CP73_38STAGE_MATRIX.md`.
- Gates at `4cb4cd4` with real PG: pytest **486 passed / 1 skipped / 0 failed** (95.01 s);
  ruff clean on the new driver.
- CP87 dependency register: `docs/programme/MD016_CP87_DEPENDENCY_REGISTER.md`.
- Configs A–E kept separate; no production/industrial authorization; no paid compute;
  uv.lock intact (`uv lock --check` exit 0) with separate model lock `requirements-model.txt`.

## E. Explicit non-claims
- MD015 acceptance is NOT granted by MD016; MD017 not started.
- No production activation, no external industrial operations, commercial discovery separate.
- Transfer of files is classified (published / transferred / prepared-but-inaccessible / blocked),
  never asserted as handoff.
- Final acceptance is against the exact final candidate only, never auto-granted.
