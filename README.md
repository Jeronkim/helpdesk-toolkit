# IT Helpdesk Troubleshooting Toolkit

A Windows desktop tool that helps an IT support technician run basic computer and network checks.
Built as an internship portfolio project with AI-assisted development.

![Dashboard](screenshots/dashboard.png)

## Features
- **System information:** hostname, Windows version, CPU, RAM, disk, architecture, user
- **Network diagnostics:** IP settings, adapters, gateway, internet and DNS tests
- **Hardware resources:** CPU, RAM and disk use, top processes by memory
- **Troubleshooting:** rule-based suggestions for "No Internet?" and "Slow PC?"
- **Reports:** TXT or JSON, with personal details hidden by default

## Installation
1. Use a Windows PC with PowerShell.
2. Install Python 3 from python.org (keep Tkinter selected and add Python to PATH).
3. Download this repository (Code > Download ZIP) and extract it, or clone it with Git.
4. Open a terminal in the project folder and run `python main.py`.

No third-party packages are needed.

## Usage
1. Click **Run Diagnostics** on the Dashboard.
2. Open a module on the left for details.
3. Run **No Internet?** or **Slow PC?** if needed.
4. Click **Export Report**.

## Project structure
| Path | Purpose |
|---|---|
| main.py | Entry point |
| ui/dashboard.py | Window and navigation |
| modules/system_info.py | System information |
| modules/network_diagnostics.py | Network tests |
| modules/hardware_diagnostics.py | Hardware resources |
| modules/troubleshooting.py | Troubleshooting rules |
| modules/report_generator.py | Report export |
| modules/powershell.py | Shared PowerShell runner and output checks |
| tests/ | Automated tests |
| reports/ | Saved reports (created by the app, not uploaded) |
| screenshots/ | Images for this README |

## Testing
Run the automated tests with `python -m unittest -v`.

Manual tests on Windows 11 Pro:
- Connected: internet troubleshooting checks passed.
- Ethernet unplugged: the failure was detected and a cable or adapter cause suggested.
- TXT and JSON reports exported with personal details hidden.

## Safety and privacy
The toolkit does not change system or network settings and does not collect passwords.
Internet tests contact 8.8.8.8 and look up example.com.
Check any report before sharing it.

## Limitations
- Results are a snapshot, not continuous monitoring or a confirmed diagnosis.
- Warning limits are simple rules of thumb.
- A blocked ping can look like a connection failure.
- A cached DNS answer can make DNS appear to work.
- Network tests use IPv4 only.
- Windows only.

## What I learned
To be written.
