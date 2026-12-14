"""P0-1: the postgres-connection self-test row is fail-closed.

The old row reported SKIP whenever no server was reachable. SKIP counts as
PASS in the summary, which is how an unpassable R12 family stayed green.
These tests pin the new contract: server binaries missing => FAIL, server
unreachable => FAIL, server answering => PASS. No Docker needed (the sandbox
runner is faked); Docker absence still degrades to SKIP in --demo mode.
"""

import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.normpath(os.path.join(HERE, "..", "..", "shared"))
if SHARED not in sys.path:
    sys.path.insert(0, SHARED)

import selftest

SOCKET_FAILURE = (
    'psql: error: connection to server on socket "%s/.s.PGSQL.%s" failed: '
    "No such file or directory\n"
    "\tIs the server running locally and accepting connections on that socket?"
    % (selftest.sandbox.CONTAINER_POSTGRES_SOCKET_DIR, selftest.sandbox.CONTAINER_POSTGRES_PORT)
)


def _fake_runner(probe_rc, psql_rc, psql_out):
    """Fake sandbox runner: `sh` probes report probe_rc, psql reports the rest."""
    calls = []

    def runner(argv, sandbox_dir=None, timeout=30, input_text=None, entrypoint=None):
        calls.append({"argv": list(argv), "entrypoint": entrypoint})
        if argv[0] == "sh":
            return probe_rc, "" if probe_rc == 0 else "sh: initdb: not found"
        return psql_rc, psql_out

    return runner, calls


class TestPostgresSelftestRow(unittest.TestCase):
    def test_row_passes_when_the_server_answers(self):
        runner, calls = _fake_runner(0, 0, "1\n")
        with mock.patch.object(selftest.sandbox, "run_in_sandbox", side_effect=runner):
            detail = selftest._check_postgres_connection()
        self.assertEqual(detail, "ok")
        psql_calls = [call for call in calls if call["argv"][0] == "psql"]
        self.assertTrue(psql_calls, calls)
        self.assertEqual(psql_calls[0]["entrypoint"], selftest.sandbox.POSTGRES_ENTRYPOINT)

    def test_row_fails_closed_when_the_server_is_unreachable(self):
        runner, _calls = _fake_runner(0, 2, SOCKET_FAILURE)
        with mock.patch.object(selftest.sandbox, "run_in_sandbox", side_effect=runner):
            with self.assertRaises(AssertionError) as caught:
                selftest._check_postgres_connection()
        self.assertNotIn("SKIP", str(caught.exception))
        self.assertIn("unusable", str(caught.exception))

    def test_row_fails_closed_when_the_image_lacks_the_server(self):
        runner, _calls = _fake_runner(127, 0, "1\n")
        with mock.patch.object(selftest.sandbox, "run_in_sandbox", side_effect=runner):
            with self.assertRaises(AssertionError) as caught:
                selftest._check_postgres_connection()
        self.assertIn("server missing", str(caught.exception))

    def test_row_is_fail_not_skip_in_run_all_checks(self):
        runner, _calls = _fake_runner(0, 2, SOCKET_FAILURE)
        with mock.patch.object(selftest.sandbox, "run_in_sandbox", side_effect=runner):
            ok, rows = selftest.run_all_checks()
        passed, detail = {name: (flag, text) for name, flag, text in rows}["postgres-connection"]
        self.assertFalse(passed)
        self.assertFalse(detail.startswith("SKIP"))
        self.assertFalse(ok)

    def test_demo_mode_still_degrades_when_docker_is_absent(self):
        def no_docker(*args, **kwargs):
            raise selftest.sandbox.SandboxRuntimeUnavailable("Docker CLI not found")

        with mock.patch.object(selftest.sandbox, "run_in_sandbox", side_effect=no_docker):
            ok, rows = selftest.run_all_checks(allow_no_docker=True)
        passed, detail = {name: (flag, text) for name, flag, text in rows}["postgres-connection"]
        self.assertTrue(passed)
        self.assertTrue(detail.startswith("SKIP: no Docker (demo mode)"))
        self.assertTrue(ok)


if __name__ == "__main__":
    unittest.main()
