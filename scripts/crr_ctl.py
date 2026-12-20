"""R11 - Coherent local operating interface for CRR.

Single entry point for the founder to operate CRR without assembling unrelated
scripts:

    python scripts/crr_ctl.py init       # initialize the synthetic demo environment
    python scripts/crr_ctl.py start      # start app + durable worker (+ intelligence)
    python scripts/crr_ctl.py status     # health, database, migrations, worker, models
    python scripts/crr_ctl.py verify     # run the verification runner
    python scripts/crr_ctl.py backup     # PostgreSQL backup via the Docker container
    python scripts/crr_ctl.py restore --target crr_restore --archive <path>
    python scripts/crr_ctl.py stop       # stop only processes this deployment started

Binds to loopback by default. Never migrates an unrelated database: the operator
must pass --database-url or set CRR_DATABASE_URL; `init` migrates only that URL.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / ".deploy"
PY = str(ROOT / ".venv" / "Scripts" / "python.exe")
if not Path(PY).exists():
    PY = sys.executable

APP_PORT = int(os.getenv("CRR_APP_PORT", "8390"))
BASE = f"http://127.0.0.1:{APP_PORT}"
DEFAULT_DB = os.getenv("CRR_DATABASE_URL", "")
PG_CONTAINER = os.getenv("CRR_PG_CONTAINER", "crr-pg-verify")


def _run_dir() -> Path:
    RUN.mkdir(exist_ok=True)
    return RUN


def _pid_file(name: str) -> Path:
    return _run_dir() / f"{name}.pid"


def _log_file(name: str) -> Path:
    return _run_dir() / f"{name}.log"


def _read_pid(name: str) -> int | None:
    p = _pid_file(name)
    if not p.exists():
        return None
    try:
        return int(p.read_text().strip())
    except ValueError:
        return None


def _alive(pid: int | None) -> bool:
    if not pid:
        return False
    try:
        out = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True
        ).stdout
        return str(pid) in out
    except Exception:  # noqa: BLE001
        return False


def _health() -> dict | None:
    try:
        with urllib.request.urlopen(f"{BASE}/health", timeout=3) as resp:
            return json.loads(resp.read())
    except Exception:  # noqa: BLE001
        return None


def _require_database_url() -> str:
    url = os.getenv("CRR_DATABASE_URL", DEFAULT_DB)
    if not url:
        print("ERROR: no database configured. Set CRR_DATABASE_URL or pass --database-url.")
        raise SystemExit(2)
    return url


def _apply_db_arg(args) -> None:
    if getattr(args, "database_url", None):
        os.environ["CRR_DATABASE_URL"] = args.database_url


# ---------------------------------------------------------------------------
# commands
# ---------------------------------------------------------------------------


def cmd_init(args) -> int:
    _apply_db_arg(args)
    url = _require_database_url()
    print(f"Initializing synthetic demo environment on {url.split('@')[-1]}")
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "CRR_DATABASE_URL": url}
    rc = subprocess.run([PY, str(ROOT / "scripts" / "demo_seed.py")], cwd=ROOT, env=env).returncode
    if rc != 0:
        print("init failed")
        return rc
    print("Synthetic demo environment ready.")
    return 0


def cmd_start(args) -> int:
    _apply_db_arg(args)
    url = _require_database_url()
    if _health() is not None:
        print(f"Application already running at {BASE}")
        return 0
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "CRR_DATABASE_URL": url}

    print(f"Starting application on {BASE} (loopback)")
    app = subprocess.Popen(
        [PY, "-m", "uvicorn", "crr.api:app", "--host", "127.0.0.1", "--port", str(APP_PORT)],
        cwd=ROOT,
        env=env,
        stdout=open(_log_file("app"), "w"),
        stderr=subprocess.STDOUT,
    )
    _pid_file("app").write_text(str(app.pid))

    if not args.no_worker:
        # Default kinds cover the durable dispatch registry (cloud_durable.DISPATCH):
        # computational jobs plus change-driven monitoring reassessment.
        worker_kinds = os.getenv(
            "CRR_WORKER_KINDS", "EVSI,PORTFOLIO_OPTIMIZE,MONITORING_REASSESSMENT"
        )
        worker = subprocess.Popen(
            [
                PY,
                str(ROOT / "scripts" / "cloud_worker.py"),
                "--kinds",
                worker_kinds,
                "--poll-seconds",
                "3",
            ],
            cwd=ROOT,
            env=env,
            stdout=open(_log_file("worker"), "w"),
            stderr=subprocess.STDOUT,
        )
        _pid_file("worker").write_text(str(worker.pid))
        print(f"Durable worker started (pid {worker.pid}, kinds {worker_kinds})")

    # readiness
    for _ in range(30):
        if _health() is not None:
            print(f"Application ready: {BASE}")
            print(f"Workspace: {BASE}/workspace/login")
            return 0
        time.sleep(1)
    print("Application did not become ready in 30s; see .deploy/app.log")
    return 1


def cmd_status(args) -> int:
    _apply_db_arg(args)
    print("CRR status")
    print("----------")
    h = _health()
    print(f"application : {'UP ' + BASE if h else 'DOWN'}")
    for name in ("worker",):
        pid = _read_pid(name)
        print(f"{name:12}: {'RUNNING pid ' + str(pid) if _alive(pid) else 'STOPPED'}")
    url = os.getenv("CRR_DATABASE_URL", DEFAULT_DB)
    if url:
        print(f"database    : {url.split('@')[-1]}")
        try:
            sys.path.insert(0, str(ROOT / "src"))
            from alembic.config import Config
            from alembic.runtime.migration import MigrationContext
            from alembic.script import ScriptDirectory
            from sqlalchemy import create_engine

            cfg = Config(str(ROOT / "alembic.ini"))
            cfg.set_main_option("script_location", str(ROOT / "migrations"))
            head = ScriptDirectory.from_config(cfg).get_current_head()
            eng = create_engine(url)
            with eng.connect() as conn:
                current = MigrationContext.configure(conn).get_current_revision()
            eng.dispose()
            print(
                f"migration   : current={current} head={head} "
                f"{'OK' if current == head else 'PENDING UPGRADE'}"
            )
        except Exception as exc:  # noqa: BLE001
            print(f"migration   : UNVERIFIABLE ({type(exc).__name__})")
    print(
        f"models      : deterministic profile always available; "
        f"intelligence providers configured={bool(os.getenv('CRR_INTELLIGENCE_PROVIDERS'))}"
    )
    return 0


def cmd_stop(args) -> int:
    for name in ("worker", "app"):
        pid = _read_pid(name)
        if _alive(pid):
            subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
            print(f"stopped {name} (pid {pid})")
        else:
            print(f"{name}: not running")
        _pid_file(name).unlink(missing_ok=True)
    return 0


def cmd_verify(args) -> int:
    _apply_db_arg(args)
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    cmd = [PY, str(ROOT / "local-verification" / "verify.py")]
    if args.stage:
        cmd += ["--stage", args.stage]
    return subprocess.run(cmd, cwd=ROOT, env=env).returncode


def _tools():
    sys.path.insert(0, str(ROOT / "scripts"))
    from db_tools import DatabaseTools

    return DatabaseTools(
        mode="docker" if PG_CONTAINER else "native",
        container=PG_CONTAINER or None,
        host=os.getenv("CRR_PG_HOST", "127.0.0.1"),
        port=int(os.getenv("CRR_PG_PORT", "5432")),
        user=os.getenv("CRR_PG_USER", "crr"),
        password=os.getenv("PGPASSWORD", "crr"),
    )


def cmd_backup(args) -> int:
    tools = _tools()
    source = args.source
    archive_c = f"/tmp/{Path(args.archive).name}"
    print(f"pg_dump {tools.version('pg_dump')} : {source} -> {archive_c}")
    tools.backup(source, archive_c)
    tools.export_archive(archive_c, args.archive)
    print(f"Backup exported to {args.archive} ({Path(args.archive).stat().st_size} bytes)")
    return 0


def cmd_restore(args) -> int:
    tools = _tools()
    if not args.target:
        print("ERROR: --target is required (must be a disposable database name)")
        return 2
    tools.drop_database(args.target, source=args.source)
    tools.create_database(args.target, source=args.source)
    tools.import_archive(args.archive, f"/tmp/{Path(args.archive).name}")
    tools.restore(args.target, f"/tmp/{Path(args.archive).name}", source=args.source)
    print(f"Restored {args.archive} into disposable database {args.target}")
    return 0


DISPOSABLE_DEMO_PREFIXES = ("demo", "br.env", "perf.env", "journeys.env", "rehearsal")


def cmd_reset(args) -> int:
    """Reset ONLY an explicitly identified disposable demo database."""
    if not args.yes:
        print("ERROR: --yes is required to reset a demo database.")
        return 2
    url = args.database_url or os.getenv("CRR_DEMO_DATABASE_URL", "")
    if not url or not url.startswith("sqlite:///"):
        print(
            "ERROR: reset requires an explicit disposable SQLite demo URL "
            "(--database-url or CRR_DEMO_DATABASE_URL); refusing."
        )
        return 2
    path = url.replace("sqlite:///", "", 1)
    if not path or path == ":memory:":
        print("ERROR: refusing to reset an in-memory or empty path.")
        return 2
    p = Path(path)
    if p.exists():
        if not p.name.startswith(DISPOSABLE_DEMO_PREFIXES):
            print(f"ERROR: {p.name} does not look like a disposable demo database; refusing.")
            return 2
        p.unlink()
        print(f"removed disposable demo database {p}")
    print("run `init` (with CRR_DATABASE_URL set to the demo URL) to recreate it")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="CRR local operating interface")
    parser.add_argument("--database-url", default=None)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init")
    p.set_defaults(func=cmd_init)
    p = sub.add_parser("start")
    p.add_argument("--no-worker", action="store_true")
    p.set_defaults(func=cmd_start)
    p = sub.add_parser("status")
    p.set_defaults(func=cmd_status)
    p = sub.add_parser("stop")
    p.set_defaults(func=cmd_stop)
    p = sub.add_parser("verify")
    p.add_argument("--stage", default=None)
    p.set_defaults(func=cmd_verify)
    p = sub.add_parser("backup")
    p.add_argument("--source", default="crr_source")
    p.add_argument("--archive", default=str(ROOT / "crr_backup.dump"))
    p.set_defaults(func=cmd_backup)
    p = sub.add_parser("restore")
    p.add_argument("--target", default=None)
    p.add_argument("--archive", default=str(ROOT / "crr_backup.dump"))
    p.add_argument("--source", default="crr_source")
    p.set_defaults(func=cmd_restore)

    p = sub.add_parser("reset")
    p.add_argument(
        "--database-url",
        default=None,
        help="explicitly identified DISPOSABLE demo database to reset",
    )
    p.add_argument("--yes", action="store_true", help="required confirmation")
    p.set_defaults(func=cmd_reset)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
