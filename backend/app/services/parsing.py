from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import PurePath
from typing import Any, Optional

from app.models.schemas import SnapshotCounts, SnapshotSummary


WINDOWS_HINTS = ("tasklist", "driverquery", "service_name:", "windefend", ".exe")
LINUX_HINTS = ("systemctl", "dpkg -l", "rpm -qa", "/usr/", "root      ", ".service")
MACOS_HINTS = ("launchctl", "brew list", "/applications/", "darwin")


@dataclass
class Artifact:
    name: str
    raw: str

    @property
    def normalized(self) -> str:
        return normalize_text(self.name)


@dataclass
class ParsedSnapshot:
    os_type: str
    source_kind: str
    source_name: str
    raw_content: str
    processes: list[Artifact] = field(default_factory=list)
    services: list[Artifact] = field(default_factory=list)
    installed_names: list[Artifact] = field(default_factory=list)
    drivers: list[Artifact] = field(default_factory=list)
    paths: list[Artifact] = field(default_factory=list)

    def summary(self) -> SnapshotSummary:
        return SnapshotSummary(
            os_type=self.os_type,
            source_kind=self.source_kind,
            source_name=self.source_name,
            counts=SnapshotCounts(
                processes=len(self.processes),
                services=len(self.services),
                installed_names=len(self.installed_names),
                drivers=len(self.drivers),
                paths=len(self.paths),
            ),
        )


def normalize_text(value: str) -> str:
    value = value.strip().lower()
    value = value.replace("\\", "/")
    value = re.sub(r"\s+", " ", value)
    return value


def extract_command_name(command_line: str) -> str:
    command_line = command_line.strip()
    if not command_line:
        return ""
    first_token = command_line.split()[0].strip('"').strip("'")
    return PurePath(first_token).name


def parse_snapshot_content(content: str, filename: Optional[str] = None) -> ParsedSnapshot:
    stripped = content.strip()
    source_name = filename or "pasted-input"
    if not stripped:
        raise ValueError("输入内容为空，无法识别。")

    try:
        payload = json.loads(stripped)
    except json.JSONDecodeError:
        return parse_raw_snapshot(stripped, source_name)

    if not isinstance(payload, dict):
        return parse_raw_snapshot(stripped, source_name)

    return parse_json_snapshot(payload, stripped, source_name)


def parse_json_snapshot(payload: dict[str, Any], raw_content: str, source_name: str) -> ParsedSnapshot:
    os_type = infer_os_type_from_payload(payload, raw_content, source_name)
    snapshot = ParsedSnapshot(os_type=os_type, source_kind="json", source_name=source_name, raw_content=raw_content)

    for item in normalize_artifacts(payload.get("processes") or payload.get("process_list"), ("name", "image", "process_name", "command", "exe")):
        snapshot.processes.append(item)

    for item in normalize_artifacts(payload.get("services") or payload.get("service_list"), ("name", "service_name", "display_name", "unit")):
        snapshot.services.append(item)

    installed_payload = (
        payload.get("installed_programs")
        or payload.get("installed_names")
        or payload.get("installed_packages")
        or payload.get("packages")
    )
    for item in normalize_artifacts(installed_payload, ("name", "display_name", "package", "package_name")):
        snapshot.installed_names.append(item)

    for item in normalize_artifacts(payload.get("drivers"), ("name", "module_name", "driver_name")):
        snapshot.drivers.append(item)

    for item in normalize_artifacts(payload.get("paths"), ("value", "path", "name")):
        snapshot.paths.append(item)

    sections = {
        "processes_raw": "processes",
        "services_raw": "services",
        "installed_raw": "installed_names",
        "drivers_raw": "drivers",
        "paths_raw": "paths",
    }
    for key, section in sections.items():
        raw_section = payload.get(key)
        if isinstance(raw_section, str) and raw_section.strip():
            merge_parsed_section(snapshot, parse_raw_snapshot(raw_section, source_name), section)

    return deduplicate_snapshot(snapshot)


