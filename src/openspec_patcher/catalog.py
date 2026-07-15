from importlib import resources
from pathlib import Path

from .errors import OspError
from .io_utils import atomic_write_bytes
from .models import PatchDocument
from .patches import load_patch, parse_patch_bytes
from .state import patch_directory


class PatchCatalog:
    def documents(self) -> list[PatchDocument]:
        documents: list[PatchDocument] = []
        bundled = resources.files("openspec_patcher.resources").joinpath("patches")
        if bundled.is_dir():
            for entry in bundled.iterdir():
                if entry.name.endswith(".json"):
                    documents.append(parse_patch_bytes(entry.read_bytes()))
        directory = patch_directory()
        if directory.is_dir():
            for path in sorted(directory.glob("*.json")):
                documents.append(load_patch(path))
        return _unique_documents(documents)

    def get(self, patch_id: str) -> PatchDocument:
        for document in self.documents():
            if document.patch_id == patch_id:
                return document
        raise OspError(f"patch not found: {patch_id}")

    def install(self, source: Path) -> tuple[PatchDocument, bool]:
        document = load_patch(source)
        destination = patch_directory() / f"{document.patch_id}.json"
        if destination.is_file():
            installed = load_patch(destination)
            if installed.sha256 == document.sha256:
                return document, False
            raise OspError(f"an installed patch already uses id {document.patch_id!r} with different content")

        for existing in self.documents():
            if existing.patch_id == document.patch_id:
                if existing.sha256 == document.sha256:
                    return document, False
                raise OspError(f"a bundled patch already uses id {document.patch_id!r} with different content")
        try:
            atomic_write_bytes(destination, source.read_bytes())
        except OSError as error:
            raise OspError(f"cannot install patch: {error}") from error
        return document, True


def _unique_documents(documents: list[PatchDocument]) -> list[PatchDocument]:
    by_id: dict[str, PatchDocument] = {}
    for document in documents:
        existing = by_id.get(document.patch_id)
        if existing is None:
            by_id[document.patch_id] = document
        elif existing.sha256 != document.sha256:
            raise OspError(f"multiple patches use id {document.patch_id!r} with different content")
    return sorted(by_id.values(), key=lambda document: document.patch_id)
