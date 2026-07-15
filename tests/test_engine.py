import json
import os
from pathlib import Path
import tempfile
import unittest

from openspec_patcher.catalog import PatchCatalog
from openspec_patcher.engine import PatchEngine
from openspec_patcher.errors import OspError
from openspec_patcher.manifest import load_manifest
from openspec_patcher.registry import Registry


ORIGINAL_SKILL = """---
metadata:
  generatedBy: \"1.4.1\"
---
alpha
bravo
charlie
delta
"""


class PatchEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.previous_data_dir = os.environ.get("OSP_DATA_DIR")
        os.environ["OSP_DATA_DIR"] = str(Path(self.temporary.name) / "user-data")
        self.addCleanup(self._restore_environment)

        self.root = Path(self.temporary.name) / "project"
        (self.root / "openspec").mkdir(parents=True)
        (self.root / "openspec" / "config.yaml").write_text("schema: spec-driven\n", encoding="utf-8")
        self.skill_path = self.root / ".tool" / "skills" / "alpha" / "SKILL.md"
        self.skill_path.parent.mkdir(parents=True)
        self.skill_path.write_text(ORIGINAL_SKILL, encoding="utf-8")
        self.registry = Registry(
            project_markers=("openspec/config.yaml",),
            skills={"alpha": {"test": ".tool/skills/alpha/SKILL.md"}},
        )
        self.catalog = PatchCatalog()
        self.engine = PatchEngine(self.registry, self.catalog)

    def test_multiple_patches_render_from_the_same_base_and_restore_one(self) -> None:
        first = self._install("first", 5, 5, "alpha\nalpha-extra")
        second = self._install("second", 7, 7, "charlie-extra")

        self.engine.apply(self.root, first)
        self.engine.apply(self.root, second)

        self.assertEqual(
            self.skill_path.read_text(encoding="utf-8"),
            ORIGINAL_SKILL.replace("alpha\n", "alpha\nalpha-extra\n").replace("charlie\n", "charlie-extra\n"),
        )
        manifest = load_manifest(self.root)
        self.assertIsNotNone(manifest)
        self.assertEqual([reference.patch_id for reference in manifest.active_patches], ["first", "second"])

        self.engine.restore(self.root, "first")
        self.assertEqual(
            self.skill_path.read_text(encoding="utf-8"), ORIGINAL_SKILL.replace("charlie\n", "charlie-extra\n")
        )

        self.engine.restore(self.root)
        self.assertEqual(self.skill_path.read_text(encoding="utf-8"), ORIGINAL_SKILL)
        self.assertIsNone(load_manifest(self.root))

    def test_rejects_overlapping_active_positions_without_writing(self) -> None:
        first = self._install("first", 5, 5, "first")
        conflicting = self._install("conflicting", 5, 6, "conflict")
        self.engine.apply(self.root, first)
        rendered_before = self.skill_path.read_text(encoding="utf-8")

        with self.assertRaisesRegex(OspError, "conflicting positions"):
            self.engine.apply(self.root, conflicting)

        self.assertEqual(self.skill_path.read_text(encoding="utf-8"), rendered_before)
        manifest = load_manifest(self.root)
        self.assertEqual([reference.patch_id for reference in manifest.active_patches], ["first"])

    def test_force_restore_replaces_drifted_skill(self) -> None:
        first = self._install("first", 5, 5, "first")
        self.engine.apply(self.root, first)
        self.skill_path.write_text("manually changed\n", encoding="utf-8")

        with self.assertRaisesRegex(OspError, "differs from rendered manifest"):
            self.engine.restore(self.root)

        self.engine.restore(self.root, force=True)
        self.assertEqual(self.skill_path.read_text(encoding="utf-8"), ORIGINAL_SKILL)
        self.assertIsNone(load_manifest(self.root))

    def test_manifest_requires_the_locally_installed_patch_hash(self) -> None:
        first = self._install("first", 5, 5, "first")
        second = self._install("second", 7, 7, "second")
        self.engine.apply(self.root, first)
        self.engine.apply(self.root, second)
        patch_path = Path(os.environ["OSP_DATA_DIR"]) / "patches" / "second.json"
        patch_path.write_text(json.dumps(_patch_payload("second", 7, 7, "different")), encoding="utf-8")

        with self.assertRaisesRegex(OspError, "SHA-256 differs"):
            self.engine.restore(self.root, "first")

    def _install(self, patch_id: str, start_line: int, end_line: int, content: str):
        source = Path(self.temporary.name) / f"{patch_id}.json"
        source.write_text(json.dumps(_patch_payload(patch_id, start_line, end_line, content)), encoding="utf-8")
        document, _ = self.catalog.install(source)
        return document

    def _restore_environment(self) -> None:
        if self.previous_data_dir is None:
            os.environ.pop("OSP_DATA_DIR", None)
        else:
            os.environ["OSP_DATA_DIR"] = self.previous_data_dir


def _patch_payload(patch_id: str, start_line: int, end_line: int, content: str) -> dict:
    return {
        "schemaVersion": 1,
        "id": patch_id,
        "name": patch_id,
        "operations": {
            "1.4.1": [
                {
                    "content": content,
                    "positions": [
                        {
                            "tool": "test",
                            "skill": "alpha",
                            "startLine": start_line,
                            "endLine": end_line,
                        }
                    ],
                }
            ]
        },
    }