def parse_raw_snapshot(content: str, source_name: str) -> ParsedSnapshot:
    os_type = infer_os_type_from_text(content, source_name)
    snapshot = ParsedSnapshot(os_type=os_type, source_kind="raw_text", source_name=source_name, raw_content=content)
    lines = [line.rstrip() for line in content.splitlines() if line.strip()]

    for line in lines:
        parse_windows_process(snapshot.processes, line)
        parse_linux_or_macos_process(snapshot.processes, line)
        parse_loose_process_name(snapshot.processes, line)
        parse_windows_service(snapshot.services, line)
        parse_systemd_service(snapshot.services, line)
        parse_loose_service_name(snapshot.services, line)
        parse_windows_installed(snapshot.installed_names, line)
        parse_linux_packages(snapshot.installed_names, line)
        parse_windows_driver(snapshot.drivers, line)
        parse_loose_driver_name(snapshot.drivers, line)
        parse_paths(snapshot.paths, line)

    return deduplicate_snapshot(snapshot)


def normalize_artifacts(items: Any, candidate_keys: tuple[str, ...]) -> list[Artifact]:
    if not items:
        return []
    normalized: list[Artifact] = []
    if isinstance(items, str):
        return [Artifact(name=items.strip(), raw=items.strip())] if items.strip() else []
    if not isinstance(items, list):
        return normalized

    for item in items:
        if isinstance(item, str):
            value = item.strip()
        elif isinstance(item, dict):
            value = ""
            for key in candidate_keys:
                if item.get(key):
                    value = str(item[key]).strip()
                    break
            if not value and item:
                value = str(next(iter(item.values()))).strip()
        else:
            value = str(item).strip()
        if value:
            normalized.append(Artifact(name=value, raw=value))
    return normalized


def merge_parsed_section(snapshot: ParsedSnapshot, raw_snapshot: ParsedSnapshot, section: str) -> None:
    section_items = getattr(raw_snapshot, section)
    target_items = getattr(snapshot, section)
    target_items.extend(section_items)


def deduplicate_snapshot(snapshot: ParsedSnapshot) -> ParsedSnapshot:
    for section in ("processes", "services", "installed_names", "drivers", "paths"):
        seen: set[str] = set()
        deduped: list[Artifact] = []
        for item in getattr(snapshot, section):
            marker = item.normalized
            if marker and marker not in seen:
                deduped.append(item)
                seen.add(marker)
        setattr(snapshot, section, deduped)
    return snapshot


def infer_os_type_from_payload(payload: dict[str, Any], raw_content: str, source_name: str) -> str:
    for key in ("os_type", "platform", "os", "system"):
        value = payload.get(key)
        if isinstance(value, str):
            lowered = value.lower()
            if "windows" in lowered:
                return "windows"
            if "linux" in lowered:
                return "linux"
            if "mac" in lowered or "darwin" in lowered:
                return "macos"
    return infer_os_type_from_text(raw_content, source_name)


def infer_os_type_from_text(content: str, source_name: str) -> str:
    lowered = f"{source_name}\n{content}".lower()
    if any(hint in lowered for hint in WINDOWS_HINTS):
        return "windows"
    if any(hint in lowered for hint in LINUX_HINTS):
        return "linux"
    if any(hint in lowered for hint in MACOS_HINTS):
        return "macos"
    return "unknown"


def parse_windows_process(bucket: list[Artifact], line: str) -> None:
    match = re.match(r"^\s*([A-Za-z0-9_.-]+\.exe)\s+\d+\s+", line)
    if match:
        bucket.append(Artifact(name=match.group(1), raw=line.strip()))


def parse_linux_or_macos_process(bucket: list[Artifact], line: str) -> None:
    match = re.match(r"^\S+\s+\d+\s+[\d.]+\s+[\d.]+\s+\S+\s+\S+\s+\S+\s+\S+\s+(.+)$", line)
    if match:
        command_name = extract_command_name(match.group(1))
        if command_name and command_name.lower() not in {"command", "cmd"}:
            bucket.append(Artifact(name=command_name, raw=line.strip()))


def parse_loose_process_name(bucket: list[Artifact], line: str) -> None:
    stripped = line.strip()
    if re.match(r"^[A-Za-z0-9_.-]+\.(exe|bin|app)$", stripped, re.IGNORECASE):
        bucket.append(Artifact(name=stripped, raw=stripped))


