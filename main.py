import os
import json
import re
import time
import shutil
import sys
import winreg
import ctypes
from tkinter import filedialog, messagebox
try:
    import customtkinter as ctk
except ImportError as exc:
    raise SystemExit(
        "CustomTkinter is required for this interface. Install dependencies with: "
        "pip install customtkinter pillow"
    ) from exc
from PIL import Image, ImageDraw, ImageOps
import subprocess
import threading

def _get_local_low_dir():
    try:
        from ctypes import wintypes

        class GUID(ctypes.Structure):
            _fields_ = [
                ("Data1", wintypes.DWORD),
                ("Data2", wintypes.WORD),
                ("Data3", wintypes.WORD),
                ("Data4", ctypes.c_ubyte * 8),
            ]

        # FOLDERID_LocalAppDataLow = {A520A1A4-1780-4FF6-BD18-167343C5AF16}
        folder_id = GUID(
            0xA520A1A4, 0x1780, 0x4FF6,
            (ctypes.c_ubyte * 8)(0xBD, 0x18, 0x16, 0x73, 0x43, 0xC5, 0xAF, 0x16),
        )
        shell32 = ctypes.WinDLL("shell32", use_last_error=True)
        ole32 = ctypes.WinDLL("ole32", use_last_error=True)
        shell32.SHGetKnownFolderPath.argtypes = [
            ctypes.POINTER(GUID), wintypes.DWORD, wintypes.HANDLE,
            ctypes.POINTER(ctypes.c_void_p),
        ]
        shell32.SHGetKnownFolderPath.restype = ctypes.c_long
        ole32.CoTaskMemFree.argtypes = [ctypes.c_void_p]
        ole32.CoTaskMemFree.restype = None

        path_ptr = ctypes.c_void_p()
        if shell32.SHGetKnownFolderPath(
                ctypes.byref(folder_id), 0, None, ctypes.byref(path_ptr)) == 0:
            try:
                if path_ptr.value:
                    return ctypes.wstring_at(path_ptr.value)
            finally:
                ole32.CoTaskMemFree(path_ptr)
    except (AttributeError, OSError, TypeError, ValueError):
        pass

    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return os.path.normpath(os.path.join(local_app_data, os.pardir, "LocalLow"))
    return os.path.join(os.path.expanduser("~"), "AppData", "LocalLow")

APP_NAME = "MellowDesk"
APP_DATA_DIR = os.path.join(_get_local_low_dir(), APP_NAME)
FAVORITES_FILE = os.path.join(APP_DATA_DIR, "favorites.json")
WALLPAPER_ENGINE_PATH_FILE = os.path.join(APP_DATA_DIR, "wallpaper_engine_path.txt")

# Utility Functions

def hex_to_bgr(hex_color: str) -> int:
    rgb = int(hex_color.lstrip('#'), 16)
    bgr = ((rgb & 0xFF) << 16) | (rgb & 0xFF00) | ((rgb >> 16) & 0xFF)
    return bgr

def reverse_hex(hex_color: str) -> str:
    hex_color = hex_color.lstrip('#')
    r = hex_color[0:2]
    g = hex_color[2:4]
    b = hex_color[4:6]
    return f"#{b}{g}{r}"

def hex_to_bgra_bytes(hex_color: str) -> bytes:
    hex_color = hex_color.lstrip('#')
    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)
    return bytes([b, g, r, 0xAA])

def darken_color(hex_color: str, factor=0.85) -> str:
    hex_color = hex_color.lstrip("#")
    r = max(0, int(int(hex_color[0:2], 16) * factor))
    g = max(0, int(int(hex_color[2:4], 16) * factor))
    b = max(0, int(int(hex_color[4:6], 16) * factor))
    return f"#{r:02x}{g:02x}{b:02x}"

def add_hover_effect(widget, base_color: str):
    darker = darken_color(base_color)
    widget.bind("<Enter>", lambda e: widget.config(bg=darker))
    widget.bind("<Leave>", lambda e: widget.config(bg=base_color))

def is_valid_hex(s: str) -> bool:
    if not s or len(s) != 7 or not s.startswith("#"): 
        return False
    try:
        int(s[1:], 16)
        return True
    except ValueError:
        return False

def hex_to_rgb_string(h: str) -> str:
    """#RRGGBB -> 'R G B'"""
    h = h.lstrip("#")
    r = int(h[0:2], 16)
    g = int(h[2:4], 16)
    b = int(h[4:6], 16)
    return f"{r} {g} {b}"

def rgb_string_to_hex(s: str) -> str:
    """'R G B' -> #RRGGBB"""
    try:
        parts = [int(p) for p in s.split()]
        if len(parts) != 3:
            return "#000000"
        r, g, b = parts
        return f"#{r:02x}{g:02x}{b:02x}"
    except Exception:
        return "#000000"


def _ensure_app_data_dir():
    os.makedirs(APP_DATA_DIR, exist_ok=True)
    return APP_DATA_DIR


def _legacy_app_dir():
    """Return the data location used by an older standalone MellowDesk build."""
    if not getattr(sys, "frozen", False):
        return None
    return os.path.dirname(os.path.abspath(sys.executable))


def _copy_legacy_data_file(file_name):
    """Copy one legacy data file into LocalLow without overwriting newer data."""
    legacy_dir = _legacy_app_dir()
    if not legacy_dir:
        return None
    source = os.path.join(legacy_dir, file_name)
    destination = os.path.join(APP_DATA_DIR, file_name)
    if not os.path.isfile(source) or os.path.exists(destination):
        return None
    try:
        _ensure_app_data_dir()
        shutil.copy2(source, destination)
        return destination
    except OSError:
        return None

def load_favorites():
    _copy_legacy_data_file("favorites.json")
    if os.path.exists(FAVORITES_FILE):
        try:
            with open(FAVORITES_FILE, "r", encoding="utf-8") as f:
                favorites = json.load(f)
            return favorites if isinstance(favorites, list) else []
        except Exception:
            return []
    return []

