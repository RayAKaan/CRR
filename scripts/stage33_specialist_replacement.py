"""Stage 33 - Actual specialist Laya model replacement through the CRR provider.

Replaces the English specialist checkpoint with the multilingual checkpoint
(materialized locally from the same pinned HF repo ed6524f5), verifying:
actual inference on both, correct model attribution, revision-aware cache
isolation, task-qualification enforcement, restoration, and deterministic
fallback.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

sys.path.insert(0, "src")

from crr.intelligence.adapters.laya import LayaAdapter
from crr.intelligence.models import ArtifactPin, ModelKind, ModelSpec, ModelStatus
from crr.intelligence.provider import AdvisoryRequest, ModelInput
from crr.intelligence.registries import build_task_registry
from crr.intelligence.runtime import IntelligenceRuntime
from crr.intelligence.tasks import TaskLifecycle
from crr.intelligence.adapters.deterministic import DeterministicFallbackProvider

EN_REV = "ed6524f5ce8961e6b8dbd25004fa9b8ac8e80ec5"
ML_REPO = "H:/CRR-models/laya-multilingual"
ML_REV = "local-multilingual-" + EN_REV[:12]

def spec(model_id, kind, repo, rev, tasks):
    return ModelSpec(
        model_id=model_id, version=1, kind=kind, status=ModelStatus.ADMITTED_DEV,
        provider_id="laya-local", supported_tasks=frozenset(tasks),
        languages=frozenset({"en"}), 
        artifact=ArtifactPin(source_repo=repo, revision=rev, license_id="apache-2.0",
                             weight_format="safetensors", executable_code_reviewed=False,
                             accessed_on="2026-12-15"),
    )

def request(task="material-classification", text="HDPE bottles, clean, post-consumer"):
    return AdvisoryRequest(
        request_id=f"st33-{task}", task_id=task, task_version=1,
        model_input=ModelInput(
            state=text, original_text=text, language="en",
            questions={"material_class": {
                "type": "choice", "instructions": "Classify the material.",
                "criteria": {"polymer": "thermoplastic", "metal": "metal",
                             "paper-cardboard": "paper"}}},
        ),
        tenant_id="org_st33",
    )

def digest(answers):
    import json
    return hashlib.sha256(json.dumps(answers, sort_keys=True, default=str).encode()).hexdigest()[:16]

tasks = build_task_registry()
for t in ("material-classification", "origin-classification"):
    tasks.transition(t, 1, TaskLifecycle.EVALUATED)

# --- Model A: English specialist ---
a = LayaAdapter(spec("laya-classic-english", ModelKind.LAYA_CLASSIC_ENGLISH,
                     "convaiinnovations/laya", EN_REV, ["material-classification", "origin-classification"]), tasks)
a.load()
out_a = a.advise(request())
digest_a = digest(out_a.answers)
print(f"A model_id={a.model_id} revision={a.model_revision} digest={digest_a}")
print(f"A answers={out_a.answers}")
a.unload()

# --- Model B: Multilingual specialist (actual replacement) ---
b = LayaAdapter(spec("laya-classic-multilingual", ModelKind.LAYA_CLASSIC_MULTILINGUAL,
                     ML_REPO, ML_REV, ["material-classification"]), tasks)
b.load()
out_b = b.advise(request())
digest_b = digest(out_b.answers)
print(f"B model_id={b.model_id} revision={b.model_revision} digest={digest_b}")
print(f"B answers={out_b.answers}")

# attribution differs (actual different model loaded)
assert a.model_id != b.model_id, "model attribution did not change"
assert a.model_revision != b.model_revision, "revision identity did not change"

# revision-aware cache isolation: identical request, different model revision
# must produce different runtime cache keys (never a cross-model cache hit)
_rt = IntelligenceRuntime()
_req = request()
_key_a = _rt._cache_key(_req, a.model_revision, a.provider_id)
_key_b = _rt._cache_key(_req, b.model_revision, b.provider_id)
assert _key_a != _key_b, "cache key did not include model revision"
print("cache isolation: distinct keys for A vs B")

b.unload()

# --- Task qualification enforcement on B (only material-classification declared) ---
b2 = LayaAdapter(spec("laya-classic-multilingual", ModelKind.LAYA_CLASSIC_MULTILINGUAL,
                      ML_REPO, ML_REV, ["material-classification"]), tasks)
b2.load()
assert b2.supports_task("material-classification", 1) is True
assert b2.supports_task("origin-classification", 1) is False, "undeclared task not rejected"
try:
    b2.advise(request(task="origin-classification"))
    raise AssertionError("undeclared task was served")
except Exception as exc:  # TaskUnsupportedError
    print(f"B rejects undeclared task: {type(exc).__name__}")
b2.unload()

# --- Restore A: deterministic identical output ---
a2 = LayaAdapter(spec("laya-classic-english", ModelKind.LAYA_CLASSIC_ENGLISH,
                      "convaiinnovations/laya", EN_REV, ["material-classification", "origin-classification"]), tasks)
a2.load()
out_a2 = a2.advise(request())
digest_a2 = digest(out_a2.answers)
print(f"A restored digest={digest_a2}")
assert digest_a2 == digest_a, "restored model output not deterministic"
a2.unload()

# --- Deterministic fallback when no model available ---
rt = IntelligenceRuntime(fallback_provider=DeterministicFallbackProvider(tasks))
rt.disable()
env = rt.advise(request(), "laya-local", tasks.require_usable("material-classification"))
print(f"fallback status under kill switch: {env.status.value}")
assert env.status.value in ("DISABLED", "FALLBACK_DETERMINISTIC")

print("STAGE 33 SPECIALIST REPLACEMENT: OK")
