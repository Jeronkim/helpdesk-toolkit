"""Module 5: turn the check results into a TXT or JSON report."""
import ipaddress
import json
import re
from datetime import datetime

PRIVATE_FIELDS = ("Hostname", "Logged-in user")
KEEP_IPS = ("8.8.8.8",)  # our public test address, not personal
NOTE = "Recommendations are possible explanations, not a confirmed diagnosis."


def hide_ips(text):
    def replace(match):
        found = match.group().rstrip(".")
        try:
            ipaddress.ip_address(found.split("%")[0])
        except ValueError:
            return match.group()
        if found in KEEP_IPS or found.startswith("255."):
            return match.group()
        return "[hidden IP]" + match.group()[len(found):]
    return re.sub(r"[0-9A-Fa-f:.]{3,}(%\d+)?", replace, text)


def clean_results(results):
    """Remove names, IP addresses and the process list."""
    cleaned = {}
    for key, value in results.items():
        if key.startswith("--- Top"):
            break  # the process list comes last, so stop here
        new_key, number = hide_ips(key), 2
        while new_key in cleaned:  # two hidden IPs must not overwrite each other
            new_key, number = f"{hide_ips(key)} ({number})", number + 1
        cleaned[new_key] = "[hidden]" if key in PRIVATE_FIELDS else hide_ips(value)
    return cleaned


def build_report(sections, hide_private):
    report = {"report_created": datetime.now().isoformat(timespec="seconds"),
              "personal_details_hidden": hide_private,
              "sections": {}, "failed_checks": [], "unavailable_checks": [],
              "recommendations": [], "note": NOTE}
    for name, section in sections.items():
        results, warnings = section["results"], section["warnings"]
        if hide_private:
            results = clean_results(results)
            # Error text can contain file paths, which include the username.
            warnings = ["Check failed to run (details hidden)" if w.startswith("Check failed to run")
                        else hide_ips(w) for w in warnings]
        report["sections"][name] = {"checked_at": section["checked_at"], "results": results}
        report["failed_checks"] += [f"{key}: {value}" for key, value in results.items()
                                    if "FAIL" in str(value)]
        report["unavailable_checks"] += [f"{key}: {value}" for key, value in results.items()
                                         if "UNAVAILABLE" in str(value)]
        if not results:
            report["unavailable_checks"].append(f"{name}: no results could be collected")
        for warning in warnings:
            if warning not in report["recommendations"] and "confirmed diagnosis" not in warning:
                report["recommendations"].append(warning)
    return report


def to_text(report):
    lines = ["IT HELPDESK DIAGNOSTIC REPORT", f"Created: {report['report_created']}",
             f"Personal details hidden: {'Yes' if report['personal_details_hidden'] else 'No'}"]
    for name, section in report["sections"].items():
        lines += ["", f"== {name.replace('_', ' ').upper()} (checked {section['checked_at']}) =="]
        lines += [f"{key}: {value}" for key, value in section["results"].items()]
    for title, key in (("FAILED CHECKS", "failed_checks"),
                       ("UNAVAILABLE CHECKS (not proof of a fault)", "unavailable_checks"),
                       ("POSSIBLE EXPLANATIONS AND RECOMMENDATIONS", "recommendations")):
        lines += ["", f"== {title} =="] + [f"- {item}" for item in report[key] or ["None recorded"]]
    return "\n".join(lines + ["", report["note"]])


def save_report(report, path):
    is_json = str(path).lower().endswith(".json")
    content = json.dumps(report, indent=4) if is_json else to_text(report)
    with open(path, "w", encoding="utf-8") as file:
        file.write(content)
