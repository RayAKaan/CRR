import sys, warnings, io
sys.path.insert(0, "src")
from crr.api import create_app

app = create_app()
# count duplicate operation ids
buf = io.StringIO()
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    spec = app.openapi()
dup = [str(w.message) for w in caught if "Duplicate Operation ID" in str(w.message)]
paths = sorted(spec["paths"].keys())
routes = len(app.routes)
print(f"routes={routes} paths={len(paths)} duplicate_operation_warnings={len(dup)}")
open("H:/CRR/.deploy_paths_before.txt", "w").write("\n".join(paths))
