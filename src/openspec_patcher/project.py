from pathlib import Path

from .errors import OspError
from .registry import Registry


def find_project_root(start: Path, registry: Registry) -> Path:
    candidate = start.resolve()
    for directory in (candidate, *candidate.parents):
        if any((directory / marker).is_file() for marker in registry.project_markers):
            return directory
    raise OspError(f"no OpenSpec project found from {start}")
