"""Module 2: network diagnostics."""
import ipaddress
import socket

from .powershell import run_powershell

PUBLIC_IP = "8.8.8.8"      # Google Public DNS
TEST_DOMAIN = "example.com"

CONFIG_SCRIPT = """
@{
    configs = @(Get-CimInstance Win32_NetworkAdapterConfiguration -Filter "IPEnabled=True" |
        Select-Object Description, IPAddress, IPSubnet, DefaultIPGateway, DNSServerSearchOrder)
    adapters = @(try { Get-NetAdapter | ForEach-Object {
        @{ name = $_.Name; status = "$($_.Status)"; description = $_.InterfaceDescription }
    } } catch {})
} | ConvertTo-Json -Depth 4
"""


def ping(address):
    """Up to 3 tries. Return (True, False or None if unavailable; text)."""
    try:
        address = str(ipaddress.ip_address(address))  # rejects anything not an IP
    except ValueError:
        return None, "UNAVAILABLE (invalid address)"
    reply = run_powershell(f"""
$p = New-Object System.Net.NetworkInformation.Ping
foreach ($i in 1..3) {{
    try {{ $r = $p.Send('{address}', 2000) }} catch {{ $r = $null }}
    if ($r.Status -eq 'Success') {{ break }}
}}
@{{ ok = ($r.Status -eq 'Success'); ms = $r.RoundtripTime }} | ConvertTo-Json
""", {"ok": bool, "ms": int})
    if not reply:
        return None, "UNAVAILABLE (test could not run)"
    if not reply["ok"]:
        return False, "FAILED (no reply)"
    return True, f"Success, {reply['ms']} ms"


def get_network_info():
    """Return (info, warnings)."""
    data = run_powershell(CONFIG_SCRIPT, {"configs": list, "adapters": list})
    info, warnings, gateways = {}, [], []
    if not data:
        warnings.append("Could not read the network configuration from Windows.")

    for number, config in enumerate(data.get("configs", []), start=1):
        info[f"Connection {number}"] = config["Description"]
        for address, mask in zip(config["IPAddress"] or [], config["IPSubnet"] or []):
            if ":" in address:  # skip IPv6
                continue
            info[f"  IPv4 address {number}"] = address
            info[f"  Subnet mask {number}"] = mask
            if address.startswith("169.254."):
                warnings.append(f"{address} is self-assigned: the PC likely got no "
                                "address from DHCP. Check cable, Wi-Fi and router.")
        found = [g for g in config["DefaultIPGateway"] or [] if ":" not in g]
        gateways += found
        info[f"  Default gateway {number}"] = ", ".join(found) or "None"
        info[f"  DNS servers {number}"] = ", ".join(config["DNSServerSearchOrder"] or []) or "None"

    for adapter in data.get("adapters", []):
        info[f"Adapter: {adapter['name']}"] = f"{adapter['status']} ({adapter['description']})"

    if not data:
        info["Gateway ping"] = "UNAVAILABLE (configuration not read)"
    elif not gateways:
        info["Gateway ping"] = "Skipped (no gateway found)"
        warnings.append("No default gateway: the PC has no route to other networks.")
    for gateway in dict.fromkeys(gateways):  # removes duplicates
        ok, text = ping(gateway)
        info[f"Gateway ping {gateway}"] = text
        if ok is False:
            warnings.append(f"Gateway {gateway} did not answer. Possible causes: weak Wi-Fi, "
                            "bad cable, wrong IP settings, router problem, or ping blocked.")

    internet_ok, info[f"Internet ping {PUBLIC_IP}"] = ping(PUBLIC_IP)

    try:
        results = socket.getaddrinfo(TEST_DOMAIN, None, socket.AF_INET)
        info[f"DNS lookup {TEST_DOMAIN}"] = results[0][4][0]
        dns_ok = True
    except OSError:
        info[f"DNS lookup {TEST_DOMAIN}"] = "FAILED"
        dns_ok = False

    if internet_ok is None:
        warnings.append("The internet ping could not be run, so it proves nothing.")
    elif not internet_ok and dns_ok:
        warnings.append("Ping failed but DNS worked: ping may be blocked. Try a website.")
    elif not internet_ok:
        warnings.append("Ping and DNS both failed: internet access is likely down.")
    elif not dns_ok:
        warnings.append("Internet ping works but DNS failed: check the DNS servers.")
    return info, warnings
