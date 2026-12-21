"""Shared helper: run a PowerShell script that returns JSON."""
import json
import subprocess


def run_powershell(script, required=None):
    """Return a dictionary, or {} if the data is unavailable.

    required maps each expected key to its type, to validate the output.
    """
    script = "$ErrorActionPreference = 'Stop'\n[Console]::OutputEncoding = [System.Text.Encoding]::UTF8\n" + script
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", script],
            capture_output=True, encoding="utf-8", timeout=30, check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        data = json.loads(result.stdout)
        if not isinstance(data, dict):
            return {}
        for key, kind in (required or {}).items():
            if not isinstance(data.get(key), kind):
                return {}
        return data
    except (OSError, subprocess.SubprocessError, ValueError):
        return {}