def save_favorites(favorites):
    try:
        _ensure_app_data_dir()
        with open(FAVORITES_FILE, "w", encoding="utf-8") as f:
            json.dump(favorites, f, indent=4)
    except Exception:
        pass

# Modern Color Picker with Favorites + Hue/Saturation
def open_modern_color_picker(initial_color="#0078D7", callback=None):
    ui.open_color_picker(initial_color, callback)

# Wallpaper Engine Integration

wallpaper_engine_path_file = WALLPAPER_ENGINE_PATH_FILE
_live_we_info = None

def _read_we_registry_values():
    values = {}
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\WallpaperEngine") as key:
            for index in range(winreg.QueryInfoKey(key)[1]):
                name, value, _ = winreg.EnumValue(key, index)
                if isinstance(value, str):
                    values[name.lower()] = os.path.expandvars(os.path.expanduser(value.strip()))
    except OSError:
        pass
    return values

def _steam_library_paths():
    roots = []
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
            steam_path, _ = winreg.QueryValueEx(key, "SteamPath")
            if isinstance(steam_path, str) and steam_path.strip():
                roots.append(os.path.normpath(os.path.expandvars(steam_path.strip())))
    except OSError:
        pass

    libraries = []
    for root in roots:
        if root not in libraries:
            libraries.append(root)
        vdf_path = os.path.join(root, "steamapps", "libraryfolders.vdf")
        try:
            with open(vdf_path, "r", encoding="utf-8-sig") as file:
                content = file.read()
            for value in re.findall(r'"(?:path|\d+)"\s*"([^"]+)"', content):
                library = os.path.normpath(value.replace("\\\\", "\\"))
                if library not in libraries:
                    libraries.append(library)
        except OSError:
            continue
    return libraries

def _saved_we_path():
    _copy_legacy_data_file("wallpaper_engine_path.txt")
    try:
        with open(wallpaper_engine_path_file, "r", encoding="utf-8-sig") as file:
            path = os.path.expandvars(os.path.expanduser(file.read().strip().strip('"')))
        return os.path.normpath(path) if path else None
    except OSError:
        return None

def _get_running_we_exe_path():
    """Find Wallpaper Engine's exact running executable path using Toolhelp APIs."""
    try:
        from ctypes import wintypes

        class PROCESSENTRY32W(ctypes.Structure):
            _fields_ = [
                ("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
                ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long),
                ("dwFlags", wintypes.DWORD), ("szExeFile", wintypes.WCHAR * 260),
            ]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
        kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        kernel32.Process32FirstW.restype = wintypes.BOOL
        kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        kernel32.Process32NextW.restype = wintypes.BOOL
        kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.QueryFullProcessImageNameW.argtypes = [
            wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
            ctypes.POINTER(wintypes.DWORD)]
        kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL
        snapshot = kernel32.CreateToolhelp32Snapshot(0x00000002, 0)
        invalid_handle = ctypes.c_void_p(-1).value
        if snapshot == invalid_handle:
            return None
        try:
            entry = PROCESSENTRY32W()
            entry.dwSize = ctypes.sizeof(entry)
            has_entry = kernel32.Process32FirstW(snapshot, ctypes.byref(entry))
            while has_entry:
                image_name = entry.szExeFile.lower()
                if image_name in ("wallpaper64.exe", "wallpaper32.exe"):
                    process = kernel32.OpenProcess(0x1000, False, entry.th32ProcessID)
                    if process:
                        try:
                            buffer = ctypes.create_unicode_buffer(32768)
                            length = wintypes.DWORD(len(buffer))
                            if kernel32.QueryFullProcessImageNameW(
                                    process, 0, buffer, ctypes.byref(length)):
                                return os.path.normpath(buffer.value)
                        finally:
                            kernel32.CloseHandle(process)
                has_entry = kernel32.Process32NextW(snapshot, ctypes.byref(entry))
        finally:
            kernel32.CloseHandle(snapshot)
    except (AttributeError, OSError, TypeError, ValueError):
        return None
    return None

def _steam_we_config_paths():
    for library in _steam_library_paths():
        yield os.path.join(library, "steamapps", "common", "wallpaper_engine", "config.json")

def get_wallpaper_engine_exe():
    saved_path = _saved_we_path()
    if saved_path and os.path.isfile(saved_path):
        if saved_path.lower().endswith(".exe"):
            return saved_path
        if os.path.basename(saved_path).lower() == "config.json":
            for executable in ("wallpaper64.exe", "wallpaper32.exe"):
                candidate = os.path.join(os.path.dirname(saved_path), executable)
                if os.path.isfile(candidate):
                    return candidate

    running_path = _get_running_we_exe_path()
    if running_path and os.path.isfile(running_path):
        return running_path

    for config_path in _steam_we_config_paths():
        for executable in ("wallpaper64.exe", "wallpaper32.exe"):
            candidate = os.path.join(os.path.dirname(config_path), executable)
            if os.path.isfile(candidate):
                return candidate

    registry_values = _read_we_registry_values()
    install_path = registry_values.get("installpath")
    if install_path:
        for executable in ("wallpaper64.exe", "wallpaper32.exe"):
            candidate = os.path.join(install_path, executable)
            if os.path.isfile(candidate):
                return candidate
    standard_dir = r"C:\Program Files (x86)\Steam\steamapps\common\wallpaper_engine"
    for executable in ("wallpaper64.exe", "wallpaper32.exe"):
        candidate = os.path.join(standard_dir, executable)
        if os.path.isfile(candidate):
            return candidate
    return None

def prompt_for_wallpaper_engine():
    path = filedialog.askopenfilename(title=APP_NAME,
                                      filetypes=[("Executable Files", "*.exe")])
    if path and os.path.isfile(path):
        try:
            _ensure_app_data_dir()
            with open(wallpaper_engine_path_file, "w", encoding="utf-8") as f:
                f.write(path)
        except OSError as error:
            messagebox.showerror(APP_NAME, f"Could not save the Wallpaper Engine location:\n{error}")
        return path
    return None

