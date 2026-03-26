from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

from app.core.config import settings
from app.models.schemas import FingerprintCreateRequest, FingerprintRecordSchema


def list_fingerprint_files() -> list[Path]:
    settings.fingerprints_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(settings.fingerprints_dir.glob("*.yaml"))
    return files


def load_fingerprints() -> list[FingerprintRecordSchema]:
    fingerprints: list[FingerprintRecordSchema] = []
    for path in list_fingerprint_files():
        content = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        items = content.get("fingerprints", [])
        for item in items:
            item["source_file"] = path.name
            item["is_custom"] = path.name == "custom.yaml"
            fingerprints.append(FingerprintRecordSchema.model_validate(item))
    return fingerprints


def save_custom_fingerprint(payload: FingerprintCreateRequest) -> FingerprintRecordSchema:
    custom_path = settings.fingerprints_dir / "custom.yaml"
    if not custom_path.exists():
        custom_path.write_text("fingerprints: []\n", encoding="utf-8")

    content = yaml.safe_load(custom_path.read_text(encoding="utf-8")) or {}
    items: list[dict[str, Any]] = content.get("fingerprints", [])

    candidate_id = payload.id or generate_fingerprint_id(payload.vendor, payload.product)
    if any(item.get("id") == candidate_id for item in items):
        raise ValueError(f"自定义指纹 ID 已存在: {candidate_id}")

    record = payload.model_dump()
    record["id"] = candidate_id
    items.append(record)
    content["fingerprints"] = items
    custom_path.write_text(
        yaml.safe_dump(content, allow_unicode=True, sort_keys=False, default_flow_style=False),
        encoding="utf-8",
    )

    record["source_file"] = "custom.yaml"
    record["is_custom"] = True
    return FingerprintRecordSchema.model_validate(record)


def generate_fingerprint_id(vendor: str, product: str) -> str:
    raw = f"custom-{vendor}-{product}".lower()
    normalized = re.sub(r"[^a-z0-9]+", "-", raw).strip("-")
    return normalized or "custom-fingerprint"
