from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    app_name: str = "ShadowProbe"
    api_prefix: str = "/api"
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"
    database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'data' / 'shadowprobe.db'}")
    fingerprints_dir: Path = Path(os.getenv("FINGERPRINTS_DIR", BASE_DIR / "fingerprints"))
    data_dir: Path = Path(os.getenv("DATA_DIR", BASE_DIR / "data"))


settings = Settings()