def launch_wallpaper_engine():
    exe_path = get_wallpaper_engine_exe()
    if not exe_path:
        exe_path = prompt_for_wallpaper_engine()
    if exe_path:
        try:
            subprocess.Popen([exe_path],
                             creationflags=getattr(subprocess, "DETACHED_PROCESS", 0) |
                             getattr(subprocess, "CREATE_NO_WINDOW", 0),
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Failed to launch Wallpaper Engine:\n{e}")
    else:
        messagebox.showwarning(APP_NAME, "Could not find or launch Wallpaper Engine.")

def get_wallpaper_engine_config_path():
    saved_path = _saved_we_path()
    if saved_path and os.path.isfile(saved_path):
        if os.path.basename(saved_path).lower() == "config.json":
            return saved_path
        if saved_path.lower().endswith(".exe"):
            custom_config = os.path.join(os.path.dirname(saved_path), "config.json")
            if os.path.isfile(custom_config):
                return custom_config

    running_path = _get_running_we_exe_path()
    if running_path:
        live_config = os.path.join(os.path.dirname(running_path), "config.json")
        if os.path.isfile(live_config):
            return live_config

    for candidate in _steam_we_config_paths():
        if os.path.isfile(candidate):
            return candidate

    registry_values = _read_we_registry_values()
    install_path = registry_values.get("installpath")
    if install_path:
        registry_config = os.path.join(install_path, "config.json")
        if os.path.isfile(registry_config):
            return registry_config
    standard_config = os.path.join(
        r"C:\Program Files (x86)\Steam\steamapps\common\wallpaper_engine", "config.json")
    if os.path.isfile(standard_config):
        return standard_config
    return None

def read_we_config(path=None):
    path = path or get_wallpaper_engine_config_path()
    if not path:
        return None
    for attempt in range(3):
        try:
            with open(path, "r", encoding="utf-8-sig") as file:
                parsed = json.load(file)
            return parsed if isinstance(parsed, dict) else None
        except (OSError, UnicodeError, json.JSONDecodeError):
            if attempt < 2:
                time.sleep(0.1)
    return None

def resolve_we_wallpaper_info(target_path):
    """Resolve a Wallpaper Engine project path or file within a project folder."""
    if not isinstance(target_path, str) or not target_path.strip():
        return None
    target_path = os.path.abspath(os.path.expanduser(target_path.strip()))
    if os.path.basename(target_path).lower() == "project.json":
        project_json = target_path
        project_dir = os.path.dirname(target_path)
    else:
        project_dir = target_path if os.path.isdir(target_path) else os.path.dirname(target_path)
        project_json = os.path.join(project_dir, "project.json")
        current = project_dir
        while not os.path.isfile(project_json):
            parent = os.path.dirname(current)
            if parent == current:
                break
            current = parent
            candidate = os.path.join(current, "project.json")
            if os.path.isfile(candidate):
                project_dir, project_json = current, candidate
                break

    if not os.path.isdir(project_dir):
        return None
    project_data = {}
    for attempt in range(3):
        try:
            with open(project_json, "r", encoding="utf-8-sig") as file:
                data = json.load(file)
            if isinstance(data, dict):
                project_data = data
            break
        except (OSError, UnicodeError, json.JSONDecodeError):
            if attempt < 2:
                time.sleep(0.1)

    title = project_data.get("title")
    if not isinstance(title, str) or not title.strip():
        title = os.path.basename(os.path.normpath(project_dir)) or "Wallpaper Engine wallpaper"
    wallpaper_type = project_data.get("type", "Unknown")
    if not isinstance(wallpaper_type, str) or not wallpaper_type.strip():
        wallpaper_type = "Unknown"

    preview_path = None
    preview_name = project_data.get("preview")
    if isinstance(preview_name, str) and preview_name.strip():
        candidate = os.path.abspath(os.path.join(project_dir, preview_name.strip()))
        try:
            if os.path.commonpath((project_dir, candidate)) == project_dir and os.path.isfile(candidate):
                preview_path = candidate
        except ValueError:
            pass
    if not preview_path:
        try:
            by_lower_name = {name.lower(): name for name in os.listdir(project_dir)}
            for name in ("preview.jpg", "preview.png", "preview.gif"):
                actual_name = by_lower_name.get(name)
                if actual_name:
                    preview_path = os.path.join(project_dir, actual_name)
                    break
        except OSError:
            pass

    workshop_id = project_data.get("workshopid", project_data.get("workshop_id"))
    if workshop_id is None:
        for folder in (os.path.basename(project_dir), os.path.basename(os.path.dirname(project_dir))):
            if folder.isdigit():
                workshop_id = folder
                break
    return {
        "title": title.strip(),
        "type": wallpaper_type.strip().title(),
        "project_path": project_json,
        "preview_image_path": preview_path,
        "workshop_id": str(workshop_id) if workshop_id is not None else "",
    }

def _case_insensitive_get(mapping, name, default=None):
    if not isinstance(mapping, dict):
        return default
    name = name.lower()
    return next((value for key, value in mapping.items()
                 if str(key).lower() == name), default)

def get_active_we_wallpaper_path(config=None):
    config = config if isinstance(config, dict) else read_we_config()
    if not isinstance(config, dict):
        return None
    user_configs = [config]
    user_configs.extend(value for value in config.values() if isinstance(value, dict))
    selections = []
    seen_selections = set()
    for user_config in user_configs:
        general = _case_insensitive_get(user_config, "general", {})
        wallpaper_config = _case_insensitive_get(general, "wallpaperconfig", {})
        selected = _case_insensitive_get(wallpaper_config, "selectedwallpapers", {})
        if isinstance(selected, dict) and id(selected) not in seen_selections:
            seen_selections.add(id(selected))
            selections.append(selected)

    monitor_entries = []
    for selected in selections:
        for monitor, entry in selected.items():
            monitor_text = str(monitor)
            normalized_monitor = monitor_text.lower()
            match = re.search(r"\d+", monitor_text)
            if normalized_monitor == "monitor0":
                priority = 0
            elif normalized_monitor == "monitor1":
                priority = 1
            elif normalized_monitor == "primary":
                priority = 2
            else:
                priority = 3
            monitor_entries.append((priority, int(match.group()) if match else 999, entry))
    monitor_entries.sort(key=lambda item: (item[0], item[1]))

    config_path = get_wallpaper_engine_config_path()
    base_dirs = []
    if config_path:
        config_dir = os.path.dirname(config_path)
        base_dirs.extend((config_dir, os.path.dirname(config_dir)))
    running_path = _get_running_we_exe_path()
    if running_path:
        running_dir = os.path.dirname(running_path)
        base_dirs.extend((running_dir, os.path.dirname(running_dir)))
    for path in _steam_we_config_paths():
        install_dir = os.path.dirname(path)
        steamapps_dir = os.path.dirname(os.path.dirname(install_dir))
        base_dirs.extend((install_dir, steamapps_dir,
                          os.path.join(steamapps_dir, "workshop", "content", "431960")))
    base_dirs = list(dict.fromkeys(os.path.normpath(path) for path in base_dirs))

    fallback_path = None
    for _, _, entry in monitor_entries:
        candidates = []
        if isinstance(entry, str) and entry.strip():
            candidates.append(entry.strip())
        elif isinstance(entry, dict):
            for field in ("file", "path", "project", "project_path", "wallpaper"):
                value = _case_insensitive_get(entry, field)
                if isinstance(value, str) and value.strip():
                    candidates.append(value)
        for raw_path in candidates:
            normalized = os.path.normpath(os.path.expandvars(
                os.path.expanduser(raw_path.strip().replace("/", os.sep).replace("\\", os.sep))))
            path_options = [normalized] if os.path.isabs(normalized) else [
                os.path.abspath(os.path.join(base_dir, normalized)) for base_dir in base_dirs]
            if not os.path.isabs(normalized) and not base_dirs:
                path_options = [os.path.abspath(normalized)]
            for path in path_options:
                current = path if os.path.isdir(path) else os.path.dirname(path)
                allowed_roots = []
                for base_dir in base_dirs:
                    try:
                        if os.path.commonpath((base_dir, os.path.abspath(path))) == base_dir:
                            allowed_roots.append(base_dir)
                    except ValueError:
                        continue
                allowed_root = max(allowed_roots, key=len) if allowed_roots else None
                for _ in range(12):
                    if not current or not os.path.isdir(current):
                        break
                    project_json = os.path.join(current, "project.json")
                    if os.path.isfile(project_json):
                        return os.path.normpath(project_json)
                    if allowed_root and os.path.normcase(current) == os.path.normcase(allowed_root):
                        break
                    parent = os.path.dirname(current)
                    if parent == current:
                        break
                    current = parent
                if fallback_path is None and os.path.exists(path):
                    fallback_path = os.path.normpath(path)
    return fallback_path

def is_wallpaper_engine_running():
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        result = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq wallpaper64.exe", "/NH"],
            capture_output=True, text=True, timeout=4, creationflags=flags, check=False)
        if "wallpaper64.exe" in result.stdout.lower():
            return True
        result = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq wallpaper32.exe", "/NH"],
            capture_output=True, text=True, timeout=4, creationflags=flags, check=False)
        return "wallpaper32.exe" in result.stdout.lower()
    except (OSError, subprocess.SubprocessError):
        return False

