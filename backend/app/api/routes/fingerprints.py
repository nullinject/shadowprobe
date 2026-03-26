from __future__ import annotations

from collections import Counter

from fastapi import APIRouter, HTTPException

from app.models.schemas import FingerprintCreateRequest, FingerprintRecordSchema, MessageResponse
from app.services.fingerprints import load_fingerprints, save_custom_fingerprint


router = APIRouter(prefix="/fingerprints", tags=["fingerprints"])


@router.get("", response_model=list[FingerprintRecordSchema])
def list_all_fingerprints() -> list[FingerprintRecordSchema]:
    return load_fingerprints()


@router.get("/summary", response_model=MessageResponse)
def fingerprint_summary() -> MessageResponse:
    fingerprints = load_fingerprints()
    data = {
        "total": len(fingerprints),
        "types": dict(Counter(item.type for item in fingerprints)),
        "regions": dict(Counter(item.region for item in fingerprints)),
    }
    return MessageResponse(message="ok", data=data)


@router.post("/custom", response_model=FingerprintRecordSchema)
def create_custom_fingerprint(payload: FingerprintCreateRequest) -> FingerprintRecordSchema:
    try:
        return save_custom_fingerprint(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
