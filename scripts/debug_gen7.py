import sys, os
sys.path.insert(0, "src")
os.environ["CRR_INTELLIGENCE_TASKS_EVALUATED"] = "1"

from crr.intelligence.service import default_service
from crr.intelligence.adapters.laya import LayaAdapter
from crr.intelligence.models import ArtifactPin, ModelKind, ModelSpec, ModelStatus
from crr.intelligence.execution import ExecutionRecorder
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from crr.models import Base

service = default_service()
service.adapters._allowlist = frozenset({"deterministic-fallback", "laya-local"})

model_spec = ModelSpec(
    model_id="laya-classic-english", version=1,
    kind=ModelKind.LAYA_CLASSIC_ENGLISH, status=ModelStatus.ADMITTED_DEV,
    provider_id="laya-local",
    supported_tasks=frozenset({"discovery-focus"}),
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
    recorder.create_budget(db, org="org_test", actor="act", max_calls=10, now=__import__('datetime').datetime.now(__import__('datetime').UTC))
    env = service.advise_durable(
        tenant_id="org_test", task_id="discovery-focus",
        payload={"state_text": "Objective: reduce cost", "language": "en"},
        request_id="r1", source_label="SYNTHETIC", db=db,
        provider_key="laya-local",
    )
    print(f"status: {env.status.value}")
    print(f"provider: {env.provider_id} model: {env.model_id}")
    print(f"diagnostics: {env.diagnostics}")
    print(f"answers: {env.answers}")
    print(f"runtime metrics: {service.runtime.metrics.snapshot()}")
