"""R01 - Reusable PostgreSQL database-tool abstraction (native + Docker modes).

Provides one validated interface over pg_dump / pg_restore / psql / createdb /
dropdb that works either with host-installed executables ("native") or with the
utilities inside the PostgreSQL Docker container ("docker").

Safety rules enforced here:
- subprocess argument arrays only (never shell-interpolated commands);
- destructive operations (restore target, drop) require the database name to be
  explicitly marked disposable (suffix _test / _restore / _drill / _disposable);
- the active source database can never be the restore/drop target;
- credentials are passed via environment (PGPASSWORD) and never logged or
  embedded in command strings.

Binary custom-format archives are handled as files: in Docker mode they are
written inside the container and exported with `docker cp` (never through text
redirection).
"""
from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass

DISPOSABLE_SUFFIXES = ("_test", "_restore", "_drill", "_disposable")
PG_BIN_ENV = "CRR_PG_BIN"  # directory containing host pg_* executables
DOCKER_CONTAINER_ENV = "CRR_PG_CONTAINER"  # container name, e.g. crr-pg-verify


class DatabaseToolError(RuntimeError):
    """A database-tool operation failed or was refused."""


def _is_disposable(database: str) -> bool:
    return database.endswith(DISPOSABLE_SUFFIXES)


def require_disposable(database: str, *, source: str | None = None,
                       operation: str = "operation") -> None:
    """Refuse a destructive operation on a non-disposable (or the source) DB."""
    if not _is_disposable(database):
        raise DatabaseToolError(
            f"{operation}: database {database!r} is not explicitly disposable "
            f"(expected suffix in {DISPOSABLE_SUFFIXES}); refusing."
        )
    if source is not None and database == source:
        raise DatabaseToolError(
            f"{operation}: refusing to target the active source database {source!r}."
        )


@dataclass(frozen=True)
class DatabaseTools:
    """Validated PostgreSQL utility runner.

    mode='native' uses executables from bin_dir (default: PATH).
    mode='docker' executes utilities inside `container`.
    """

    mode: str
    bin_dir: str | None = None
    container: str | None = None
    host: str = "127.0.0.1"
    port: int = 5432
    user: str = "crr"
    password: str | None = None  # never logged

    def __post_init__(self) -> None:
        if self.mode not in ("native", "docker"):
            raise DatabaseToolError(f"unknown mode {self.mode!r} (native|docker)")
        if self.mode == "docker" and not self.container:
            raise DatabaseToolError("docker mode requires a container name")

    # -- low level ---------------------------------------------------------
    def _env(self) -> dict[str, str]:
        env = dict(os.environ)
        if self.password:
            env["PGPASSWORD"] = self.password
        return env

    def _exe(self, name: str) -> str:
        if self.mode == "native":
            if self.bin_dir:
                candidate = os.path.join(self.bin_dir, name + ".exe")
                if not os.path.exists(candidate):
                    candidate = os.path.join(self.bin_dir, name)
                if not os.path.exists(candidate):
                    raise DatabaseToolError(f"native executable not found: {name} in {self.bin_dir}")
                return candidate
            found = shutil.which(name)
            if not found:
                raise DatabaseToolError(f"native executable not found on PATH: {name}")
            return found
        # docker mode: resolve inside the container
        return name

    def build_command(self, name: str, args: list[str]) -> list[str]:
        """Build the argv array for a PostgreSQL utility (no shell)."""
        exe = self._exe(name)
        if self.mode == "docker":
            return ["docker", "exec", "-i", "-e", "PGPASSWORD",
                    self.container, exe, *args]
        return [exe, *args]

    def run(self, name: str, args: list[str], *, timeout: int = 300,
            check: bool = True) -> subprocess.CompletedProcess:
        cmd = self.build_command(name, args)
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=timeout, env=self._env())
        if check and proc.returncode != 0:
            raise DatabaseToolError(
                f"{name} failed (rc={proc.returncode}); stderr tail: "
                f"{proc.stderr.strip()[-500:]}"  # never contains credentials
            )
        return proc

    # -- operations --------------------------------------------------------
    def version(self, name: str) -> str:
        return self.run(name, ["--version"]).stdout.strip() or self.run(name, ["-V"]).stdout.strip()

    def backup(self, database: str, archive: str) -> None:
        """pg_dump custom format into `archive` (a container path in docker mode)."""
        self.run("pg_dump", ["-h", self.host, "-p", str(self.port), "-U", self.user,
                             "-Fc", "-f", archive, database])

    def export_archive(self, container_path: str, local_path: str) -> None:
        """Copy a container-side archive to the host (docker cp in docker mode)."""
        if self.mode == "docker":
            proc = subprocess.run(["docker", "cp",
                                   f"{self.container}:{container_path}", local_path],
                                  capture_output=True, text=True)
            if proc.returncode != 0:
                raise DatabaseToolError(f"docker cp failed: {proc.stderr.strip()[-300:]}")
        else:
            shutil.copyfile(container_path, local_path)

    def import_archive(self, local_path: str, container_path: str) -> None:
        if self.mode == "docker":
            proc = subprocess.run(["docker", "cp", local_path,
                                   f"{self.container}:{container_path}"],
                                  capture_output=True, text=True)
            if proc.returncode != 0:
                raise DatabaseToolError(f"docker cp failed: {proc.stderr.strip()[-300:]}")
        else:
            shutil.copyfile(local_path, container_path)

    def create_database(self, database: str, *, source: str | None = None) -> None:
        require_disposable(database, source=source, operation="create_database")
        # createdb may already exist; tolerate "already exists" via check=False
        proc = self.run("createdb", ["-h", self.host, "-p", str(self.port),
                                     "-U", self.user, database], check=False)
        if proc.returncode != 0 and "already exists" not in proc.stderr:
            raise DatabaseToolError(f"createdb failed: {proc.stderr.strip()[-300:]}")

    def restore(self, database: str, archive: str, *, source: str | None = None) -> None:
        require_disposable(database, source=source, operation="restore")
        self.run("pg_restore", ["-h", self.host, "-p", str(self.port), "-U", self.user,
                                "-d", database, "--no-owner", "--no-privileges",
                                "--exit-on-error", archive])

    def query(self, database: str, sql: str) -> str:
        return self.run("psql", ["-h", self.host, "-p", str(self.port), "-U", self.user,
                                 "-d", database, "-t", "-A", "-c", sql]).stdout.strip()

    def drop_database(self, database: str, *, source: str | None = None) -> None:
        require_disposable(database, source=source, operation="drop_database")
        self.run("dropdb", ["-h", self.host, "-p", str(self.port), "-U", self.user,
                            "--if-exists", database])


def from_environment() -> DatabaseTools:
    """Build the configured runner (docker if CRR_PG_CONTAINER is set, else native)."""
    container = os.getenv(DOCKER_CONTAINER_ENV)
    if container:
        return DatabaseTools(mode="docker", container=container,
                             password=os.getenv("PGPASSWORD"))
    return DatabaseTools(mode="native", bin_dir=os.getenv(PG_BIN_ENV),
                         password=os.getenv("PGPASSWORD"))
