"""Automated tests. They use made-up data, so no network is needed."""
import unittest
from unittest.mock import patch

from modules import powershell, report_generator as report
from modules import troubleshooting as troubleshooter
from modules import status


class ToolkitTests(unittest.TestCase):
    def test_report_hides_local_ip_but_keeps_public_test_ip(self):
        text = report.hide_ips("192.168.1.5 and 8.8.8.8")
        self.assertEqual(text, "[hidden IP] and 8.8.8.8")

    def test_report_hides_username(self):
        cleaned = report.clean_results({"Logged-in user": "juan"})
        self.assertEqual(cleaned["Logged-in user"], "[hidden]")

    def test_missing_powershell_gives_no_data(self):
        with patch("modules.powershell.subprocess.run", side_effect=OSError):
            self.assertEqual(powershell.run_powershell("anything"), {})

    def test_wrong_output_is_rejected(self):
        with patch("modules.powershell.subprocess.run") as run:
            run.return_value.stdout = '{"count": "many"}'
            self.assertEqual(powershell.run_powershell("x", {"count": int}), {})

    def test_unreadable_data_is_unavailable_not_failed(self):
        with patch("modules.troubleshooting.run_powershell", return_value={}), \
             patch("modules.troubleshooting.ping", return_value=(None, "")), \
             patch("modules.troubleshooting.socket.getaddrinfo"):
            results, _ = troubleshooter.troubleshoot_internet()
        self.assertEqual(results["1. Network adapter connected"], "UNAVAILABLE")
        self.assertEqual(results["4. Public IP replies"], "UNAVAILABLE")

    def test_only_real_checks_are_counted(self):
        section = {"results": {"CPU": "Ryzen", "Gateway ping": "Success, 0 ms",
                               "Internet ping": "FAILED (no reply)"}, "warnings": []}
        self.assertEqual(status.count_checks(section),
                         {"Passed": 1, "Failed": 1, "Unavailable": 0})

    def test_information_only_module_is_not_called_passed(self):
        section = {"results": {"CPU": "Ryzen"}, "warnings": []}
        self.assertEqual(status.module_status("system", section), "Collected")

    def test_txt_and_json_hold_the_same_results(self):
        sections = {"network": {"checked_at": "2026-01-01T10:00:00", "warnings": [],
                    "results": {"Gateway ping 10.0.0.1": "Success, 1 ms",
                                "Gateway ping 10.0.0.2": "FAILED (no reply)"}}}
        data = report.build_report(sections, True)
        text = report.to_text(data)
        self.assertEqual(len(data["sections"]["network"]["results"]), 2)
        for key, value in data["sections"]["network"]["results"].items():
            self.assertIn(f"{key}: {value}", text)
        self.assertIn("2026-01-01T10:00:00", text)


if __name__ == "__main__":
    unittest.main()
