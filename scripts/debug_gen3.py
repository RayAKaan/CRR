"""Debug TaskUnsupportedError source."""
import sys, os, time
sys.path.insert(0, "src")
os.environ["CRR_INTELLIGENCE_TASKS_EVALUATED"] = "1"

from crr.intelligence.adapters.laya import LayaAdapter
from crr.intelligence.models import (
    ArtifactPin, ModelKind, ModelSpec, ModelStatus,
)
from crr.intelligence.service import IntelligenceService
from crr.intelligence.tasks import TaskLifecycle
from crr.intelligence.execution import ExecutionRecorder
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from crr.models import Base

service = IntelligenceService(
    allowlist=frozenset({"laya-local"}),
)

# Check task lifecycle
for tid in ("discovery-focus", "inverse-discovery", "blocker-diagnosis"):
    spec = service.tasks.get(tid, 1)
    print(f"Task {tid}: lifecycle={spec.lifecycle.value}, is_usable={spec.is_usable()}")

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
adapter = LayaAdapter(model_spec, service.tasks)
print(f"Adapter supports discovery-focus: {adapter.supports_task('discovery-focus', 1)}")
print(f"Adapter supports inverse-discovery: {adapter.supports_task('inverse-discovery', 1)}")
print(f"Adapter supports blocker-diagnosis: {adapter.supports_task('blocker-diagnosis', 1)}")

adapter.load()
service.runtime.register_provider("laya-local", adapter)

eng = create_engine("sqlite://")
Base.metadata.create_all(eng)

with Session(eng) as db:
    recorder = ExecutionRecorder(lambda: db)
    budget = recorder.create_budget(
        db, org="org_test", actor="act_admin",
        max_calls=10, max_cost=None, currency="SAR",
        label="debug", now=__import__('datetime').datetime.now(__import__('datetime').UTC),
    )
    
    from crr.intelligence.provider import AdvisoryRequest, ModelInput
    
    for tid in ("discovery-focus", "inverse-discovery", "blocker-diagnosis"):
        print(f"\n--- Testing {tid} ---")
        try:
            env = service.advise_durable(
                tenant_id="org_test", task_id=tid,
                payload={
                    "state_text": "Objective: test discovery",
                    "questions": {"answer": {"type": "choice", "instructions": "Classify", "criteria": {"a": "A", "b": "B"}}},
                    "language": "en",
                },
                request_id=f"debug-{tid}", source_label="SYNTHETIC", db=db,
            )
            print(f"  Status: {env.status.value}")
            print(f"  Provider: {env.provider_id}, Model: {env.model_id}")
        except Exception as e:
            print(f"  Error: {type(e).__name__}: {e}")
