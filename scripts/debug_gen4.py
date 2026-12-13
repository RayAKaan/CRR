"""Direct test of Laya through service.advise_durable with full traceback."""
import sys, os, traceback, time
sys.path.insert(0, "src")
os.environ["CRR_INTELLIGENCE_TASKS_EVALUATED"] = "1"

from crr.intelligence.adapters.laya import LayaAdapter
from crr.intelligence.models import (
    ArtifactPin, ModelKind, ModelSpec, ModelStatus,
)
from crr.intelligence.service import IntelligenceService, default_service
from crr.intelligence.execution import ExecutionRecorder
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from crr.models import Base

# Use the singleton
service = default_service()
print(f"Singleton default_provider_key: {service._default_provider_key}")

# Check task lifecycle
for tid in ("discovery-focus", "inverse-discovery", "blocker-diagnosis"):
    spec = service.tasks.get(tid, 1)
    print(f"Task {tid}: lifecycle={spec.lifecycle.value}, is_usable={spec.is_usable()}")

# Check what providers are registered
print(f"Runtime providers: {list(service.runtime._providers.keys())}")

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
adapter.load()
service.runtime.register_provider("laya-local", adapter)
print(f"Runtime providers after register: {list(service.runtime._providers.keys())}")
service._default_provider_key = "laya-local"
print(f"Default provider key after set: {service._default_provider_key}")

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

    # Test 1: Direct runtime.advise with provider_key="laya-local"
    print("\n--- Test 1: runtime.advise with provider_key=laya-local ---")
    try:
        from crr.intelligence.provider import AdvisoryRequest as AR, ModelInput as MI
        task = service.tasks.require_usable("discovery-focus", 1)
        req = build_model_input_direct(task, "r1", "org_test",
            {"state_text": "Objective: test", "questions": {"answer": {"type": "choice", "instructions": "Classify", "criteria": {"a": "A", "b": "B"}}}, "language": "en"})
        env = service.runtime.advise(req, "laya-local", task)
        print(f"  Status: {env.status.value}")
        print(f"  Provider: {env.provider_id}")
    except Exception as e:
        print(f"  Error: {type(e).__name__}: {e}")
        traceback.print_exc()

    # Test 2: advise_durable with provider_key="laya-local"
    print("\n--- Test 2: advise_durable with provider_key=laya-local ---")
    try:
        env = service.advise_durable(
            tenant_id="org_test", task_id="discovery-focus",
            payload={
                "state_text": "Objective: test discovery",
                "questions": {"answer": {"type": "choice", "instructions": "Classify", "criteria": {"a": "A", "b": "B"}}},
                "language": "en",
            },
            request_id="debug-001", source_label="SYNTHETIC", db=db,
            provider_key="laya-local",
        )
        print(f"  Status: {env.status.value}")
        print(f"  Provider: {env.provider_id}")
    except Exception as e:
        print(f"  Error: {type(e).__name__}: {e}")
        traceback.print_exc()

def build_model_input_direct(task, request_id, tenant_id, payload):
    from crr.intelligence.inputs import build_model_input
    return build_model_input(
        task=task, request_id=request_id, tenant_id=tenant_id,
        payload=payload, source_label="SYNTHETIC",
    )
