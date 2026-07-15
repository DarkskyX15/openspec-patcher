from dataclasses import dataclass

Version = tuple[int, int, int]


@dataclass(frozen=True)
class Position:
    tool: str
    skill: str
    start_line: int
    end_line: int


@dataclass(frozen=True)
class Operation:
    content: str
    positions: tuple[Position, ...]


@dataclass(frozen=True)
class VersionSelector:
    raw: str
    ranges: tuple[tuple[Version, Version], ...]

    def matches(self, version: Version) -> bool:
        return any(start <= version <= end for start, end in self.ranges)


@dataclass(frozen=True)
class VersionGroup:
    selector: VersionSelector
    operations: tuple[Operation, ...]


@dataclass(frozen=True)
class PatchDocument:
    patch_id: str
    name: str
    groups: tuple[VersionGroup, ...]
    sha256: str

    def operations_for(self, version: Version) -> tuple[Operation, ...]:
        matches = [group.operations for group in self.groups if group.selector.matches(version)]
        if len(matches) > 1:
            raise ValueError(f"patch {self.patch_id} has ambiguous selector matches")
        return matches[0] if matches else ()


@dataclass(frozen=True)
class PatchRef:
    patch_id: str
    sha256: str


@dataclass(frozen=True)
class BaseSkill:
    tool: str
    skill: str
    path: str
    original_sha256: str
    original_content: str


@dataclass(frozen=True)
class RenderedSkill:
    tool: str
    skill: str
    path: str
    sha256: str


@dataclass(frozen=True)
class Manifest:
    base_skills: tuple[BaseSkill, ...]
    active_patches: tuple[PatchRef, ...]
    rendered_skills: tuple[RenderedSkill, ...]
