import os, sys, time, tempfile
path = tempfile.mktemp(suffix=".sqlite", prefix="mig_probe_")
os.environ["CRR_DATABASE_URL"] = f"sqlite:///{path}"
sys.path.insert(0, "src")
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

cfg = Config("alembic.ini")
cfg.set_main_option("sqlalchemy.url", f"sqlite:///{path}")
cfg.set_main_option("script_location", "migrations")
script = ScriptDirectory.from_config(cfg)
revs = list(script.walk_revisions())  # head -> base
revs.reverse()
t0 = time.perf_counter()
for rev in revs:
    t = time.perf_counter()
    command.upgrade(cfg, rev.revision)
    print(f"{rev.revision:16s} {time.perf_counter()-t:7.2f}s  {rev.doc.splitlines()[0][:50] if rev.doc else ''}", flush=True)
print(f"TOTAL {time.perf_counter()-t0:.2f}s over {len(revs)} migrations")
os.remove(path)
