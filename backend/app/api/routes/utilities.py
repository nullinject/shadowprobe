from __future__ import annotations

from fastapi import APIRouter

from app.models.schemas import AcquisitionCommandItem, AcquisitionCommandsResponse, MessageResponse


WINDOWS_POWERSHELL_COMMAND = r"""$output = @{
  os_type = "windows"
  collected_at = (Get-Date).ToString("s")
  hostname = $env:COMPUTERNAME
  processes = Get-Process | Select-Object ProcessName, Id, Path
  services = Get-Service | Select-Object Name, DisplayName, Status
  installed_programs = @(
    Get-ItemProperty HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\* -ErrorAction SilentlyContinue |
      Where-Object { $_.DisplayName } |
      Select-Object @{Name="name";Expression={$_.DisplayName}}, DisplayVersion, Publisher
  ) + @(
    Get-ItemProperty HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\* -ErrorAction SilentlyContinue |
      Where-Object { $_.DisplayName } |
      Select-Object @{Name="name";Expression={$_.DisplayName}}, DisplayVersion, Publisher
  )
  drivers = driverquery /fo csv | ConvertFrom-Csv | Select-Object @{Name="name";Expression={$_."Module Name"}}, @{Name="display_name";Expression={$_."Display Name"}}, Type, State
} | ConvertTo-Json -Depth 6
$output | Out-File -Encoding utf8 shadowprobe_windows_snapshot.json
Write-Host "Saved to shadowprobe_windows_snapshot.json" """

WINDOWS_CMD_COMMAND = r"""@echo off
setlocal
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$output = @{ ^
    os_type = 'windows'; ^
    collected_at = (Get-Date).ToString('s'); ^
    hostname = $env:COMPUTERNAME; ^
    processes = Get-Process | Select-Object ProcessName, Id, Path; ^
    services = Get-Service | Select-Object Name, DisplayName, Status; ^
    installed_programs = @( ^
      Get-ItemProperty HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\* -ErrorAction SilentlyContinue ^| ^
        Where-Object { $_.DisplayName } ^| ^
        Select-Object @{Name='name';Expression={$_.DisplayName}}, DisplayVersion, Publisher ^
    ) + @( ^
      Get-ItemProperty HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\* -ErrorAction SilentlyContinue ^| ^
        Where-Object { $_.DisplayName } ^| ^
        Select-Object @{Name='name';Expression={$_.DisplayName}}, DisplayVersion, Publisher ^
    ); ^
    drivers = driverquery /fo csv ^| ConvertFrom-Csv ^| Select-Object @{Name='name';Expression={$_.'Module Name'}}, @{Name='display_name';Expression={$_.'Display Name'}}, Type, State ^
  } ^| ConvertTo-Json -Depth 6; ^
  [System.IO.File]::WriteAllText('shadowprobe_windows_snapshot.json', $output, [System.Text.UTF8Encoding]::new($false))"
echo Saved to shadowprobe_windows_snapshot.json
endlocal"""

LINUX_BASH_COMMAND = r"""cat <<'EOF' > /tmp/shadowprobe_collect.sh
#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
import json, os, platform, subprocess

def run(cmd):
    return subprocess.check_output(cmd, shell=True, text=True, stderr=subprocess.DEVNULL).strip()

payload = {
    "os_type": "linux",
    "collected_at": run("date -Iseconds"),
    "hostname": platform.node(),
    "processes": [{"name": line.split(None, 10)[10].split()[0].split('/')[-1], "raw": line}
                  for line in run("ps aux").splitlines()[1:] if len(line.split(None, 10)) >= 11],
    "services_raw": run("systemctl list-units --type=service --all --no-pager || true"),
    "installed_programs": [],
    "drivers": [],
    "paths": []
}
dpkg = run("dpkg -l 2>/dev/null || true")
rpm = run("rpm -qa 2>/dev/null || true")
packages = []
for line in dpkg.splitlines():
    if line.startswith("ii "):
        parts = line.split(None, 4)
        if len(parts) >= 2:
            packages.append({"name": parts[1], "raw": line})
for line in rpm.splitlines():
    if line.strip():
        packages.append({"name": line.strip(), "raw": line})
payload["installed_programs"] = packages
print(json.dumps(payload, ensure_ascii=False, indent=2))
PY
EOF
bash /tmp/shadowprobe_collect.sh > shadowprobe_linux_snapshot.json
echo "Saved to shadowprobe_linux_snapshot.json" """

MACOS_BASH_COMMAND = r"""cat <<'EOF' > /tmp/shadowprobe_macos_collect.sh
#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
import json, platform, subprocess

def run(cmd):
    return subprocess.check_output(cmd, shell=True, text=True, stderr=subprocess.DEVNULL).strip()

payload = {
    "os_type": "macos",
    "collected_at": run("date -Iseconds"),
    "hostname": platform.node(),
    "processes": [{"name": line.split(None, 10)[10].split()[0].split('/')[-1], "raw": line}
                  for line in run("ps aux").splitlines()[1:] if len(line.split(None, 10)) >= 11],
    "services_raw": run("launchctl list || true"),
    "installed_programs": [{"name": line.strip(), "raw": line} for line in run("brew list 2>/dev/null || true").splitlines() if line.strip()],
    "drivers": [],
    "paths": []
}
print(json.dumps(payload, ensure_ascii=False, indent=2))
PY
EOF
bash /tmp/shadowprobe_macos_collect.sh > shadowprobe_macos_snapshot.json
echo "Saved to shadowprobe_macos_snapshot.json" """


router = APIRouter(tags=["utilities"])


@router.get("/health", response_model=MessageResponse)
def health() -> MessageResponse:
    return MessageResponse(message="ok", data={"status": "healthy"})


@router.get("/commands", response_model=AcquisitionCommandsResponse)
def acquisition_commands() -> AcquisitionCommandsResponse:
    return AcquisitionCommandsResponse(
        items=[
            AcquisitionCommandItem(
                id="windows-powershell",
                platform="windows",
                shell="powershell",
                title="Windows PowerShell",
                description="标准 PowerShell 采集脚本，输出 JSON，覆盖进程、服务、安装程序与驱动。",
                command=WINDOWS_POWERSHELL_COMMAND,
            ),
            AcquisitionCommandItem(
                id="windows-cmd",
                platform="windows",
                shell="cmd",
                title="Windows CMD",
                description="适合 cmd.exe 直接执行的批处理版本，内部调用 PowerShell 输出标准 JSON。",
                command=WINDOWS_CMD_COMMAND,
            ),
            AcquisitionCommandItem(
                id="linux-bash",
                platform="linux",
                shell="bash",
                title="Linux Bash",
                description="兼容 systemd、dpkg、rpm 的 Bash 采集脚本，输出标准 JSON。",
                command=LINUX_BASH_COMMAND,
            ),
            AcquisitionCommandItem(
                id="macos-bash",
                platform="macos",
                shell="bash",
                title="macOS Bash",
                description="适用于 macOS 终端的 Bash 采集脚本，采集 ps、launchctl 与 brew 信息。",
                command=MACOS_BASH_COMMAND,
            ),
        ]
    )
