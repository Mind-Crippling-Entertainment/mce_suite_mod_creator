#!/usr/bin/env python3
"""
Mind Crippling Entertainment: The Suite — Standalone Mod Creator
Cross-platform (Windows / Linux / macOS), zero external dependencies (Python 3.9+ stdlib + Tkinter).

Helps creators build, validate, and export Godot Mod Loader packages containing:
  - Custom Fireworks (`BaseFirework` + `FireworkEffectEntry` `.tres`)
  - Custom DMX Fixtures (`BaseDmxFixture` `.tres`)
  - Custom 3D Models, Textures/Gobos, Audio Clips, and ILDA Presets
"""

from __future__ import annotations

import copy
import json
import tkinter as tk
from pathlib import Path
from tkinter import colorchooser, filedialog, messagebox, scrolledtext, ttk
from typing import List, Optional, Tuple

import mce_mod_core as core


BG = "#0d121d"
SURFACE = "#151d2e"
SURFACE2 = "#1d2840"
FG = "#e6eefb"
MUTED = "#93a7c6"
ACCENT = "#38bdf8"
GREEN = "#22c55e"


class ModCreatorApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"MCE: The Suite — Standalone Mod Creator (v{core.APP_VERSION})")
        self.geometry("1120x740")
        self.minsize(920, 620)
        self.configure(bg=BG)

        self.project = core.ModProject(
            fireworks=[core.FireworkSpec()],
            dmx_fixtures=[core.DmxFixtureSpec()],
        )
        self.project_file: Optional[Path] = None
        self.sel_fw_idx: int = 0
        self.sel_eff_idx: int = 0
        self.sel_dmx_idx: int = 0
        self._loading_form = False

        self._configure_styles()
        self._build_topbar()
        self._build_tabs()
        self._load_meta_to_ui()
        self._refresh_fw_list()
        self._refresh_dmx_list()
        self._refresh_asset_list()

    def _configure_styles(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(".", background=BG, foreground=FG, fieldbackground=SURFACE2, font=("Segoe UI", 9))
        style.configure("TFrame", background=BG)
        style.configure("Card.TFrame", background=SURFACE, relief="flat")
        style.configure("TLabel", background=BG, foreground=FG)
        style.configure("Card.TLabel", background=SURFACE, foreground=FG)
        style.configure("Muted.TLabel", background=SURFACE, foreground=MUTED)
        style.configure("Header.TLabel", background=BG, foreground=ACCENT, font=("Segoe UI", 12, "bold"))
        style.configure("TButton", background=SURFACE2, foreground=FG, padding=(10, 5))
        style.map("TButton", background=[("active", "#263659")])
        style.configure("Accent.TButton", background="#15803d", foreground="#ffffff", font=("Segoe UI", 9, "bold"))
        style.map("Accent.TButton", background=[("active", "#16a34a")])
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", background=SURFACE, foreground=MUTED, padding=(14, 7))
        style.map("TNotebook.Tab", background=[("selected", SURFACE2)], foreground=[("selected", ACCENT)])
        style.configure("TEntry", fieldbackground=SURFACE2, foreground=FG, insertcolor=FG)
        style.configure("TCombobox", fieldbackground=SURFACE2, foreground=FG, selectbackground=SURFACE2)
        style.configure("TCheckbutton", background=SURFACE, foreground=FG)

    # =========================================================================
    # Top Toolbar
    # =========================================================================

    def _build_topbar(self) -> None:
        bar = ttk.Frame(self, padding=(12, 8))
        bar.pack(fill="x")

        ttk.Label(bar, text="MCE: The Suite — Mod Creator", style="Header.TLabel").pack(side="left")

        self.lbl_mod_id = ttk.Label(bar, text="", foreground=GREEN)
        self.lbl_mod_id.pack(side="left", padx=(16, 0))

        ttk.Button(bar, text="Export Mod Pack (.zip)", style="Accent.TButton", command=self._export_mod_dialog).pack(side="right", padx=4)
        ttk.Button(bar, text="Save Project", command=self._save_project).pack(side="right", padx=4)
        ttk.Button(bar, text="Open Project", command=self._open_project).pack(side="right", padx=4)
        ttk.Button(bar, text="New Project", command=self._new_project).pack(side="right", padx=4)

    def _build_tabs(self) -> None:
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.tab_meta = ttk.Frame(self.nb, padding=14)
        self.tab_fw = ttk.Frame(self.nb, padding=10)
        self.tab_dmx = ttk.Frame(self.nb, padding=10)
        self.tab_assets = ttk.Frame(self.nb, padding=12)
        self.tab_export = ttk.Frame(self.nb, padding=14)

        self.nb.add(self.tab_meta, text=" 1. Mod Info ")
        self.nb.add(self.tab_fw, text=" 2. Fireworks ")
        self.nb.add(self.tab_dmx, text=" 3. DMX Fixtures ")
        self.nb.add(self.tab_assets, text=" 4. 3D Models / Assets ")
        self.nb.add(self.tab_export, text=" 5. Validate & Export ")

        self._build_meta_tab()
        self._build_fireworks_tab()
        self._build_dmx_tab()
        self._build_assets_tab()
        self._build_export_tab()

    # =========================================================================
    # Tab 1: Mod Info
    # =========================================================================

    def _build_meta_tab(self) -> None:
        card = ttk.Frame(self.tab_meta, style="Card.TFrame", padding=18)
        card.pack(fill="both", expand=True)

        self.var_author = tk.StringVar()
        self.var_mod_name = tk.StringVar()
        self.var_version = tk.StringVar()
        self.var_game_ver = tk.StringVar()
        self.var_website = tk.StringVar()
        self.var_license = tk.StringVar()

        fields = [
            ("Author / Namespace:", self.var_author, "Your name or studio (e.g. SkylinePyro)"),
            ("Mod Name:", self.var_mod_name, "Pack name (e.g. NeonShowPack)"),
            ("Mod Version (Year.Month.Day.Commit):", self.var_version, "e.g. 2026.12.26.0"),
            ("Compatible MCE: The Suite Version:", self.var_game_ver, "e.g. 2026.12.26.0"),
            ("Website / GitHub URL:", self.var_website, "Optional project link"),
            ("Your Mod License:", self.var_license, "e.g. MIT, All Rights Reserved, Commercial"),
        ]
        for r, (lbl, var, hint) in enumerate(fields):
            ttk.Label(card, text=lbl, style="Card.TLabel").grid(row=r, column=0, sticky="w", pady=6, padx=(0, 12))
            ent = ttk.Entry(card, textvariable=var, width=44)
            ent.grid(row=r, column=1, sticky="ew", pady=6)
            ttk.Label(card, text=hint, style="Muted.TLabel").grid(row=r, column=2, sticky="w", padx=(12, 0))
            var.trace_add("write", lambda *_: self._sync_meta_from_ui())

        ttk.Label(card, text="Description:", style="Card.TLabel").grid(row=len(fields), column=0, sticky="nw", pady=8)
        self.txt_meta_desc = tk.Text(card, height=6, bg=SURFACE2, fg=FG, insertbackground=FG, relief="flat", padx=8, pady=6)
        self.txt_meta_desc.grid(row=len(fields), column=1, columnspan=2, sticky="nsew", pady=8)
        self.txt_meta_desc.bind("<KeyRelease>", lambda _e: self._sync_meta_from_ui())

        btn_prev = ttk.Button(card, text="Preview manifest.json & mod_main.gd", command=self._preview_manifest)
        btn_prev.grid(row=len(fields) + 1, column=1, sticky="w", pady=(10, 0))

        card.columnconfigure(1, weight=1)
        card.rowconfigure(len(fields), weight=1)

    def _load_meta_to_ui(self) -> None:
        self._loading_form = True
        m = self.project.meta
        self.var_author.set(m.author)
        self.var_mod_name.set(m.mod_name)
        self.var_version.set(m.version)
        self.var_game_ver.set(m.compatible_game_version)
        self.var_website.set(m.website_url)
        self.var_license.set(m.license_name)
        self.txt_meta_desc.delete("1.0", "end")
        self.txt_meta_desc.insert("1.0", m.description)
        self._loading_form = False
        self._update_mod_id_badge()

    def _sync_meta_from_ui(self) -> None:
        if self._loading_form:
            return
        m = self.project.meta
        m.author = self.var_author.get().strip()
        m.mod_name = self.var_mod_name.get().strip()
        m.version = self.var_version.get().strip()
        m.compatible_game_version = self.var_game_ver.get().strip()
        m.website_url = self.var_website.get().strip()
        m.license_name = self.var_license.get().strip()
        m.description = self.txt_meta_desc.get("1.0", "end").strip()
        self._update_mod_id_badge()

    def _update_mod_id_badge(self) -> None:
        self.lbl_mod_id.configure(text=f"Mod ID: {self.project.meta.mod_id}  (v{self.project.meta.version})")

    # =========================================================================
    # Tab 2: Fireworks Editor
    # =========================================================================

    def _build_fireworks_tab(self) -> None:
        left = ttk.Frame(self.tab_fw, style="Card.TFrame", padding=10, width=240)
        left.pack(side="left", fill="y", padx=(0, 10))
        left.pack_propagate(False)

        ttk.Label(left, text="Fireworks in Mod", style="Card.TLabel", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.lb_fw = tk.Listbox(left, bg=SURFACE2, fg=FG, selectbackground=ACCENT, selectforeground="#000", relief="flat")
        self.lb_fw.pack(fill="both", expand=True, pady=8)
        self.lb_fw.bind("<<ListboxSelect>>", self._on_fw_selected)

        b_row = ttk.Frame(left, style="Card.TFrame")
        b_row.pack(fill="x")
        ttk.Button(b_row, text="+ Add", command=self._add_firework).pack(side="left", expand=True, fill="x", padx=(0, 3))
        ttk.Button(b_row, text="Dup", command=self._dup_firework).pack(side="left", expand=True, fill="x", padx=3)
        ttk.Button(b_row, text="Del", command=self._del_firework).pack(side="left", expand=True, fill="x", padx=(3, 0))

        # Right scrollable editor
        right = ttk.Frame(self.tab_fw, style="Card.TFrame", padding=12)
        right.pack(side="left", fill="both", expand=True)

        self.fw_vars = {
            "name": tk.StringVar(),
            "slug": tk.StringVar(),
            "maker": tk.StringVar(),
            "part_number": tk.StringVar(),
            "tags": tk.StringVar(),
            "type": tk.StringVar(),
            "hazard": tk.StringVar(),
            "shot_size": tk.DoubleVar(value=3.0),
            "size_unit": tk.StringVar(),
            "shot_count": tk.IntVar(value=1),
            "pattern": tk.StringVar(),
            "lift_time": tk.DoubleVar(value=2.4),
            "duration": tk.DoubleVar(value=4.0),
            "burst_height": tk.DoubleVar(value=80.0),
            "safety_dist": tk.DoubleVar(value=65.0),
            "nec": tk.DoubleVar(value=130.0),
            "comet": tk.BooleanVar(value=True),
            "mine": tk.BooleanVar(value=False),
            "accent": tk.StringVar(value="#ffc740"),
            "desc": tk.StringVar(),
        }

        grid = ttk.Frame(right, style="Card.TFrame")
        grid.pack(fill="x")
        self._add_entry_pair(grid, 0, 0, "Display Name:", self.fw_vars["name"])
        self._add_entry_pair(grid, 0, 2, "Slug / File ID:", self.fw_vars["slug"])
        self._add_entry_pair(grid, 1, 0, "Maker / Brand:", self.fw_vars["maker"])
        self._add_entry_pair(grid, 1, 2, "Part Number:", self.fw_vars["part_number"])
        self._add_combo_pair(grid, 2, 0, "Firework Type:", self.fw_vars["type"], [t[1] for t in core.FIREWORK_TYPES])
        self._add_combo_pair(grid, 2, 2, "Hazard Class:", self.fw_vars["hazard"], [h[1] for h in core.HAZARD_CLASSES])
        self._add_entry_pair(grid, 3, 0, "Shot Size:", self.fw_vars["shot_size"])
        self._add_combo_pair(grid, 3, 2, "Size Unit:", self.fw_vars["size_unit"], [u[1] for u in core.SIZE_UNITS])
        self._add_entry_pair(grid, 4, 0, "Shot Count:", self.fw_vars["shot_count"])
        self._add_combo_pair(grid, 4, 2, "Firing Pattern:", self.fw_vars["pattern"], [p[1] for p in core.FIRING_PATTERNS])
        self._add_entry_pair(grid, 5, 0, "Lift Time (s):", self.fw_vars["lift_time"])
        self._add_entry_pair(grid, 5, 2, "Duration (s):", self.fw_vars["duration"])
        self._add_entry_pair(grid, 6, 0, "Burst Height (m):", self.fw_vars["burst_height"])
        self._add_entry_pair(grid, 6, 2, "Safety Dist (m):", self.fw_vars["safety_dist"])
        self._add_entry_pair(grid, 7, 0, "NEC Weight (g):", self.fw_vars["nec"])
        self._add_entry_pair(grid, 7, 2, "Tags (comma):", self.fw_vars["tags"])
        self._add_entry_pair(grid, 8, 0, "Description:", self.fw_vars["desc"], colspan=3)

        opt_row = ttk.Frame(right, style="Card.TFrame")
        opt_row.pack(fill="x", pady=(6, 8))
        ttk.Checkbutton(opt_row, text="Has Rising Comet Tail", variable=self.fw_vars["comet"]).pack(side="left", padx=(0, 12))
        ttk.Checkbutton(opt_row, text="Has Ground Mine Lift", variable=self.fw_vars["mine"]).pack(side="left", padx=(0, 12))
        self.btn_fw_accent = tk.Button(opt_row, text="Accent Color", bg="#ffc740", fg="#000", relief="flat", padx=8,
                                       command=lambda: self._pick_color(self.fw_vars["accent"], self.btn_fw_accent))
        self.btn_fw_accent.pack(side="left", padx=6)
        ttk.Button(opt_row, text="Apply Firework Changes", style="Accent.TButton", command=self._save_fw_form).pack(side="right")
        ttk.Button(opt_row, text="Preview .tres", command=self._preview_fw_tres).pack(side="right", padx=6)

        for c in (1, 3):
            grid.columnconfigure(c, weight=1)

        # Sub-effects section
        ttk.Separator(right, orient="horizontal").pack(fill="x", pady=6)
        eff_hdr = ttk.Frame(right, style="Card.TFrame")
        eff_hdr.pack(fill="x")
        ttk.Label(eff_hdr, text="Sub-Effects (Tail, Main Break, Pistil, Crackle...)", style="Card.TLabel", font=("Segoe UI", 9, "bold")).pack(side="left")
        ttk.Button(eff_hdr, text="+ Add Effect", command=self._add_effect).pack(side="right", padx=3)
        ttk.Button(eff_hdr, text="- Remove", command=self._del_effect).pack(side="right", padx=3)

        eff_body = ttk.Frame(right, style="Card.TFrame")
        eff_body.pack(fill="both", expand=True, pady=(6, 0))
        self.lb_eff = tk.Listbox(eff_body, width=26, height=6, bg=SURFACE2, fg=FG, selectbackground=ACCENT, selectforeground="#000", relief="flat")
        self.lb_eff.pack(side="left", fill="y", padx=(0, 10))
        self.lb_eff.bind("<<ListboxSelect>>", self._on_eff_selected)

        eg = ttk.Frame(eff_body, style="Card.TFrame")
        eg.pack(side="left", fill="both", expand=True)
        self.eff_vars = {
            "name": tk.StringVar(),
            "shape": tk.StringVar(),
            "duration": tk.DoubleVar(value=3.5),
            "delay": tk.DoubleVar(value=0.0),
            "spread": tk.DoubleVar(value=25.0),
            "primary": tk.StringVar(value="#ffd159"),
            "secondary": tk.StringVar(value="#ffffff"),
        }
        self._add_entry_pair(eg, 0, 0, "Effect Name:", self.eff_vars["name"])
        self._add_combo_pair(eg, 0, 2, "Shape:", self.eff_vars["shape"], [s[1] for s in core.EFFECT_SHAPES])
        self._add_entry_pair(eg, 1, 0, "Duration (s):", self.eff_vars["duration"])
        self._add_entry_pair(eg, 1, 2, "Delay (s):", self.eff_vars["delay"])
        self._add_entry_pair(eg, 2, 0, "Spread Radius (m):", self.eff_vars["spread"])

        ec_row = ttk.Frame(eg, style="Card.TFrame")
        ec_row.grid(row=2, column=2, columnspan=2, sticky="w", pady=4)
        self.btn_eff_pri = tk.Button(ec_row, text="Primary Color", bg="#ffd159", fg="#000", relief="flat", padx=8,
                                     command=lambda: self._pick_color(self.eff_vars["primary"], self.btn_eff_pri))
        self.btn_eff_pri.pack(side="left", padx=(0, 6))
        self.btn_eff_sec = tk.Button(ec_row, text="Secondary Color", bg="#ffffff", fg="#000", relief="flat", padx=8,
                                     command=lambda: self._pick_color(self.eff_vars["secondary"], self.btn_eff_sec))
        self.btn_eff_sec.pack(side="left", padx=(0, 6))
        ttk.Button(ec_row, text="Apply Effect", command=self._save_eff_form).pack(side="left")
        eg.columnconfigure(1, weight=1)
        eg.columnconfigure(3, weight=1)

    # =========================================================================
    # Tab 3: DMX Fixtures Editor
    # =========================================================================

    def _build_dmx_tab(self) -> None:
        left = ttk.Frame(self.tab_dmx, style="Card.TFrame", padding=10, width=240)
        left.pack(side="left", fill="y", padx=(0, 10))
        left.pack_propagate(False)

        ttk.Label(left, text="DMX Fixtures in Mod", style="Card.TLabel", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.lb_dmx = tk.Listbox(left, bg=SURFACE2, fg=FG, selectbackground=ACCENT, selectforeground="#000", relief="flat")
        self.lb_dmx.pack(fill="both", expand=True, pady=8)
        self.lb_dmx.bind("<<ListboxSelect>>", self._on_dmx_selected)

        b_row = ttk.Frame(left, style="Card.TFrame")
        b_row.pack(fill="x")
        ttk.Button(b_row, text="+ Add", command=self._add_dmx).pack(side="left", expand=True, fill="x", padx=(0, 3))
        ttk.Button(b_row, text="Dup", command=self._dup_dmx).pack(side="left", expand=True, fill="x", padx=3)
        ttk.Button(b_row, text="Del", command=self._del_dmx).pack(side="left", expand=True, fill="x", padx=(3, 0))

        right = ttk.Frame(self.tab_dmx, style="Card.TFrame", padding=12)
        right.pack(side="left", fill="both", expand=True)

        self.dmx_vars = {
            "name": tk.StringVar(),
            "slug": tk.StringVar(),
            "maker": tk.StringVar(),
            "model_number": tk.StringVar(),
            "type": tk.StringVar(),
            "channels": tk.IntVar(value=12),
            "channel_map": tk.StringVar(),
            "tags": tk.StringVar(),
            "desc": tk.StringVar(),
            "pan_range": tk.DoubleVar(value=540.0),
            "tilt_range": tk.DoubleVar(value=270.0),
            "min_angle": tk.DoubleVar(value=3.0),
            "max_angle": tk.DoubleVar(value=24.0),
            "def_angle": tk.DoubleVar(value=8.0),
            "beam_range": tk.DoubleVar(value=60.0),
            "energy": tk.DoubleVar(value=12.0),
            "opacity": tk.DoubleVar(value=0.55),
            "strobe_hz": tk.DoubleVar(value=20.0),
            "def_color": tk.StringVar(value="#bfe6ff"),
            "accent": tk.StringVar(value="#8c6bfa"),
            "has_dimmer": tk.BooleanVar(value=True),
            "has_rgb": tk.BooleanVar(value=True),
            "has_pt": tk.BooleanVar(value=True),
            "has_gobo": tk.BooleanVar(value=True),
            "has_strobe": tk.BooleanVar(value=True),
            "has_zoom": tk.BooleanVar(value=True),
            "has_prism": tk.BooleanVar(value=False),
            "is_flood": tk.BooleanVar(value=False),
        }

        g = ttk.Frame(right, style="Card.TFrame")
        g.pack(fill="x")
        self._add_entry_pair(g, 0, 0, "Fixture Name:", self.dmx_vars["name"])
        self._add_entry_pair(g, 0, 2, "Slug / File ID:", self.dmx_vars["slug"])
        self._add_entry_pair(g, 1, 0, "Maker:", self.dmx_vars["maker"])
        self._add_entry_pair(g, 1, 2, "Model #:", self.dmx_vars["model_number"])
        self._add_combo_pair(g, 2, 0, "Fixture Type:", self.dmx_vars["type"], [t[1] for t in core.DMX_FIXTURE_TYPES])
        self._add_entry_pair(g, 2, 2, "Channel Count:", self.dmx_vars["channels"])
        self._add_entry_pair(g, 3, 0, "Channel Map:", self.dmx_vars["channel_map"], colspan=3)
        self._add_entry_pair(g, 4, 0, "Pan Range (°):", self.dmx_vars["pan_range"])
        self._add_entry_pair(g, 4, 2, "Tilt Range (°):", self.dmx_vars["tilt_range"])
        self._add_entry_pair(g, 5, 0, "Min Beam (°):", self.dmx_vars["min_angle"])
        self._add_entry_pair(g, 5, 2, "Max Beam (°):", self.dmx_vars["max_angle"])
        self._add_entry_pair(g, 6, 0, "Default Beam (°):", self.dmx_vars["def_angle"])
        self._add_entry_pair(g, 6, 2, "Beam Range (m):", self.dmx_vars["beam_range"])
        self._add_entry_pair(g, 7, 0, "Light Energy:", self.dmx_vars["energy"])
        self._add_entry_pair(g, 7, 2, "Beam Opacity:", self.dmx_vars["opacity"])
        self._add_entry_pair(g, 8, 0, "Tags (comma):", self.dmx_vars["tags"])
        self._add_entry_pair(g, 8, 2, "Max Strobe (Hz):", self.dmx_vars["strobe_hz"])
        self._add_entry_pair(g, 9, 0, "Description:", self.dmx_vars["desc"], colspan=3)
        g.columnconfigure(1, weight=1)
        g.columnconfigure(3, weight=1)

        cap_row = ttk.Frame(right, style="Card.TFrame")
        cap_row.pack(fill="x", pady=10)
        for text, key in [
            ("Dimmer", "has_dimmer"), ("RGB Color", "has_rgb"), ("Pan/Tilt", "has_pt"),
            ("Gobo", "has_gobo"), ("Strobe", "has_strobe"), ("Zoom", "has_zoom"),
            ("Prism", "has_prism"), ("Ambient Flood", "is_flood"),
        ]:
            ttk.Checkbutton(cap_row, text=text, variable=self.dmx_vars[key]).pack(side="left", padx=(0, 8))

        act_row = ttk.Frame(right, style="Card.TFrame")
        act_row.pack(fill="x", pady=(6, 0))
        self.btn_dmx_def = tk.Button(act_row, text="Beam Color", bg="#bfe6ff", fg="#000", relief="flat", padx=8,
                                     command=lambda: self._pick_color(self.dmx_vars["def_color"], self.btn_dmx_def))
        self.btn_dmx_def.pack(side="left", padx=(0, 8))
        self.btn_dmx_acc = tk.Button(act_row, text="Accent Color", bg="#8c6bfa", fg="#fff", relief="flat", padx=8,
                                     command=lambda: self._pick_color(self.dmx_vars["accent"], self.btn_dmx_acc))
        self.btn_dmx_acc.pack(side="left")
        ttk.Button(act_row, text="Apply Fixture Changes", style="Accent.TButton", command=self._save_dmx_form).pack(side="right")
        ttk.Button(act_row, text="Preview .tres", command=self._preview_dmx_tres).pack(side="right", padx=6)

    # =========================================================================
    # Tab 4: Assets (3D Models, Textures, Gobos, Audio, ILDA Presets)
    # =========================================================================

    def _build_assets_tab(self) -> None:
        card = ttk.Frame(self.tab_assets, style="Card.TFrame", padding=14)
        card.pack(fill="both", expand=True)

        ttk.Label(
            card,
            text="Import custom 3D Models (.glb/.gltf/.tscn), Textures/Gobos/Icons (.png/.jpg/.webp), Audio (.wav/.ogg/.mp3), or ILDA Presets (.json/.ild):",
            style="Card.TLabel",
        ).pack(anchor="w", pady=(0, 10))

        btn_row = ttk.Frame(card, style="Card.TFrame")
        btn_row.pack(fill="x", pady=(0, 10))
        ttk.Button(btn_row, text="+ Add 3D Model", command=lambda: self._import_asset("models", [("3D Models", "*.glb *.gltf *.tscn *.obj")])).pack(side="left", padx=(0, 6))
        ttk.Button(btn_row, text="+ Add Texture / Gobo / Icon", command=lambda: self._import_asset("textures", [("Images", "*.png *.jpg *.jpeg *.webp *.svg")])).pack(side="left", padx=6)
        ttk.Button(btn_row, text="+ Add Audio Clip", command=lambda: self._import_asset("audio", [("Audio", "*.wav *.ogg *.mp3")])).pack(side="left", padx=6)
        ttk.Button(btn_row, text="+ Add ILDA Preset", command=lambda: self._import_asset("ilda", [("ILDA / Mapping", "*.json *.ild")])).pack(side="left", padx=6)
        ttk.Button(btn_row, text="Remove Selected", command=self._remove_selected_asset).pack(side="right")

        self.lb_assets = tk.Listbox(card, bg=SURFACE2, fg=FG, selectbackground=ACCENT, selectforeground="#000", relief="flat")
        self.lb_assets.pack(fill="both", expand=True)

    # =========================================================================
    # Tab 5: Validate & Export
    # =========================================================================

    def _build_export_tab(self) -> None:
        card = ttk.Frame(self.tab_export, style="Card.TFrame", padding=16)
        card.pack(fill="both", expand=True)

        ttk.Label(card, text="Validate & Package Mod for Mind Crippling Entertainment: The Suite", style="Card.TLabel", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        ttk.Label(
            card,
            text="Exports both an unpacked Godot Mod Loader folder (`mods-unpacked/<Author-ModName>/`) and a ready-to-share `.zip` mod archive.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(2, 12))

        row = ttk.Frame(card, style="Card.TFrame")
        row.pack(fill="x", pady=(0, 10))
        ttk.Button(row, text="Run Validator", command=self._run_validation_ui).pack(side="left", padx=(0, 8))
        ttk.Button(row, text="Export Mod Pack (.zip + Unpacked)...", style="Accent.TButton", command=self._export_mod_dialog).pack(side="left")

        self.txt_export_log = scrolledtext.ScrolledText(card, bg=SURFACE2, fg=FG, relief="flat", padx=10, pady=8)
        self.txt_export_log.pack(fill="both", expand=True)

    # =========================================================================
    # Form Helpers & Event Handlers
    # =========================================================================

    def _add_entry_pair(self, parent: ttk.Frame, row: int, col: int, label: str, var: tk.Variable, colspan: int = 1) -> None:
        ttk.Label(parent, text=label, style="Card.TLabel").grid(row=row, column=col, sticky="w", padx=(0 if col == 0 else 10, 6), pady=3)
        ttk.Entry(parent, textvariable=var).grid(row=row, column=col + 1, columnspan=colspan, sticky="ew", pady=3)

    def _add_combo_pair(self, parent: ttk.Frame, row: int, col: int, label: str, var: tk.StringVar, values: List[str]) -> None:
        ttk.Label(parent, text=label, style="Card.TLabel").grid(row=row, column=col, sticky="w", padx=(0 if col == 0 else 10, 6), pady=3)
        ttk.Combobox(parent, textvariable=var, values=values, state="readonly").grid(row=row, column=col + 1, sticky="ew", pady=3)

    def _pick_color(self, var: tk.StringVar, btn: tk.Button) -> None:
        chosen = colorchooser.askcolor(color=var.get(), parent=self)
        if chosen and chosen[1]:
            var.set(chosen[1])
            btn.configure(bg=chosen[1])

    @staticmethod
    def _enum_idx(items: List[Tuple[int, str]], label: str) -> int:
        for idx, name in items:
            if name == label:
                return idx
        return 0

    @staticmethod
    def _enum_label(items: List[Tuple[int, str]], val: int) -> str:
        for idx, name in items:
            if idx == val:
                return name
        return items[0][1]

    # --- Firework Handlers ---

    def _refresh_fw_list(self) -> None:
        self.lb_fw.delete(0, "end")
        for fw in self.project.fireworks:
            self.lb_fw.insert("end", fw.firework_name or fw.slug)
        if self.project.fireworks:
            self.sel_fw_idx = max(0, min(self.sel_fw_idx, len(self.project.fireworks) - 1))
            self.lb_fw.selection_set(self.sel_fw_idx)
            self._load_fw_form(self.project.fireworks[self.sel_fw_idx])

    def _on_fw_selected(self, _event: object = None) -> None:
        sel = self.lb_fw.curselection()
        if sel:
            self.sel_fw_idx = int(sel[0])
            self._load_fw_form(self.project.fireworks[self.sel_fw_idx])

    def _load_fw_form(self, fw: core.FireworkSpec) -> None:
        v = self.fw_vars
        v["name"].set(fw.firework_name)
        v["slug"].set(fw.slug)
        v["maker"].set(fw.maker)
        v["part_number"].set(fw.part_number)
        v["tags"].set(", ".join(fw.tags))
        v["type"].set(self._enum_label(core.FIREWORK_TYPES, fw.firework_type))
        v["hazard"].set(self._enum_label(core.HAZARD_CLASSES, fw.hazard_class))
        v["shot_size"].set(fw.shot_size)
        v["size_unit"].set(self._enum_label(core.SIZE_UNITS, fw.size_unit))
        v["shot_count"].set(fw.shot_count)
        v["pattern"].set(self._enum_label(core.FIRING_PATTERNS, fw.firing_pattern))
        v["lift_time"].set(fw.lift_time)
        v["duration"].set(fw.effect_duration)
        v["burst_height"].set(fw.burst_height_m)
        v["safety_dist"].set(fw.safety_distance_m)
        v["nec"].set(fw.net_explosive_weight_g)
        v["comet"].set(fw.has_comet_component)
        v["mine"].set(fw.has_mine_component)
        v["accent"].set(fw.accent_color_hex)
        v["desc"].set(fw.effect_description)
        self.btn_fw_accent.configure(bg=fw.accent_color_hex)
        self._refresh_eff_list(fw)

    def _save_fw_form(self) -> None:
        if not self.project.fireworks:
            return
        fw = self.project.fireworks[self.sel_fw_idx]
        v = self.fw_vars
        fw.firework_name = v["name"].get().strip() or "Unnamed Firework"
        fw.slug = core.slugify(v["slug"].get().strip() or fw.firework_name)
        fw.maker = v["maker"].get().strip()
        fw.part_number = v["part_number"].get().strip()
        fw.tags = [t.strip() for t in v["tags"].get().split(",") if t.strip()]
        fw.firework_type = self._enum_idx(core.FIREWORK_TYPES, v["type"].get())
        fw.hazard_class = self._enum_idx(core.HAZARD_CLASSES, v["hazard"].get())
        fw.shot_size = float(v["shot_size"].get())
        fw.size_unit = self._enum_idx(core.SIZE_UNITS, v["size_unit"].get())
        fw.shot_count = max(1, int(v["shot_count"].get()))
        fw.firing_pattern = self._enum_idx(core.FIRING_PATTERNS, v["pattern"].get())
        fw.lift_time = float(v["lift_time"].get())
        fw.effect_duration = float(v["duration"].get())
        fw.burst_height_m = float(v["burst_height"].get())
        fw.safety_distance_m = float(v["safety_dist"].get())
        fw.net_explosive_weight_g = float(v["nec"].get())
        fw.has_comet_component = bool(v["comet"].get())
        fw.has_mine_component = bool(v["mine"].get())
        fw.accent_color_hex = v["accent"].get()
        fw.effect_description = v["desc"].get().strip()
        self._refresh_fw_list()

    def _add_firework(self) -> None:
        n = len(self.project.fireworks) + 1
        self.project.fireworks.append(core.FireworkSpec(slug=f"custom_firework_{n}", firework_name=f"Custom Firework {n}", maker=self.project.meta.author))
        self.sel_fw_idx = len(self.project.fireworks) - 1
        self._refresh_fw_list()

    def _dup_firework(self) -> None:
        if not self.project.fireworks:
            return
        cp = copy.deepcopy(self.project.fireworks[self.sel_fw_idx])
        cp.slug += "_copy"
        cp.firework_name += " Copy"
        self.project.fireworks.append(cp)
        self.sel_fw_idx = len(self.project.fireworks) - 1
        self._refresh_fw_list()

    def _del_firework(self) -> None:
        if not self.project.fireworks:
            return
        del self.project.fireworks[self.sel_fw_idx]
        self._refresh_fw_list()

    def _refresh_eff_list(self, fw: core.FireworkSpec) -> None:
        self.lb_eff.delete(0, "end")
        for e in fw.effects:
            self.lb_eff.insert("end", e.effect_name or "Effect")
        if fw.effects:
            self.sel_eff_idx = max(0, min(self.sel_eff_idx, len(fw.effects) - 1))
            self.lb_eff.selection_set(self.sel_eff_idx)
            self._load_eff_form(fw.effects[self.sel_eff_idx])

    def _on_eff_selected(self, _e: object = None) -> None:
        if not self.project.fireworks:
            return
        sel = self.lb_eff.curselection()
        if sel:
            self.sel_eff_idx = int(sel[0])
            self._load_eff_form(self.project.fireworks[self.sel_fw_idx].effects[self.sel_eff_idx])

    def _load_eff_form(self, eff: core.FireworkEffectSpec) -> None:
        ev = self.eff_vars
        ev["name"].set(eff.effect_name)
        ev["shape"].set(self._enum_label(core.EFFECT_SHAPES, eff.effect_shape))
        ev["duration"].set(eff.effect_duration)
        ev["delay"].set(eff.start_delay)
        ev["spread"].set(eff.spread_radius_m)
        ev["primary"].set(eff.primary_color_hex)
        ev["secondary"].set(eff.secondary_color_hex)
        self.btn_eff_pri.configure(bg=eff.primary_color_hex)
        self.btn_eff_sec.configure(bg=eff.secondary_color_hex)

    def _save_eff_form(self) -> None:
        if not self.project.fireworks:
            return
        fw = self.project.fireworks[self.sel_fw_idx]
        if not fw.effects:
            return
        eff = fw.effects[self.sel_eff_idx]
        ev = self.eff_vars
        eff.effect_name = ev["name"].get().strip() or "Effect"
        eff.effect_shape = self._enum_idx(core.EFFECT_SHAPES, ev["shape"].get())
        eff.effect_duration = float(ev["duration"].get())
        eff.start_delay = float(ev["delay"].get())
        eff.spread_radius_m = float(ev["spread"].get())
        eff.primary_color_hex = ev["primary"].get()
        eff.secondary_color_hex = ev["secondary"].get()
        self._refresh_eff_list(fw)

    def _add_effect(self) -> None:
        if not self.project.fireworks:
            return
        fw = self.project.fireworks[self.sel_fw_idx]
        fw.effects.append(core.FireworkEffectSpec(effect_name=f"Effect {len(fw.effects) + 1}"))
        self.sel_eff_idx = len(fw.effects) - 1
        self._refresh_eff_list(fw)

    def _del_effect(self) -> None:
        if not self.project.fireworks:
            return
        fw = self.project.fireworks[self.sel_fw_idx]
        if len(fw.effects) > 1:
            del fw.effects[self.sel_eff_idx]
            self._refresh_eff_list(fw)

    # --- DMX Handlers ---

    def _refresh_dmx_list(self) -> None:
        self.lb_dmx.delete(0, "end")
        for fx in self.project.dmx_fixtures:
            self.lb_dmx.insert("end", fx.fixture_name or fx.slug)
        if self.project.dmx_fixtures:
            self.sel_dmx_idx = max(0, min(self.sel_dmx_idx, len(self.project.dmx_fixtures) - 1))
            self.lb_dmx.selection_set(self.sel_dmx_idx)
            self._load_dmx_form(self.project.dmx_fixtures[self.sel_dmx_idx])

    def _on_dmx_selected(self, _e: object = None) -> None:
        sel = self.lb_dmx.curselection()
        if sel:
            self.sel_dmx_idx = int(sel[0])
            self._load_dmx_form(self.project.dmx_fixtures[self.sel_dmx_idx])

    def _load_dmx_form(self, fx: core.DmxFixtureSpec) -> None:
        v = self.dmx_vars
        v["name"].set(fx.fixture_name)
        v["slug"].set(fx.slug)
        v["maker"].set(fx.maker)
        v["model_number"].set(fx.model_number)
        v["type"].set(self._enum_label(core.DMX_FIXTURE_TYPES, fx.fixture_type))
        v["channels"].set(fx.channel_footprint)
        v["channel_map"].set(", ".join(fx.channel_map))
        v["tags"].set(", ".join(fx.tags))
        v["desc"].set(fx.description)
        v["pan_range"].set(fx.pan_range_deg)
        v["tilt_range"].set(fx.tilt_range_deg)
        v["min_angle"].set(fx.min_beam_angle_deg)
        v["max_angle"].set(fx.max_beam_angle_deg)
        v["def_angle"].set(fx.default_beam_angle_deg)
        v["beam_range"].set(fx.beam_range_m)
        v["energy"].set(fx.max_light_energy)
        v["opacity"].set(fx.beam_opacity)
        v["strobe_hz"].set(fx.max_strobe_hz)
        v["def_color"].set(fx.default_color_hex)
        v["accent"].set(fx.accent_color_hex)
        v["has_dimmer"].set(fx.has_dimmer)
        v["has_rgb"].set(fx.has_color_rgb)
        v["has_pt"].set(fx.has_pan_tilt)
        v["has_gobo"].set(fx.has_gobo)
        v["has_strobe"].set(fx.has_strobe)
        v["has_zoom"].set(fx.has_zoom)
        v["has_prism"].set(fx.has_prism)
        v["is_flood"].set(fx.is_ambient_flood)
        self.btn_dmx_def.configure(bg=fx.default_color_hex)
        self.btn_dmx_acc.configure(bg=fx.accent_color_hex)

    def _save_dmx_form(self) -> None:
        if not self.project.dmx_fixtures:
            return
        fx = self.project.dmx_fixtures[self.sel_dmx_idx]
        v = self.dmx_vars
        fx.fixture_name = v["name"].get().strip() or "Unnamed DMX Fixture"
        fx.slug = core.slugify(v["slug"].get().strip() or fx.fixture_name)
        fx.maker = v["maker"].get().strip()
        fx.model_number = v["model_number"].get().strip()
        fx.fixture_type = self._enum_idx(core.DMX_FIXTURE_TYPES, v["type"].get())
        fx.channel_footprint = max(1, min(64, int(v["channels"].get())))
        fx.channel_map = [c.strip() for c in v["channel_map"].get().split(",") if c.strip()]
        fx.tags = [t.strip() for t in v["tags"].get().split(",") if t.strip()]
        fx.description = v["desc"].get().strip()
        fx.pan_range_deg = float(v["pan_range"].get())
        fx.tilt_range_deg = float(v["tilt_range"].get())
        fx.min_beam_angle_deg = float(v["min_angle"].get())
        fx.max_beam_angle_deg = float(v["max_angle"].get())
        fx.default_beam_angle_deg = float(v["def_angle"].get())
        fx.beam_range_m = float(v["beam_range"].get())
        fx.max_light_energy = float(v["energy"].get())
        fx.beam_opacity = float(v["opacity"].get())
        fx.max_strobe_hz = float(v["strobe_hz"].get())
        fx.default_color_hex = v["def_color"].get()
        fx.accent_color_hex = v["accent"].get()
        fx.has_dimmer = bool(v["has_dimmer"].get())
        fx.has_color_rgb = bool(v["has_rgb"].get())
        fx.has_pan_tilt = bool(v["has_pt"].get())
        fx.has_gobo = bool(v["has_gobo"].get())
        fx.has_strobe = bool(v["has_strobe"].get())
        fx.has_zoom = bool(v["has_zoom"].get())
        fx.has_prism = bool(v["has_prism"].get())
        fx.is_ambient_flood = bool(v["is_flood"].get())
        self._refresh_dmx_list()

    def _add_dmx(self) -> None:
        n = len(self.project.dmx_fixtures) + 1
        self.project.dmx_fixtures.append(core.DmxFixtureSpec(slug=f"custom_fixture_{n}", fixture_name=f"Custom DMX Fixture {n}", maker=self.project.meta.author))
        self.sel_dmx_idx = len(self.project.dmx_fixtures) - 1
        self._refresh_dmx_list()

    def _dup_dmx(self) -> None:
        if not self.project.dmx_fixtures:
            return
        cp = copy.deepcopy(self.project.dmx_fixtures[self.sel_dmx_idx])
        cp.slug += "_copy"
        cp.fixture_name += " Copy"
        self.project.dmx_fixtures.append(cp)
        self.sel_dmx_idx = len(self.project.dmx_fixtures) - 1
        self._refresh_dmx_list()

    def _del_dmx(self) -> None:
        if not self.project.dmx_fixtures:
            return
        del self.project.dmx_fixtures[self.sel_dmx_idx]
        self._refresh_dmx_list()

    # --- Assets ---

    def _import_asset(self, category: str, filetypes: List[Tuple[str, str]]) -> None:
        paths = filedialog.askopenfilenames(title=f"Select {category} files", filetypes=filetypes + [("All Files", "*.*")])
        for p in paths:
            fp = Path(p)
            self.project.assets.append(core.ImportedAssetSpec(category=category, source_path=str(fp), target_filename=fp.name))
        self._refresh_asset_list()

    def _remove_selected_asset(self) -> None:
        sel = self.lb_assets.curselection()
        if sel:
            del self.project.assets[int(sel[0])]
            self._refresh_asset_list()

    def _refresh_asset_list(self) -> None:
        self.lb_assets.delete(0, "end")
        for a in self.project.assets:
            self.lb_assets.insert("end", f"[{a.category}] {a.target_filename}  <-  {a.source_path}")

    # --- Previews, Save/Open & Export ---

    def _show_code_preview(self, title: str, content: str) -> None:
        win = tk.Toplevel(self)
        win.title(title)
        win.geometry("760x560")
        win.configure(bg=BG)
        txt = scrolledtext.ScrolledText(win, bg=SURFACE2, fg=FG, font=("Consolas", 10), padx=10, pady=8)
        txt.pack(fill="both", expand=True, padx=10, pady=10)
        txt.insert("1.0", content)
        txt.configure(state="disabled")

    def _preview_manifest(self) -> None:
        self._sync_meta_from_ui()
        txt = "=== manifest.json ===\n" + core.serialize_manifest_json(self.project.meta)
        txt += "\n=== mod_main.gd ===\n" + core.serialize_mod_main_gd(self.project.meta)
        self._show_code_preview("Mod Manifest & Entry Script Preview", txt)

    def _preview_fw_tres(self) -> None:
        self._save_fw_form()
        if self.project.fireworks:
            fw = self.project.fireworks[self.sel_fw_idx]
            self._show_code_preview(f"{fw.slug}.tres Preview", core.serialize_firework_tres(fw, self.project.meta.mod_id))

    def _preview_dmx_tres(self) -> None:
        self._save_dmx_form()
        if self.project.dmx_fixtures:
            fx = self.project.dmx_fixtures[self.sel_dmx_idx]
            self._show_code_preview(f"{fx.slug}.tres Preview", core.serialize_dmx_fixture_tres(fx, self.project.meta.mod_id))

    def _new_project(self) -> None:
        self.project = core.ModProject(fireworks=[core.FireworkSpec()], dmx_fixtures=[core.DmxFixtureSpec()])
        self.project_file = None
        self._load_meta_to_ui()
        self._refresh_fw_list()
        self._refresh_dmx_list()
        self._refresh_asset_list()

    def _save_project(self) -> None:
        self._sync_meta_from_ui()
        self._save_fw_form()
        self._save_dmx_form()
        path = filedialog.asksaveasfilename(
            title="Save Mod Creator Project",
            defaultextension=".mcemod.json",
            initialfile=f"{self.project.meta.mod_id}.mcemod.json",
            filetypes=[("MCE Mod Project", "*.mcemod.json"), ("JSON", "*.json")],
        )
        if not path:
            return
        self.project_file = Path(path)
        self.project_file.write_text(json.dumps(self.project.to_dict(), indent=2), encoding="utf-8")
        messagebox.showinfo("Saved", f"Saved mod project to:\n{self.project_file}")

    def _open_project(self) -> None:
        path = filedialog.askopenfilename(
            title="Open Mod Creator Project",
            filetypes=[("MCE Mod Project", "*.mcemod.json *.json")],
        )
        if not path:
            return
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        self.project = core.ModProject.from_dict(data)
        self.project_file = Path(path)
        self._load_meta_to_ui()
        self._refresh_fw_list()
        self._refresh_dmx_list()
        self._refresh_asset_list()

    def _run_validation_ui(self) -> List[str]:
        self._sync_meta_from_ui()
        self._save_fw_form()
        self._save_dmx_form()
        issues = core.validate_project(self.project)
        self.txt_export_log.delete("1.0", "end")
        if issues:
            self.txt_export_log.insert("end", "VALIDATION ISSUES FOUND:\n")
            for i in issues:
                self.txt_export_log.insert("end", f"  [!] {i}\n")
        else:
            self.txt_export_log.insert(
                "end",
                f"[OK] Mod '{self.project.meta.mod_id}' v{self.project.meta.version} passed validation!\n"
                f"     Fireworks: {len(self.project.fireworks)} | DMX Fixtures: {len(self.project.dmx_fixtures)} | Imported Assets: {len(self.project.assets)}\n",
            )
        return issues

    def _export_mod_dialog(self) -> None:
        issues = self._run_validation_ui()
        if issues:
            messagebox.showwarning("Validation Issues", "Please fix the validation issues shown in the Validate & Export tab first.")
            self.nb.select(self.tab_export)
            return
        out_dir = filedialog.askdirectory(title="Choose Output Folder for Mod Package")
        if not out_dir:
            return
        unpacked, zip_path = core.export_mod_package(self.project, Path(out_dir), create_zip=True)
        self.nb.select(self.tab_export)
        self.txt_export_log.insert("end", f"\n[SUCCESS] Exported unpacked mod:\n  {unpacked}\n")
        if zip_path:
            self.txt_export_log.insert("end", f"[SUCCESS] Exported Mod Loader ZIP:\n  {zip_path}\n")
        self.txt_export_log.insert("end", "\nInstall by dropping the .zip into your MCE: The Suite mods folder (or copying mods-unpacked/<ModID> into res://mods-unpacked/).\n")
        messagebox.showinfo("Mod Exported", f"Successfully exported mod pack!\n\nZIP: {zip_path}")


if __name__ == "__main__":
    app = ModCreatorApp()
    app.mainloop()
