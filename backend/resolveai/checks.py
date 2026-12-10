"""Local-only, user-initiated checks. Scripts and network destinations are fixed."""
import os
from pathlib import Path
import shutil
import subprocess

import httpx

PS = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
MS = "https://learn.microsoft.com/en-us/"
CHECKS = {
    "audio": ("Sound output", "Active playback endpoints and the Windows default for media.", MS + "windows/win32/coreaudio/mmdevice-api",
              "Open Settings > System > Sound and compare the selected output with the device you want to hear. Select that device and use its Test button."),
    "tools": ("Developer tools", "Executable paths found on this app's PATH.", "https://docs.python.org/3/library/shutil.html#shutil.which",
              "If a tool is missing, check its installation and PATH, then reopen ResolveAI."),
    "python": ("Python package", "The chosen interpreter and whether its environment contains the import name.", "https://docs.python.org/3/library/importlib.html#importlib.util.find_spec",
               "Select this interpreter in your IDE or install the missing package in the intended environment."),
    "network": ("OpenRouter connection", "DNS, TCP port 443 and the public HTTPS model catalog.", "https://openrouter.ai/docs/api-reference/overview",
                "Start with the first failed stage. A successful public catalog request leaves account access and model availability to check."),
    "adapters": ("Network adapters", "Windows network adapter names, link status and link speeds.", MS + "powershell/module/netadapter/get-netadapter",
                 "Look for your Wi-Fi or Ethernet adapter. If its status is Disconnected, check the wireless connection or cable. An Up link still needs working internet service."),
    "storage": ("Free disk space", "Used and available space on the Windows system drive.", MS + "windows-server/administration/windows-commands/fsutil-volume",
                "Compare free space with the amount your download or installation requires."),
    "memory": ("Available memory", "Windows total and currently available physical memory.", MS + "windows/win32/cimwin32prov/win32-operatingsystem",
               "If little memory is available during the slowdown, open Task Manager and sort Processes by Memory."),
    "battery": ("Battery status", "Charge percentage and status reported by Windows.", MS + "windows/win32/cimwin32prov/win32-battery",
                "Connect the charger and recheck. A desktop or unsupported battery may report no reading."),
    "display": ("Graphics driver", "Adapters and driver versions reported by Windows.", MS + "windows/win32/cimwin32prov/win32-videocontroller",
                "Compare the reported adapter and driver with the requirements of the application that fails."),
    "printer": ("Printer queue", "Print spooler service state and printer queue status.", MS + "powershell/module/printmanagement/get-printer",
                "If the spooler is running, open the affected printer queue and check for a paused or failed job."),
}
SCRIPTS = {
    "adapters": "Get-NetAdapter | Select-Object Name,Status,LinkSpeed | Format-Table -AutoSize | Out-String",
    "tools": """foreach ($tool in 'git','java','gcc','g++','node','python','py') {
 $cmd = Get-Command $tool -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
 if (!$cmd) { "${tool}: Missing from PATH"; continue }
 $version = (Get-Item -LiteralPath $cmd.Source).VersionInfo.ProductVersion
 if (!$version) { $version = 'no file version reported' }
 "${tool}: $($cmd.Source) | $version"
}""",
    "audio": r"""
$null = [Windows.Media.Devices.MediaDevice,Windows.Media.Devices,ContentType=WindowsRuntime]
$id = [Windows.Media.Devices.MediaDevice]::GetDefaultAudioRenderId(0)
$root = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio\Render'
$active = 0
foreach ($device in Get-ChildItem -LiteralPath $root) {
  if ((Get-ItemProperty -LiteralPath $device.PSPath).DeviceState -ne 1) { continue }
  $active++
  $props = Get-ItemProperty -LiteralPath ($device.PSPath + '\Properties')
  $name = $props.'{a45c254e-df1c-4efd-8020-67d146a850e0},14'
  if (!$name) { $name = $props.'{a45c254e-df1c-4efd-8020-67d146a850e0},2' }
  if (!$name) { $name = $device.PSChildName }
  $driver = $props.'{b3f8fa53-0004-438e-9003-51a46e139bfc},6'
  if ($driver) { $name = "$name ($driver)" }
  $role = if ($id -and $id.IndexOf($device.PSChildName,[StringComparison]::OrdinalIgnoreCase) -ge 0) { 'Default media output' } else { 'Active playback endpoint' }
  "$role | $name"
}
if (!$active) { 'Windows returned no active playback endpoints.' }
if (!$id) { 'Windows returned no default media output.' }
""",
    "display": r"""$class = 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
(Get-Item -LiteralPath $class).GetSubKeyNames() | Where-Object { $_ -match '^\d{4}$' } | ForEach-Object {
 $p = Get-ItemProperty -LiteralPath (Join-Path $class $_)
 if ($p.DriverDesc) { "$($p.DriverDesc) | Installed driver $($p.DriverVersion)" }
}""",
    "printer": "$s=Get-Service Spooler -ErrorAction SilentlyContinue; if (!$s) { 'Print spooler unavailable to this process.'; return }; $s | Select-Object Name,Status | Out-String; Get-Printer | Select-Object Name,PrinterStatus | Format-Table -AutoSize | Out-String",
}

