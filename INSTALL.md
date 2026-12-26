# Installation & Raw Project Setup Guide

This guide is for users and developers who want to run **MCE: The Suite — Mod Creator** directly from the raw Python source code (or compile their own standalone `.exe` / Linux binary).

> **Don't want to install Python?** Download the precompiled **`MCE-TheSuite-ModCreator.exe`** from the GitHub **Releases** page and double-click it — no Python installation required!

---

## Requirements (Raw Python Project)

- **Python 3.9 or newer** (standard library only — **zero external `pip` dependencies** required to run the GUI!)
- **Tkinter** (included automatically with official Python installers on Windows & macOS; separate system package on some Linux distros)

---

## 1. Windows (Raw Project)

1. Download and install **Python 3** from https://www.python.org/downloads/
   - **Important:** Check **"Add python.exe to PATH"** on the first installer screen, and keep **tcl/tk and IDLE** checked.
2. Clone or download this repository:
   ```powershell
   git clone https://github.com/<your-org>/mce-suite-mod-creator.git
   cd mce-suite-mod-creator
   ```
3. Launch the Mod Creator:
   - Double-click **`run_windows.bat`**, **or**
   - Run from PowerShell / Command Prompt:
     ```powershell
     python mod_creator.py
     ```

---

## 2. Linux (Raw Project)

1. Install Python 3 and Tkinter using your distro's package manager:
   - **Ubuntu / Debian / Linux Mint / Raspberry Pi OS:**
     ```bash
     sudo apt update && sudo apt install -y python3 python3-tk git
     ```
   - **Fedora:**
     ```bash
     sudo dnf install -y python3 python3-tkinter git
     ```
   - **Arch Linux / Manjaro:**
     ```bash
     sudo pacman -S --needed python tk git
     ```
2. Clone and run:
   ```bash
   git clone https://github.com/<your-org>/mce-suite-mod-creator.git
   cd mce-suite-mod-creator
   chmod +x run_linux.sh
   ./run_linux.sh
   ```

---

## 3. macOS (Raw Project)

1. Install Python 3 from https://www.python.org/downloads/macos/ (includes Tkinter) or via Homebrew (`brew install python python-tk`).
2. Clone and run:
   ```bash
   git clone https://github.com/<your-org>/mce-suite-mod-creator.git
   cd mce-suite-mod-creator
   python3 mod_creator.py
   ```

---

## 4. Compiling Your Own Standalone Executable (No Python Needed for End Users)

### Windows (`.exe`)
Double-click **`build_exe_windows.bat`** (or run `.\build_exe_windows.bat` in PowerShell).  
It creates a temporary `.build_venv`, installs PyInstaller, and outputs:
```text
dist/MCE-TheSuite-ModCreator.exe
```

### Linux
```bash
chmod +x build_linux.sh
./build_linux.sh
```
Outputs:
```text
dist/MCE-TheSuite-ModCreator
```

### Multi-Platform Release Builder (Windows + WSL Ubuntu + `7z` Archives)
If you have **WSL (Ubuntu)** and **`7z`** on your Windows `PATH`, run:
```powershell
.\build_all_releases.bat
```
*(Automatically versions as **`Year.Month.Day.Commit`** — e.g. `2026.12.26.0`, matching MCE: The Suite — or pass `-Version 2026.12.26.1` to override.)*

This runs unit tests, compiles the Windows `.exe`, compiles the Ubuntu Linux binary via WSL, and creates all recommended release archives + `SHA256SUMS.txt` in `dist/`:
- `MCE-TheSuite-ModCreator-v<Year.Month.Day.Commit>-win64.zip` & `.7z`
- `MCE-TheSuite-ModCreator-v<Year.Month.Day.Commit>-ubuntu-x64.tar.gz` & `.7z`
- `MCE-TheSuite-ModCreator-v<Year.Month.Day.Commit>-source.zip`
- `MCE-TheSuite-ModCreator-v<Year.Month.Day.Commit>-all-in-one.zip` & `.7z`
- `SHA256SUMS.txt`

---

## 5. Running the Unit Tests

```bash
python -m unittest discover -s tests -v
```