def _we_process_flags():
    return getattr(subprocess, "CREATE_NO_WINDOW", 0)

def apply_we_wallpaper_async(info):
    project_path = info.get("project_path") if isinstance(info, dict) else None
    if not project_path:
        update_status("Wallpaper Engine project path is missing", is_error=True)
        return
    update_status(f"Applying Wallpaper Engine wallpaper: {info.get('title', 'Wallpaper')}…", True)

    def apply_in_background():
        try:
            exe_path = get_wallpaper_engine_exe()
            if not exe_path:
                raise FileNotFoundError("Wallpaper Engine was not found. Check its install path.")
            if not os.path.isfile(project_path):
                raise FileNotFoundError(f"Wallpaper project was not found: {project_path}")
            if not is_wallpaper_engine_running():
                subprocess.Popen([exe_path], creationflags=_we_process_flags(),
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                deadline = time.monotonic() + 10
                while time.monotonic() < deadline and not is_wallpaper_engine_running():
                    time.sleep(0.25)
            subprocess.Popen(
                [exe_path, "-control", "openWallpaper", "-file", project_path],
                creationflags=_we_process_flags(), stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL)
            message = f"Wallpaper Engine command sent: {info.get('title', 'Wallpaper')}"
            root.after(0, lambda: update_status(message))
        except Exception as error:
            root.after(0, lambda detail=str(error): update_status(
                f"Wallpaper Engine apply failed: {detail}", is_error=True))

    threading.Thread(target=apply_in_background, daemon=True).start()

def load_wallpaper_image(path, size):
    """Load a static frame and crop it to the requested 16:9 preview size."""
    with Image.open(path) as source:
        if (source.format or "").upper() == "GIF":
            source.seek(0)
        image = ImageOps.fit(source.convert("RGB"), size,
                             method=Image.Resampling.LANCZOS).convert("RGBA")
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1),
                                           radius=9, fill=255)
    image.putalpha(mask)
    return image

def write_we_config(config_dict):
    path = get_wallpaper_engine_config_path()
    if not path:
        raise FileNotFoundError("Wallpaper Engine config path not found.")
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(config_dict, f, indent=4)
        os.replace(tmp, path)
    except Exception as e:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except Exception:
            pass
        raise

