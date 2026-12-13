"""Debug generative suggestions - test advise_durable directly."""
import sys, time
sys.path.insert(0, "src")

from crr.intelligence.adapters.laya import LayaAdapter
from crr.intelligence.models import (
    ArtifactPin, ModelKind, ModelSpec, ModelStatus,
)
from crr.intelligence.registries import build_task_registry
from crr.intelligence.service import IntelligenceService
from crr.intelligence.tasks import TaskLifecycle
from crr.intelligence.execution import ExecutionRecorder
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from crr.models import Base

service = IntelligenceService()
service.tasks.transition("discovery-focus", 1, TaskLifecycle.EVALUATED)
service.tasks.transition("inverse-discovery", 1, TaskLifecycle.EVALUATED)
service.tasks.transition("blocker-diagnosis", 1, TaskLifecycle.EVALUATED)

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

# Create disposable DB with intelligence budget tables
eng = create_engine("sqlite://")
Base.metadata.create_all(eng)

with Session(eng) as db:
    # Create intelligence budget
    recorder = ExecutionRecorder(lambda: db)
    budget = recorder.create_budget(
        db, org="org_test", actor="act_admin",
        max_calls=10, max_cost=None, currency="SAR",
        label="debug budget", now=__import__('datetime').datetime.now(__import__('datetime').UTC),
    )
    print(f"Created intelligence budget: {budget.id}, max_calls={budget.max_calls}")
    
    # Check budget
    check = recorder.check_budget(db, "org_test")
    print(f"Budget check: allowed={check.allowed}, reason={check.reason}")
    
    # Try advise_durable
    from crr.intelligence.provider import AdvisoryRequest, ModelInput
    try:
        env = service.advise_durable(
            tenant_id="org_test", task_id="discovery-focus",
            payload={
                "state_text": "Objective: Reduce manufacturing input cost",
                "questions": {"answer": {"type": "choice", "instructions": "Classify", "criteria": {"materials": "focus on materials", "applications": "focus on applications"}}},
                "language": "en",
            },
            request_id="debug-001", source_label="SYNTHETIC", db=db,
        )
        print(f"Status: {env.status.value}")
        print(f"Provider: {env.provider_id}, Model: {env.model_id}")
        print(f"Answers: {env.answers}")
        print(f"Diagnostics: {env.diagnostics}")
    except Exception as e:
        print(f"advise_durable error: {type(e).__name__}: {e}")
