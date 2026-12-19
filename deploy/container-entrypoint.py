"""Adapt file credentials to the existing API contract without printing secrets."""

import os
import sys
from pathlib import Path
from urllib.parse import quote


def main():
    password = Path("/run/secrets/db_password").read_text().strip()
    if not password:
        raise SystemExit("database credential is empty")
    os.environ["DATABASE_URL"] = (
        "postgresql+asyncpg://airmedsim:"
        + quote(password, safe="")
        + "@postgres:5432/airmedsim"
    )
    if sys.argv[1] == "uvicorn":
        # Prove the cache covers every source hospital before API startup can
        # enter its geocoding path. This check never contacts a network service.
        import pandas as pd

        from airmedsim.data.cms_hospitals import CMSHospitalDataLoader

        cache = Path("/app/data/raw")
        if not (cache / "cms_hospitals_MT.csv").is_file():
            raise SystemExit("offline CMS hospital cache required")
        loader = CMSHospitalDataLoader(cache)
        hospitals = loader.process_hospitals(loader.download_hospitals())
        coords = pd.read_csv(cache / "geocoded_hospitals.csv")
        covered = coords.dropna(subset=["latitude", "longitude"])["cms_id"]
        if bool(hospitals.empty) or not bool(hospitals["cms_id"].isin(covered).all()):
            raise SystemExit("complete offline geocoding cache required")
    # No server Maps key: startup must use fully prepared cache, not paid geocoding.
    for name in ("GOOGLE_MAPS_API_KEY", "NEW_RELIC_LICENSE_KEY"):
        os.environ.pop(name, None)
    os.execvp(sys.argv[1], sys.argv[1:])  # noqa: S606 - fixed argv from the image CMD


if __name__ == "__main__":
    main()
