from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Optional

from app.models.schemas import AnalysisSummary, DetectionResult, EvidenceItem, FingerprintRecordSchema
from app.services.parsing import Artifact, ParsedSnapshot, normalize_text


SECURITY_KEYWORDS = {
    "agent",
    "security",
    "protect",
    "falcon",
    "sentinel",
    "defender",
    "sensor",
    "shield",
    "guard",
    "edr",
    "xdr",
    "av",
    "virus",
    "antivirus",
    "wazuh",
    "qualys",
    "tenable",
    "rapid7",
    "huntress",
    "safedog",
    "tanium",
}

GENERIC_CLUSTER_STOPWORDS = {
    "service",
    "agent",
    "security",
    "endpoint",
    "daemon",
    "monitor",
    "system",
    "client",
    "server",
    "cloud",
    "running",
    "program",
    "corp",
    "inc",
    "ltd",
}

FUZZY_THRESHOLDS = {
    "processes": 0.94,
    "services": 0.92,
    "installed_names": 0.82,
    "drivers": 0.94,
    "paths": 0.86,
}


@dataclass(frozen=True)
class MatchContext:
    section: str
    artifact: Artifact
    indicator_value: str
    confidence: int
    layer: str
    detail: str
    score_ratio: float


class DetectionEngine:
    def __init__(self, fingerprints: list[FingerprintRecordSchema]) -> None:
        self.fingerprints = fingerprints

    def analyze(self, snapshot: ParsedSnapshot) -> tuple[list[DetectionResult], AnalysisSummary]:
        results: list[DetectionResult] = []
        matched_markers: set[tuple[str, str]] = set()

        for fingerprint in self.fingerprints:
            contexts = self._match_fingerprint(snapshot, fingerprint)
            if not contexts:
                continue
            result = self._build_result(fingerprint, contexts)
            if result.confidence < 45:
                continue
            results.append(result)
            for context in contexts:
                matched_markers.add((context.section, context.artifact.normalized))

        unknown_results = self._cluster_unknowns(snapshot, matched_markers)
        results.extend(unknown_results)
        results.sort(key=lambda item: (item.confidence, len(item.evidence)), reverse=True)

        summary = AnalysisSummary(
            total_products=len(results),
            type_distribution=dict(Counter(result.type for result in results)),
            average_confidence=round(sum(result.confidence for result in results) / len(results)) if results else 0,
            evidence_hits=sum(len(result.evidence) for result in results),
        )
        return results, summary

    def _match_fingerprint(self, snapshot: ParsedSnapshot, fingerprint: FingerprintRecordSchema) -> list[MatchContext]:
        contexts: list[MatchContext] = []
        sections = {
            "processes": snapshot.processes,
            "services": snapshot.services,
            "installed_names": snapshot.installed_names,
            "drivers": snapshot.drivers,
            "paths": snapshot.paths,
        }

        for section, artifacts in sections.items():
            indicators = getattr(fingerprint.indicators, section)
            for indicator in indicators:
                indicator_normalized = normalize_text(indicator.value)
                for artifact in artifacts:
                    match = self._compare_values(section, artifact.normalized, indicator_normalized)
                    if not match:
                        continue
                    layer, ratio, detail = match
                    contexts.append(
                        MatchContext(
                            section=section,
                            artifact=artifact,
                            indicator_value=indicator.value,
                            confidence=indicator.confidence,
                            layer=layer,
                            detail=detail,
                            score_ratio=ratio,
                        )
                    )

        return self._dedupe_contexts(contexts)

    def _compare_values(self, section: str, artifact_value: str, indicator_value: str) -> Optional[tuple[str, float, str]]:
        if not artifact_value or not indicator_value:
            return None

        if section in {"installed_names", "paths"}:
            if indicator_value in artifact_value or artifact_value in indicator_value:
                return ("exact", 1.0, "关键词包含命中")
        elif artifact_value == indicator_value:
            return ("exact", 1.0, "名称完全一致")
        elif section == "services":
            trimmed_artifact = artifact_value.removesuffix(".service")
            trimmed_indicator = indicator_value.removesuffix(".service")
            if trimmed_artifact == trimmed_indicator:
                return ("exact", 1.0, "服务名规范化后一致")

        if len(indicator_value) < 5 or len(artifact_value) < 5:
            return None

        similarity = SequenceMatcher(None, artifact_value, indicator_value).ratio()
        threshold = FUZZY_THRESHOLDS[section]
        if similarity >= threshold:
            return ("fuzzy", similarity, f"模糊匹配，相似度 {round(similarity * 100)}%")
        return None

    def _dedupe_contexts(self, contexts: list[MatchContext]) -> list[MatchContext]:
        winners: dict[tuple[str, str, str], MatchContext] = {}
        for context in contexts:
            key = (context.section, context.artifact.normalized, normalize_text(context.indicator_value))
            current = winners.get(key)
            if current is None or self._context_score(context) > self._context_score(current):
                winners[key] = context
        return list(winners.values())

    def _context_score(self, context: MatchContext) -> float:
        layer_weight = 1.0 if context.layer == "exact" else 0.8
        return context.confidence * context.score_ratio * layer_weight

    def _build_result(self, fingerprint: FingerprintRecordSchema, contexts: list[MatchContext]) -> DetectionResult:
        evidences = [
            EvidenceItem(
                layer=context.layer,
                indicator_type=context.section,
                matched_value=context.artifact.name,
                indicator_value=context.indicator_value,
                confidence=max(1, min(100, round(context.confidence * context.score_ratio))),
                detail=context.detail,
            )
            for context in sorted(contexts, key=self._context_score, reverse=True)[:8]
        ]
        combined_score = self._combine_scores(
            [max(0.02, (context.confidence / 100) * (1.0 if context.layer == "exact" else 0.78) * context.score_ratio) for context in contexts]
        )
        layer_breakdown = dict(Counter(context.layer for context in contexts))
        return DetectionResult(
            fingerprint_id=fingerprint.id,
            vendor=fingerprint.vendor,
            product=fingerprint.product,
            name_zh=fingerprint.name_zh,
            name_en=fingerprint.name_en,
            type=fingerprint.type,
            deployment=fingerprint.deployment,
            region=fingerprint.region,
            tags=fingerprint.tags,
            confidence=combined_score,
            layer_breakdown=layer_breakdown,
            evidence=evidences,
        )

    def _combine_scores(self, values: list[float]) -> int:
        probability = 0.0
        for value in sorted(values, reverse=True)[:6]:
            probability = 1 - ((1 - probability) * (1 - min(0.97, value)))
        return round(probability * 100)

    def _cluster_unknowns(
        self,
        snapshot: ParsedSnapshot,
        matched_markers: set[tuple[str, str]],
    ) -> list[DetectionResult]:
        buckets: dict[str, list[tuple[str, Artifact]]] = defaultdict(list)
        sections: dict[str, list[Artifact]] = {
            "processes": snapshot.processes,
            "services": snapshot.services,
            "installed_names": snapshot.installed_names,
            "drivers": snapshot.drivers,
            "paths": snapshot.paths,
        }

        for section, artifacts in sections.items():
            for artifact in artifacts:
                if (section, artifact.normalized) in matched_markers:
                    continue
                if not self._looks_security_related(artifact.normalized):
                    continue
                anchor = self._cluster_anchor(artifact.normalized)
                if anchor:
                    buckets[anchor].append((section, artifact))

        results: list[DetectionResult] = []
        for anchor, items in buckets.items():
            unique_items = {(section, artifact.normalized): (section, artifact) for section, artifact in items}
            if len(unique_items) < 2:
                continue
            evidence = [
                EvidenceItem(
                    layer="unknown_cluster",
                    indicator_type=section,
                    matched_value=artifact.name,
                    indicator_value=anchor,
                    confidence=min(72, 35 + (index * 7)),
                    detail="未命中内置指纹，按可疑安全特征聚类",
                )
                for index, (section, artifact) in enumerate(unique_items.values(), start=1)
            ][:6]
            results.append(
                DetectionResult(
                    fingerprint_id=f"unknown-{anchor}",
                    vendor="Unknown",
                    product=f"Unknown Security Component ({anchor.title()})",
                    name_zh=f"未知安全组件（{anchor}）",
                    name_en=f"Unknown Security Component ({anchor.title()})",
                    type="Other",
                    deployment="both",
                    region="global",
                    tags=["unknown-cluster", anchor],
                    confidence=min(68, 30 + (len(evidence) * 8)),
                    layer_breakdown={"unknown_cluster": len(evidence)},
                    evidence=evidence,
                    is_unknown=True,
                )
            )
        return results

    def _looks_security_related(self, normalized_name: str) -> bool:
        tokens = set(token for token in normalized_name.replace("/", " ").replace("\\", " ").split() if token)
        if any(keyword in normalized_name for keyword in SECURITY_KEYWORDS):
            return True
        return bool(tokens & SECURITY_KEYWORDS)

    def _cluster_anchor(self, normalized_name: str) -> Optional[str]:
        tokens = [token for token in normalize_text(normalized_name).replace("/", " ").replace("\\", " ").replace("-", " ").split() if token]
        filtered = [token for token in tokens if len(token) > 3 and token not in GENERIC_CLUSTER_STOPWORDS]
        return filtered[0] if filtered else None
