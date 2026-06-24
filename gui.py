import os
import queue
import threading
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk, filedialog, messagebox
from typing import Tuple

from analyzer.base_analyzer import CodeSmell
from analyzer.smell_catalog import enrich_smell
from utils.analysis import analyze_file, scan_directory
from utils.languages import detect_language, is_scannable
from utils.project_analyzer import ProjectAnalyzer
from utils.paths import normalize_path

# Grey / black theme
BG = "#121212"
SURFACE = "#1e1e1e"
SURFACE_ALT = "#282828"
PRIMARY = "#b0b0b0"
PRIMARY_HOVER = "#d4d4d4"
BORDER = "#3a3a3a"
TEXT = "#f0f0f0"
MUTED = "#9ca3af"
# Light accents (buttons & selective labels only)
BTN_SCAN_BG = "#2c3e50"
BTN_SCAN_FG = "#d6e4f5"
BTN_SCAN_HOVER = "#3a5168"
BTN_SAVE_BG = "#2a3d32"
BTN_SAVE_FG = "#c8ecd4"
BTN_SAVE_HOVER = "#355a42"
BTN_GHOST_FG = "#b8c5d6"
LABEL_ACCENT = "#a8c4e8"
LABEL_HINT = "#e8c9a0"
SUGGEST_FG = "#f1f5f9"
DIRTY_FG = "#f0c987"
STATUS_ACCENT = "#5b7a9d"
EDITOR_BG = "#0a0a0a"
EDITOR_FG = "#e5e5e5"
GUTTER_BG = "#050505"
GUTTER_FG = "#6b7280"
# Severity: High = maroon, Medium = light orange, Low = steel blue (green reserved for quality gate)
SEV_HIGH_BG = "#8b2942"
SEV_HIGH_FG = "#ffe8e8"
SEV_MED_BG = "#f5c76a"
SEV_MED_FG = "#fff8eb"
SEV_MED_ROW_BG = "#6b5230"
SEV_MED_ROW_FG = "#ffe8b0"
SEV_MED_TITLE = "#ffd080"
SEV_LOW_BG = "#4a6a8a"
SEV_LOW_FG = "#d4e8f8"
ACCENT = "#525252"
GATE_NEUTRAL_BG = "#2a2a2a"
GATE_SCAN_BG = "#3a3428"
GATE_SCAN_FG = "#fde9b8"
GATE_ISSUE_BG = "#3a2828"
GATE_ISSUE_FG = "#f5d0d0"
GATE_OK_BG = "#243328"
GATE_OK_FG = "#b8e6c8"
GATE_ERR_BG = "#353535"
GATE_ERR_FG = "#e8c4c4"

FONT_UI = ("Segoe UI", 10)
FONT_UI_SM = ("Segoe UI", 9)
FONT_UI_XS = ("Segoe UI", 8)
FONT_MONO = ("Cascadia Mono", 10)
FONT_MONO_FALLBACK = ("Consolas", 10)


