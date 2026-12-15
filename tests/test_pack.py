"""Tests for the pack's data files and for the pack checker itself.

Run from the repo root:

    python -m unittest discover -s tests -v
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_pack import check_pack  # noqa: E402

REPO = Path(__file__).resolve().parent.parent

# "never" is used on purpose in rules as a code no item provides (always false).
IGNORED_CODES = {"never"}


class PackTest(unittest.TestCase):
    def test_pack_has_no_errors(self):
        report = check_pack(REPO, IGNORED_CODES)
        self.assertEqual(report.errors, [], "\n".join(report.errors))

    def test_pack_has_no_unexpected_warnings(self):
        report = check_pack(REPO, IGNORED_CODES)
        self.assertEqual(report.warnings, [], "\n".join(report.warnings))

    def test_every_location_file_is_loaded_by_init(self):
        init = (REPO / "scripts" / "init.lua").read_text(encoding="utf-8")
        for path in sorted((REPO / "locations").rglob("*.json")):
            rel = path.relative_to(REPO).as_posix()
            self.assertIn(f'"{rel}"', init, f"{rel} is not loaded in scripts/init.lua")

    def test_versions_json_lists_manifest_version(self):
        manifest = json.loads((REPO / "manifest.json").read_text(encoding="utf-8-sig"))
        versions = json.loads((REPO / "versions.json").read_text(encoding="utf-8-sig"))
        listed = [v.get("package_version") for v in versions.get("versions", [])]
        self.assertIn(manifest["package_version"], listed)


def _find_lua():
    """A Lua 5.4 interpreter: $LUA, then the usual names on PATH, then the Windows installer's folder."""
    if os.environ.get("LUA"):
        return os.environ["LUA"]
    for name in ("lua5.4", "lua54", "lua"):
        found = shutil.which(name)
        if found:
            return found
    local = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Lua" / "bin" / "lua.exe"
    return str(local) if local.is_file() else None


def _location_paths():
    """Every "Area/.../Location/Section" path the location files define, plus the location paths."""
    paths = set()

    def walk(node, prefix):
        path = f"{prefix}/{node['name']}" if prefix else node["name"]
        paths.add(path)
        for section in node.get("sections", []):
            paths.add(f"{path}/{section['name']}")
        for child in node.get("children", []):
            walk(child, path)

    for file in (REPO / "locations").rglob("*.json"):
        for node in json.loads(file.read_text(encoding="utf-8-sig")):
            walk(node, "")
    return paths


def _item_codes():
    codes = set()
    for file in (REPO / "items").glob("*.json"):
        for item in json.loads(file.read_text(encoding="utf-8-sig")):
            codes.update(c.strip() for c in item.get("codes", "").split(",") if c.strip())
    return codes


class LuaScriptTest(unittest.TestCase):
    def test_lua_scripts(self):
        lua = _find_lua()
        if not lua:
            self.skipTest("no Lua interpreter found (set LUA or install Lua 5.4)")
        result = subprocess.run([lua, "tests/lua/test_scripts.lua"], cwd=REPO,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class AutotrackingMappingTest(unittest.TestCase):
    def test_location_mapping_points_at_real_sections(self):
        text = (REPO / "scripts" / "autotracking" / "location_mapping.lua").read_text(encoding="utf-8")
        refs = re.findall(r'\[\d+\]\s*=\s*"@([^"]+)"', text)
        self.assertTrue(refs, "no location mappings found")
        paths = _location_paths()
        missing = sorted({r for r in refs if r not in paths})
        self.assertEqual(missing, [], "unknown locations in location_mapping.lua")

    def test_location_rules_point_at_real_locations(self):
        paths = _location_paths()
        missing = set()
        for file in (REPO / "locations").rglob("*.json"):
            text = file.read_text(encoding="utf-8-sig")
            for ref in re.findall(r'@([^",\]\[{}]+)', text):
                if ref.strip() not in paths:
                    missing.add(f"{file.relative_to(REPO).as_posix()}: @{ref.strip()}")
        self.assertEqual(sorted(missing), [], "unknown @location references in rules")

    def test_item_mapping_points_at_real_items(self):
        text = (REPO / "scripts" / "autotracking" / "item_mapping.lua").read_text(encoding="utf-8")
        codes = set(re.findall(r'\{\s*"([a-z0-9_]+)"\s*,\s*"(?:toggle|progressive|consumable)"', text))
        self.assertTrue(codes, "no item mappings found")
        self.assertEqual(sorted(codes - _item_codes()), [], "unknown item codes in item_mapping.lua")


class CheckerTest(unittest.TestCase):
    """Make sure the checker really catches broken packs."""

    def _pack(self, files):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        base = {
            "manifest.json": {"name": "n", "game_name": "g", "package_version": "1", "package_uid": "u"},
            "items/items.json": [{"name": "Thing", "type": "toggle", "codes": "thing"}],
            "maps/maps.json": [{"name": "map1"}],
        }
        base.update(files)
        for rel, data in base.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            text = data if isinstance(data, str) else json.dumps(data)
            path.write_text(text, encoding="utf-8")
        return root

    def test_clean_pack_passes(self):
        self.assertTrue(check_pack(self._pack({})).ok)

    def test_bad_json_is_an_error(self):
        report = check_pack(self._pack({"items/bad.json": "{ not json"}))
        self.assertFalse(report.ok)

    def test_missing_image_is_an_error(self):
        items = [{"name": "Thing", "type": "toggle", "codes": "thing", "img": "images/nope.png"}]
        report = check_pack(self._pack({"items/items.json": items}))
        self.assertTrue(any("image not found" in e for e in report.errors))

    def test_unknown_itemgrid_code_is_an_error(self):
        layout = {"main": {"type": "itemgrid", "rows": [["thing", "ghost"]]}}
        report = check_pack(self._pack({"layouts/main.json": layout}))
        self.assertTrue(any("'ghost'" in e for e in report.errors))

    def test_unknown_map_is_an_error(self):
        locs = [{"name": "Spot", "map_locations": [{"map": "nowhere", "x": 1, "y": 1}]}]
        report = check_pack(self._pack({"locations/l.json": locs}))
        self.assertTrue(any("unknown map" in e for e in report.errors))

    def test_unknown_rule_code_is_a_warning(self):
        locs = [{"name": "Spot", "access_rules": ["thing,ghost"]}]
        report = check_pack(self._pack({"locations/l.json": locs}))
        self.assertTrue(report.ok)
        self.assertTrue(any("'ghost'" in w for w in report.warnings))


if __name__ == "__main__":
    unittest.main()
