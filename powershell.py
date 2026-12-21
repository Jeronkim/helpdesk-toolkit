"""Shared helper: run a PowerShell script that returns JSON."""
import json
import subprocess


def run_powershell(script):
    """Return a dictionary, or {} if anything fails."""
    script = "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8\n" + script
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", script],
            capture_output=True, encoding="utf-8", timeout=30, check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError):
        return {}