class SmellDetectorGUI:
    def __init__(self, root: tk.Tk, analyzer: ProjectAnalyzer):
        self.root = root
        self.analyzer = analyzer
        self.root.title("Smell Detector")
        self.root.geometry("1280x800")
        self.root.minsize(960, 640)
        self.root.configure(bg=BG)

        self._mono = FONT_MONO if "Cascadia Mono" in tkfont.families() else FONT_MONO_FALLBACK

        self.selected_folder = tk.StringVar()
        self.status_var = tk.StringVar(
            value="Ready — choose a folder and scan your codebase (Python + other languages)."
        )
        self.detected_smells: list[CodeSmell] = []
        self.selected_smell: CodeSmell | None = None
        self.current_file: str | None = None
        self.highlight_line = 0
        self.is_dirty = False
        self.queue: queue.Queue = queue.Queue()
        self.scan_thread: threading.Thread | None = None
        self._btn_refs: list[tk.Button] = []

        self._styles()
        self._layout()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── styling helpers ──────────────────────────────────────────────

    def _styles(self):
        s = ttk.Style()
        s.theme_use("clam")
        s.configure(
            "Custom.Treeview",
            background=SURFACE,
            fieldbackground=SURFACE,
            foreground=TEXT,
            rowheight=30,
            borderwidth=0,
            font=FONT_UI_SM,
        )
        s.configure(
            "Custom.Treeview.Heading",
            background=SURFACE_ALT,
            foreground=MUTED,
            relief="flat",
            font=("Segoe UI", 8, "bold"),
            padding=(8, 6),
        )
        s.map(
            "Custom.Treeview",
            background=[("selected", ACCENT)],
            foreground=[("selected", "#ffffff")],
        )
        s.configure("Vertical.TScrollbar", troughcolor=SURFACE_ALT, borderwidth=0, arrowsize=12)
        s.configure("Horizontal.TScrollbar", troughcolor=SURFACE_ALT, borderwidth=0, arrowsize=12)

    def _card(self, parent, **kw) -> tk.Frame:
        bg = kw.pop("bg", SURFACE)
        return tk.Frame(
            parent,
            bg=bg,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=BORDER,
            **kw,
        )

    def _button(
        self,
        parent,
        text: str,
        command,
        variant: str = "secondary",
        state: str = "normal",
    ) -> tk.Button:
        styles = {
            "primary": (BTN_SCAN_BG, BTN_SCAN_FG, BTN_SCAN_HOVER),
            "success": (BTN_SAVE_BG, BTN_SAVE_FG, BTN_SAVE_HOVER),
            "secondary": (SURFACE_ALT, TEXT, "#383838"),
            "ghost": (SURFACE_ALT, BTN_GHOST_FG, "#353535"),
        }
        bg, fg, hover = styles.get(variant, styles["secondary"])
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            font=("Segoe UI", 9, "bold" if variant in ("primary", "success") else "normal"),
            bg=bg,
            fg=fg,
            activebackground=hover,
            activeforeground=fg,
            relief="flat",
            bd=0,
            padx=14,
            pady=7,
            cursor="hand2",
            state=state,
        )

        def on_enter(_e):
            if str(btn["state"]) != "disabled":
                btn.configure(bg=hover)

        def on_leave(_e):
            if str(btn["state"]) != "disabled":
                btn.configure(bg=bg)

        btn.bind("<Enter>", on_enter)
        btn.bind("<Leave>", on_leave)
        self._btn_refs.append(btn)
        return btn

    @staticmethod
    def _severity_tag(severity: str) -> str:
        s = (severity or "Medium").strip().lower()
        if s == "high":
            return "sev_high"
        if s == "low":
            return "sev_low"
        return "sev_medium"

    @staticmethod
    def _severity_title_color(severity: str) -> str:
        """Text color for titles on the dark detail panel."""
        s = (severity or "Medium").strip().lower()
        if s == "high":
            return SEV_HIGH_FG
        if s == "low":
            return SEV_LOW_FG
        return SEV_MED_TITLE

    @staticmethod
    def _severity_badge_colors(severity: str) -> Tuple[str, str]:
        """Background and foreground for badge / side strip."""
        s = (severity or "Medium").strip().lower()
        if s == "high":
            return SEV_HIGH_BG, SEV_HIGH_FG
        if s == "low":
            return SEV_LOW_BG, SEV_LOW_FG
        return SEV_MED_BG, SEV_MED_FG

    def _highlight_editor_tag(self, severity: str) -> str:
        s = (severity or "Medium").strip().lower()
        if s == "high":
            return "highlight_high"
        if s == "low":
            return "highlight_low"
        return "highlight_medium"

    def _clear_editor_highlights(self):
        for tag in ("highlight_high", "highlight_medium", "highlight_low"):
            self.editor.tag_remove(tag, "1.0", tk.END)

    def _section_title(self, parent, text: str):
        tk.Label(
            parent,
            text=text.upper(),
            font=("Segoe UI", 8, "bold"),
            fg=MUTED,
            bg=parent["bg"],
        ).pack(anchor="w", padx=14, pady=(12, 4))

    # ── layout ───────────────────────────────────────────────────────

    def _layout(self):
        # Header
        header = self._card(self.root, bg=SURFACE)
        header.pack(fill=tk.X, padx=14, pady=(14, 8))

        brand = tk.Frame(header, bg=SURFACE)
        brand.pack(side=tk.LEFT, padx=16, pady=14)
        tk.Label(brand, text="Smell Detector", font=("Segoe UI", 15, "bold"), fg=LABEL_ACCENT, bg=SURFACE).pack(anchor="w")
        tk.Label(
            brand,
            text="Static analysis for Python and other source files",
            font=FONT_UI_SM,
            fg=MUTED,
            bg=SURFACE,
        ).pack(anchor="w")

        path_row = tk.Frame(header, bg=SURFACE)
        path_row.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 16), pady=14)

        path_box = tk.Frame(path_row, bg=SURFACE_ALT, highlightthickness=1, highlightbackground=BORDER)
        path_box.pack(fill=tk.X)
        tk.Label(path_box, text="📁", font=FONT_UI, bg=SURFACE_ALT, fg=MUTED).pack(side=tk.LEFT, padx=(10, 0))
        self.path_entry = tk.Entry(
            path_box,
            textvariable=self.selected_folder,
            font=FONT_UI_SM,
            bg=SURFACE_ALT,
            fg=TEXT,
            relief="flat",
            insertbackground=TEXT,
        )
        self.path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=8, padx=(4, 10))

        actions = tk.Frame(header, bg=SURFACE)
        actions.pack(side=tk.RIGHT, padx=16, pady=14)
        self._button(actions, "Browse", self.browse_folder, "ghost").pack(side=tk.LEFT, padx=(0, 6))
        self.scan_btn = self._button(actions, "▶  Scan", self.start_analysis, "primary")
        self.scan_btn.pack(side=tk.LEFT)

        # Body
        body = tk.PanedWindow(
            self.root, orient=tk.HORIZONTAL, sashwidth=8, sashrelief=tk.FLAT, bg=BG, bd=0
        )
        body.pack(fill=tk.BOTH, expand=True, padx=14, pady=(0, 8))

        # Left panel
        left = self._card(body, width=360)
        body.add(left, minsize=300)

        gate_card = tk.Frame(left, bg=SURFACE_ALT, padx=14, pady=12)
        gate_card.pack(fill=tk.X, padx=12, pady=(12, 6))
        tk.Label(gate_card, text="Quality gate", font=("Segoe UI", 8, "bold"), fg=MUTED, bg=SURFACE_ALT).pack(anchor="w")
        self.gate_lbl = tk.Label(
            gate_card, text="No scan yet", font=("Segoe UI", 12, "bold"),
            bg=GATE_NEUTRAL_BG, fg=MUTED, padx=12, pady=8, anchor="w",
        )
        self.gate_lbl.pack(fill=tk.X, pady=(8, 0))
        self.count_lbl = tk.Label(gate_card, text="—", font=FONT_UI_XS, fg=MUTED, bg=SURFACE_ALT)
        self.count_lbl.pack(anchor="w", pady=(6, 0))

        legend = tk.Frame(left, bg=SURFACE)
        legend.pack(fill=tk.X, padx=12, pady=(4, 0))
        for label, bg, fg in (
            ("High", "#3d1218", SEV_HIGH_FG),
            ("Medium", SEV_MED_ROW_BG, SEV_MED_ROW_FG),
            ("Low", "#2a3d4f", SEV_LOW_FG),
        ):
            tk.Label(
                legend, text=f" {label} ", font=FONT_UI_XS, bg=bg, fg=fg,
            ).pack(side=tk.LEFT, padx=(0, 6))

        self._section_title(left, "Findings")
        tf = tk.Frame(left, bg=SURFACE)
        tf.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 12))
        sb = ttk.Scrollbar(tf, style="Vertical.TScrollbar")
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        cols = ("file", "smell", "sev", "line")
        self.tree = ttk.Treeview(
            tf, columns=cols, show="headings", style="Custom.Treeview", yscrollcommand=sb.set
        )
        self.tree.pack(fill=tk.BOTH, expand=True)
        sb.config(command=self.tree.yview)
        self.tree.heading("file", text="FILE")
        self.tree.heading("smell", text="SMELL")
        self.tree.heading("sev", text="SEV")
        self.tree.heading("line", text="LINE")
        self.tree.column("file", width=95, minwidth=60, stretch=True)
        self.tree.column("smell", width=130, minwidth=80, stretch=True)
        self.tree.column("sev", width=56, anchor="center", stretch=False)
        self.tree.column("line", width=42, anchor="center", stretch=False)
        self.tree.tag_configure("sev_high", background="#3d1218", foreground=SEV_HIGH_FG)
        self.tree.tag_configure("sev_medium", background=SEV_MED_ROW_BG, foreground=SEV_MED_ROW_FG)
        self.tree.tag_configure("sev_low", background="#2a3d4f", foreground=SEV_LOW_FG)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        # Right panel
        right = tk.Frame(body, bg=BG)
        body.add(right, minsize=520)

        editor_card = self._card(right)
        editor_card.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        bar = tk.Frame(editor_card, bg=SURFACE_ALT, height=44)
        bar.pack(fill=tk.X)
        bar.pack_propagate(False)
        self.file_lbl = tk.Label(bar, text="Editor", font=("Segoe UI", 10, "bold"), fg=TEXT, bg=SURFACE_ALT)
        self.file_lbl.pack(side=tk.LEFT, padx=14, pady=10)
        self.dirty_lbl = tk.Label(bar, text="", font=FONT_UI_XS, fg=DIRTY_FG, bg=SURFACE_ALT)
        self.dirty_lbl.pack(side=tk.LEFT)
        btn_bar = tk.Frame(bar, bg=SURFACE_ALT)
        btn_bar.pack(side=tk.RIGHT, padx=10, pady=6)
        self.recheck_btn = self._button(btn_bar, "Re-check", self.recheck_file, "ghost", state="disabled")
        self.recheck_btn.pack(side=tk.RIGHT, padx=(4, 0))
        self.save_btn = self._button(btn_bar, "Save", self.save_file, "success", state="disabled")
        self.save_btn.pack(side=tk.RIGHT, padx=(4, 0))

        editor_wrap = tk.Frame(editor_card, bg=EDITOR_BG)
        editor_wrap.pack(fill=tk.BOTH, expand=True, padx=1, pady=(0, 1))

        self.gutter = tk.Text(
            editor_wrap, width=5, padx=6, pady=10, font=self._mono,
            bg=GUTTER_BG, fg=GUTTER_FG, relief="flat", state="disabled",
            takefocus=0, cursor="arrow",
        )
        self.gutter.pack(side=tk.LEFT, fill=tk.Y)

        self.editor = tk.Text(
            editor_wrap, wrap=tk.NONE, font=self._mono, bg=EDITOR_BG, fg=EDITOR_FG,
            insertbackground=TEXT, selectbackground=ACCENT, selectforeground="#ffffff",
            relief="flat", padx=8, pady=10, undo=True, spacing1=2,
        )
        ysb = ttk.Scrollbar(editor_wrap, command=self._scroll_both, style="Vertical.TScrollbar")
        xsb = ttk.Scrollbar(editor_card, orient=tk.HORIZONTAL, command=self.editor.xview, style="Horizontal.TScrollbar")
        self.editor.configure(yscrollcommand=ysb.set, xscrollcommand=xsb.set)
        ysb.pack(side=tk.RIGHT, fill=tk.Y)
        self.editor.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        xsb.pack(fill=tk.X)

        self.editor.tag_configure("highlight_high", background=SEV_HIGH_BG, foreground=SEV_HIGH_FG)
        self.editor.tag_configure("highlight_medium", background=SEV_MED_BG, foreground="#2a1f08")
        self.editor.tag_configure("highlight_low", background=SEV_LOW_BG, foreground=SEV_LOW_FG)
        self.editor.bind("<<Modified>>", self._on_edit)
        self.editor.bind("<KeyRelease>", lambda _e: self._sync_gutter())
        self.editor.bind("<Button-1>", lambda _e: self.root.after(10, self._sync_gutter))

        report = self._card(right)
        report.pack(fill=tk.X, side=tk.BOTTOM)
        report.pack_propagate(True)
        inner = tk.Frame(report, bg=SURFACE, padx=16, pady=14)
        inner.pack(fill=tk.X)
        inner.pack_propagate(True)

        tk.Frame(inner, bg=BORDER, height=1).pack(fill=tk.X, pady=(0, 10))
        title_row = tk.Frame(inner, bg=SURFACE)
        title_row.pack(fill=tk.X)
        self.sev_strip = tk.Frame(title_row, bg=GATE_NEUTRAL_BG, width=6)
        self.sev_strip.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10), pady=2)
        self.info_lbl = tk.Label(
            title_row, text="Select a finding to inspect", font=("Segoe UI", 11, "bold"),
            fg=TEXT, bg=SURFACE, anchor="w", justify=tk.LEFT,
        )
        self.info_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.sev_badge = tk.Label(
            title_row, text="", font=("Segoe UI", 8, "bold"), padx=8, pady=2,
        )
        self.sev_badge.pack(side=tk.RIGHT, padx=(8, 0))
        self.desc_lbl = tk.Label(
            inner, text="Details and refactoring hints appear here.",
            font=FONT_UI_SM, fg=TEXT, bg=SURFACE, anchor="w", justify=tk.LEFT, wraplength=720,
        )
        self.desc_lbl.pack(fill=tk.X, pady=(8, 0))
        self.desc_lbl.bind("<Configure>", lambda e: self.desc_lbl.config(wraplength=max(200, e.width - 8)))

        sug_head = tk.Frame(inner, bg=SURFACE)
        sug_head.pack(fill=tk.X, pady=(14, 4))
        tk.Label(sug_head, text="Suggested fix", font=("Segoe UI", 8, "bold"), fg=LABEL_HINT, bg=SURFACE).pack(side=tk.LEFT)
        sug_box = tk.Frame(inner, bg=SURFACE_ALT, highlightthickness=1, highlightbackground=BORDER)
        sug_box.pack(fill=tk.X, pady=(6, 0), ipady=4)
        self.suggest_lbl = tk.Label(
            sug_box,
            text="Select a finding to see how to fix it.",
            font=FONT_UI_SM,
            fg=SUGGEST_FG,
            bg=SURFACE_ALT,
            anchor="nw",
            justify="left",
            wraplength=520,
        )
        self.suggest_lbl.pack(fill=tk.X, padx=12, pady=10)
        sug_box.bind("<Configure>", lambda e: self.suggest_lbl.config(wraplength=max(200, e.width - 28)))

        # Status bar
        status = self._card(self.root, bg=SURFACE_ALT)
        status.pack(fill=tk.X, padx=14, pady=(0, 14))
        accent = tk.Frame(status, bg=STATUS_ACCENT, width=4)
        accent.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 0), pady=0)
        tk.Label(
            status, textvariable=self.status_var, font=FONT_UI_XS, fg=MUTED, bg=SURFACE_ALT, anchor="w",
        ).pack(fill=tk.X, padx=12, pady=8)

    def _scroll_both(self, *args):
        self.editor.yview(*args)
        self._sync_gutter()

    def _sync_gutter(self):
        self.gutter.config(state="normal")
        self.gutter.delete("1.0", tk.END)
        line_count = int(self.editor.index("end-1c").split(".")[0])
        yview = self.editor.yview()
        first = int(float(yview[0]) * line_count) + 1
        visible = int((float(yview[1]) - float(yview[0])) * line_count) + 2
        last = min(line_count, first + visible)
        for n in range(first, last + 1):
            self.gutter.insert(tk.END, f"{n:4d}\n")
        self.gutter.config(state="disabled")
        self.gutter.yview_moveto(yview[0])

    def _update_gutter_full(self, line_count: int):
        self.gutter.config(state="normal")
        self.gutter.delete("1.0", tk.END)
        self.gutter.insert("1.0", "\n".join(f"{i:4d}" for i in range(1, line_count + 1)))
        self.gutter.config(state="disabled")

    # ── events ─────────────────────────────────────────────────────────

    def _on_edit(self, _event=None):
        if self.editor.edit_modified():
            self.is_dirty = True
            self.dirty_lbl.config(text="● unsaved")
            self.save_btn.config(state="normal")
            self.editor.edit_modified(False)

    def _on_close(self):
        if self.is_dirty and not messagebox.askyesno("Unsaved changes", "Discard unsaved edits?"):
            return
        self.root.destroy()

    def browse_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.selected_folder.set(normalize_path(folder))

    def start_analysis(self):
        folder = self.selected_folder.get().strip()
        if not folder or not os.path.isdir(folder):
            messagebox.showwarning("Scan", "Choose a valid folder first.")
            return
        self.scan_btn.config(state="disabled")
        self.tree.delete(*self.tree.get_children())
        self.detected_smells.clear()
        self.selected_smell = None
        self._set_gate("Scanning…", GATE_SCAN_BG, GATE_SCAN_FG)
        self.status_var.set("Scanning project…")
        self.analyzer.reset_all()
        self.scan_thread = threading.Thread(target=self._scan_worker, args=(folder,), daemon=True)
        self.scan_thread.start()
        self.root.after(80, self._poll)

    def _scan_worker(self, folder: str):
        try:
            self.queue.put(("done", scan_directory(self.analyzer, folder)))
        except Exception as exc:
            self.queue.put(("error", str(exc)))

    def _poll(self):
        try:
            while True:
                kind, payload = self.queue.get_nowait()
                if kind == "error":
                    messagebox.showerror("Scan failed", payload)
                    self._set_gate("Scan failed", GATE_ERR_BG, GATE_ERR_FG)
                else:
                    self.detected_smells = payload
                    self._fill_tree()
                self.scan_btn.config(state="normal")
        except queue.Empty:
            pass
        if self.scan_thread and self.scan_thread.is_alive():
            self.root.after(80, self._poll)

    def _smell_key(self, smell: CodeSmell) -> tuple:
        return (
            normalize_path(smell.file_path),
            smell.smell_type,
            smell.line_number,
            smell.scope,
        )

    def _fill_tree(self, keep_selection: bool = False):
        selected_key = self._smell_key(self.selected_smell) if keep_selection and self.selected_smell else None
        select_iid = None

        self.tree.delete(*self.tree.get_children())
        folder = self.selected_folder.get().strip()
        for i, smell in enumerate(self.detected_smells):
            rel = os.path.relpath(smell.file_path, folder) if folder else os.path.basename(smell.file_path)
            sev_tag = self._severity_tag(smell.severity)
            iid = str(i)
            self.tree.insert(
                "", tk.END, iid=iid,
                values=(rel, smell.smell_type, smell.severity.upper(), smell.line_number),
                tags=(sev_tag,),
            )
            if selected_key and self._smell_key(smell) == selected_key:
                select_iid = iid

        n = len(self.detected_smells)
        self.count_lbl.config(text=f"{n} finding{'s' if n != 1 else ''} across scanned files")
        if n:
            self._set_gate("Issues found", GATE_ISSUE_BG, GATE_ISSUE_FG)
            if not keep_selection:
                self.status_var.set(f"Scan complete — {n} finding(s). Select one to review.")
        else:
            self._set_gate("All clear", GATE_OK_BG, GATE_OK_FG)
            if not keep_selection:
                self.status_var.set("No code smells detected. Nice work!")

        if select_iid:
            self.tree.selection_set(select_iid)
            self.tree.see(select_iid)
            idx = int(select_iid)
            if idx < len(self.detected_smells):
                self._show_smell_detail(self.detected_smells[idx], reload_editor=False)
        elif not keep_selection:
            self._reset_detail_panel()

    def _set_suggestion(self, text: str):
        display = (text or "").strip()
        if not display:
            display = "No suggestion available for this smell type."
        self.suggest_lbl.config(text=display, fg=SUGGEST_FG)

    def _reset_detail_panel(self):
        self.sev_strip.config(bg=GATE_NEUTRAL_BG)
        self.sev_badge.config(text="", bg=SURFACE, fg=MUTED)
        self.info_lbl.config(text="Select a finding to inspect", fg=TEXT)
        self.desc_lbl.config(text="Details appear here when you select a finding.")
        self._set_suggestion("Select a finding to see how to fix it.")

    def _show_smell_detail(self, smell: CodeSmell, reload_editor: bool = True):
        smell = enrich_smell(smell)
        self.selected_smell = smell
        badge_bg, badge_fg = self._severity_badge_colors(smell.severity)
        self.sev_strip.config(bg=badge_bg)
        self.info_lbl.config(text=smell.smell_type, fg=self._severity_title_color(smell.severity))
        self.sev_badge.config(text=smell.severity.upper(), bg=badge_bg, fg=badge_fg)
        self.desc_lbl.config(
            text=(
                f"{smell.description}\n\n"
                f"Scope: {smell.scope}  ·  Line {smell.line_number}  ·  {smell.severity} severity"
            )
        )
        self._set_suggestion(smell.suggestion)
        if reload_editor:
            self._load_editor(smell.file_path, smell.line_number, smell.severity)

    def _show_resolved_state(self):
        self.selected_smell = None
        self.info_lbl.config(text="Resolved", fg=GATE_OK_FG)
        self.desc_lbl.config(text="This smell is no longer detected in the current file.")
        self._set_suggestion("Run a full Scan to refresh cross-file findings.")
        self._clear_editor_highlights()
        self.sev_strip.config(bg=GATE_OK_BG)
        self.sev_badge.config(text="RESOLVED", bg=GATE_OK_BG, fg=GATE_OK_FG)

    def _set_gate(self, text: str, bg: str, fg: str):
        self.gate_lbl.config(text=text, bg=bg, fg=fg)

    def on_select(self, _event=None):
        sel = self.tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        if idx >= len(self.detected_smells):
            return
        self.detected_smells[idx] = enrich_smell(self.detected_smells[idx])
        self._show_smell_detail(self.detected_smells[idx])

    def _load_editor(self, path: str, line: int, severity: str = "Medium"):
        path = normalize_path(path)
        self.current_file = path
        self.highlight_line = line
        self.is_dirty = False
        self.dirty_lbl.config(text="")
        self.file_lbl.config(text=os.path.basename(path), fg=LABEL_ACCENT)
        self.save_btn.config(state="disabled")
        self.recheck_btn.config(state="normal")
        self.editor.delete("1.0", tk.END)
        self._clear_editor_highlights()
        if not os.path.isfile(path):
            self.editor.insert("1.0", f"# File not found: {path}")
            self._update_gutter_full(1)
            return
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        self.editor.insert("1.0", content)
        line_count = max(1, int(self.editor.index("end-1c").split(".")[0]))
        self._update_gutter_full(line_count)
        if line > 0:
            htag = self._highlight_editor_tag(severity)
            self.editor.tag_add(htag, f"{line}.0", f"{line}.end")
            self.editor.see(f"{line}.0")
        self.editor.edit_modified(False)
        self._sync_gutter()

    def save_file(self):
        if not self.current_file:
            return
        content = self.editor.get("1.0", "end-1c")
        with open(self.current_file, "w", encoding="utf-8", newline="") as f:
            f.write(content)
            if not content.endswith("\n"):
                f.write("\n")
        self.is_dirty = False
        self.dirty_lbl.config(text="")
        self.save_btn.config(state="disabled")
        self.status_var.set(f"Saved {os.path.basename(self.current_file)}")

    def recheck_file(self):
        if not self.current_file:
            messagebox.showinfo("Re-check", "Open a file by selecting a finding first.")
            return

        path = normalize_path(self.current_file)
        had_edits = self.is_dirty
        if had_edits:
            self.save_file()

        prior_key = self._smell_key(self.selected_smell) if self.selected_smell else None
        old_file_smells = [
            s for s in self.detected_smells if normalize_path(s.file_path) == path
        ]

        if not is_scannable(path):
            messagebox.showinfo(
                "Re-check",
                "This file type is not supported for smell detection.",
            )
            return

        try:
            content = self.editor.get("1.0", "end-1c")
            new_smells = analyze_file(self.analyzer, path, content)
        except SyntaxError as se:
            if detect_language(path) == "python":
                messagebox.showwarning("Syntax error", se.msg)
                return
            raise

        def _keys(smells):
            return sorted((s.smell_type, s.line_number, s.scope) for s in smells)

        unchanged = _keys(old_file_smells) == _keys(new_smells)

        kept = [s for s in self.detected_smells if normalize_path(s.file_path) != path]
        self.detected_smells = kept + new_smells
        self._fill_tree(keep_selection=True)

        if prior_key and prior_key[0] == path:
            match = next((s for s in new_smells if self._smell_key(s) == prior_key), None)
            if match:
                for i, s in enumerate(self.detected_smells):
                    if self._smell_key(s) == prior_key:
                        self.detected_smells[i] = enrich_smell(s)
                        self._show_smell_detail(self.detected_smells[i], reload_editor=False)
                        break
                if unchanged and not had_edits:
                    self.status_var.set(
                        f"Re-check complete — no edits made; {len(new_smells)} issue(s) still in this file."
                    )
                else:
                    self.status_var.set("Issue still present — keep editing or re-check after changes.")
            else:
                self._show_resolved_state()
                self.status_var.set("Resolved — this smell is no longer detected in the file.")
        else:
            self.status_var.set(f"Re-checked file — {len(new_smells)} issue(s) found.")
