# Mind Crippling Entertainment: The Suite — Standalone Mod Creator

A lightweight, cross-platform, **zero-dependency** GUI tool for creating, validating, and packaging custom mods and addons for **Mind Crippling Entertainment: The Suite** (`MCE: The Suite`).

Creators can build, copyright, distribute, and even **sell their own addons/mods** (per the MCE: The Suite License Agreement, without claiming any base project assets or code as their own).

---

## Features

- **Firework Creator (`BaseFirework` + `FireworkEffectEntry` `.tres`):**
  - Supports all 15 firework types (Shell, Comet, Mine, Cake, Fountain, Roman Candle, Slice, Single Shot, Gerb, Wheel, Lance, Rocket, Waterfall, Strobe Pot, Custom), hazard classes (`1.3G`, `1.4G`, `1.4G Pro`, `1.4S`, `1.1G`), firing patterns, lift/burst/safety specs, and **multi-layer sub-effects** (rising tail, main break, pistil, crackle, strobe, etc.) with interactive color pickers.
- **DMX Fixture Creator (`BaseDmxFixture` `.tres`):**
  - Supports Moving Head Beam/Spot/Wash, Strobes, LED Par Cans, Audience Blinders, Laser Beams, and Custom fixtures with configurable DMX channel footprints (`1–64`), custom channel maps, optical beam angles, pan/tilt ranges, strobe rates, and capability flags.
- **3D Models, Textures, Gobos, Audio & ILDA Presets Importer:**
  - Bundle `.glb`/`.gltf`/`.tscn` 3D models, `.png`/`.jpg`/`.webp` textures/gobos/icons, `.wav`/`.ogg`/`.mp3` audio clips, and `.json`/`.ild` laser presets straight into your mod package.
- **Live `.tres` / `manifest.json` / `mod_main.gd` Preview & Validator:**
  - Inspect generated Godot 4 resource files and catch duplicate IDs or missing files before exporting.
- **One-Click Mod Loader Packager:**
  - Exports both an unpacked `mods-unpacked/<Author-ModName>/` directory and a ready-to-share `<Author-ModName>-<version>.zip` archive.

---

## Quick Start

### Option A: Standalone `.exe` (No Python Required)
Download **`MCE-TheSuite-ModCreator.exe`** from GitHub Releases and double-click it — or build your own single-file `.exe` anytime by running **`build_exe_windows.bat`** (Windows) or **`./build_linux.sh`** (Linux).

### Option B: Run from Raw Python Source (Zero Dependencies — Python 3.9+)
See **[INSTALL.md](INSTALL.md)** for full Windows, Linux, and macOS setup instructions.

#### Windows
Double-click `run_windows.bat` or run:
```powershell
python mod_creator.py
```

#### Linux / macOS
```bash
chmod +x run_linux.sh
./run_linux.sh
```
*(On Debian/Ubuntu, if Tkinter is not installed yet: `sudo apt install python3-tk`.)*

---

## Generated Mod Package Structure

```text
mods-unpacked/
└── AuthorName-ModName/
    ├── manifest.json          # Godot Mod Loader manifest
    ├── mod_main.gd            # Auto-registers fireworks/ and dmx/ directories
    ├── fireworks/
    │   └── my_shell.tres      # Auto-discovered by FireworkRegistry
    ├── dmx/
    │   └── my_beam.tres       # Auto-discovered by DmxFixtureRegistry
    ├── models/                # Optional imported 3D models (.glb/.gltf/.tscn)
    ├── textures/              # Optional imported textures, gobos, icons
    ├── audio/                 # Optional imported sound effects
    └── ilda/                  # Optional imported ILDA laser presets
```

---

## Running Unit Tests

```bash
python -m unittest discover -s tests -v
```

---

## License

This Mod Creator tool is licensed under the **MIT License** (see `LICENSE`).  
**Mind Crippling Entertainment: The Suite** is © 2026 Mind Crippling Entertainment LLC.
