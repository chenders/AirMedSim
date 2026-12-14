"""Tests for scripts/port_free.py (Makefile :8000 guard)."""

import socket
import subprocess
import sys
import unittest
from pathlib import Path

# Wildcard listeners are a case under test (bound to port 0, closed at once).
ALL_V4 = "0.0.0.0"  # nosec B104  # noqa: S104
SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "port_free.py"


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def port_free(port: int) -> int:
    return subprocess.run([sys.executable, str(SCRIPT), str(port)]).returncode


class TestPortFree(unittest.TestCase):
    def test_free_port(self):
        self.assertEqual(port_free(free_port()), 0)

    def test_listeners_are_detected(self):
        cases = [(socket.AF_INET, "127.0.0.1"), (socket.AF_INET, ALL_V4)]
        if socket.has_ipv6:
            cases += [(socket.AF_INET6, "::1"), (socket.AF_INET6, "::")]
        for family, host in cases:
            with self.subTest(host=host):
                try:
                    s = socket.socket(family, socket.SOCK_STREAM)
                    s.bind((host, 0))
                except OSError:
                    self.skipTest(f"{host} unavailable on this host")
                with s:
                    s.listen(1)  # accepts connections but never speaks HTTP
                    self.assertEqual(port_free(s.getsockname()[1]), 1)

    def test_closed_listener_frees_port(self):
        with socket.socket() as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("127.0.0.1", 0))
            s.listen(1)
            port = s.getsockname()[1]
            c = socket.create_connection(("127.0.0.1", port))
            conn, _ = s.accept()
            conn.close()  # server closes first -> TIME_WAIT on the server side
            c.close()
        self.assertEqual(port_free(port), 0)


if __name__ == "__main__":
    unittest.main()
