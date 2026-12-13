"""Debug why generative suggestions are 0."""
import sys, time
sys.path.insert(0, "src")

from crr.intelligence.adapters.laya import LayaAdapter
from crr.intelligence.models import (
    ArtifactPin, ModelKind, ModelSpec, ModelStatus,
)
from crr.intelligence.registries import build_task_registry
from crr.intelligence.service import IntelligenceService
from crr.intelligence.tasks import TaskLifecycle

service = IntelligenceService()
service.tasks.transition("discovery-focus", 1, TaskLifecycle.EVALUATED)

model_spec = ModelSpec(
    model_id="laya-classic-english", version=1,
    kind=ModelKind.LAYA_CLASSIC_ENGLISH, status=ModelStatus.ADMITTED_DEV,
    provider_id="laya-local",
    supported_tasks=frozenset({"discovery-focus"}), languages=frozenset({"en"}),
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

# Test direct advise
from crr.intelligence.provider import AdvisoryRequest, ModelInput
req = AdvisoryRequest(
    request_id="debug-001", task_id="discovery-focus", task_version=1,
    model_input=ModelInput(
        state_text="Objective: Reduce manufacturing input cost",
        questions={"answer": {"type": "choice", "instructions": "Classify", "criteria": {"a": "A", "b": "B"}}},
        language="en",
    ),
    tenant_id="org_test",
    timeout_seconds=30.0,
)

print("Calling service.advise_durable...")
try:
    # advise_durable needs a db session
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    eng = create_engine("sqlite://")
    from crr.models import Base
    Base.metadata.create_all(eng)
    with Session(eng) as db:
        env = service.advise_durable(
            tenant_id="org_test", task_id="discovery-focus",
            payload={"state_text": "Objective: Reduce manufacturing input cost",
                     "questions": {"answer": {"type": "choice", "instructions": "Classify", "criteria": {"a": "A", "b": "B"}}},
                     "language": "en"},
            request_id="debug-001", source_label="SYNTHETIC", db=db,
        )
    print(f"Status: {env.status.value}")
    print(f"Provider: {env.provider_id}, Model: {env.model_id}")
    print(f"Answers: {env.answers}")
    print(f"Diagnostics: {env.diagnostics}")
except Exception as e:
    print(f"Error: {type(e).__name__}: {e}")
