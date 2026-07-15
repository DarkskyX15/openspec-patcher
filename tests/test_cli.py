import json
import os
from pathlib import Path
import tempfile
import unittest

from openspec_patcher.cli import main
from openspec_patcher.manifest import load_manifest


class CliTests(unittest.TestCase):
    def test_install_and_list(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            previous = os.environ.get("OSP_DATA_DIR")
            os.environ["OSP_DATA_DIR"] = str(Path(temporary) / "data")
            try:
                source = Path(temporary) / "custom.json"
                source.write_text(json.dumps(_patch()), encoding="utf-8")
                self.assertEqual(main(["install", str(source)]), 0)
                self.assertEqual(main(["list"]), 0)
            finally:
                if previous is None:
                    os.environ.pop("OSP_DATA_DIR", None)
                else:
                    os.environ["OSP_DATA_DIR"] = previous

    def test_builtin_patch_applies_and_restores_in_an_opencode_project(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "project"
            (root / "openspec").mkdir(parents=True)
            (root / "openspec" / "config.yaml").write_text("schema: spec-driven\n", encoding="utf-8")
            originals = _create_opencode_skills(root)
            previous_data = os.environ.get("OSP_DATA_DIR")
            previous_directory = Path.cwd()
            os.environ["OSP_DATA_DIR"] = str(Path(temporary) / "data")
            os.chdir(root)
            try:
                self.assertEqual(main(["zh-cn-output"]), 0)
                self.assertIsNotNone(load_manifest(root))
                for path, original in originals.items():
                    self.assertIn("**必须使用中文进行文档编写和用户交互**", path.read_text(encoding="utf-8"))
                    self.assertIn(original.splitlines()[11], path.read_text(encoding="utf-8"))

                self.assertEqual(main(["restore"]), 0)
                self.assertIsNone(load_manifest(root))
                for path, original in originals.items():
                    self.assertEqual(path.read_text(encoding="utf-8"), original)

                self.assertEqual(main([]), 0)
                self.assertIsNotNone(load_manifest(root))
                self.assertEqual(main(["restore"]), 0)
                self.assertIsNone(load_manifest(root))
            finally:
                os.chdir(previous_directory)
                if previous_data is None:
                    os.environ.pop("OSP_DATA_DIR", None)
                else:
                    os.environ["OSP_DATA_DIR"] = previous_data


def _patch() -> dict:
    return {
        "schemaVersion": 1,
        "id": "cli-test",
        "name": "CLI test",
        "operations": {
            "1.4.1": [
                {
                    "content": "patched",
                    "positions": [
                        {"tool": "test", "skill": "alpha", "startLine": 1, "endLine": 1}
                    ],
                }
            ]
        },
    }


def _create_opencode_skills(root: Path) -> dict[Path, str]:
    intros = {
        "openspec-apply-change": "Implement tasks from an OpenSpec change.",
        "openspec-archive-change": "Archive a completed change in the experimental workflow.",
        "openspec-explore": "Enter explore mode. Think deeply. Visualize freely. Follow the conversation wherever it goes.",
        "openspec-propose": "Propose a new change - create the change and generate all artifacts in one step.",
        "openspec-sync-specs": "Sync delta specs from a change to main specs.",
    }
    originals: dict[Path, str] = {}
    for skill, intro in intros.items():
        path = root / ".opencode" / "skills" / skill / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        content = (
            "---\n"
            f"name: {skill}\n"
            "description: test\n"
            "license: MIT\n"
            "compatibility: Requires openspec CLI.\n"
            "metadata:\n"
            "  author: openspec\n"
            "  version: \"1.0\"\n"
            "  generatedBy: \"1.4.1\"\n"
            "---\n"
            "\n"
            f"{intro}\n"
        )
        path.write_text(content, encoding="utf-8")
        originals[path] = content
    return originals