def reload_wallpaper_engine(exe_path=None):
    if exe_path is None:
        exe_path = get_wallpaper_engine_exe()
    if not exe_path:
        return False
    try:
        subprocess.run(["taskkill", "/IM", "wallpaper64.exe", "/F"], check=False,
                       creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NO_WINDOW,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["taskkill", "/IM", "wallpaper32.exe", "/F"], check=False,
                       creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NO_WINDOW,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.Popen([exe_path],
                         creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NO_WINDOW,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception as e:
        print("Failed to reload Wallpaper Engine:", e)
        return False

# Core Theme Functions

def set_accent_color(hex_color):
    """hex_color MUST be reversed (BGR byte order) as caller already does reverse_hex(color)."""
    try:
        bgr_color_value = hex_to_bgr(hex_color)
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\Accent",
                            0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, "AccentColorMenu", 0, winreg.REG_DWORD, bgr_color_value)

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
                            0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, "ColorPrevalence", 0, winreg.REG_DWORD, 1)

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\DWM",
                            0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, "ColorizationColor", 0, winreg.REG_DWORD, bgr_color_value)
            winreg.SetValueEx(key, "ColorizationAfterglow", 0, winreg.REG_DWORD, bgr_color_value)
            winreg.SetValueEx(key, "AccentColor", 0, winreg.REG_DWORD, bgr_color_value)

        # Light refresh
        ctypes.windll.user32.SystemParametersInfoW(20, 0, 0, 0)  # SPI_SETDESKWALLPAPER broadcast
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, 0, 0, 1000, None)  # WM_SETTINGCHANGE
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x031A, 0, 0, 0, 1000, None)  # WM_THEMECHANGED
    except Exception as e:
        messagebox.showerror(APP_NAME, f"Failed to set accent color:\n{e}")

def set_accent_palette(accent_color, optional_colors):
    try:
        reversed_accent = reverse_hex(accent_color)
        main_bytes = hex_to_bgra_bytes(reversed_accent)

        optional_bytes = []
        for color in optional_colors:
            if color and is_valid_hex(color):
                reversed_color = reverse_hex(color)
                optional_bytes.append(hex_to_bgra_bytes(reversed_color))
            else:
                optional_bytes.append(bytes([0, 0, 0, 0xAA]))

        # 8 * 4 bytes = 32 bytes binary palette
        palette = (
            optional_bytes[0] +
            optional_bytes[1] +
            optional_bytes[2] +
            optional_bytes[3] +
            optional_bytes[4] +
            main_bytes +
            main_bytes +
            main_bytes
        )

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\Accent",
                            0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, "AccentPalette", 0, winreg.REG_BINARY, palette)
    except Exception as e:
        messagebox.showerror(APP_NAME, f"Failed to set accent palette:\n{e}")

def set_wallpaper(image_path):
    try:
        ctypes.windll.user32.SystemParametersInfoW(20, 0, image_path, 3)
    except Exception as e:
        messagebox.showerror(APP_NAME, f"Failed to set wallpaper:\n{e}")

