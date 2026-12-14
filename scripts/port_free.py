#!/usr/bin/env python3
"""Exit 0 if a TCP port is free to listen on, 1 if it is in use.

Used by Makefile guards before starting a backend. Binding (rather than
probing with HTTP) detects any listener: non-HTTP, slow, or still starting.
The probe binds the way uvicorn does (SO_REUSEADDR, then listen), so sockets
left in TIME_WAIT by a just-stopped server do not count as "in use". Only
EADDRINUSE means occupied; an address family the host cannot use (IPv6
disabled) is skipped.

Usage: scripts/port_free.py PORT
"""

import errno
import socket
import sys


def in_use(family: int, host: str, port: int) -> bool:
    try:
        s = socket.socket(family, socket.SOCK_STREAM)
    except OSError:
        return False  # family unsupported on this host
    with s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if family == socket.AF_INET6:
            s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
        try:
            s.bind((host, port))
            s.listen(1)
        except OSError as e:
            return e.errno == errno.EADDRINUSE
    return False


def main() -> int:
    port = int(sys.argv[1])
    # With SO_REUSEADDR (as uvicorn binds), BSD/macOS let a wildcard bind
    # coexist with a loopback-only listener, so probe loopback explicitly too.
    # Probe-only binds: closed immediately, never served.
    probes = [
        (socket.AF_INET, ""),
        (socket.AF_INET, "127.0.0.1"),
    ]  # nosec B104  # noqa: S104
    if socket.has_ipv6:
        probes += [(socket.AF_INET6, "::"), (socket.AF_INET6, "::1")]
    return 1 if any(in_use(f, h, port) for f, h in probes) else 0


if __name__ == "__main__":
    sys.exit(main())
