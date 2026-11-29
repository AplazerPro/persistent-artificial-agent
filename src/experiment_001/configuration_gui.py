"""Lightweight, schema-driven Tkinter configuration editor.

Run from the repository root:
    python -m experiment_001.configuration_gui
with PYTHONPATH=src, or use the root-level run_settings.py launcher.
"""
from __future__ import annotations

import copy
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from typing import Any

from .configuration import (
    CONFIG_DIR,
    PROFILE_DIR,
    ConfigurationError,
    _get_path,
    _set_path,
    load_configuration,
    load_schema,
    save_profile,
    update_profile,
    validate_configuration,
)


class SettingsApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Experiment 001 — Simulation Settings")
        self.geometry("1080x720")
        self.minsize(820, 560)

        self.schema = load_schema()
        self.categories = self.schema.get("categories", [])
        self.profile_id = "baseline_001"
        self.config_data = load_configuration(self.profile_id)
        self.variables: dict[str, tk.Variable] = {}
        self.setting_definitions: dict[str, dict[str, Any]] = {}
        self.dirty = False

        self._build_shell()
        self._load_category(0)
        self._refresh_profile_label()

    def _build_shell(self) -> None:
        header = ttk.Frame(self, padding=(14, 12))
        header.pack(fill="x")
        ttk.Label(header, text="EXPERIMENT 001", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        ttk.Label(header, text="Simulation configuration", font=("Segoe UI", 19, "bold")).pack(anchor="w")
        ttk.Label(
            header,
            text="Edit settings without changing Python source code. The baseline is protected.",
            foreground="#555555",
        ).pack(anchor="w", pady=(2, 8))

        toolbar = ttk.Frame(header)
        toolbar.pack(fill="x", pady=(6, 0))
        ttk.Label(toolbar, text="Profile:").pack(side="left")
        self.profile_label = ttk.Label(toolbar, text="baseline_001", font=("Segoe UI", 10, "bold"))
        self.profile_label.pack(side="left", padx=(6, 16))
        ttk.Button(toolbar, text="Load profile", command=self._choose_profile).pack(side="left", padx=3)
        ttk.Button(toolbar, text="Duplicate", command=self._duplicate).pack(side="left", padx=3)
        ttk.Button(toolbar, text="Save", command=self._save).pack(side="left", padx=3)
        ttk.Button(toolbar, text="Save as…", command=self._save_as).pack(side="left", padx=3)
        ttk.Button(toolbar, text="Discard edits", command=self._discard).pack(side="left", padx=3)

        body = ttk.Frame(self, padding=(14, 4, 14, 10))
        body.pack(fill="both", expand=True)

        self.sidebar = ttk.Frame(body, width=205)
        self.sidebar.pack(side="left", fill="y", padx=(0, 12))
        self.sidebar.pack_propagate(False)
        ttk.Label(self.sidebar, text="CATEGORIES", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(4, 8))
        self.category_buttons: list[ttk.Button] = []
        for index, category in enumerate(self.categories):
            button = ttk.Button(
                self.sidebar,
                text=category["title"],
                command=lambda i=index: self._load_category(i),
            )
            button.pack(fill="x", pady=2)
            self.category_buttons.append(button)

        content = ttk.Frame(body)
        content.pack(side="left", fill="both", expand=True)
        self.canvas = tk.Canvas(content, highlightthickness=0)
        scrollbar = ttk.Scrollbar(content, orient="vertical", command=self.canvas.yview)
        self.settings_frame = ttk.Frame(self.canvas, padding=(8, 4, 14, 12))
        self.settings_frame.bind(
            "<Configure>", lambda _event: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        self.canvas_window = self.canvas.create_window((0, 0), window=self.settings_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.bind("<Configure>", self._resize_canvas_content)
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        footer = ttk.Frame(self, padding=(14, 6))
        footer.pack(fill="x")
        self.status_label = ttk.Label(footer, text="Ready")
        self.status_label.pack(side="left")
        ttk.Label(footer, text=f"Profiles folder: {PROFILE_DIR.relative_to(CONFIG_DIR.parent)}", foreground="#666").pack(side="right")

    def _resize_canvas_content(self, event: tk.Event) -> None:
        self.canvas.itemconfigure(self.canvas_window, width=event.width)

    def _refresh_profile_label(self) -> None:
        suffix = "  • unsaved changes" if self.dirty else ""
        self.profile_label.configure(text=self.profile_id + suffix)

    def _mark_dirty(self, *_args: Any) -> None:
        self.dirty = True
        self._refresh_profile_label()

    def _load_category(self, index: int) -> None:
        if self.variables:
            try:
                self.config_data = self._collect_values(validate=False)
            except ConfigurationError as exc:
                messagebox.showerror("Invalid setting", str(exc))
                return
        for child in self.settings_frame.winfo_children():
            child.destroy()
        self.variables.clear()
        self.setting_definitions.clear()

        category = self.categories[index]
        ttk.Label(self.settings_frame, text=category["title"], font=("Segoe UI", 17, "bold")).pack(anchor="w")
        ttk.Label(
            self.settings_frame,
            text=category.get("description", ""),
            foreground="#555555",
            wraplength=720,
        ).pack(anchor="w", pady=(2, 14))

        for setting in category.get("settings", []):
            self._add_setting(setting)

        for button_index, button in enumerate(self.category_buttons):
            button.state(["pressed"] if button_index == index else ["!pressed"])
        self.canvas.yview_moveto(0)

    def _add_setting(self, setting: dict[str, Any]) -> None:
        path = setting["path"]
        value = _get_path(self.config_data, path)
        kind = setting["type"]
        self.setting_definitions[path] = setting

        card = ttk.Frame(self.settings_frame, padding=(10, 8))
        card.pack(fill="x", pady=4)
        top = ttk.Frame(card)
        top.pack(fill="x")
        label_text = setting["label"]
        if setting.get("unit"):
            label_text += f" ({setting['unit']})"
        ttk.Label(top, text=label_text, font=("Segoe UI", 10, "bold")).pack(side="left")

        if kind == "boolean":
            variable = tk.BooleanVar(value=bool(value))
            control = ttk.Checkbutton(top, text="Enabled" if value else "Disabled", variable=variable,
                                      command=lambda v=variable: self._mark_dirty())
            control.pack(side="right")
            variable.trace_add("write", lambda *_args, v=variable, w=control: w.configure(
                text="Enabled" if v.get() else "Disabled"
            ))
        elif kind == "choice":
            variable = tk.StringVar(value=str(value))
            control = ttk.Combobox(top, textvariable=variable, values=setting.get("options", []),
                                   state="readonly", width=22)
            control.pack(side="right")
            variable.trace_add("write", self._mark_dirty)
        else:
            variable = tk.StringVar(value=str(value))
            control = ttk.Entry(top, textvariable=variable, width=18)
            control.pack(side="right")
            variable.trace_add("write", self._mark_dirty)

        self.variables[path] = variable
        ttk.Label(
            card,
            text=setting.get("description", ""),
            foreground="#555555",
            wraplength=720,
        ).pack(anchor="w", pady=(4, 0))
        limits = []
        if "min" in setting:
            limits.append(f"minimum {setting['min']}")
        if "max" in setting:
            limits.append(f"maximum {setting['max']}")
        if limits:
            ttk.Label(card, text=" · ".join(limits), foreground="#777777", font=("Segoe UI", 8)).pack(anchor="w")

    def _collect_values(self, validate: bool = True) -> dict[str, Any]:
        candidate = copy.deepcopy(self.config_data)
        for path, variable in self.variables.items():
            setting = self.setting_definitions[path]
            raw = variable.get()
            kind = setting["type"]
            try:
                if kind == "boolean":
                    value = bool(raw)
                elif kind == "integer":
                    value = int(str(raw).strip())
                elif kind == "number":
                    value = float(str(raw).strip())
                else:
                    value = str(raw)
            except (TypeError, ValueError) as exc:
                raise ConfigurationError(f"{setting['label']}: enter a valid {kind}.") from exc
            _set_path(candidate, path, value)

        # Episode length is derived, so changing either input keeps it consistent.
        env = candidate["environment"]
        env["maximum_ticks_per_episode"] = env["ticks_per_day"] * env["maximum_days"]
        errors = validate_configuration(candidate)
        if errors:
            raise ConfigurationError("Please correct these settings:\n- " + "\n- ".join(errors))
        return candidate

    def _save(self) -> None:
        try:
            candidate = self._collect_values()
            if self.profile_id == "baseline_001":
                messagebox.showinfo(
                    "Baseline protected",
                    "The baseline cannot be overwritten. Use Save as… or Duplicate to create an editable profile.",
                )
                return
            update_profile(candidate, self.profile_id)
            self.config_data = candidate
            self.dirty = False
            self._refresh_profile_label()
            self.status_label.configure(text=f"Saved profile: {self.profile_id}")
        except ConfigurationError as exc:
            messagebox.showerror("Cannot save settings", str(exc))

    def _save_as(self) -> None:
        try:
            candidate = self._collect_values()
            new_id = simpledialog.askstring("Save profile as", "New profile name (letters, numbers, _ or -):", parent=self)
            if not new_id:
                return
            save_profile(candidate, new_id.strip())
            self.profile_id = new_id.strip()
            self.config_data = candidate
            self.dirty = False
            self._refresh_profile_label()
            self.status_label.configure(text=f"Created profile: {self.profile_id}")
        except ConfigurationError as exc:
            messagebox.showerror("Cannot create profile", str(exc))

    def _duplicate(self) -> None:
        new_id = simpledialog.askstring("Duplicate profile", "Name for the copy:", parent=self)
        if not new_id:
            return
        try:
            candidate = self._collect_values()
            save_profile(candidate, new_id.strip())
            self.profile_id = new_id.strip()
            self.config_data = load_configuration(self.profile_id)
            self.dirty = False
            self._refresh_profile_label()
            self._load_category(0)
            self.status_label.configure(text=f"Duplicated profile: {self.profile_id}")
        except ConfigurationError as exc:
            messagebox.showerror("Cannot duplicate profile", str(exc))

    def _choose_profile(self) -> None:
        if self.dirty and not messagebox.askyesno("Discard unsaved changes?", "Load another profile and discard current edits?"):
            return
        choices = ["baseline_001"]
        if PROFILE_DIR.exists():
            choices.extend(sorted(path.stem for path in PROFILE_DIR.glob("*.json")))
        dialog = ProfileDialog(self, choices)
        self.wait_window(dialog)
        if dialog.selection:
            try:
                self.profile_id = dialog.selection
                self.config_data = load_configuration(self.profile_id)
                self.dirty = False
                self._refresh_profile_label()
                self._load_category(0)
                self.status_label.configure(text=f"Loaded profile: {self.profile_id}")
            except ConfigurationError as exc:
                messagebox.showerror("Cannot load profile", str(exc))

    def _discard(self) -> None:
        if not self.dirty:
            return
        if not messagebox.askyesno("Discard edits", "Discard unsaved changes and reload this profile?"):
            return
        try:
            self.config_data = load_configuration(self.profile_id)
            self.dirty = False
            self._refresh_profile_label()
            self._load_category(0)
            self.status_label.configure(text="Unsaved changes discarded")
        except ConfigurationError as exc:
            messagebox.showerror("Cannot reload profile", str(exc))


class ProfileDialog(tk.Toplevel):
    def __init__(self, parent: tk.Tk, profiles: list[str]) -> None:
        super().__init__(parent)
        self.title("Load configuration profile")
        self.resizable(False, False)
        self.selection: str | None = None
        ttk.Label(self, text="Choose a saved profile:", padding=12).pack(anchor="w")
        self.listbox = tk.Listbox(self, height=min(12, max(3, len(profiles))), width=42, exportselection=False)
        for profile in profiles:
            self.listbox.insert("end", profile)
        self.listbox.selection_set(0)
        self.listbox.pack(padx=12, pady=(0, 10))
        buttons = ttk.Frame(self, padding=(12, 0, 12, 12))
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="right")
        ttk.Button(buttons, text="Load", command=self._select).pack(side="right", padx=6)
        self.listbox.bind("<Double-Button-1>", lambda _event: self._select())
        self.transient(parent)
        self.grab_set()

    def _select(self) -> None:
        selected = self.listbox.curselection()
        if selected:
            self.selection = self.listbox.get(selected[0])
            self.destroy()


def main() -> None:
    app = SettingsApp()
    app.mainloop()


if __name__ == "__main__":
    main()
