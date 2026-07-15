import json
import os
import sys
from pathlib import Path

from .errors import OspError
from .io_utils import atomic_write_text


def user_data_dir() -> Path:
    override = os.environ.get("OSP_DATA_DIR")
    if override:
        return Path(override).expanduser()
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "openspec-patcher"


def patch_directory() -> Path:
    return user_data_dir() / "patches"


def state_path() -> Path:
    return user_data_dir() / "state.json"


def get_last_patch_id() -> str | None:
    path = state_path()
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise OspError(f"cannot read state file {path}: {error}") from error
    value = payload.get("lastPatchId") if isinstance(payload, dict) else None
    if value is not None and not isinstance(value, str):
        raise OspError("state lastPatchId must be a string")
    return value


def set_last_patch_id(patch_id: str) -> None:
    try:
        atomic_write_text(state_path(), json.dumps({"schemaVersion": 1, "lastPatchId": patch_id}, indent=2) + "\n")
    except OSError as error:
        raise OspError(f"cannot write state file {state_path()}: {error}") from error
