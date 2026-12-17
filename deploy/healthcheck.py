"""Read-only container health probe; acceptance additionally checks OSRM JSON."""

import urllib.request

urllib.request.urlopen("http://127.0.0.1:8000/health/ready", timeout=5).close()  # noqa: S310 - fixed internal HTTP endpoint
