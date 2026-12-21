"""The window (GUI). Run this file."""
import json
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, ttk

from network_info import get_network_info
from system_info import get_system_info


class HelpdeskApp:
    def __init__(self, root):
        self.root = root
        self.report = {}
        self.result = None
        root.title("IT Helpdesk Toolkit")
        root.geometry("850x550")

        buttons = ttk.Frame(root, padding=10)
        buttons.pack(fill="x")
        self.run_buttons = []
        for label, name, function in (("Run system check", "system", get_system_info),
                                      ("Run network check", "network", get_network_info)):
            button = ttk.Button(buttons, text=label,
                                command=lambda n=name, f=function: self.run_check(n, f))
            button.pack(side="left", padx=(0, 8))
            self.run_buttons.append(button)
        self.save_button = ttk.Button(buttons, text="Save report", command=self.save_report,
                                      state="disabled")
        self.save_button.pack(side="left")

        self.output = tk.Text(root, wrap="word", font=("Consolas", 10), state="disabled")
        self.output.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def show(self, text):
        self.output.config(state="normal")
        self.output.delete("1.0", "end")
        self.output.insert("end", text)
        self.output.config(state="disabled")

    def run_check(self, name, function):
        # Work in a background thread so the window does not freeze.
        for button in self.run_buttons:
            button.config(state="disabled")
        self.save_button.config(state="disabled")
        self.show("Checking...")
        self.result = None
        self.worker = threading.Thread(target=self.collect, args=(function,), daemon=True)
        self.worker.start()
        self.root.after(200, self.check_done, name)

    def collect(self, function):
        try:
            self.result = function()
        except Exception as error:
            self.result = error

    def check_done(self, name):
        if self.worker.is_alive():
            self.root.after(200, self.check_done, name)
            return
        for button in self.run_buttons:
            button.config(state="normal")
        if isinstance(self.result, Exception):
            self.show(f"Check failed: {self.result}")
            if self.report:
                self.save_button.config(state="normal")
            return
        info, warnings = self.result
        self.report["created"] = datetime.now().isoformat(timespec="seconds")
        self.report[name] = {"results": info, "warnings": warnings}
        lines = [f"{key:<28}{value}" for key, value in info.items()]
        lines += ["", "Findings:"] + (warnings or ["No issues found by these checks."])
        self.show("\n".join(lines))
        self.save_button.config(state="normal")

    def save_report(self):
        folder = Path(__file__).parent / "reports"
        path = folder / f"report_{datetime.now():%Y%m%d_%H%M%S}.json"
        try:
            folder.mkdir(exist_ok=True)
            path.write_text(json.dumps(self.report, indent=4), encoding="utf-8")
        except OSError as error:
            messagebox.showerror("Save failed", str(error))
            return
        messagebox.showinfo("Saved", f"Report saved to:\n{path}")


if __name__ == "__main__":
    window = tk.Tk()
    HelpdeskApp(window)
    window.mainloop()
