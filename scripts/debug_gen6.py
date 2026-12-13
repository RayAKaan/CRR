"""Direct test of advise_durable with Laya."""
import sys, os, time, traceback
sys.path.insert(0, "src")
os.environ["CRR_INTELLIGENCE_TASKS_EVALUATED"] = "1"

from crr.intelligence.service import default_service
from crr.intelligence.adapters.laya import LayaAdapter
from crr.intelligence.models import (
    ArtifactPin, ModelKind, ModelSpec, ModelStatus,
)
from crr.intelligence.execution import ExecutionRecorder
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from crr.models import Base
from crr.intelligence.provider import AdvisoryRequest, ModelInput
from crr.intelligence.inputs import build_model_input

service = default_service()
service.adapters._allowlist = frozenset({"deterministic-fallback", "laya-local"})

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
service._default_provider_key = "laya-local"

eng = create_engine("sqlite://")
Base.metadata.create_all(eng)

with Session(eng) as db:
    recorder = ExecutionRecorder(lambda: db)
    budget = recorder.create_budget(
        db, org="org_test", actor="act_admin",
        max_calls=10, max_cost=None, currency="SAR",
        label="debug", now=__import__('datetime').datetime.now(__import__('datetime').UTC),
    )

    # Test 1: Direct runtime.advise (should work)
    print("=== Test 1: Direct runtime.advise ===")
    task = service.tasks.require_usable("discovery-focus", 1)
    req = build_model_input(
        task=task, request_id="r1", tenant_id="org_test",
        payload={
            "state_text": "HDPE bottles clean",
            "questions": {"answer": {"type": "choice", "instructions": "Classify", "criteria": {"polymer": "P", "metal": "M"}}},
            "language": "en",
        },
        source_label="SYNTHETIC",
    )
    try:
        env = service.runtime.advise(req, "laya-local", task)
        print(f"  Status: {env.status.value}, Provider: {env.provider_id}")
    except Exception as e:
        print(f"  Error: {type(e).__name__}: {e}")

    # Debug: check what route() does
    print("\n=== Debug: AdapterRegistry.route() internals ===")
    try:
        adapter = service.adapters.build("laya-local")
        print(f"  build(laya-local) succeeded: {adapter.provider_id}")
        print(f"  adapter._model.supported_tasks: {sorted(adapter._model.supported_tasks)}")
        print(f"  adapter._model.supports('discovery-focus'): {adapter._model.supports('discovery-focus')}")
        print(f"  adapter.supports_task('discovery-focus', 1): {adapter.supports_task('discovery-focus', 1)}")
        print(f"  adapter.model_id: {adapter.model_id}")
        print(f"  adapter.model_revision: {adapter.model_revision}")
        print(f"  adapter._registry.get('discovery-focus', 1): {adapter._registry.get('discovery-focus', 1).lifecycle.value}")
    except Exception as e:
        print(f"  build error: {type(e).__name__}: {e}")

    try:
        decision = service.adapters.route("discovery-focus", 1)
        print(f"  route() succeeded: {decision.provider_key}")
    except Exception as e:
        print(f"  route() error: {type(e).__name__}: {e}")

    # Test 2: advise_durable with provider_key="laya-local"
    print("\n=== Test 2: advise_durable with provider_key=laya-local ===")
    try:
        env = service.advise_durable(
            tenant_id="org_test", task_id="discovery-focus",
            payload={
                "state_text": "HDPE bottles clean",
                "questions": {"answer": {"type": "choice", "instructions": "Classify", "criteria": {"polymer": "P", "metal": "M"}}},
                "language": "en",
            },
            request_id="r2", source_label="SYNTHETIC", db=db,
            provider_key="laya-local",
        )
        print(f"  Status: {env.status.value}, Provider: {env.provider_id}")
    except Exception as e:
        print(f"  Error: {type(e).__name__}: {e}")
        traceback.print_exc()

    # Test 3: advise_durable WITHOUT provider_key (uses _default_provider_key)
    print("\n=== Test 3: advise_durable without provider_key ===")
    try:
        env = service.advise_durable(
            tenant_id="org_test", task_id="discovery-focus",
            payload={
                "state_text": "HDPE bottles clean",
                "questions": {"answer": {"type": "choice", "instructions": "Classify", "criteria": {"polymer": "P", "metal": "M"}}},
                "language": "en",
            },
            request_id="r3", source_label="SYNTHETIC", db=db,
        )
        print(f"  Status: {env.status.value}, Provider: {env.provider_id}")
    except Exception as e:
        print(f"  Error: {type(e).__name__}: {e}")
        traceback.print_exc()
