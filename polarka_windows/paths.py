"""Where the program keeps its wallet and settings."""

import json
import os
import sys


def data_dir():
    given = os.environ.get("POLARKA_WINDOWS_HOME")
    if given and not getattr(sys, "frozen", False):       # a development switch; the released program ignores it
        return given
    if sys.platform == "win32":
        return os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "Polarka")
    return os.path.join(os.path.expanduser("~"), ".polarka-windows-dev")


def wallet_dir():
    return os.path.join(data_dir(), "wallet")


def settings_path():
    return os.path.join(data_dir(), "settings.json")


def load_settings():
    try:
        with open(settings_path(), encoding="utf-8") as f:
            s = json.load(f)
        return s if isinstance(s, dict) else {}
    except (OSError, ValueError):
        return {}


def save_settings(settings):
    os.makedirs(data_dir(), exist_ok=True)
    tmp = settings_path() + ".new"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=1)
    os.replace(tmp, settings_path())
