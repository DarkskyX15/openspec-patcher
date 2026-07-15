import argparse
from pathlib import Path
import sys

from .catalog import PatchCatalog
from .engine import PatchEngine
from .errors import OspError
from .manifest import load_manifest
from .project import find_project_root
from .registry import load_registry
from .state import get_last_patch_id, set_last_patch_id


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        if argv and argv[0] == "install":
            return _install(argv[1:])
        if argv and argv[0] == "list":
            return _list(argv[1:])
        if argv and argv[0] == "status":
            return _status(argv[1:])
        if argv and argv[0] == "restore":
            return _restore(argv[1:])
        if argv and argv[0] == "apply":
            argv = argv[1:]
        return _apply(argv)
    except OspError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


def _apply(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="osp", description="Apply an OpenSpec skill patch")
    parser.add_argument("patch_id", nargs="?")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    patch_id = args.patch_id or get_last_patch_id()
    if patch_id is None:
        raise OspError("no patch id supplied and no last-used patch is recorded")
    registry, catalog, project_root = _context()
    document = catalog.get(patch_id)
    result = PatchEngine(registry, catalog).apply(project_root, document, dry_run=args.dry_run)
    if not args.dry_run:
        set_last_patch_id(patch_id)
    _print_result("Applied", patch_id, result.changed_paths, result.active_patch_ids, args.dry_run)
    return 0


def _install(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="osp install")
    parser.add_argument("path", type=Path)
    args = parser.parse_args(argv)
    document, installed = PatchCatalog().install(args.path)
    action = "Installed" if installed else "Already installed"
    print(f"{action}: {document.patch_id} ({document.sha256})")
    return 0


def _list(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="osp list")
    parser.parse_args(argv)
    documents = PatchCatalog().documents()
    if not documents:
        print("No patches installed.")
        return 0
    for document in documents:
        print(f"{document.patch_id}\t{document.name}\t{document.sha256}")
    return 0


def _status(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="osp status")
    parser.parse_args(argv)
    registry, _, project_root = _context()
    manifest = load_manifest(project_root)
    print(f"Project: {project_root}")
    if manifest is None:
        print("Active patches: none")
        return 0
    print("Active patches:")
    for reference in manifest.active_patches:
        print(f"- {reference.patch_id} ({reference.sha256})")
    print("Tracked skills:")
    for base in manifest.base_skills:
        print(f"- {base.tool}/{base.skill}: {base.path}")
    return 0


def _restore(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="osp restore")
    parser.add_argument("patch_id", nargs="?")
    parser.add_argument("-f", "--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    registry, catalog, project_root = _context()
    result = PatchEngine(registry, catalog).restore(
        project_root, args.patch_id, force=args.force, dry_run=args.dry_run
    )
    label = "Restored all patches" if args.patch_id is None else f"Restored {args.patch_id}"
    _print_result(label, None, result.changed_paths, result.active_patch_ids, args.dry_run)
    return 0


def _context():
    registry = load_registry()
    return registry, PatchCatalog(), find_project_root(Path.cwd(), registry)


def _print_result(
    action: str, patch_id: str | None, changed_paths: tuple[Path, ...], active_patch_ids: tuple[str, ...], dry_run: bool
) -> None:
    suffix = " (dry run)" if dry_run else ""
    if patch_id is None:
        print(f"{action}{suffix}.")
    else:
        print(f"{action}: {patch_id}{suffix}.")
    if changed_paths:
        print("Changed skills:")
        for path in changed_paths:
            print(f"- {path}")
    print("Active patches: " + (", ".join(active_patch_ids) if active_patch_ids else "none"))