def execute(argv):
    try:
        result = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8",
                                errors="replace", timeout=15, creationflags=subprocess.CREATE_NO_WINDOW)
    except subprocess.TimeoutExpired as exc:
        raise ValueError("The check timed out after 15 seconds.") from exc
    if result.returncode:
        raise ValueError((result.stderr.strip() or "Windows could not complete the check.")[:900])
    return result.stdout.strip()[:5000] or "Windows returned no readings."

def measure(kind, body):
    if kind in SCRIPTS:
        return execute([str(PS), "-NoProfile", "-NonInteractive", "-Command",
                        "$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[Text.UTF8Encoding]::new(); " + SCRIPTS[kind]])
    if kind == "memory":
        import ctypes
        class Memory(ctypes.Structure):
            _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32),
                        ("total", ctypes.c_uint64), ("available", ctypes.c_uint64),
                        ("other", ctypes.c_uint64 * 5)]
        mem = Memory()
        mem.length = ctypes.sizeof(mem)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)):
            raise ctypes.WinError()
        return f"Available: {mem.available / 2**30:.1f} GiB of {mem.total / 2**30:.1f} GiB"
    if kind == "battery":
        import ctypes
        class Power(ctypes.Structure):
            _fields_ = [("ac",ctypes.c_ubyte),("flags",ctypes.c_ubyte),("percent",ctypes.c_ubyte),
                        ("saving",ctypes.c_ubyte),("life",ctypes.c_uint32),("full",ctypes.c_uint32)]
        power = Power()
        if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(power)):
            raise ctypes.WinError()
        if power.flags == 128:
            return "Windows reports no system battery."
        charge = f"{power.percent}%" if power.percent <= 100 else "unknown"
        supply = {0:"battery",1:"AC power"}.get(power.ac,"unknown")
        return f"Charge: {charge} | Power source: {supply}"
    if kind == "storage":
        root = os.environ.get("SystemDrive", "C:") + "\\"
        usage = shutil.disk_usage(root)
        return f"{root}  Free: {usage.free / 2**30:.1f} GiB   Used: {usage.used / 2**30:.1f} GiB   Total: {usage.total / 2**30:.1f} GiB"
    if kind == "network":
        import socket
        lines = []
        host = "openrouter.ai"
        try:
            socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
            lines.append("DNS: resolved openrouter.ai")
            with socket.create_connection((host, 443), timeout=5):
                lines.append("TCP: connected to port 443")
            response = httpx.get("https://openrouter.ai/api/v1/models", timeout=6)
            lines.append(f"HTTPS: HTTP {response.status_code} from public catalog")
        except (OSError, httpx.RequestError) as exc:
            stage = ("DNS", "TCP", "HTTPS")[len(lines)]
            lines.append(f"{stage}: {str(exc)[:280]}")
        return "\n".join(lines)
    if kind == "python":
        import re
        path = Path(str(body.get("interpreter", "")).strip().strip('"'))
        module = body.get("module", "")
        if not isinstance(module, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,99}", module):
            raise ValueError("Enter a top-level Python import name, for example numpy.")
        if not path.is_absolute() or path.drive.startswith("\\\\") or path.name.lower() != "python.exe" or not path.is_file():
            raise ValueError("Choose the full local path to your trusted project's python.exe.")
        # -I -S avoids project imports, startup customizations and executable .pth files.
        probe = """import sys,sysconfig,pathlib,importlib.machinery as m
exe=pathlib.Path(sys.executable)
venv=exe.parent.parent
paths=list(sys.path)
if (venv/'pyvenv.cfg').is_file():
 paths.append(str(venv/'Lib'/'site-packages'))
else:
 paths.extend([sysconfig.get_path('purelib'),sysconfig.get_path('platlib')])
found=sys.argv[1] in sys.builtin_module_names or m.PathFinder.find_spec(sys.argv[1],paths) is not None
print(sys.executable,sys.version.split()[0],sep=' | ')
print(sys.argv[1]+(': found' if found else ': not found')+' in inspected standard paths')
"""
        return execute([str(path), "-I", "-S", "-c", probe, module])
    raise ValueError("Unknown check.")