def restart_explorer_smooth():
    """Broadcast theme changes first; then restart Explorer to force apply if needed."""
    try:
        # Broadcast change
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, 0, 0, 1000, None)  # WM_SETTINGCHANGE
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x031A, 0, 0, 0, 1000, None)  # WM_THEMECHANGED
    except Exception:
        pass
    try:
        subprocess.run(["taskkill", "/f", "/im", "explorer.exe"], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.Popen(["explorer.exe"], shell=False,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        messagebox.showerror(APP_NAME, f"Failed to restart Explorer:\n{e}")

# Transparency toggle
def toggle_transparency():
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
            value = 1 if transparency_var.get() else 0
            winreg.SetValueEx(key, "EnableTransparency", 0, winreg.REG_DWORD, value)
    except Exception as e:
        print("Failed to update transparency:", e)

def load_transparency_setting():
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            value, _ = winreg.QueryValueEx(key, "EnableTransparency")
            transparency_var.set(bool(value))
    except FileNotFoundError:
        transparency_var.set(True)  # Default to on

# Presets

PRESET_LIMIT = 12

def _is_preset_file(path):
    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)
        return isinstance(data, dict) and "accent_color" in data
    except (OSError, UnicodeError, json.JSONDecodeError):
        return False

def _migrate_legacy_presets():
    legacy_dir = _legacy_app_dir()
    if not legacy_dir or not os.path.isdir(legacy_dir):
        return
    for name in os.listdir(legacy_dir):
        if not name.lower().endswith(".json") or name.lower() == "favorites.json":
            continue
        source = os.path.join(legacy_dir, name)
        destination = os.path.join(APP_DATA_DIR, name)
        if os.path.exists(destination) or not _is_preset_file(source):
            continue
        try:
            _ensure_app_data_dir()
            shutil.copy2(source, destination)
        except OSError:
            continue

def _preset_filename(name):
    clean_name = re.sub(r'[<>:"/\\|?*\x00-\x1F]', "_", name).strip().rstrip(". ")
    reserved_names = {"favorites", "wallpaper_engine_path"}
    if not clean_name or clean_name.casefold() in reserved_names:
        return None
    return f"{clean_name}.json"

def list_valid_presets():
    _migrate_legacy_presets()
    files = []
    if not os.path.isdir(APP_DATA_DIR):
        return files
    for name in os.listdir(APP_DATA_DIR):
        if name.lower().endswith(".json") and name.lower() != "favorites.json":
            path = os.path.join(APP_DATA_DIR, name)
            if _is_preset_file(path):
                files.append(path)
    return sorted(files, key=lambda path: os.path.basename(path).lower())

def save_preset(accent_color, wallpaper, optional_colors, control_panel_colors,
                wallpaper_engine_info=None):
    preset_files = list_valid_presets()
    if len(preset_files) >= PRESET_LIMIT:
        messagebox.showerror(APP_NAME, f"You can only save up to {PRESET_LIMIT} presets.")
        return

    if not accent_color or not is_valid_hex(accent_color):
        messagebox.showerror(APP_NAME, "Please select a valid accent color before saving the preset.")
        return

    def show_custom_preset_naming_popup():
        popup = ctk.CTkToplevel(root)
        popup.title(APP_NAME)
        ui.apply_window_icon(popup)
        popup.configure(fg_color="#111318")
        popup.resizable(False, False)
        popup.transient(root)
        popup.grab_set()

        ctk.CTkLabel(popup, text="Name this preset", text_color="#F3F4F6",
                     font=("Segoe UI", 15, "bold")).pack(pady=(18, 8))
        entry = ctk.CTkEntry(popup, font=("Segoe UI", 12), width=290,
                             placeholder_text="e.g. Midnight blue")
        entry.pack(pady=4)
        entry.focus_set()

        def on_confirm():
            name = entry.get().strip()
            if name:
                filename = _preset_filename(name)
                if not filename:
                    messagebox.showerror(APP_NAME, "Enter a valid preset name.", parent=popup)
                    return
                preset_path = os.path.join(APP_DATA_DIR, filename)
                if os.path.exists(preset_path):
                    if not messagebox.askyesno(APP_NAME, f"'{name}' already exists.\nDo you want to overwrite it?", parent=popup):
                        return
                preset_data = {
                    "accent_color": accent_color,
                    "wallpaper": wallpaper,
                    "wallpaper_engine": wallpaper_engine_info,
                    "wallpaper_engine_project_path": (
                        wallpaper_engine_info.get("project_path")
                        if isinstance(wallpaper_engine_info, dict) else ""),
                    "wallpaper_engine_title": (
                        wallpaper_engine_info.get("title")
                        if isinstance(wallpaper_engine_info, dict) else ""),
                    "optional_colors": optional_colors,
                    "control_panel_colors": control_panel_colors,
                    "we_config": read_we_config()
                }
                try:
                    _ensure_app_data_dir()
                    with open(preset_path, "w", encoding="utf-8") as f:
                        json.dump(preset_data, f, indent=4)
                    update_preset_viewer()
                    messagebox.showinfo(APP_NAME, f"Saved preset: {filename}")
                except Exception as e:
                    messagebox.showerror(APP_NAME, f"Failed to save preset:\n{e}")
                finally:
                    popup.destroy()

        def on_cancel():
            popup.destroy()

        button_frame = ctk.CTkFrame(popup, fg_color="transparent")
        button_frame.pack(pady=(12, 10))

        ctk.CTkButton(button_frame, text="Save preset", command=on_confirm,
                  font=("Segoe UI", 11, "bold"), fg_color="#4F6BED",
                  hover_color="#405BD4", width=124, height=35,
                  corner_radius=8).pack(side="left", padx=6)
        ctk.CTkButton(button_frame, text="Cancel", command=on_cancel,
                  font=("Segoe UI", 11), fg_color="#222733",
                  hover_color="#2B3140", width=100, height=35,
                  corner_radius=8).pack(side="left", padx=6)
        ui._fit_window_to_work_area(popup, minimum_width=360)
        ui._dark_titlebar(popup)

    show_custom_preset_naming_popup()

def load_preset(preset_file):
    try:
        with open(preset_file, "r", encoding="utf-8") as file:
            return json.load(file)
    except Exception as e:
        messagebox.showerror(APP_NAME, f"Failed to load preset:\n{e}")
        return None

def delete_preset(preset_file):
    if not os.path.exists(preset_file):
        return
    if messagebox.askyesno(APP_NAME, f"Are you sure you want to delete '{os.path.basename(preset_file)}'?"):
        try:
            os.remove(preset_file)
            update_preset_viewer()
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Failed to delete preset:\n{e}")

def apply_preset(preset_file):
    preset = load_preset(preset_file)
    if not preset:
        return

    accent_color = str(preset.get("accent_color", "")).strip()
    wallpaper = str(preset.get("wallpaper", "")).strip()
    optional_colors = preset.get("optional_colors", [""] * 5)
    cp_colors = preset.get("control_panel_colors", {})
    saved_we_info = preset.get("wallpaper_engine")
    saved_we_path = preset.get("wallpaper_engine_project_path", "")
    if isinstance(saved_we_info, dict):
        saved_we_path = saved_we_info.get("project_path") or saved_we_path
    if ("wallpaper_engine" not in preset and not saved_we_path and not wallpaper and
            isinstance(preset.get("we_config"), dict)):
        saved_we_path = get_active_we_wallpaper_path(preset["we_config"])
    wallpaper_engine_info = resolve_we_wallpaper_info(saved_we_path) if saved_we_path else None
    if wallpaper_engine_info and isinstance(saved_we_info, dict):
        if saved_we_info.get("title"):
            wallpaper_engine_info["title"] = saved_we_info["title"]
        if saved_we_info.get("type"):
            wallpaper_engine_info["type"] = saved_we_info["type"]

    if not is_valid_hex(accent_color):
        messagebox.showerror(APP_NAME, "Invalid accent color in preset.")
        return

    # UI sync
    selected_color.set(accent_color)
    update_accent_ui(accent_color)

    for i, color in enumerate(optional_colors):
        if i >= len(optional_color_vars):
            break
        optional_color_vars[i].set(color)
        update_color_row("optional", i)

    # Control Panel colors
    for key in control_panel_color_vars.keys():
        rgb = cp_colors.get(key, "")
        control_panel_color_vars[key].set(rgb)
        update_color_row("control_panel", key)

    # Apply
    set_accent_color(reverse_hex(accent_color))
    set_accent_palette(accent_color, optional_colors)

    # Write Control Panel colors
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Colors", 0, winreg.KEY_SET_VALUE) as key:
            for k, v in cp_colors.items():
                if v:
                    winreg.SetValueEx(key, k, 0, winreg.REG_SZ, v)
    except Exception as e:
        messagebox.showerror(APP_NAME, f"Failed to set Control Panel colors:\n{e}")

    if wallpaper_engine_info:
        set_we_wallpaper_selection(wallpaper_engine_info, "saved")
        apply_we_wallpaper_async(wallpaper_engine_info)
    elif wallpaper and os.path.isfile(wallpaper):
        set_static_wallpaper(wallpaper)
        set_wallpaper(wallpaper)
    else:
        clear_wallpaper_selection(refresh_status=False)

    restart_explorer_smooth()
    preset_name = os.path.splitext(os.path.basename(preset_file))[0]
    update_status(f"Applied preset: {preset_name}")
    messagebox.showinfo(APP_NAME, f"Applied preset: {preset_name}")

def update_preset_viewer():
    ui.refresh_presets()

# GUI Callbacks

def choose_accent_color():
    def on_pick(color):
        selected_color.set(color)
        update_accent_ui(color)
    open_modern_color_picker(initial_color=selected_color.get() or "#4F6BED", callback=on_pick)

def choose_optional_color(index, initial_color=None):
    def on_pick(color):
        optional_color_vars[index].set(color)
        update_color_row("optional", index)
    open_modern_color_picker(
        initial_color=initial_color or optional_color_vars[index].get() or "#4F6BED",
        callback=on_pick
    )

def choose_control_panel_color(key_name, initial_color=None):
    # initial from current var -> hex
    current_rgb = control_panel_color_vars[key_name].get()
    initial_hex = initial_color or (rgb_string_to_hex(current_rgb) if current_rgb else "#0078D7")

    def on_pick(hex_color):
        rgb_string = hex_to_rgb_string(hex_color)
        control_panel_color_vars[key_name].set(rgb_string)
        update_color_row("control_panel", key_name)
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Colors", 0, winreg.KEY_SET_VALUE) as key:
                winreg.SetValueEx(key, key_name, 0, winreg.REG_SZ, rgb_string)
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Failed to set {key_name}:\n{e}")

    open_modern_color_picker(initial_color=initial_hex, callback=on_pick)

def choose_wallpaper():
    path = filedialog.askopenfilename(
        title=APP_NAME,
        filetypes=[("Image Files", "*.jpg *.jpeg *.png *.bmp *.gif")])
    if path:
        set_static_wallpaper(path)

def set_static_wallpaper(path):
    wallpaper_path.set(path)
    wallpaper_engine_project_path.set("")
    ui.set_wallpaper_details(os.path.basename(path), "static")
    ui.set_wallpaper_engine_status(_live_we_info, state="live", selected=False)
    display_wallpaper_preview(path)

def set_we_wallpaper_selection(info, state="live", thumbnail_image=None):
    if not isinstance(info, dict):
        clear_wallpaper_selection(refresh_status=False)
        return
    resolved = resolve_we_wallpaper_info(
        info.get("project_path") or info.get("preview_image_path") or "")
    if resolved:
        for field in ("title", "type", "workshop_id", "preview_image_path"):
            if not resolved.get(field) and info.get(field):
                resolved[field] = info[field]
        info = resolved
    if thumbnail_image is None and info.get("preview_image_path"):
        try:
            thumbnail_image = load_wallpaper_image(info["preview_image_path"], (64, 36))
        except (OSError, ValueError):
            thumbnail_image = None
    wallpaper_path.set("")
    wallpaper_engine_project_path.set(info.get("project_path", ""))
    ui.set_wallpaper_details(info.get("title", "Wallpaper Engine wallpaper"),
                             "wallpaper_engine")
    thumbnail_ref = (ctk.CTkImage(light_image=thumbnail_image, dark_image=thumbnail_image,
                                  size=(64, 36)) if thumbnail_image else None)
    ui.set_wallpaper_engine_status(info, state=state, selected=True, image=thumbnail_ref)
    display_wallpaper_preview(info.get("preview_image_path"), info=info,
                              status_state=state, selected=True,
                              thumbnail_image=thumbnail_image)

def clear_wallpaper_selection(refresh_status=True):
    wallpaper_path.set("")
    wallpaper_engine_project_path.set("")
    ui.set_wallpaper_details()
    ui.set_wallpaper_preview(text="No wallpaper selected")
    ui.set_wallpaper_engine_status(_live_we_info, state="live", selected=False)
    if refresh_status:
        refresh_wallpaper_engine(select=False)

def display_wallpaper_preview(path, info=None, status_state="live", selected=False,
                              thumbnail_image=None):
    global _preview_generation
    _preview_generation = getattr(display_wallpaper_preview, "generation", 0) + 1
    display_wallpaper_preview.generation = _preview_generation
    request_id = _preview_generation
    if path:
        ui.set_wallpaper_preview(text="Loading preview…")
    else:
        ui.set_wallpaper_preview(text="Preview unavailable")

    def load_thumbnail():
        image = None
        thumbnail = thumbnail_image
        preview_error = None
        try:
            if path:
                image = load_wallpaper_image(path, (360, 203))
        except Exception as error:
            preview_error = error
        if thumbnail is None and info and info.get("preview_image_path"):
            try:
                thumbnail = load_wallpaper_image(info["preview_image_path"], (64, 36))
            except Exception:
                thumbnail = None
        root.after(0, lambda: finish_preview(
            image, thumbnail, preview_error, request_id, info, status_state, selected))

    def finish_preview(image, thumbnail, error, generation, we_info, state, is_selected):
        if generation != display_wallpaper_preview.generation:
            return
        if error is not None:
            ui.set_wallpaper_preview(text="Preview unavailable")
            if not we_info:
                update_status(f"Wallpaper preview unavailable: {error}", is_error=True)
        elif image is not None:
            image_ref = ctk.CTkImage(light_image=image, dark_image=image, size=(360, 203))
            ui.set_wallpaper_preview(image_ref)
        if we_info:
            thumbnail_ref = (ctk.CTkImage(light_image=thumbnail, dark_image=thumbnail,
                                          size=(64, 36)) if thumbnail else None)
            ui.set_wallpaper_engine_status(we_info, state=state,
                                          selected=is_selected, image=thumbnail_ref)

    threading.Thread(target=load_thumbnail, daemon=True).start()

def refresh_wallpaper_engine(select=False):
    if select:
        update_status("Syncing the active Wallpaper Engine wallpaper…", True)

    def inspect_active_wallpaper():
        info = None
        error_message = ""
        thumbnail = None
        try:
            config_path = get_wallpaper_engine_config_path()
            if not config_path or not os.path.isfile(config_path):
                error_message = (
                    "Wallpaper Engine config.json not found — click Wallpaper Engine to locate it")
            else:
                config = read_we_config(config_path)
                if not isinstance(config, dict):
                    error_message = "Wallpaper Engine config.json could not be read"
                active_path = get_active_we_wallpaper_path(config) if isinstance(config, dict) else None
                if active_path:
                    info = resolve_we_wallpaper_info(active_path)
                if not info and not error_message:
                    error_message = "No active Wallpaper Engine wallpaper was found"
                if info and info.get("preview_image_path"):
                    try:
                        thumbnail = load_wallpaper_image(
                            info["preview_image_path"], (64, 36))
                    except Exception:
                        thumbnail = None
        except Exception as error:
            error_message = str(error)
        root.after(0, lambda: finish_sync(info, thumbnail, error_message, select))

    def finish_sync(info, thumbnail, error_message, should_select):
        global _live_we_info
        _live_we_info = info
        if should_select and info:
            set_we_wallpaper_selection(info, "live", thumbnail)
        elif should_select:
            clear_wallpaper_selection(refresh_status=False)
            ui.set_wallpaper_engine_status(None, selected=False)
        else:
            thumbnail_ref = (ctk.CTkImage(light_image=thumbnail, dark_image=thumbnail,
                                          size=(64, 36)) if thumbnail else None)
            ui.set_wallpaper_engine_status(info, state="live", selected=False,
                                           image=thumbnail_ref)
        if should_select:
            if error_message:
                update_status(error_message, is_error=True)
            else:
                update_status(f"Synced: {info.get('title', 'Wallpaper Engine wallpaper')}")

    threading.Thread(target=inspect_active_wallpaper, daemon=True).start()

def confirm_and_apply():
    color = selected_color.get()
    if color and is_valid_hex(color):
        optional_colors = [var.get() for var in optional_color_vars]
        set_accent_color(reverse_hex(color))
        set_accent_palette(color, optional_colors)

        # Write Control Panel colors
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Colors", 0, winreg.KEY_SET_VALUE) as key:
                for k, v in control_panel_color_vars.items():
                    val = v.get()
                    if val:
                        winreg.SetValueEx(key, k, 0, winreg.REG_SZ, val)
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Failed to set Control Panel colors:\n{e}")

        if wallpaper_engine_project_path.get():
            info = resolve_we_wallpaper_info(wallpaper_engine_project_path.get())
            if info:
                apply_we_wallpaper_async(info)
            else:
                update_status("Wallpaper Engine project could not be resolved", is_error=True)
        elif wallpaper_path.get():
            set_wallpaper(wallpaper_path.get())
        restart_explorer_smooth()
        messagebox.showinfo(APP_NAME, f"Applied color: {color.upper()}")
    else:
        messagebox.showerror(APP_NAME, "Please choose a valid accent color.")

def launch_we():
    exe_path = get_wallpaper_engine_exe() or prompt_for_wallpaper_engine()
    if not exe_path:
        update_status("Wallpaper Engine was not found", is_error=True)
        return

    def launch_in_background():
        try:
            subprocess.Popen([exe_path], creationflags=_we_process_flags(),
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            root.after(0, lambda: update_status("Wallpaper Engine launched"))
        except Exception as error:
            root.after(0, lambda detail=str(error): update_status(
                f"Wallpaper Engine launch failed: {detail}", is_error=True))

    threading.Thread(target=launch_in_background, daemon=True).start()

# GUI Setup
from theme_switcher_ui import ThemeManagerUI

def _reset_color(kind, key):
    if kind == "optional":
        optional_color_vars[key].set("")
    else:
        control_panel_color_vars[key].set("")
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Colors",
                                0, winreg.KEY_SET_VALUE) as registry_key:
                winreg.DeleteValue(registry_key, key)
        except FileNotFoundError:
            pass
        except Exception as error:
            messagebox.showerror(APP_NAME, f"Could not reset {key}:\n{error}")
            return
    update_color_row(kind, key)
    update_status("Color reset to default")

def do_save_preset():
    cp_colors = {key: value.get() for key, value in control_panel_color_vars.items()}
    we_info = (resolve_we_wallpaper_info(wallpaper_engine_project_path.get())
               if wallpaper_engine_project_path.get() else None)
    save_preset(selected_color.get(), wallpaper_path.get(),
                [value.get() for value in optional_color_vars], cp_colors, we_info)

ui = ThemeManagerUI({
    "choose_accent": choose_accent_color,
    "choose_optional": choose_optional_color,
    "choose_control_panel": choose_control_panel_color,
    "choose_wallpaper": choose_wallpaper,
    "launch_wallpaper_engine": launch_we,
    "sync_wallpaper_engine": lambda: refresh_wallpaper_engine(select=True),
    "clear_wallpaper_engine": clear_wallpaper_selection,
    "apply": confirm_and_apply,
    "save_preset": do_save_preset,
    "logoff": lambda: ctypes.windll.user32.ExitWindowsEx(0, 0),
    "toggle_transparency": toggle_transparency,
    "list_presets": list_valid_presets,
    "apply_preset": apply_preset,
    "delete_preset": delete_preset,
    "reset_color": _reset_color,
    "load_favorites": load_favorites,
    "save_favorites": save_favorites,
}, PRESET_LIMIT)
root = ui.root
wallpaper_path = ui.wallpaper_path
wallpaper_engine_project_path = ui.wallpaper_engine_project_path
selected_color = ui.selected_color
optional_color_vars = ui.optional_color_vars
transparency_var = ui.transparency_var
we_update_var = ui.we_update_var
control_panel_color_vars = ui.control_panel_color_vars
optional_preview_labels = ui.optional_preview_labels
control_panel_preview_labels = ui.control_panel_preview_labels
wallpaper_label = ui.wallpaper_label
wallpaper_preview_label = ui.wallpaper_preview
preview_label = ui.accent_hex_label
preset_count_label = ui.preset_count
preset_frame = ui.preset_frame
status_label = ui.status_label
status_dot = ui.status_dot
apply_btn = ui.apply_button

def update_accent_ui(color):
    ui.update_accent(color)

def update_color_row(kind, key):
    ui.refresh_color_row(kind, key)

def update_status(message, is_loading=False, is_error=False):
    ui.update_status(message, is_loading, is_error)

load_transparency_setting()
update_status("Ready")
update_preset_viewer()
root.after(300, lambda: refresh_wallpaper_engine(select=False))
root.mainloop()