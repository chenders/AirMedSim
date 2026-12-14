#!/usr/bin/env python3
"""Exit 0 if a TCP port is free to bind on this host, 1 if it is in use.

Used by Makefile guards before starting a backend. Binding (rather than
probing with HTTP) detects any listener: non-HTTP, slow, or still starting.

Usage: scripts/port_free.py PORT
"""

import contextlib
import socket
import sys


def bindable(family: int, host: str, port: int) -> bool:
    try:
        with socket.socket(family, socket.SOCK_STREAM) as s:
            if family == socket.AF_INET6:
                s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
            s.bind((host, port))
        return True
    except OSError:
        return False


def main() -> int:
    port = int(sys.argv[1])
    free = bindable(socket.AF_INET, "", port)
    if free and socket.has_ipv6:
        with contextlib.suppress(OSError):  # IPv6 unavailable on this host
            free = bindable(socket.AF_INET6, "::", port)
    return 0 if free else 1


if __name__ == "__main__":
    sys.exit(main())
