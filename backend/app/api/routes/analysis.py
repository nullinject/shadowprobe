from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.report import ReportRecord
from app.models.schemas import AnalysisRequest, AnalysisResponse, ReportDetail, ReportSummary
from app.services.detection import DetectionEngine
from app.services.fingerprints import load_fingerprints
from app.services.parsing import parse_snapshot_content


router = APIRouter(prefix="/analysis", tags=["analysis"])


@router.post("", response_model=AnalysisResponse)
def analyze_snapshot(payload: AnalysisRequest, db: Session = Depends(get_db)) -> AnalysisResponse:
    try:
        snapshot = parse_snapshot_content(payload.content, payload.filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    fingerprints = load_fingerprints()
    engine = DetectionEngine(fingerprints)
    results, summary = engine.analyze(snapshot)

    report = ReportRecord(
        source_name=snapshot.source_name,
        os_type=snapshot.os_type,
        summary_json=summary.model_dump_json(),
        results_json=json.dumps([result.model_dump() for result in results], ensure_ascii=False),
        raw_excerpt=snapshot.raw_content[:4000],
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    return AnalysisResponse(report_id=report.id, snapshot=snapshot.summary(), summary=summary, results=results)


@router.get("/reports", response_model=list[ReportSummary])
def list_reports(db: Session = Depends(get_db)) -> list[ReportSummary]:
    records = db.scalars(select(ReportRecord).order_by(ReportRecord.id.desc()).limit(12)).all()
    summaries: list[ReportSummary] = []
    for record in records:
        summary = json.loads(record.summary_json)
        summaries.append(
            ReportSummary(
                id=record.id,
                created_at=record.created_at.isoformat(),
                source_name=record.source_name,
                os_type=record.os_type,
                total_products=summary.get("total_products", 0),
                average_confidence=summary.get("average_confidence", 0),
            )
        )
    return summaries


@router.get("/reports/{report_id}", response_model=ReportDetail)
def get_report(report_id: int, db: Session = Depends(get_db)) -> ReportDetail:
    record = db.get(ReportRecord, report_id)
    if record is None:
        raise HTTPException(status_code=404, detail="报告不存在。")

    return ReportDetail(
        id=record.id,
        created_at=record.created_at.isoformat(),
        source_name=record.source_name,
        os_type=record.os_type,
        raw_excerpt=record.raw_excerpt,
        summary=json.loads(record.summary_json),
        results=json.loads(record.results_json),
    )
