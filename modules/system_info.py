"""Module 1: collects system information. No GUI code lives here."""
import getpass
import os
import platform
import shutil
import socket

from .powershell import run_powershell

# PowerShell asks Windows for details and returns them as JSON text.
PS_SCRIPT = """
$os  = Get-CimInstance Win32_OperatingSystem
$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
$pc  = Get-CimInstance Win32_ComputerSystem
@{
    os_name    = $os.Caption
    os_version = $os.Version
    cpu        = $cpu.Name
    ram_bytes  = $pc.TotalPhysicalMemory
} | ConvertTo-Json
"""


def to_gb(number_of_bytes):
    return round(number_of_bytes / 1024 ** 3, 1)


def get_system_info():
    """Return (info, warnings)."""
    windows = run_powershell(PS_SCRIPT, {"ram_bytes": int})
    drive = os.environ.get("SystemDrive", "C:") + "\\" if os.name == "nt" else "/"
    disk = shutil.disk_usage(drive)
    ram = windows.get("ram_bytes")

    info = {
        "Hostname": socket.gethostname(),
        "Operating system": windows.get("os_name") or platform.system(),
        "OS version": windows.get("os_version") or platform.version(),
        "CPU": (windows.get("cpu") or platform.processor() or "Unknown").strip(),
        "Usable RAM": f"{to_gb(ram)} GB" if ram else "UNAVAILABLE",
        "Disk (system drive)": f"{to_gb(disk.free)} GB free of {to_gb(disk.total)} GB",
        "Architecture": platform.machine(),
        "Logged-in user": getpass.getuser(),
    }

    warnings = []
    if disk.free / disk.total < 0.10:
        warnings.append("Low disk space: less than 10% free.")
    if ram and to_gb(ram) < 7:
        warnings.append("Low RAM: under about 8 GB may cause slowness.")
    if not windows:
        warnings.append("PowerShell query failed: some details are limited.")
    return info, warnings
