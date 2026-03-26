from __future__ import annotations

from typing import Any, Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, Field


FingerprintType = Literal["AV", "EDR", "XDR", "HIDS", "RMM", "VM_Scanner", "Cloud_Agent", "Other"]
DeploymentType = Literal["workstation", "server", "both"]
RegionType = Literal["cn", "global"]
MatchLayer = Literal["exact", "fuzzy", "unknown_cluster"]


class IndicatorEntry(BaseModel):
    value: str
    confidence: int = Field(default=70, ge=0, le=100)


class IndicatorSet(BaseModel):
    processes: list[IndicatorEntry] = Field(default_factory=list)
    services: list[IndicatorEntry] = Field(default_factory=list)
    installed_names: list[IndicatorEntry] = Field(default_factory=list)
    drivers: list[IndicatorEntry] = Field(default_factory=list)
    paths: list[IndicatorEntry] = Field(default_factory=list)


class FingerprintRecordSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    vendor: str
    product: str
    name_zh: str
    name_en: str
    type: FingerprintType
    deployment: DeploymentType
    region: RegionType
    indicators: IndicatorSet
    tags: list[str] = Field(default_factory=list)
    source_file: Optional[str] = None
    is_custom: bool = False


class FingerprintCreateRequest(BaseModel):
    id: Optional[str] = None
    vendor: str
    product: str
    name_zh: str
    name_en: str
    type: FingerprintType
    deployment: DeploymentType
    region: RegionType
    indicators: IndicatorSet
    tags: list[str] = Field(default_factory=list)


class AnalysisRequest(BaseModel):
    content: str = Field(min_length=1)
    filename: Optional[str] = None


class SnapshotCounts(BaseModel):
    processes: int = 0
    services: int = 0
    installed_names: int = 0
    drivers: int = 0
    paths: int = 0


class SnapshotSummary(BaseModel):
    os_type: str
    source_kind: str
    source_name: str
    counts: SnapshotCounts


class EvidenceItem(BaseModel):
    layer: MatchLayer
    indicator_type: str
    matched_value: str
    indicator_value: str
    confidence: int = Field(ge=0, le=100)
    detail: str


class DetectionResult(BaseModel):
    fingerprint_id: str
    vendor: str
    product: str
    name_zh: str
    name_en: str
    type: Union[FingerprintType, str]
    deployment: Union[DeploymentType, str]
    region: Union[RegionType, str]
    tags: list[str] = Field(default_factory=list)
    confidence: int = Field(ge=0, le=100)
    layer_breakdown: dict[str, int] = Field(default_factory=dict)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    is_unknown: bool = False


class AnalysisSummary(BaseModel):
    total_products: int
    type_distribution: dict[str, int]
    average_confidence: int
    evidence_hits: int


class AnalysisResponse(BaseModel):
    report_id: int
    snapshot: SnapshotSummary
    summary: AnalysisSummary
    results: list[DetectionResult]


class ReportSummary(BaseModel):
    id: int
    created_at: str
    source_name: str
    os_type: str
    total_products: int
    average_confidence: int


class ReportDetail(BaseModel):
    id: int
    created_at: str
    source_name: str
    os_type: str
    raw_excerpt: str
    summary: AnalysisSummary
    results: list[DetectionResult]


class AcquisitionCommandItem(BaseModel):
    id: str
    platform: str
    shell: str
    title: str
    description: str
    command: str


class AcquisitionCommandsResponse(BaseModel):
    items: list[AcquisitionCommandItem]


class MessageResponse(BaseModel):
    message: str
    data: Optional[dict[str, Any]] = None
