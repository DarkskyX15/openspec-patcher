import re

from .errors import OspError
from .models import Version, VersionSelector

VERSION_PATTERN = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")


def parse_version(value: str) -> Version:
    match = VERSION_PATTERN.fullmatch(value.strip())
    if not match:
        raise OspError(f"invalid version: {value!r}; expected MAJOR.MINOR.PATCH")
    return tuple(int(part) for part in match.groups())  # type: ignore[return-value]


def format_version(version: Version) -> str:
    return ".".join(str(part) for part in version)


def parse_selector(value: str) -> VersionSelector:
    if not isinstance(value, str) or not value.strip():
        raise OspError("version selector must be a non-empty string")

    ranges: list[tuple[Version, Version]] = []
    for term in value.split(","):
        term = term.strip()
        if not term:
            raise OspError(f"invalid empty term in version selector {value!r}")
        parts = term.split("-")
        if len(parts) == 1:
            start = end = parse_version(parts[0])
        elif len(parts) == 2:
            start, end = parse_version(parts[0]), parse_version(parts[1])
            if end < start:
                raise OspError(f"invalid descending version range: {term!r}")
        else:
            raise OspError(f"invalid version range: {term!r}")
        ranges.append((start, end))
    return VersionSelector(raw=value, ranges=tuple(ranges))


def selectors_overlap(left: VersionSelector, right: VersionSelector) -> bool:
    return any(
        max(left_start, right_start) <= min(left_end, right_end)
        for left_start, left_end in left.ranges
        for right_start, right_end in right.ranges
    )