def parse_windows_service(bucket: list[Artifact], line: str) -> None:
    named = re.search(r"SERVICE_NAME:\s*([A-Za-z0-9_.-]+)", line, re.IGNORECASE)
    if named:
        bucket.append(Artifact(name=named.group(1), raw=line.strip()))
        return

    table_match = re.match(r"^\s*(Running|Stopped|Paused)\s+([A-Za-z0-9_.-]+)\s+.+$", line)
    if table_match:
        bucket.append(Artifact(name=table_match.group(2), raw=line.strip()))


def parse_systemd_service(bucket: list[Artifact], line: str) -> None:
    match = re.match(r"^\s*([A-Za-z0-9_.@-]+\.service)\s+\S+\s+\S+\s+\S+\s+.+$", line)
    if match:
        bucket.append(Artifact(name=match.group(1), raw=line.strip()))


def parse_loose_service_name(bucket: list[Artifact], line: str) -> None:
    stripped = line.strip()
    if re.match(r"^[A-Za-z0-9_.@-]+\.service$", stripped, re.IGNORECASE):
        bucket.append(Artifact(name=stripped, raw=stripped))
        return
    if re.match(r"^[A-Za-z][A-Za-z0-9_. -]{2,}(Service|Agent)$", stripped, re.IGNORECASE):
        bucket.append(Artifact(name=stripped, raw=stripped))


def parse_windows_installed(bucket: list[Artifact], line: str) -> None:
    reg_match = re.search(r"DisplayName(?:\"|\s+REG_SZ)?\s*[=:]\s*(.+)$", line, re.IGNORECASE)
    if reg_match:
        bucket.append(Artifact(name=reg_match.group(1).strip().strip('"'), raw=line.strip()))
        return

    if re.match(r"^\s*-{3,}\s*$", line):
        return

    winget_match = re.match(r"^\s*([A-Za-z0-9][A-Za-z0-9 .()_\-+/]{3,})\s{2,}\S+\s+\S+.*$", line)
    if winget_match and not winget_match.group(1).lower().startswith(("name", "module")):
        bucket.append(Artifact(name=winget_match.group(1).strip(), raw=line.strip()))


def parse_linux_packages(bucket: list[Artifact], line: str) -> None:
    dpkg_match = re.match(r"^ii\s+([A-Za-z0-9.+:_-]+)\s+\S+\s+\S+\s+(.+)$", line)
    if dpkg_match:
        bucket.append(Artifact(name=dpkg_match.group(1), raw=line.strip()))
        bucket.append(Artifact(name=dpkg_match.group(2), raw=line.strip()))
        return

    rpm_match = re.match(r"^([A-Za-z0-9_.+-]+)-\d[\w.:-]*\.[A-Za-z0-9_]+$", line)
    if rpm_match:
        bucket.append(Artifact(name=line.strip(), raw=line.strip()))
        return

    brew_match = re.match(r"^([A-Za-z0-9@+._-]+)$", line.strip())
    if brew_match and len(line.strip()) > 3:
        bucket.append(Artifact(name=line.strip(), raw=line.strip()))


def parse_windows_driver(bucket: list[Artifact], line: str) -> None:
    driverquery_match = re.match(r"^\s*([A-Za-z0-9_.-]+)\s+.+\s+(Kernel|File System|Adapter|Recognizer)\s+.+$", line)
    if driverquery_match:
        bucket.append(Artifact(name=driverquery_match.group(1), raw=line.strip()))
        return

    sys_match = re.search(r"([A-Za-z0-9_.-]+\.sys)\b", line, re.IGNORECASE)
    if sys_match:
        bucket.append(Artifact(name=sys_match.group(1), raw=line.strip()))


def parse_loose_driver_name(bucket: list[Artifact], line: str) -> None:
    stripped = line.strip()
    if re.match(r"^[A-Za-z0-9_.-]+\.sys$", stripped, re.IGNORECASE):
        bucket.append(Artifact(name=stripped, raw=stripped))


def parse_paths(bucket: list[Artifact], line: str) -> None:
    if "/" in line or "\\" in line:
        parts = re.findall(r"([A-Za-z]:\\[^\s]+|/[^\s]+)", line)
        for part in parts:
            bucket.append(Artifact(name=part, raw=line.strip()))
