"""R01 actual Docker-backed backup/restore through DatabaseTools."""
import sys, os
sys.path.insert(0, "scripts")
from db_tools import DatabaseTools

tools = DatabaseTools(mode="docker", container="crr-pg-verify",
                      password="crr", host="127.0.0.1", port=5432, user="crr")
SOURCE = "crr_source"
RESTORE = "crr_r01_restore_restore"
ARCHIVE_C = "/tmp/r01_archive.dump"
ARCHIVE_H = "H:/CRR/r01_archive.dump"

print("pg_dump", tools.version("pg_dump"))
print("pg_restore", tools.version("pg_restore"))

tools.backup(SOURCE, ARCHIVE_C)
tools.export_archive(ARCHIVE_C, ARCHIVE_H)
print("archive exported:", os.path.getsize(ARCHIVE_H), "bytes")

tools.drop_database(RESTORE, source=SOURCE)
tools.create_database(RESTORE, source=SOURCE)
tools.import_archive(ARCHIVE_H, ARCHIVE_C)
tools.restore(RESTORE, ARCHIVE_C, source=SOURCE)

src_n = tools.query(SOURCE, "SELECT COUNT(*) FROM resource_states")
res_n = tools.query(RESTORE, "SELECT COUNT(*) FROM resource_states")
src_org = tools.query(SOURCE, "SELECT COUNT(*) FROM organizations")
res_org = tools.query(RESTORE, "SELECT COUNT(*) FROM organizations")
src_head = tools.query(SOURCE, "SELECT version_num FROM alembic_version")
res_head = tools.query(RESTORE, "SELECT version_num FROM alembic_version")
print(f"resource_states: source={src_n} restore={res_n}")
print(f"organizations:   source={src_org} restore={res_org}")
print(f"migration head:  source={src_head} restore={res_head}")
assert src_n == res_n and src_org == res_org and src_head == res_head

tools.drop_database(RESTORE, source=SOURCE)
os.remove(ARCHIVE_H)
print("R01 BACKUP/RESTORE THROUGH ABSTRACTION: OK")
