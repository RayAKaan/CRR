import sys
sys.path.insert(0, "src")
from sqlalchemy import create_engine, make_url, text
from crr.database import make_engine

url = make_url("postgresql+psycopg://crr:crr@127.0.0.1:5432/crr_test")
with create_engine(url).begin() as c:
    c.exec_driver_sql("CREATE SCHEMA IF NOT EXISTS test_diag")
scoped = url.update_query_dict({"options": "-c search_path=test_diag,public"})
s = scoped.render_as_string(hide_password=False)
print("scoped url:", s.replace("crr:crr", "crr:***"))
eng = make_engine(s)
with eng.connect() as c:
    print("current_schema():", c.execute(text("SELECT current_schema()")).scalar())
    print("search_path:", c.execute(text("SHOW search_path")).scalar())
eng.dispose()
with create_engine(url).begin() as c:
    c.exec_driver_sql("DROP SCHEMA test_diag CASCADE")
