"""Module 3: how busy the computer is right now."""
from .powershell import run_powershell

SCRIPT = """
$os = Get-CimInstance Win32_OperatingSystem
$all = @(Get-Process)
@{
    cpu = (Get-CimInstance Win32_Processor | Measure-Object LoadPercentage -Average).Average
    ram_total_kb = $os.TotalVisibleMemorySize
    ram_free_kb = $os.FreePhysicalMemory
    disk_idle = $(try { (Get-CimInstance Win32_PerfFormattedData_PerfDisk_PhysicalDisk -Filter "Name='_Total'").PercentIdleTime } catch {})
    drives = @(Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" |
        Select-Object DeviceID, Size, FreeSpace)
    count = $all.Count
    top = @($all | Sort-Object WorkingSet64 -Descending | Select-Object -First 15 |
        ForEach-Object { @{ name = $_.ProcessName; id = $_.Id; bytes = $_.WorkingSet64 } })
} | ConvertTo-Json -Depth 3
"""


def get_hardware_info():
    """Return (info, warnings)."""
    data = run_powershell(SCRIPT, {"ram_total_kb": int, "ram_free_kb": int,
                                   "drives": list, "count": int, "top": list})
    if not data or data["ram_total_kb"] <= 0:
        return {}, ["Could not read hardware data from Windows."]
    info, warnings = {}, []

    cpu = data.get("cpu")
    if not isinstance(cpu, (int, float)):
        cpu = None
    info["CPU utilization"] = f"{cpu:.0f}%" if cpu is not None else "UNAVAILABLE"
    if cpu is not None and cpu > 85:
        warnings.append("High CPU use. Run the check again to see if it stays high.")

    total, free = data["ram_total_kb"], data["ram_free_kb"]
    used = (total - free) / total * 100
    info["RAM utilization"] = f"{used:.0f}% of {total / 1024 ** 2:.1f} GB"
    if used > 85:
        warnings.append("High RAM use. Check the largest processes below.")

    if not isinstance(data.get("disk_idle"), int):
        info["Disk activity (all disks)"] = "UNAVAILABLE"
    else:
        active = max(0, 100 - data["disk_idle"])
        info["Disk activity (all disks)"] = f"{active}%"
        if active > 90:
            warnings.append("Disk is very busy. This can make the PC feel slow.")

    for drive in data["drives"]:
        size, space = drive["Size"], drive["FreeSpace"]
        if not size or space is None:
            continue
        name = drive["DeviceID"]
        info[f"Drive {name} space used"] = f"{(size - space) / size * 100:.0f}%"
        info[f"Drive {name} available"] = f"{space / 1024 ** 3:.1f} GB"
        if space / size < 0.10:
            warnings.append(f"Drive {name} has less than 10% free space.")

    info["Running processes"] = str(data["count"])
    info["--- Top 15 by memory ---"] = ""
    for process in data["top"]:
        label = f"{process['name']} (PID {process['id']})"
        info[label] = f"{process['bytes'] / 1024 ** 2:.0f} MB"
    return info, warnings
