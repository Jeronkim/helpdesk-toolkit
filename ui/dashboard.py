"""The dashboard window (GUI)."""
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from modules.hardware_diagnostics import get_hardware_info
from modules.network_diagnostics import get_network_info
from modules.report_generator import build_report, save_report
from modules.status import check_status, count_checks, findings, module_status
from modules.system_info import get_system_info
from modules.troubleshooting import troubleshoot_internet, troubleshoot_slow_pc

BG, PANEL, TEXT, MUTED, ACCENT = "#1e1f22", "#2b2d31", "#e8e8e8", "#9a9da3", "#2563eb"
COLORS = {"Passed": "#4ade80", "Failed": "#f87171", "Warning": "#fbbf24",
          "Unavailable": "#c4b5fd",
          "Collected": "#93c5fd", "Not run": MUTED}
FONT = "Segoe UI"

CORE = ("system", "network", "hardware")  # what the dashboard runs
MODULES = {
    "system": ("System Information", get_system_info),
    "network": ("Network Diagnostics", get_network_info),
    "hardware": ("Hardware Resources", get_hardware_info),
    "internet_problem": ("No Internet?", troubleshoot_internet),
    "slow_pc_problem": ("Slow PC?", troubleshoot_slow_pc),
}


class HelpdeskApp:
    def __init__(self, root):
        self.root = root
        self.report = {}
        self.page = "dashboard"
        self.worker = None
        self.last_run = ()  # modules collected by the latest run
        root.title("IT Helpdesk Toolkit")
        root.geometry("1000x650")
        root.minsize(850, 500)
        root.configure(bg=BG)

        sidebar = tk.Frame(root, bg=PANEL, width=210)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        tk.Label(sidebar, text="IT Helpdesk\nToolkit", bg=PANEL, fg=TEXT, justify="left",
                 font=(FONT, 15, "bold")).pack(anchor="w", padx=16, pady=20)
        self.nav = {}
        pages = [("dashboard", "Dashboard")] + [(n, m[0]) for n, m in MODULES.items()]
        for name, title in pages:
            button = self.button(sidebar, title, lambda n=name: self.open_page(n), PANEL)
            button.config(anchor="w")
            button.pack(fill="x", padx=8, pady=2)
            self.nav[name] = button

        main = tk.Frame(root, bg=BG, padx=20, pady=16)
        main.pack(side="left", fill="both", expand=True)
        header = tk.Frame(main, bg=BG)
        header.pack(fill="x")
        self.title = tk.Label(header, bg=BG, fg=TEXT, font=(FONT, 18, "bold"))
        self.title.pack(side="left")
        self.export_button = self.button(header, "Export Report", self.export, PANEL)
        self.export_button.pack(side="right")
        self.run_button = self.button(header, "Run Diagnostics", self.run, ACCENT)
        self.run_button.pack(side="right", padx=8)

        self.hide_private = tk.BooleanVar(value=True)
        tk.Checkbutton(main, text="Hide names, IP addresses and process list in report",
                       variable=self.hide_private, bg=BG, fg=MUTED, selectcolor=PANEL,
                       activebackground=BG, activeforeground=TEXT).pack(anchor="e", pady=4)

        cards = tk.Frame(main, bg=BG)
        cards.pack(fill="x", pady=(0, 10))
        self.counts = {}
        for column, state in enumerate(("Passed", "Failed", "Warning", "Unavailable")):
            card = tk.Frame(cards, bg=PANEL, padx=16, pady=8)
            card.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 8, 0))
            cards.columnconfigure(column, weight=1, uniform="cards")
            self.counts[state] = tk.Label(card, bg=PANEL, fg=COLORS[state],
                                          font=(FONT, 22, "bold"))
            self.counts[state].pack(anchor="w")
            label = {"Warning": "Warnings", "Unavailable": "Unavailable"}.get(state, f"{state} checks")
            tk.Label(card, text=label, bg=PANEL, fg=MUTED).pack(anchor="w")

        body = tk.Frame(main, bg=PANEL)
        body.pack(fill="both", expand=True)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Vertical.TScrollbar", background=PANEL, troughcolor=BG,
                        arrowcolor=TEXT, bordercolor=BG)
        style.map("Vertical.TScrollbar", background=[("disabled", PANEL), ("active", MUTED)],
                  arrowcolor=[("disabled", MUTED)])
        scroll = ttk.Scrollbar(body, orient="vertical")
        scroll.pack(side="right", fill="y")
        self.output = tk.Text(body, bg=PANEL, fg=TEXT, font=(FONT, 10), wrap="word",
                              relief="flat", padx=14, pady=10, spacing1=4, tabs=("110",),
                              yscrollcommand=scroll.set)
        self.output.pack(side="left", fill="both", expand=True)
        scroll.config(command=self.output.yview)
        for state, color in COLORS.items():
            self.output.tag_config(state, foreground=color, font=(FONT, 10, "bold"))
        self.output.tag_config("heading", font=(FONT, 12, "bold"), spacing1=14)
        self.output.tag_config("item", lmargin2=110)
        self.output.tag_config("detail", foreground=MUTED, lmargin2=110)
        self.open_page("dashboard")

    def button(self, parent, text, command, color):
        return tk.Button(parent, text=text, command=command, bg=color, fg=TEXT,
                         activebackground=ACCENT, activeforeground="white", relief="flat",
                         font=(FONT, 10), padx=12, pady=6, cursor="hand2")

    def open_page(self, name):
        self.page = name
        self.render()

    def write(self, text, *tags):
        self.output.insert("end", text, tags)

    def line(self, state, text):
        self.write(f"{state or ''}\t", state or "item")
        self.write(text + "\n", "item")

    def render(self):
        for name, button in self.nav.items():
            button.config(bg=ACCENT if name == self.page else PANEL)
        self.title.config(text="Dashboard" if self.page == "dashboard" else MODULES[self.page][0])

        totals = {"Passed": 0, "Failed": 0, "Unavailable": 0}
        warnings = set()  # a set, so the same finding is not counted twice
        for name, section in self.report.items():
            for state, number in count_checks(section).items():
                totals[state] += number
            warnings.update(findings(name, section))
        totals["Warning"] = len(warnings)
        for state, label in self.counts.items():
            label.config(text=str(totals[state]))

        busy = self.worker is not None and self.worker.is_alive()
        self.run_button.config(state="disabled" if busy else "normal",
                               text="Running..." if busy else "Run Diagnostics")
        self.export_button.config(state="normal" if self.report and not busy else "disabled")

        self.output.config(state="normal")
        self.output.delete("1.0", "end")
        if self.page == "dashboard":
            self.render_dashboard()
        else:
            self.render_module(self.page)
        self.output.config(state="disabled")

    def updated_text(self, name):
        """When a module was last run, and whether it is from an earlier run."""
        section = self.report[name]
        text = f"Last updated {section['checked_at'].replace('T', ' ')}"
        if self.worker is not None and self.worker.is_alive():
            return text + " (previous result, new run in progress)"
        return text if name in self.last_run else text + " (from an earlier run)"

    def render_dashboard(self):
        self.write("Module status\n", "heading")
        for name, (title, _) in MODULES.items():
            section = self.report.get(name)
            self.line(module_status(name, section), title)
            if section:
                c = count_checks(section)
                detail = (f"{c['Passed']} passed, {c['Failed']} failed, "
                          f"{c['Unavailable']} unavailable" if any(c.values())
                          else "Information only, no pass/fail checks")
                self.write(f"\t{detail}. {self.updated_text(name)}\n", "detail")
        self.write("\nThe cards count individual checks from every module that has run. "
                   "The list above gives one status per module.\n"
                   "A passed check means that test succeeded. It does not prove the whole "
                   "computer is healthy.\n"
                   "Run Diagnostics here updates system, network and hardware only.\n")

    def render_module(self, name):
        section = self.report.get(name)
        if section is None:
            self.write("Not run yet. Click Run Diagnostics.\n")
            return
        self.write(self.updated_text(name) + "\n")
        if section["warnings"]:
            title = "Findings and possible explanations (not confirmed)"
            self.write(title + "\n", "heading")
            for warning in section["warnings"]:
                self.line("Warning" if warning in findings(name, section) else None, warning)
        self.write("Results\n", "heading")
        for key, value in section["results"].items():
            if key.startswith("---"):
                self.write(key.strip("- ") + "\n", "heading")
            else:
                self.line(check_status(key, value), f"{key.strip()}: {value}")

    def run(self):
        names = CORE if self.page == "dashboard" else (self.page,)
        self.finished = {}
        self.worker = threading.Thread(target=self.collect, args=(names,), daemon=True)
        self.worker.start()
        self.render()
        self.root.after(200, self.check_done)

    def collect(self, names):
        for name in names:
            try:
                results, warnings = MODULES[name][1]()
            except Exception as error:
                results, warnings = {}, [f"Check failed to run: {error}"]
            self.finished[name] = {"checked_at": datetime.now().isoformat(timespec="seconds"),
                                   "results": results, "warnings": warnings}

    def check_done(self):
        if self.worker.is_alive():
            self.root.after(200, self.check_done)
            return
        self.report.update(self.finished)
        self.last_run = tuple(self.finished)
        self.render()

    def export(self):
        missing = [MODULES[n][0] for n in CORE if n not in self.report]
        if missing and not messagebox.askyesno(
                "Incomplete report", f"Not run yet: {', '.join(missing)}. Export anyway?"):
            return
        folder = Path(__file__).parent.parent / "reports"
        try:
            folder.mkdir(exist_ok=True)
            path = filedialog.asksaveasfilename(
                initialdir=folder, initialfile=f"report_{datetime.now():%Y%m%d_%H%M%S}",
                defaultextension=".txt",
                filetypes=[("Text file", "*.txt"), ("JSON file", "*.json")])
            if not path:  # the user pressed Cancel
                return
            save_report(build_report(self.report, self.hide_private.get()), path)
        except OSError as error:
            messagebox.showerror("Export failed", str(error))
            return
        messagebox.showinfo("Saved", f"Report saved to:\n{path}")

