"""Module 4: rule-based troubleshooting. Suggests causes, never confirms them."""
import socket

from .hardware_diagnostics import get_hardware_info
from .network_diagnostics import CONFIG_SCRIPT, PUBLIC_IP, TEST_DOMAIN, ping
from .powershell import run_powershell

ADAPTER_SCRIPT = """
@{ adapters = @(Get-NetAdapter -Physical |
    ForEach-Object { @{ name = $_.Name; status = "$($_.Status)" } }) } | ConvertTo-Json
"""


def label(result):
    return {True: "PASS", False: "FAIL", None: "UNAVAILABLE"}[result]


def ping_result(address):
    return ping(address)[0]


def troubleshoot_internet():
    """Return (check results, possible explanations)."""
    adapters = run_powershell(ADAPTER_SCRIPT, {"adapters": list}).get("adapters")
    configs = run_powershell(CONFIG_SCRIPT, {"configs": list}).get("configs")

    adapter_ok = None if not adapters else any(a["status"] == "Up" for a in adapters)

    addresses, gateways = [], []
    for config in configs or []:
        addresses += [a for a in config["IPAddress"] or [] if ":" not in a]
        gateways += [g for g in config["DefaultIPGateway"] or [] if ":" not in g]
    ip_ok = None if configs is None else any(
        not a.startswith(("169.254.", "0.")) for a in addresses)

    if configs is None:
        gateway_ok = None
    else:
        replies = [ping_result(g) for g in dict.fromkeys(gateways)]
        gateway_ok = True if True in replies else None if None in replies else False

    internet_ok = ping_result(PUBLIC_IP)
    try:
        socket.getaddrinfo(TEST_DOMAIN, None, socket.AF_INET)
        dns_ok = True
    except OSError:
        dns_ok = False

    info = {
        "1. Network adapter connected": label(adapter_ok),
        "2. Usable IPv4 address": label(ip_ok),
        "3. Default gateway replies": label(gateway_ok),
        "4. Public IP replies": label(internet_ok),
        "5. DNS resolves a name": label(dns_ok),
    }
    if configs is not None and not gateways:
        info["3. Default gateway replies"] = "SKIPPED (no gateway found)"

    causes = []
    if internet_ok and dns_ok:
        causes.append("Basic connectivity works. If one site or app still fails, it may be "
                      "that service, the browser, a proxy or a firewall.")
    elif internet_ok:
        causes.append("Possible DNS problem: check DNS server settings, or restart the router.")
    elif dns_ok and internet_ok is False:
        causes.append("Ping may be blocked (DNS results can also be cached). Try opening a website.")
    elif adapter_ok is False:
        causes.append("Possibly Wi-Fi off, adapter disabled, airplane mode or unplugged cable.")
    elif ip_ok is False:
        causes.append("Possibly DHCP failed or IP settings are wrong. Reconnect or restart the router.")
    elif gateway_ok is False:
        causes.append("Possible local network problem: weak Wi-Fi, cable, router or IP settings.")
    elif gateway_ok:
        causes.append("Possible problem beyond your PC: router's internet link or provider outage.")
    else:
        causes.append("Not enough results to suggest a cause. Check the adapter and cables manually.")
    causes.append("These are possible explanations, not a confirmed diagnosis.")
    return info, causes


def troubleshoot_slow_pc():
    info, findings = get_hardware_info()
    unavailable = any("UNAVAILABLE" in str(value) for value in info.values())
    if unavailable and not findings:
        findings = ["Some readings were unavailable, so not every limit could be checked."]
    elif info and not findings:
        findings = ["No limit was exceeded in this snapshot. Run it again while the PC is slow. "
                    "Startup programs, heat or a failing drive could also be involved."]
    return info, findings + ["These are possible explanations, not a confirmed diagnosis."]
