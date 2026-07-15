import json
import unittest

from openspec_patcher.errors import OspError
from openspec_patcher.patches import parse_patch_bytes
from openspec_patcher.versions import parse_selector, parse_version


class VersionSelectorTests(unittest.TestCase):
    def test_selector_supports_ranges_and_exact_versions(self) -> None:
        selector = parse_selector("1.4.0-1.4.3,1.5.0")
        self.assertTrue(selector.matches(parse_version("1.4.2")))
        self.assertTrue(selector.matches(parse_version("1.5.0")))
        self.assertFalse(selector.matches(parse_version("1.5.1")))

    def test_patch_rejects_overlapping_selectors(self) -> None:
        payload = {
            "schemaVersion": 1,
            "id": "overlap",
            "name": "Overlap",
            "operations": {
                "1.4.0-1.4.2": [_operation()],
                "1.4.2-1.4.3": [_operation()],
            },
        }
        with self.assertRaisesRegex(OspError, "overlapping version selectors"):
            parse_patch_bytes(json.dumps(payload).encode())


def _operation() -> dict:
    return {
        "content": "replacement",
        "positions": [{"tool": "test", "skill": "alpha", "startLine": 1, "endLine": 1}],
    }
