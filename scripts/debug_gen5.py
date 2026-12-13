"""Direct test of AdapterRegistry.route with modified allowlist."""
import sys, os, time
sys.path.insert(0, "src")
os.environ["CRR_INTELLIGENCE_TASKS_EVALUATED"] = "1"

from crr.intelligence.service import default_service
from crr.intelligence.adapters.laya import LayaAdapter
from crr.intelligence.models import (
    ArtifactPin, ModelKind, ModelSpec, ModelStatus,
)

service = default_service()
print(f"adapters id: {id(service.adapters)}")
print(f"allowlist before: {sorted(service.adapters._allowlist)}")

# Modify allowlist
service.adapters._allowlist = frozenset(
    {"deterministic-fallback", "laya-local"}
)
print(f"allowlist after: {sorted(service.adapters._allowlist)}")

# Try build
try:
    adapter = service.adapters.build("laya-local")
    print(f"build(laya-local) succeeded: {adapter}")
except Exception as e:
    print(f"build(laya-local) failed: {type(e).__name__}: {e}")

# Try route
try:
    decision = service.adapters.route("discovery-focus", 1)
    print(f"route succeeded: {decision.provider_key}, {decision.model_id}")
except Exception as e:
    print(f"route failed: {type(e).__name__}: {e}")
    print(f"  This means allowlist still doesn't have laya-local or supports_task failed")

# Check if LayaAdapter.supports_task works
from crr.intelligence.registries import build_task_registry
task_registry = build_task_registry()
for tid in ("discovery-focus", "inverse-discovery", "blocker-diagnosis"):
    task_registry.transition(tid, 1, __import__('crr.intelligence.tasks', fromlist=['TaskLifecycle']).TaskLifecycle.EVALUATED)

model_spec = ModelSpec(
    model_id="laya-classic-english", version=1,
    kind=ModelKind.LAYA_CLASSIC_ENGLISH, status=ModelStatus.ADMITTED_DEV,
    provider_id="laya-local",
    supported_tasks=frozenset({"discovery-focus", "inverse-discovery", "blocker-diagnosis"}),
    languages=frozenset({"en"}),
    artifact=ArtifactPin(
        source_repo="convaiinnovations/laya",
        revision="ed6524f5ce8961e6b8dbd25004fa9b8ac8e80ec5",
        license_id="apache-2.0", weight_format="safetensors",
        executable_code_reviewed=False, accessed_on="2026-12-13",
    ),
)
adapter = LayaAdapter(model_spec, task_registry)
print(f"LayaAdapter supports discovery-focus: {adapter.supports_task('discovery-focus', 1)}")
print(f"LayaAdapter supports inverse-discovery: {adapter.supports_task('inverse-discovery', 1)}")
print(f"LayaAdapter supports blocker-diagnosis: {adapter.supports_task('blocker-diagnosis', 1)}")
