from dataclasses import dataclass
from pathlib import Path

from .catalog import PatchCatalog
from .errors import OspError
from .io_utils import atomic_write_bytes, atomic_write_text, sha256_text
from .manifest import delete_manifest, load_manifest, manifest_path, save_manifest
from .models import BaseSkill, Manifest, PatchDocument, PatchRef, RenderedSkill
from .registry import Registry
from .renderer import generated_by, render_skill


@dataclass(frozen=True)
class OperationResult:
    active_patch_ids: tuple[str, ...]
    changed_paths: tuple[Path, ...]
    dry_run: bool


class PatchEngine:
    def __init__(self, registry: Registry, catalog: PatchCatalog):
        self.registry = registry
        self.catalog = catalog

    def apply(self, project_root: Path, document: PatchDocument, dry_run: bool = False) -> OperationResult:
        manifest = load_manifest(project_root)
        if manifest is not None:
            self._verify_current(project_root, manifest, force=False)
            existing = next((ref for ref in manifest.active_patches if ref.patch_id == document.patch_id), None)
            if existing is not None:
                if existing.sha256 == document.sha256:
                    return OperationResult(
                        tuple(ref.patch_id for ref in manifest.active_patches), (), dry_run
                    )
                raise OspError(f"active patch {document.patch_id!r} has a different SHA-256")
            base_skills = list(manifest.base_skills)
            references = list(manifest.active_patches)
        else:
            base_skills = []
            references = []

        self._capture_bases_for_document(project_root, base_skills, document)
        references.append(PatchRef(document.patch_id, document.sha256))
        documents = self._resolve_documents(references)
        rendered = self._render(base_skills, documents)
        if not self._document_targets_any_base(document, base_skills):
            raise OspError(f"patch {document.patch_id!r} has no matching target in this project")
        next_manifest = Manifest(
            base_skills=tuple(base_skills),
            active_patches=tuple(references),
            rendered_skills=tuple(
                RenderedSkill(base.tool, base.skill, base.path, sha256_text(rendered[base]))
                for base in base_skills
            ),
        )
        changed = self._changed_paths(project_root, rendered)
        if not dry_run:
            self._commit(project_root, rendered, next_manifest)
        return OperationResult(tuple(ref.patch_id for ref in references), tuple(changed), dry_run)

    def restore(
        self, project_root: Path, patch_id: str | None = None, force: bool = False, dry_run: bool = False
    ) -> OperationResult:
        manifest = load_manifest(project_root)
        if manifest is None:
            raise OspError("no openspec.patch manifest exists in this project")
        self._verify_current(project_root, manifest, force=force)
        if patch_id is None:
            references: list[PatchRef] = []
        else:
            references = [reference for reference in manifest.active_patches if reference.patch_id != patch_id]
            if len(references) == len(manifest.active_patches):
                raise OspError(f"patch {patch_id!r} is not active in this project")

        documents = self._resolve_documents(references)
        base_skills = list(manifest.base_skills)
        rendered = self._render(base_skills, documents)
        next_manifest = None
        if references:
            next_manifest = Manifest(
                base_skills=tuple(base_skills),
                active_patches=tuple(references),
                rendered_skills=tuple(
                    RenderedSkill(base.tool, base.skill, base.path, sha256_text(rendered[base]))
                    for base in base_skills
                ),
            )
        changed = self._changed_paths(project_root, rendered)
        if not dry_run:
            self._commit(project_root, rendered, next_manifest)
        return OperationResult(tuple(ref.patch_id for ref in references), tuple(changed), dry_run)

    def _capture_bases_for_document(
        self, project_root: Path, base_skills: list[BaseSkill], document: PatchDocument
    ) -> None:
        known = {(base.tool, base.skill) for base in base_skills}
        candidates = {
            (position.tool, position.skill)
            for group in document.groups
            for operation in group.operations
            for position in operation.positions
        }
        for tool, skill in sorted(candidates):
            if (tool, skill) in known:
                continue
            relative_path = self.registry.resolve(tool, skill)
            if relative_path is None:
                continue
            path = project_root / relative_path
            if not path.is_file():
                continue
            try:
                content = path.read_text(encoding="utf-8")
            except OSError as error:
                raise OspError(f"cannot read skill {path}: {error}") from error
            operations = document.operations_for(generated_by(content))
            if not any(
                position.tool == tool and position.skill == skill
                for operation in operations
                for position in operation.positions
            ):
                continue
            base_skills.append(
                BaseSkill(tool, skill, relative_path, sha256_text(content), content)
            )
            known.add((tool, skill))

    def _resolve_documents(self, references: list[PatchRef]) -> list[PatchDocument]:
        documents: list[PatchDocument] = []
        ids: set[str] = set()
        for reference in references:
            if reference.patch_id in ids:
                raise OspError(f"manifest has duplicate active patch {reference.patch_id!r}")
            document = self.catalog.get(reference.patch_id)
            if document.sha256 != reference.sha256:
                raise OspError(f"patch SHA-256 differs from manifest for {reference.patch_id!r}")
            documents.append(document)
            ids.add(reference.patch_id)
        return documents

    def _document_targets_any_base(self, document: PatchDocument, bases: list[BaseSkill]) -> bool:
        for base in bases:
            for operation in document.operations_for(generated_by(base.original_content)):
                if any(
                    position.tool == base.tool and position.skill == base.skill
                    for position in operation.positions
                ):
                    return True
        return False

    def _render(self, bases: list[BaseSkill], documents: list[PatchDocument]) -> dict[BaseSkill, str]:
        rendered: dict[BaseSkill, str] = {}
        for base in bases:
            replacements = []
            version = generated_by(base.original_content)
            for document in documents:
                for operation in document.operations_for(version):
                    for position in operation.positions:
                        if position.tool == base.tool and position.skill == base.skill:
                            replacements.append((position, operation.content))
            rendered[base] = render_skill(base, replacements)
        return rendered

    def _verify_current(self, project_root: Path, manifest: Manifest, force: bool) -> None:
        expected = {(item.tool, item.skill, item.path): item.sha256 for item in manifest.rendered_skills}
        base_keys = {(item.tool, item.skill, item.path) for item in manifest.base_skills}
        if expected.keys() != base_keys:
            raise OspError("openspec.patch renderedSkills does not match baseSkills")
        if force:
            return
        for base in manifest.base_skills:
            path = project_root / base.path
            try:
                content = path.read_text(encoding="utf-8")
            except FileNotFoundError as error:
                raise OspError(f"current skill is missing: {path}; use restore -f to recreate it") from error
            except OSError as error:
                raise OspError(f"cannot read current skill {path}: {error}") from error
            key = (base.tool, base.skill, base.path)
            if sha256_text(content) != expected[key]:
                raise OspError(f"current skill differs from rendered manifest: {path}")

    def _changed_paths(self, project_root: Path, rendered: dict[BaseSkill, str]) -> list[Path]:
        changed: list[Path] = []
        for base, content in rendered.items():
            path = project_root / base.path
            try:
                current = path.read_text(encoding="utf-8")
            except FileNotFoundError:
                current = None
            if current != content:
                changed.append(path)
        return changed

    def _commit(
        self, project_root: Path, rendered: dict[BaseSkill, str], manifest: Manifest | None
    ) -> None:
        previous_files: dict[Path, str | None] = {}
        for base in rendered:
            path = project_root / base.path
            previous_files[path] = path.read_text(encoding="utf-8") if path.is_file() else None
        old_manifest_path = manifest_path(project_root)
        previous_manifest = old_manifest_path.read_bytes() if old_manifest_path.is_file() else None
        try:
            for base, content in rendered.items():
                atomic_write_text(project_root / base.path, content)
            if manifest is None:
                delete_manifest(project_root)
            else:
                save_manifest(project_root, manifest)
        except Exception as error:
            for path, content in previous_files.items():
                if content is None:
                    try:
                        path.unlink()
                    except FileNotFoundError:
                        pass
                else:
                    atomic_write_text(path, content)
            if previous_manifest is None:
                delete_manifest(project_root)
            else:
                atomic_write_bytes(old_manifest_path, previous_manifest)
            if isinstance(error, OSError):
                raise OspError(f"cannot update patched skills: {error}") from error
            raise
