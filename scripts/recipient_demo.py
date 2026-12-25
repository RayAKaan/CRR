"""Run the two-role demonstration on loopback with a disposable SQLite database."""

from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from secrets import token_urlsafe
from tempfile import TemporaryDirectory

import uvicorn
from sqlalchemy.orm import sessionmaker

from crr.api import create_app
from crr.database import make_engine
from crr.models import Actor, APIKey, Base, Organization
from crr.recipient_api import REVIEW, WRITE


def demo(engine):
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    org = "comparison-demo"
    app = create_app(
        sessions,
        catalogue_development_tenant=org,
        verification_development_tenant=org,
        synthetic_reviewers=frozenset({"reviewer"}),
    )
    Base.metadata.create_all(engine)
    now = datetime.now(UTC)
    keys = {}
    with sessions.begin() as db:
        db.add(Organization(id=org, name="Synthetic mill", status="ACTIVE", created_at=now))
        db.flush()
        for actor, scopes in (("operator", WRITE), ("reviewer", REVIEW)):
            db.add(
                Actor(
                    id=actor,
                    organization_id=org,
                    name=actor,
                    role="OPERATOR",
                    active=True,
                    created_at=now,
                )
            )
            db.flush()
            keys[actor] = token_urlsafe(32)
            db.add(
                APIKey(
                    id=actor,
                    organization_id=org,
                    actor_id=actor,
                    secret_hash=sha256(keys[actor].encode()).hexdigest(),
                    scopes=sorted(scopes),
                    created_at=now,
                    expires_at=now + timedelta(hours=2),
                )
            )
    return app, keys


if __name__ == "__main__":
    with TemporaryDirectory(prefix="crr-recipient-") as folder:
        engine = make_engine(f"sqlite:///{Path(folder).as_posix()}/demo.db")
        try:
            app, keys = demo(engine)
            print("Synthetic data only. Open http://127.0.0.1:8396/workspace/login")
            print("Use separate browser profiles. Temporary keys expire in two hours.")
            for role, key in keys.items():
                print(f"{role}: {key}", flush=True)
            uvicorn.run(app, host="127.0.0.1", port=8396, access_log=False)
        finally:
            engine.dispose()
