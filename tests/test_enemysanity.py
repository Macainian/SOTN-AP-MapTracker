"""Tests for the enemysanity squares, their generator and their auto-tracking mapping."""
import json
import re
import struct
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

import generate_enemysanity as gen  # noqa: E402


def _read_json(rel):
    return json.loads((REPO / rel).read_text(encoding="utf-8-sig"))


def _png_size(rel):
    data = (REPO / rel).read_bytes()[:24]
    return struct.unpack(">II", data[16:24])


class GeneratedFilesTest(unittest.TestCase):
    def test_locations_file_is_up_to_date(self):
        self.assertEqual(_read_json("locations/enemysanity.json"), gen.build_locations(),
                         "run: python generate_enemysanity.py")

    def test_lua_mapping_is_up_to_date(self):
        text = (REPO / "scripts/autotracking/enemy_mapping.lua").read_text(encoding="utf-8")
        self.assertEqual(text.replace("\r\n", "\n"), gen.build_lua_mapping(),
                         "run: python generate_enemysanity.py")

    def test_map_images_have_the_strip(self):
        self.assertEqual(_png_size("images/maps/base/map_normal.png"), (gen.MAP_WIDTH, gen.MAP_HEIGHT))
        self.assertEqual(_png_size("images/maps/base/map_inverted.png"), (gen.MAP_WIDTH, gen.MAP_HEIGHT))
        for name, info in gen.MAPS.items():
            expected = (gen.MAP_WIDTH, gen.STRIP_HEIGHT * len(info["rows"]) + gen.MAP_HEIGHT * len(info["base"]))
            self.assertEqual(_png_size(f"images/maps/map_{name}.png"), expected, name)


class EnemyDataTest(unittest.TestCase):
    def test_every_enemy_id_is_listed_once(self):
        ids = [e[0] for e in gen.ENEMIES]
        self.assertEqual(sorted(ids), list(range(400, 541)))

    def test_every_zone_has_an_area_and_every_area_a_square(self):
        areas = set(gen.NORMAL_AREAS) | set(gen.INVERTED_AREAS)
        self.assertEqual(len(gen.NORMAL_AREAS), 13)
        self.assertEqual(len(gen.INVERTED_AREAS), 13)
        for location_id, name, zones in gen.ENEMIES:
            for zone in zones:
                self.assertIn(gen.ZONE_AREAS.get(zone), areas, f"{name}: zone {zone}")

    def test_square_areas_are_real_tracker_areas(self):
        roots = set()
        for path in (REPO / "locations").glob("*/*.json"):
            roots.update(node["name"] for node in _read_json(path.relative_to(REPO).as_posix()))
        for area in gen.NORMAL_AREAS + gen.INVERTED_AREAS:
            self.assertIn(area, roots)

    def test_every_area_has_enemies(self):
        for square in gen.build_locations()[0]["children"]:
            self.assertTrue(square["sections"], square["name"])

    def test_enemy_in_several_areas_is_listed_in_each(self):
        bat = next(e for e in gen.ENEMIES if e[1] == "Bat")
        squares = [s["name"] for s in gen.build_locations()[0]["children"]
                   if any(sec["name"] == "Bat" for sec in s["sections"])]
        self.assertEqual(len(squares), len(gen.enemy_areas(bat[2])))
        self.assertGreater(len(squares), 1)

    def test_special_rule_only_in_first_area(self):
        squares = {s["name"]: s for s in gen.build_locations()[0]["children"]}
        rules = {name: next((sec["access_rules"] for sec in s["sections"] if sec["name"] == "Lesser demon"), None)
                 for name, s in squares.items()}
        self.assertEqual(rules["Long Library Enemies"], ["$canJump,$canCheckEnemies"])
        self.assertEqual(rules["Necromancy Laboratory Enemies"], ["$canAccessInvertedCastle,$canCheckEnemies"])


