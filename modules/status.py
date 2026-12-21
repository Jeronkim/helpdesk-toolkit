"""How results are classified and counted. No window code, so it can be tested."""

# Warnings with these beginnings mean "could not run", not "found a problem".
NOT_PROBLEMS = ("No limit", "Could not", "PowerShell query failed",
                "The internet ping could not", "Some readings")


def check_status(key, value):
    """Status of one result line, or None if it is only information."""
    value = str(value)
    if "UNAVAILABLE" in value:
        return "Unavailable"
    if "FAIL" in value:
        return "Failed"
    if value == "PASS" or value.startswith("Success") or key.startswith("DNS lookup"):
        return "Passed"
    return None


def findings(name, section):
    """Warnings that count as problems found."""
    if name == "internet_problem":  # its text only explains the checks
        return []
    return [w for w in section["warnings"]
            if not w.startswith(NOT_PROBLEMS) and "confirmed diagnosis" not in w]


def count_checks(section):
    """Count the individual checks in one module."""
    counts = {"Passed": 0, "Failed": 0, "Unavailable": 0}
    for key, value in section["results"].items():
        state = check_status(key, value)
        if state:
            counts[state] += 1
    if not section["results"]:
        counts["Unavailable"] = 1
    return counts


def module_status(name, section):
    """One label for a whole module. The worst result wins."""
    if section is None:
        return "Not run"
    counts = count_checks(section)
    if counts["Failed"]:
        return "Failed"
    if findings(name, section):
        return "Warning"
    if counts["Unavailable"]:
        return "Unavailable"
    return "Passed" if counts["Passed"] else "Collected"
