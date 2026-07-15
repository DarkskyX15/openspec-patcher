import json
import re
from pathlib import Path

from .errors import OspError
from .io_utils import sha256_bytes
from .models import Operation, PatchDocument, Position, VersionGroup
from .versions import parse_selector, selectors_overlap

PATCH_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def load_patch(path: Path) -> PatchDocument:
    try:
        return parse_patch_bytes(path.read_bytes())
    except OSError as error:
        raise OspError(f"cannot read patch {path}: {error}") from error


def parse_patch_bytes(data: bytes) -> PatchDocument:
    try:
        payload = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise OspError(f"patch must be UTF-8 JSON: {error}") from error
    if not isinstance(payload, dict) or payload.get("schemaVersion") != 1:
        raise OspError("patch schemaVersion must be 1")

    patch_id = payload.get("id")
    if not isinstance(patch_id, str) or not PATCH_ID_PATTERN.fullmatch(patch_id):
        raise OspError("patch id must contain only letters, numbers, '.', '_' or '-'")
    name = payload.get("name")
    if not isinstance(name, str) or not name.strip():
        raise OspError("patch name must be a non-empty string")
    operation_map = payload.get("operations")
    if not isinstance(operation_map, dict) or not operation_map:
        raise OspError("patch operations must be a non-empty object")

    groups: list[VersionGroup] = []
    for selector_text, raw_operations in operation_map.items():
        if not isinstance(selector_text, str) or not isinstance(raw_operations, list):
            raise OspError("each operations entry must map a selector string to an array")
        selector = parse_selector(selector_text)
        operations = tuple(_parse_operation(raw) for raw in raw_operations)
        if not operations:
            raise OspError(f"operations for {selector_text!r} must not be empty")
        groups.append(VersionGroup(selector=selector, operations=operations))

    for index, group in enumerate(groups):
        for other in groups[index + 1 :]:
            if selectors_overlap(group.selector, other.selector):
                raise OspError(
                    f"overlapping version selectors: {group.selector.raw!r} and {other.selector.raw!r}"
                )
    return PatchDocument(patch_id=patch_id, name=name, groups=tuple(groups), sha256=sha256_bytes(data))


def _parse_operation(value: object) -> Operation:
    if not isinstance(value, dict):
        raise OspError("operation must be an object")
    content = value.get("content")
    positions = value.get("positions")
    if not isinstance(content, str):
        raise OspError("operation content must be a string")
    if not isinstance(positions, list) or not positions:
        raise OspError("operation positions must be a non-empty array")
    return Operation(content=content, positions=tuple(_parse_position(position) for position in positions))


def _parse_position(value: object) -> Position:
    if not isinstance(value, dict):
        raise OspError("position must be an object")
    tool, skill = value.get("tool"), value.get("skill")
    start_line, end_line = value.get("startLine"), value.get("endLine")
    if not isinstance(tool, str) or not tool:
        raise OspError("position tool must be a non-empty string")
    if not isinstance(skill, str) or not skill:
        raise OspError("position skill must be a non-empty string")
    if type(start_line) is not int or type(end_line) is not int:
        raise OspError("position startLine and endLine must be integers")
    if start_line < 1 or end_line < start_line:
        raise OspError("position lines must satisfy 1 <= startLine <= endLine")
    return Position(tool=tool, skill=skill, start_line=start_line, end_line=end_line)
