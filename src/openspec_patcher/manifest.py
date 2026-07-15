import json
from pathlib import Path

from .errors import OspError
from .io_utils import atomic_write_text
from .models import BaseSkill, Manifest, PatchRef, RenderedSkill

MANIFEST_NAME = "openspec.patch"


def manifest_path(project_root: Path) -> Path:
    return project_root / MANIFEST_NAME


def load_manifest(project_root: Path) -> Manifest | None:
    path = manifest_path(project_root)
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise OspError(f"cannot read {MANIFEST_NAME}: {error}") from error
    if not isinstance(payload, dict) or payload.get("schemaVersion") != 1:
        raise OspError(f"{MANIFEST_NAME} schemaVersion must be 1")
    return Manifest(
        base_skills=tuple(_parse_base(item) for item in _required_list(payload, "baseSkills")),
        active_patches=tuple(_parse_ref(item) for item in _required_list(payload, "activePatches")),
        rendered_skills=tuple(_parse_rendered(item) for item in _required_list(payload, "renderedSkills")),
    )


def save_manifest(project_root: Path, manifest: Manifest) -> None:
    payload = {
        "schemaVersion": 1,
        "baseSkills": [
            {
                "tool": skill.tool,
                "skill": skill.skill,
                "path": skill.path,
                "originalSha256": skill.original_sha256,
                "originalContent": skill.original_content,
            }
            for skill in manifest.base_skills
        ],
        "activePatches": [
            {"id": reference.patch_id, "sha256": reference.sha256}
            for reference in manifest.active_patches
        ],
        "renderedSkills": [
            {
                "tool": skill.tool,
                "skill": skill.skill,
                "path": skill.path,
                "sha256": skill.sha256,
            }
            for skill in manifest.rendered_skills
        ],
    }
    atomic_write_text(manifest_path(project_root), json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def delete_manifest(project_root: Path) -> None:
    try:
        manifest_path(project_root).unlink()
    except FileNotFoundError:
        pass
    except OSError as error:
        raise OspError(f"cannot remove {MANIFEST_NAME}: {error}") from error


def _required_list(payload: dict, key: str) -> list:
    value = payload.get(key)
    if not isinstance(value, list):
        raise OspError(f"{MANIFEST_NAME} {key} must be an array")
    return value


def _parse_base(value: object) -> BaseSkill:
    if not isinstance(value, dict):
        raise OspError("baseSkills entries must be objects")
    tool, skill, path = _strings(value, "tool", "skill", "path")
    original_sha256, original_content = _strings(value, "originalSha256", "originalContent")
    return BaseSkill(tool, skill, path, original_sha256, original_content)


def _parse_ref(value: object) -> PatchRef:
    if not isinstance(value, dict):
        raise OspError("activePatches entries must be objects")
    patch_id, sha256 = _strings(value, "id", "sha256")
    return PatchRef(patch_id, sha256)


def _parse_rendered(value: object) -> RenderedSkill:
    if not isinstance(value, dict):
        raise OspError("renderedSkills entries must be objects")
    tool, skill, path, sha256 = _strings(value, "tool", "skill", "path", "sha256")
    return RenderedSkill(tool, skill, path, sha256)


def _strings(value: dict, *keys: str) -> tuple[str, ...]:
    result = tuple(value.get(key) for key in keys)
    if not all(isinstance(item, str) and item for item in result):
        raise OspError(f"{MANIFEST_NAME} contains missing or invalid fields: {', '.join(keys)}")
    return result  # type: ignore[return-value]
