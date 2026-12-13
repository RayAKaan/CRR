import sys, os, traceback
sys.path.insert(0, "src")
os.environ["CRR_INTELLIGENCE_TASKS_EVALUATED"] = "1"

from crr.intelligence.service import default_service
from crr.intelligence.adapters.laya import LayaAdapter
from crr.intelligence.models import ArtifactPin, ModelKind, ModelSpec, ModelStatus
from crr.intelligence.inputs import build_model_input
from concurrent.futures import ThreadPoolExecutor

service = default_service()
model_spec = ModelSpec(
    model_id="laya-classic-english", version=1,
    kind=ModelKind.LAYA_CLASSIC_ENGLISH, status=ModelStatus.ADMITTED_DEV,
    provider_id="laya-local", supported_tasks=frozenset({"discovery-focus"}),
    languages=frozenset({"en"}),
    artifact=ArtifactPin(source_repo="convaiinnovations/laya",
        revision="ed6524f5ce8961e6b8dbd25004fa9b8ac8e80ec5", license_id="apache-2.0",
        weight_format="safetensors", executable_code_reviewed=False, accessed_on="2026-12-13"),
)
adapter = LayaAdapter(model_spec, service.tasks)
adapter.load()

task = service.tasks.require_usable("discovery-focus", 1)
req = build_model_input(task=task, request_id="r1", tenant_id="org",
    payload={"state_text": "Objective: reduce cost", "language": "en"}, source_label="SYNTHETIC")

# Main thread
print("=== Main thread ===")
try:
    raw = adapter.advise(req)
    print(f"  OK answers: {raw.answers}")
except Exception:
    traceback.print_exc()

# Executor thread (like runtime does)
print("=== Executor thread ===")
try:
    with ThreadPoolExecutor(max_workers=1) as ex:
        fut = ex.submit(adapter.advise, req)
        raw = fut.result(timeout=30)
        print(f"  OK answers: {raw.answers}")
except Exception:
    traceback.print_exc()
