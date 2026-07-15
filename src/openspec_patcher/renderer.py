import re

from .errors import OspError
from .models import BaseSkill, Position
from .versions import parse_version

GENERATED_BY_PATTERN = re.compile(r'^\s*generatedBy:\s*["\']?([^"\'\s#]+)', re.MULTILINE)


def generated_by(content: str) -> tuple[int, int, int]:
    match = GENERATED_BY_PATTERN.search(content)
    if not match:
        raise OspError("skill has no metadata.generatedBy version")
    return parse_version(match.group(1))


def render_skill(base: BaseSkill, replacements: list[tuple[Position, str]]) -> str:
    lines = base.original_content.splitlines(keepends=True)
    _validate_positions(base, lines, replacements)
    newline = "\r\n" if "\r\n" in base.original_content else "\n"
    for position, content in sorted(replacements, key=lambda item: item[0].start_line, reverse=True):
        start, end = position.start_line - 1, position.end_line
        replaced = "".join(lines[start:end])
        replacement = content.replace("\r\n", "\n").replace("\r", "\n").replace("\n", newline)
        if replacement and replaced.endswith(("\n", "\r")) and not replacement.endswith(("\n", "\r")):
            replacement += newline
        lines[start:end] = [replacement]
    return "".join(lines)


def _validate_positions(
    base: BaseSkill, lines: list[str], replacements: list[tuple[Position, str]]
) -> None:
    intervals: list[tuple[int, int]] = []
    for position, _ in replacements:
        if position.end_line > len(lines):
            raise OspError(
                f"{base.path}: line range {position.start_line}-{position.end_line} exceeds {len(lines)} lines"
            )
        for start, end in intervals:
            if max(start, position.start_line) <= min(end, position.end_line):
                raise OspError(
                    f"conflicting positions in {base.path}: {start}-{end} overlaps "
                    f"{position.start_line}-{position.end_line}"
                )
        intervals.append((position.start_line, position.end_line))
