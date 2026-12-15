"""Preferences and cache locations for the PN Tool plugin."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys

APP_DIR_NAME = "PNTool"

DEFAULTS = {
    "mode": "legacy",
    # Light generator.  Angles are stored in degrees in the UI; Painter's
    # Horizontal_Angle / Vertical_Angle parameters use 0..1 = 0..360 degrees.
    "light_angle": 90.0,
    "light_elevation": 90.0,
    "light_glossiness": 0.5,
    "light_level": 0.0,
    "light_attenuation": 0.57,
    "light_invert": 1,
    # Blur Slope filter (values copied from the user's painterly stack).
    # 0.337 was subtle on Shirt_M; 0.6 matches the stronger stack variant.
    "blur_intensity": 0.6,
    "blur_divider": 1,
    "blur_mode": 1,
    "blur_quality": 1.0,
    "blur_source_type": 0,
    "blur_noise_blur": 0.0,
    "blur_noise_level": 0.5,
    "blur_noise_contrast": 0.0,
    "blur_noise_scale": 1.0,
    # Layer options.
    "opacity": 1.0,
    "add_mask": True,
    # Legacy (Base Color -> Normal) mode.
    "legacy_style": "Oil",
    "legacy_strength": 1.5,
    "legacy_detail_scale": 1.0,
    "legacy_angle": 0.0,
    "legacy_blend": 1.0,
    "legacy_directx": False,
    # Environment / behaviour.
    "open_on_start": True,
}


def app_dir():
    """Return a writable per-user directory for settings and cache."""
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    path = os.path.join(base, APP_DIR_NAME)
    os.makedirs(path, exist_ok=True)
    return path


def cache_dir():
    path = os.path.join(app_dir(), "cache")
    os.makedirs(path, exist_ok=True)
    return path


def prefs_path():
    return os.path.join(app_dir(), "prefs.json")


def load_prefs():
    values = dict(DEFAULTS)
    try:
        with open(prefs_path(), "r", encoding="utf-8") as handle:
            stored = json.load(handle)
        if isinstance(stored, dict):
            values.update({key: stored[key] for key in DEFAULTS if key in stored})
    except (OSError, ValueError):
        pass
    return values


def save_prefs(values):
    merged = dict(DEFAULTS)
    merged.update({key: values[key] for key in DEFAULTS if key in values})
    path = prefs_path()
    temporary = path + ".tmp"
    with open(temporary, "w", encoding="utf-8") as handle:
        json.dump(merged, handle, indent=2, sort_keys=True)
    os.replace(temporary, path)
    return merged


def interpreter_candidates(prefs=None):
    """Ordered list of Python interpreters to try for the processor."""
    prefs = prefs or {}
    candidates = []

    configured = (prefs.get("python_path") or "").strip()
    if configured:
        candidates.append(configured)

    environment = (os.environ.get("PN_TOOL_PYTHON") or "").strip()
    if environment:
        candidates.append(environment)

    # Prefer Painter's bundled interpreter: it is always the right Python
    # version and writes to the real filesystem (unlike Windows Store Python).
    candidates.extend(_bundled_python_candidates())

    for name in ("python", "python3", "py"):
        found = shutil.which(name)
        if found and not _is_store_alias(found):
            candidates.append(found)

    local_appdata = os.environ.get("LOCALAPPDATA")
    if local_appdata:
        candidates.extend(
            [
                os.path.join(
                    local_appdata,
                    "Programs",
                    "Python",
                    "Python313",
                    "python.exe",
                ),
                os.path.join(
                    local_appdata,
                    "Programs",
                    "Python",
                    "Python312",
                    "python.exe",
                ),
            ]
        )

    # De-duplicate while preserving order.
    seen = set()
    unique = []
    for candidate in candidates:
        key = os.path.normcase(os.path.abspath(candidate))
        if key not in seen:
            seen.add(key)
            unique.append(candidate)
    return unique


def _bundled_python_candidates():
    paths = []
    executable = sys.executable or ""
    if os.path.basename(executable).lower().startswith("python"):
        if not _is_store_alias(executable):
            paths.append(executable)
    base = os.path.dirname(executable)
    if base:
        paths.append(os.path.join(base, "resources", "pythonsdk", "python.exe"))
        paths.append(os.path.join(base, "pythonsdk", "python.exe"))

    program_files = os.environ.get("ProgramFiles")
    if program_files:
        paths.append(
            os.path.join(
                program_files,
                "Adobe",
                "Adobe Substance 3D Painter",
                "resources",
                "pythonsdk",
                "python.exe",
            )
        )
    return paths


def _is_store_alias(path):
    """Windows Store Python redirects %LOCALAPPDATA%, hiding output files."""
    lowered = os.path.normcase(path)
    return "windowsapps" in lowered


_PROBE_CACHE = {}
_FIND_CACHE = {}


def interpreter_has_dependencies(executable, timeout=20):
    """Return True when *executable* can import numpy/Pillow and write a file
    that the plugin (a normal desktop process) can actually see.

    The filesystem probe matters because Windows Store Python redirects
    ``%LOCALAPPDATA%`` into a private package cache; imports succeed there but
    generated maps never reach Painter.

    Results are cached per process so repeated Apply presses do not pay the
    interpreter startup cost on every run.
    """
    cache_key = os.path.normcase(os.path.abspath(executable))
    if cache_key in _PROBE_CACHE:
        return _PROBE_CACHE[cache_key]

    probe = os.path.join(cache_dir(), "_python_probe.txt")
    try:
        if os.path.exists(probe):
            os.remove(probe)
    except OSError:
        pass

    code = (
        "import sys, numpy, PIL\n"
        "open(sys.argv[1], 'w', encoding='utf-8').write('ok')\n"
    )
    try:
        completed = subprocess.run(
            [executable, "-c", code, probe],
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.SubprocessError):
        _PROBE_CACHE[cache_key] = False
        return False

    usable = completed.returncode == 0 and os.path.isfile(probe)
    if os.path.isfile(probe):
        try:
            os.remove(probe)
        except OSError:
            pass
    _PROBE_CACHE[cache_key] = usable
    return usable


def find_interpreter(prefs=None):
    """Find a usable processor interpreter, or return None."""
    prefs = prefs or load_prefs()
    cache_key = tuple(interpreter_candidates(prefs))
    if cache_key in _FIND_CACHE:
        return _FIND_CACHE[cache_key]

    found = None
    for candidate in cache_key:
        if interpreter_has_dependencies(candidate):
            found = candidate
            break
    _FIND_CACHE[cache_key] = found
    return found
