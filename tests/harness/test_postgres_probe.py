"""P0-1: the server probe must find Alpine's versioned postgres bindir.

The image installs initdb/pg_ctl/postgres under /usr/libexec/postgresql<major>/
and does not put them on PATH. A `command -v`-only probe therefore reported
the server missing on a correct image and failed the harness self-test in CI.
These tests run the real probe script against a temporary bindir, so they
need no Docker and would have caught that bug.
"""

import os
import stat
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.normpath(os.path.join(HERE, "..", "..", "shared"))
if SHARED not in sys.path:
    sys.path.insert(0, SHARED)

import sandbox

SERVER_BINARIES = ("initdb", "pg_ctl", "postgres")


def _make_bindir(root, binaries=SERVER_BINARIES):
    """Create <root>/bin with executable stubs for the given binaries."""
    bindir = os.path.join(root, "bin")
    os.makedirs(bindir, exist_ok=True)
    for name in binaries:
        path = os.path.join(bindir, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("#!/bin/sh\nexit 0\n")
        os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return bindir


def _run_probe(bindirs):
    script = sandbox._postgres_probe_script(bindirs)
    # PATH is emptied so only the bindirs argument can satisfy the probe.
    return subprocess.run(
        ["/bin/sh", "-c", script],
        capture_output=True,
        text=True,
        env={"PATH": "/nonexistent"},
        timeout=30,
    )


class PostgresProbeTests(unittest.TestCase):
    def test_versioned_bindir_satisfies_probe(self):
        with tempfile.TemporaryDirectory() as root:
            bindir = _make_bindir(root)
            result = _run_probe((bindir,))
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_glob_pattern_satisfies_probe(self):
        with tempfile.TemporaryDirectory() as root:
            _make_bindir(os.path.join(root, "postgresql17"))
            result = _run_probe((os.path.join(root, "postgresql*", "bin"),))
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_missing_server_fails_probe(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "bin"), exist_ok=True)
            result = _run_probe((os.path.join(root, "bin"),))
            self.assertNotEqual(result.returncode, 0)

    def test_partial_server_fails_probe(self):
        with tempfile.TemporaryDirectory() as root:
            bindir = _make_bindir(root, binaries=("initdb", "pg_ctl"))
            result = _run_probe((bindir,))
            self.assertNotEqual(result.returncode, 0)

    def test_default_bindirs_cover_alpine_layout(self):
        script = sandbox._postgres_probe_script()
        self.assertIn("/usr/libexec/postgresql*", script)
        self.assertIn("/usr/lib/postgresql*/bin", script)


if __name__ == "__main__":
    unittest.main()
