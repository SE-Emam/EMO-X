"""R12 / P0-1: the sandbox image ships and starts a PostgreSQL server.

Layers, cheapest first:

1. image contract    - ``Dockerfile.sandbox`` installs the postgres SERVER
                       (not only the client) and the entrypoint wrapper;
                       the wrapper starts a scratch server on the sandbox
                       socket with TCP listening off. Runs without Docker,
                       and is the guard that fails if the server is removed
                       from the image again.
2. command contract  - ``docker run`` keeps its hardening (no network,
                       read-only root, only the work dir mounted) when the
                       postgres entrypoint is used, and every other caller
                       keeps the image's empty entrypoint.
3. executor          - R12 scores a correct query PASS, a wrong query
                       FAIL, and a missing server ERROR (never a model
                       FAIL). Runs without Docker via a fake runner.
4. Docker-gated      - the real image scores R12 on merit.
"""

import importlib.util
import os
import re
import shutil
import subprocess
import sys
import unittest
from unittest import mock

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SUITE = os.path.join(ROOT, "suites", "code-bench-25")
SHARED = os.path.join(ROOT, "shared")
for _path in (SHARED, ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import sandbox

CORRECT_SQL = "```sql\nSELECT name FROM products WHERE price < 100 ORDER BY price DESC\n```"
WRONG_SQL = "```sql\nSELECT name FROM products ORDER BY price DESC\n```"
CONNECTION_REFUSED = (
    'psql: error: connection to server on socket "%s/.s.PGSQL.%s" failed: '
    "No such file or directory\n"
    "\tIs the server running locally and accepting connections on that socket?"
    % (sandbox.CONTAINER_POSTGRES_SOCKET_DIR, sandbox.CONTAINER_POSTGRES_PORT)
)


def _load_executor():
    path = os.path.join(SUITE, "executor.py")
    spec = importlib.util.spec_from_file_location("code25_r12_executor", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load code25 executor from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _docker_image_available():
    if shutil.which("docker") is None:
        return False
    try:
        proc = subprocess.run(
            ["docker", "image", "inspect", sandbox._SANDBOX_IMAGE],
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return proc.returncode == 0


needs_sandbox_image = unittest.skipUnless(
    _docker_image_available(),
    "Docker or the emox-sandbox image is unavailable (R12 integration is Docker-gated)",
)


def _run_r12(reply, runner=None, sandbox_module=None):
    """Run R12 through the real executor, optionally with a fake runner."""
    executor = _load_executor()
    chat = lambda messages, **options: (reply, 0.01, {})  # noqa: E731
    if runner is None:
        return executor.run_family("R12", chat, run_id="RUN-r12-test", model_id="fixture")
    module = sandbox_module or executor.sandbox
    with mock.patch.object(module, "run_in_sandbox", side_effect=runner):
        return executor.run_family("R12", chat, run_id="RUN-r12-test", model_id="fixture")


class TestImageContract(unittest.TestCase):
    """The image must ship the server; removing it must break these tests."""

    def setUp(self):
        with open(os.path.join(ROOT, "Dockerfile.sandbox"), encoding="utf-8") as dockerfile:
            self.dockerfile = dockerfile.read()
        with open(
            os.path.join(SHARED, "sandbox-postgres-entrypoint.sh"), encoding="utf-8"
        ) as script:
            self.entrypoint = script.read()

    def _apk_packages(self):
        text = self.dockerfile.replace("\\\n", " ")
        line = next((item for item in text.splitlines() if "apk add" in item), "")
        tokens = line.split()
        if "add" not in tokens:
            return []
        packages = []
        for token in tokens[tokens.index("add") + 1 :]:
            if not token.startswith("-"):
                packages.append(token)
        return packages

    def test_image_installs_the_postgres_server(self):
        packages = self._apk_packages()
        server = [name for name in packages if re.fullmatch(r"postgresql\d*", name)]
        self.assertTrue(
            server,
            "Dockerfile.sandbox must install the postgres SERVER package "
            "(postgresql, which provides initdb/pg_ctl/postgres); installed: %r" % (packages,),
        )

    def test_image_still_installs_the_postgres_client(self):
        self.assertIn("postgresql-client", self._apk_packages())

    def test_entrypoint_is_copied_and_made_executable(self):
        self.assertIn(
            "COPY shared/sandbox-postgres-entrypoint.sh /usr/local/bin/emox-postgres-entrypoint",
            self.dockerfile,
        )
        self.assertRegex(
            self.dockerfile,
            r"chmod 0?755 /usr/local/bin/emox-postgres-entrypoint",
        )

    def test_default_entrypoint_stays_empty(self):
        """Only R12 opts in: every other family keeps the plain command."""
        self.assertTrue(self.dockerfile.rstrip().endswith("ENTRYPOINT []"))

    def test_entrypoint_script_starts_a_networkless_scratch_server(self):
        script = self.entrypoint
        self.assertIn("initdb", script)
        self.assertIn("pg_ctl", script)
        self.assertIn(sandbox.CONTAINER_POSTGRES_SOCKET_DIR, script)
        self.assertIn(sandbox.CONTAINER_POSTGRES_PORT, script)
        self.assertIn("unix_socket_directories", script)
        self.assertIn("listen_addresses=''", script)
        self.assertIn(sandbox.POSTGRES_UNAVAILABLE_MARKER, script)
        self.assertIn('"$@"', script)
        self.assertIn('exit "$status"', script)


class TestDockerCommandContract(unittest.TestCase):
    """Hardening is unchanged when the postgres entrypoint is in play."""

    def test_postgres_entrypoint_keeps_container_hardening(self):
        command = sandbox._docker_run_command(
            "docker",
            "emox-sandbox-test",
            "/tmp/emox-root",
            "emox-sandbox:latest",
            ["psql", "-c", "SELECT 1;"],
            entrypoint=sandbox.POSTGRES_ENTRYPOINT,
        )
        for flag in (
            "--network=none",
            "--read-only",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--pids-limit=" + sandbox._SANDBOX_PIDS,
        ):
            self.assertIn(flag, command)
        self.assertIn("--entrypoint", command)
        self.assertEqual(command[command.index("--entrypoint") + 1], sandbox.POSTGRES_ENTRYPOINT)
        self.assertIn("--user", command)
        mounts = [command[index + 1] for index, item in enumerate(command) if item == "--mount"]
        self.assertEqual(mounts, ["type=bind,src=/tmp/emox-root,dst=/workspace"])
        image_index = command.index("emox-sandbox:latest")
        self.assertEqual(command[image_index + 1 :], ["psql", "-c", "SELECT 1;"])

    def test_plain_callers_get_no_entrypoint_override(self):
        command = sandbox._docker_run_command(
            "docker", "emox-sandbox-test", "/tmp/emox-root", "emox-sandbox:latest", ["echo", "hi"]
        )
        self.assertNotIn("--entrypoint", command)
        self.assertIn("--network=none", command)

    def test_invalid_entrypoint_is_refused(self):
        with self.assertRaises(ValueError):
            sandbox._docker_run_command(
                "docker",
                "emox-sandbox-test",
                "/tmp/emox-root",
                "emox-sandbox:latest",
                ["psql"],
                entrypoint="psql; rm -rf /",
            )

    def test_psql_argv_targets_the_mounted_socket(self):
        argv = sandbox.psql_argv("SELECT 1;")
        self.assertEqual(argv[0], "psql")
        self.assertIn(sandbox.CONTAINER_POSTGRES_SOCKET_DIR, argv)
        self.assertIn(sandbox.CONTAINER_POSTGRES_PORT, argv)
        self.assertIn("-U", argv)
        self.assertTrue(
            sandbox.CONTAINER_POSTGRES_SOCKET_DIR.startswith("/workspace/"),
            "the socket must live inside the only mounted directory",
        )


class TestExecutorClassification(unittest.TestCase):
    """R12 must score on merit, and a missing server must never be model blame."""

    def test_correct_query_passes_and_uses_the_postgres_entrypoint(self):
        seen = {}

        def runner(argv, sandbox_dir=None, timeout=30, input_text=None, entrypoint=None):
            seen["argv"] = list(argv)
            seen["entrypoint"] = entrypoint
            return 0, "Keyboard\nMouse\n"

        attempt, _response = _run_r12(CORRECT_SQL, runner)
        self.assertEqual(attempt["primary_status"], "PASS")
        self.assertEqual(seen["entrypoint"], sandbox.POSTGRES_ENTRYPOINT)
        self.assertEqual(seen["argv"][0], "psql")
        self.assertIn(sandbox.CONTAINER_POSTGRES_SOCKET_DIR, seen["argv"])

    def test_wrong_query_fails(self):
        def runner(argv, sandbox_dir=None, timeout=30, input_text=None, entrypoint=None):
            return 0, "Monitor\nMouse\n"

        attempt, _response = _run_r12(WRONG_SQL, runner)
        self.assertEqual(attempt["primary_status"], "FAIL")
        self.assertEqual(attempt["primary_failure"], "WRONG_RESULT")

    def test_sql_error_is_a_model_fail_not_infrastructure(self):
        def runner(argv, sandbox_dir=None, timeout=30, input_text=None, entrypoint=None):
            return 1, 'psql: error: ERROR:  column "pricee" does not exist\nLINE 1: ...\n'

        attempt, _response = _run_r12(WRONG_SQL, runner)
        self.assertEqual(attempt["primary_status"], "FAIL")

    def test_missing_server_is_error_not_fail(self):
        def runner(argv, sandbox_dir=None, timeout=30, input_text=None, entrypoint=None):
            return 2, CONNECTION_REFUSED

        attempt, _response = _run_r12(CORRECT_SQL, runner)
        self.assertEqual(attempt["primary_status"], "ERROR")
        self.assertEqual(attempt["primary_failure"], "HARNESS_ERROR")
        self.assertFalse(attempt["eligible_for_pass_rate"])
        self.assertIn("infra:", attempt["log"])

    def test_entrypoint_failure_marker_is_error_not_fail(self):
        def runner(argv, sandbox_dir=None, timeout=30, input_text=None, entrypoint=None):
            return 97, "%s: initdb failed\n" % sandbox.POSTGRES_UNAVAILABLE_MARKER

        attempt, _response = _run_r12(CORRECT_SQL, runner)
        self.assertEqual(attempt["primary_status"], "ERROR")


class TestDockerIntegration(unittest.TestCase):
    """Real image, real container. Requires Docker plus emox-sandbox:latest."""

    @needs_sandbox_image
    def test_image_ships_the_postgres_server_binaries(self):
        missing = sandbox.postgres_server_missing()
        self.assertEqual(missing, "", missing)
        rc, output = sandbox.run_in_sandbox(["sh", "-c", "command -v psql"])
        self.assertEqual(rc, 0, output)

    @needs_sandbox_image
    def test_r12_scores_on_merit(self):
        attempt, _response = _run_r12(CORRECT_SQL)
        self.assertEqual(attempt["primary_status"], "PASS", attempt["log"])

    @needs_sandbox_image
    def test_r12_wrong_query_fails_on_merit(self):
        attempt, _response = _run_r12(WRONG_SQL)
        self.assertEqual(attempt["primary_status"], "FAIL", attempt["log"])

    @needs_sandbox_image
    def test_r12_without_the_server_is_an_infrastructure_error(self):
        """Server removed from the image => ERROR, never a model FAIL."""
        executor = _load_executor()
        with mock.patch.object(executor.sandbox, "POSTGRES_ENTRYPOINT", None):
            attempt, _response = _run_r12(CORRECT_SQL)
        self.assertEqual(attempt["primary_status"], "ERROR", attempt["log"])


class EntrypointSettingsTests(unittest.TestCase):
    """P0-1: the wrapper must configure postgres through postgresql.conf.

    postgres does not strip quotes from a -c value, so
    `pg_ctl -o "-c listen_addresses=''"` hands the server the two-character
    hostname "''" and the postmaster refuses to start. The settings belong in
    postgresql.conf, where the single quotes are real quotes.
    """

    WRAPPER = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "shared",
        "sandbox-postgres-entrypoint.sh",
    )

    def setUp(self):
        with open(self.WRAPPER, encoding="utf-8") as handle:
            self.text = handle.read()

    def test_settings_are_not_passed_through_pg_ctl_o(self):
        self.assertNotIn("listen_addresses='' -c", self.text)
        self.assertNotIn('-o "-c', self.text)

    def test_settings_are_written_to_postgresql_conf(self):
        self.assertIn("postgresql.conf", self.text)
        self.assertIn("listen_addresses = ''", self.text)
        self.assertIn("unix_socket_directories = '$PGSOCK'", self.text)


if __name__ == "__main__":
    unittest.main()