class RegionRuleTest(unittest.TestCase):
    """Enemies follow the randomizer's regions, including areas split into parts."""

    def _rules(self, square, enemy):
        squares = {s["name"]: s for s in gen.build_locations()[0]["children"]}
        return next(sec["access_rules"] for sec in squares[square]["sections"] if sec["name"] == enemy)

    def test_upper_olrox_needs_flight(self):
        self.assertEqual(self._rules("Olrox's Quarters Enemies", "Bloody zombie"), ["$canFly,$canCheckEnemies"])

    def test_lower_olrox_needs_a_jump_or_the_colosseum_backdoor(self):
        self.assertEqual(self._rules("Olrox's Quarters Enemies", "Hammer"),
                         ["$canJump,$canCheckEnemies", "open_are,jewelofopen,$canCheckEnemies"])

    def test_no_repeated_requirements(self):
        self.assertEqual(self._rules("Olrox's Quarters Enemies", "Olrox"), ["$canFly,$canTransform,$canCheckEnemies"])

    def test_succubus_needs_flight(self):
        for rule in self._rules("Underground Caverns Enemies", "Succubus"):
            self.assertIn("$canFly", rule.split(","))

    def test_starting_areas_need_nothing(self):
        self.assertEqual(self._rules("Castle Entrance Enemies", "Bat"), ["$canCheckEnemies"])

    def test_every_inverted_enemy_needs_the_inverted_castle(self):
        for square in gen.build_locations()[0]["children"]:
            if square["name"][:-len(" Enemies")] in gen.INVERTED_AREAS:
                for sec in square["sections"]:
                    for rule in sec["access_rules"]:
                        self.assertIn("$canAccessInvertedCastle", rule.split(","), f"{square['name']}: {sec['name']}")

    def test_every_rule_ends_with_the_faerie_scroll_check(self):
        for square in gen.build_locations()[0]["children"]:
            for sec in square["sections"]:
                for rule in sec["access_rules"]:
                    self.assertTrue(rule.endswith(gen.BASE_RULE), rule)

    def test_every_zone_has_a_region(self):
        for location_id, name, zones in gen.ENEMIES:
            for zone in zones:
                self.assertIn(gen.enemy_region(zone, name), gen.REGION_RULES, f"{name}: {zone}")

    def test_split_area_overrides_name_real_enemies(self):
        for zone, name in gen.ENEMY_REGIONS:
            self.assertTrue(any(e[1] == name and zone in e[2] for e in gen.ENEMIES), f"{zone} {name}")

    def test_every_mapped_code_is_a_real_section(self):
        sections = set()
        root = _read_json("locations/enemysanity.json")[0]
        for square in root["children"]:
            for sec in square["sections"]:
                sections.add(f"@{root['name']}/{square['name']}/{sec['name']}")
        text = (REPO / "scripts/autotracking/enemy_mapping.lua").read_text(encoding="utf-8")
        codes = re.findall(r'"(@[^"]+)"', text)
        self.assertEqual(sorted(set(codes) - sections), [])
        self.assertEqual(len(set(codes)), len(sections), "every section is reachable from an ID")


class MapLayoutTest(unittest.TestCase):
    def test_squares_fit_in_their_row(self):
        for square in gen.build_locations()[0]["children"]:
            for loc in square["map_locations"]:
                rows = len(gen.MAPS[loc["map"]]["rows"])
                half = gen.SQUARE_SIZE / 2
                self.assertGreaterEqual(loc["x"] - half, 0)
                self.assertLessEqual(loc["x"] + half, gen.MAP_WIDTH)
                self.assertLessEqual(loc["y"] + half, gen.STRIP_HEIGHT * rows)

    def test_squares_do_not_overlap(self):
        for map_name in gen.MAPS:
            spots = [(loc["x"], loc["y"]) for s in gen.build_locations()[0]["children"]
                     for loc in s["map_locations"] if loc["map"] == map_name]
            for i, a in enumerate(spots):
                for b in spots[i + 1:]:
                    self.assertTrue(abs(a[0] - b[0]) >= gen.SQUARE_SIZE or abs(a[1] - b[1]) >= gen.SQUARE_SIZE,
                                    f"{map_name}: {a} and {b}")

    def test_castle_locations_sit_below_the_strip(self):
        for path in (REPO / "locations").glob("*/*.json"):
            def walk(node):
                for loc in node.get("map_locations", []):
                    strip = gen.STRIP_HEIGHT * len(gen.MAPS[loc["map"]]["rows"])
                    self.assertGreater(loc["y"], strip, f"{path.name}: {node['name']}")
                for child in node.get("children", []):
                    walk(child)
            for node in _read_json(path.relative_to(REPO).as_posix()):
                walk(node)


if __name__ == "__main__":
    unittest.main()
