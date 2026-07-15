import json
from dataclasses import dataclass
from importlib import resources

from .errors import OspError


@dataclass(frozen=True)
class Registry:
    project_markers: tuple[str, ...]
    skills: dict[str, dict[str, str]]

    def resolve(self, tool: str, skill: str) -> str | None:
        return self.skills.get(skill, {}).get(tool)


def load_registry() -> Registry:
    resource = resources.files("openspec_patcher.resources").joinpath("paths.json")
    try:
        payload = json.loads(resource.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise OspError(f"cannot read bundled paths.json: {error}") from error
    if not isinstance(payload, dict) or payload.get("schemaVersion") != 1:
        raise OspError("paths.json schemaVersion must be 1")
    markers = payload.get("projectMarkers")
    skills = payload.get("skills")
    if not isinstance(markers, list) or not all(isinstance(marker, str) for marker in markers):
        raise OspError("paths.json projectMarkers must be an array of strings")
    if not isinstance(skills, dict):
        raise OspError("paths.json skills must be an object")
    normalized: dict[str, dict[str, str]] = {}
    for skill, tools in skills.items():
        if not isinstance(skill, str) or not isinstance(tools, dict):
            raise OspError("paths.json skills entries must be objects")
        normalized[skill] = {}
        for tool, path in tools.items():
            if not isinstance(tool, str) or not isinstance(path, str) or not path:
                raise OspError("paths.json skill paths must be non-empty strings")
            normalized[skill][tool] = path
    return Registry(project_markers=tuple(markers), skills=normalized)
