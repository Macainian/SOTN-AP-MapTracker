#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Enemysanity locations for the map tracker.
#
# Each castle area gets a square in a strip above the maps. Clicking a square lists every enemy that can be
# hit in that area; an enemy found in several areas is listed in each of them.
#
# Writes:
#   locations/enemysanity.json                 the squares and their enemy sections
#   scripts/autotracking/enemy_mapping.lua     enemy location ID -> every section that enemy appears in
#   images/maps/map_*.png                      the maps with the area strip on top (needs Pillow)
#
# The plain maps are kept in images/maps/base/. Run "python generate_enemysanity.py" after changing
# anything below. Pass --no-images to skip the map images.

import json
import os
import sys

# Enemy location IDs, names and game zones, in the order the randomizer defines them.
# The first zone is the one the randomizer's logic uses for that enemy.
ENEMIES = [
    (400, "Blood skeleton", ["NZ0", "CAT", "RCAT"]),
    (401, "Bat", ["NO3", "NP3", "DAI", "NO4", "CHI", "RCAT", "RCHI"]),
    (402, "Stone skull", ["RARE", "RNO0", "RNO1"]),
    (403, "Zombie", ["NO3", "NP3"]),
    (404, "Merman", ["NO3", "NP3"]),
    (405, "Skeleton", ["NZ0", "NO0", "NO1", "RCAT"]),
    (406, "Warg", ["NO3", "NP3"]),
    (407, "Bone scimitar", ["NZ0", "ARE", "NO3"]),
    (408, "Merman(red)", ["NO3", "NP3"]),
    (409, "Spittle bone", ["NZ0"]),
    (410, "Axe knight", ["NZ0", "NO0"]),
    (411, "Bloody zombie", ["NZ0", "NO2", "NP3"]),
    (412, "Slinger", ["NO0"]),
    (413, "Ouija table", ["NO0"]),
    (414, "Skelerang", ["NO0", "DAI", "NO2"]),
    (415, "Thornweed", ["CAT", "LIB", "RCHI", "RNO0"]),
    (416, "Gaibon", ["NZ0", "NP3", "RCHI"]),
    (417, "Ghost", ["NO0"]),
    (418, "Marionette", ["NO0"]),
    (419, "Slogra", ["NZ0", "NP3", "RCHI"]),
    (420, "Diplocephalus", ["NO0"]),
    (421, "Flea man", ["LIB", "NO0"]),
    (422, "Medusa head", ["NO1", "NZ1", "RNO0", "RNO2", "RNZ1"]),
    (423, "Blade soldier", ["ARE"]),
    (424, "Bone musket", ["NO1", "ARE"]),
    (425, "Medusa head(yellow)", ["NO1", "NZ1", "RNO0", "RNO2", "RNZ1"]),
    (426, "Plate lord", ["NO0", "ARE"]),
    (427, "Stone rose", ["NO0"]),
    (428, "Axe knight(armored)", ["NO1", "TOP", "ARE"]),
    (429, "Ctulhu", ["NO0", "RNO2", "RNZ0"]),
    (430, "Bone archer", ["NO1", "NO4"]),
    (431, "Bone pillar", ["DAI"]),
    (432, "Doppleganger10", ["NO1", "BO4"]),
    (433, "Owl", ["NO3", "NP3", "ARE"]),
    (434, "Phantom skull", ["NZ1"]),
    (435, "Scylla wyrm", ["NO4", "BO3"]),
    (436, "Skeleton ape", ["NO1", "NO4"]),
    (437, "Spear guard", ["NO1", "NO4"]),
    (438, "Spellbook", ["LIB"]),
    (439, "Winged guard", ["DAI"]),
    (440, "Ectoplasm", ["LIB"]),
    (441, "Sword lord", ["NO1", "NZ1"]),
    (442, "Toad", ["NO4"]),
    (443, "Armor lord", ["NO1", "ARE"]),
    (444, "Corner guard", ["DAI"]),
    (445, "Dhuron", ["LIB"]),
    (446, "Frog", ["NO4"]),
    (447, "Frozen shade", ["NO4"]),
    (448, "Magic tome", ["LIB"]),
    (449, "Skull lord", ["NZ1", "RTOP"]),
    (450, "Black crow", ["DAI"]),
    (451, "Blue raven", ["DAI"]),
    (452, "Corpseweed", ["LIB", "NO4", "CHI", "RCHI", "RNO0"]),
    (453, "Flail guard", ["NZ1"]),
    (454, "Flea rider", ["TOP"]),
    (455, "Spectral sword", ["NO2"]),
    (456, "Bone halberd", ["DAI"]),
    (457, "Scylla", ["NO4", "BO3"]),
    (458, "Hunting girl", ["DAI", "ARE"]),
    (459, "Owl knight", ["NO3", "NP3", "ARE"]),
    (460, "Spectral sword(swords)", ["DAI"]),
    (461, "Vandal sword", ["NZ1"]),
    (462, "Flea armor", ["LIB", "NZ1"]),
    (463, "Hippogryph", ["DAI", "BO5"]),
    (464, "Paranthropus", ["ARE", "RNO1"]),
    (465, "Slime", ["CAT"]),
    (466, "Blade master", ["ARE"]),
    (467, "Wereskeleton", ["CAT"]),
    (468, "Grave keeper", ["ARE", "CAT"]),
    (469, "Gremlin", ["CHI", "CAT", "RNZ0"]),
    (470, "Harpy", ["NZ1"]),
    (471, "Minotaurus", ["ARE", "BO2"]),
    (472, "Werewolf", ["ARE", "BO2"]),
    (473, "Bone ark", ["CAT"]),
    (474, "Valhalla knight", ["ARE", "NO2", "RNZ1"]),
    (475, "Cloaked knight", ["NZ1", "RNZ1"]),
    (476, "Fishhead", ["NO4"]),
    (477, "Lesser demon", ["LIB", "RNZ0"]),
    (478, "Lossoth", ["CAT"]),
    (479, "Salem witch", ["CHI", "RNZ0"]),
    (480, "Blade", ["NO2", "NO3", "NP3", "RNO0"]),
    (481, "Gurkha", ["NO3", "NP3", "RNO0"]),
    (482, "Hammer", ["NO2"]),
    (483, "Discus lord", ["CAT"]),
    (484, "Karasuman", ["NZ1", "RNO2"]),
    (485, "Large slime", ["CAT"]),
    (486, "Hellfire beast", ["CAT"]),
    (487, "Cerberos", ["CHI", "BO7"]),
    (488, "Killer fish", ["NO4", "RNO4"]),
    (489, "Olrox", ["NO2", "BO0"]),
    (490, "Succubus", ["NO4", "DRE"]),
    (491, "Tombstone", ["RTOP"]),
    (492, "Venus weed", ["CHI"]),
    (493, "Lion", ["RLIB"]),
    (494, "Scarecrow", ["RLIB"]),
    (495, "Granfaloon", ["CAT", "BO1"]),
    (496, "Schmoo", ["RLIB"]),
    (497, "Tin man", ["RLIB"]),
    (498, "Ballon pod", ["RDAI", "RNO4"]),
    (499, "Yorick", ["RTOP"]),
    (500, "Bomb knight", ["RNZ1"]),
    (501, "Flying zombie", ["RNO2"]),
    (502, "Bitterfly", ["RNZ0"]),
    (503, "Jack O'bones", ["RNO0", "RNO1", "RNO3", "RNO4"]),
    (504, "Archer", ["RDAI"]),
    (505, "Werewolf(reverse)", ["RARE"]),
    (506, "Black panther", ["RDAI"]),
    (507, "Darkwing bat", ["RNZ1"]),
    (508, "Dragon rider", ["RNO3"]),
    (509, "Minotaur", ["RARE"]),
    (510, "Nova skeleton", ["RNO0", "RNO1", "RNO3", "RNO4"]),
    (511, "Orobourous", ["RNO3"]),
    (512, "White dragon", ["RARE"]),
    (513, "Fire warg", ["RNO3"]),
    (514, "Rock knight", ["RNO4"]),
    (515, "Sniper of goth", ["RDAI"]),
    (516, "Spectral sword(shields)", ["RDAI"]),
    (517, "Ghost dancer", ["RNO2"]),
    (518, "Warg rider", ["RNO3"]),
    (519, "Cave troll", ["RNO4"]),
    (520, "Dark octopus", ["RNO4"]),
    (521, "Fire demon", ["RNZ0"]),
    (522, "Gorgon", ["RNO0"]),
    (523, "Malachi", ["RNO2"]),
    (524, "Akmodan II", ["RNO2", "RBO7"]),
    (525, "Blue venus weed", ["RNO3", "RNO4"]),
    (526, "Doppleganger40", ["RNO4", "RBO5"]),
    (527, "Medusa", ["RDAI", "RBO3"]),
    (528, "The creature", ["RNO1", "RBO4"]),
    (529, "Fake Grant", ["RARE", "RBO0"]),
    (530, "Fake Trevor", ["RARE", "RBO0"]),
    (531, "Imp", ["RDAI", "RNZ0", "RNO4"]),
    (532, "Fake Sipha", ["RARE", "RBO0"]),
    (533, "Beezelbub", ["RNZ0", "RBO1"]),
    (534, "Azaghal", ["RARE", "RNO2"]),
    (535, "Frozen half", ["RCAT"]),
    (536, "Salome", ["RCAT"]),
    (537, "Dodo bird", ["RNO3"]),
    (538, "Galamoth", ["RCAT", "RBO8"]),
    (539, "Guardian", ["RNO0"]),
    (540, "Death", ["RCHI", "RBO2"]),
]

# Game zone -> tracker area. Boss rooms count as part of the area they are in.
ZONE_AREAS = {
    'NO3': 'Castle Entrance', 'NP3': 'Castle Entrance',
    'NZ0': 'Alchemy Laboratory',
    'NO0': 'Marble Gallery',
    'NO1': 'Outer Wall', 'BO4': 'Outer Wall',
    'LIB': 'Long Library',
    'DAI': 'Royal Chapel', 'BO5': 'Royal Chapel',
    'NO2': "Olrox's Quarters", 'BO0': "Olrox's Quarters",
    'ARE': 'Colosseum', 'BO2': 'Colosseum',
    'NO4': 'Underground Caverns', 'BO3': 'Underground Caverns', 'DRE': 'Underground Caverns',
    'CHI': 'Abandoned Mine', 'BO7': 'Abandoned Mine',
    'CAT': 'Catacombs', 'BO1': 'Catacombs',
    'NZ1': 'Clock Tower',
    'TOP': 'Castle Keep',
    'RNO3': 'Reverse Entrance',
    'RNZ0': 'Necromancy Laboratory', 'RBO1': 'Necromancy Laboratory',
    'RNO0': 'Black Marble Gallery',
    'RNO1': 'Reverse Outer Wall', 'RBO4': 'Reverse Outer Wall',
    'RLIB': 'Forbidden Library',
    'RDAI': 'Anti-Chapel', 'RBO3': 'Anti-Chapel',
    'RNO2': "Death Wing's Lair", 'RBO7': "Death Wing's Lair",
    'RARE': 'Reverse Colosseum', 'RBO0': 'Reverse Colosseum',
    'RNO4': 'Reverse Caverns', 'RBO5': 'Reverse Caverns',
    'RCHI': 'Cave', 'RBO2': 'Cave',
    'RCAT': 'Floating Catacombs', 'RBO8': 'Floating Catacombs',
    'RNZ1': 'Reverse Clock Tower',
    'RTOP': 'Reverse Castle Keep',
}

# Squares from left to right, in the order the areas are usually visited.
NORMAL_AREAS = [
    'Castle Entrance', 'Alchemy Laboratory', 'Marble Gallery', 'Outer Wall', 'Long Library', 'Royal Chapel',
    "Olrox's Quarters", 'Colosseum', 'Underground Caverns', 'Abandoned Mine', 'Catacombs', 'Clock Tower',
    'Castle Keep',
]
INVERTED_AREAS = [
    'Reverse Castle Keep', 'Reverse Clock Tower', 'Reverse Outer Wall', 'Forbidden Library',
    'Black Marble Gallery', 'Reverse Entrance', 'Necromancy Laboratory', 'Reverse Colosseum',
    "Death Wing's Lair", 'Anti-Chapel', 'Reverse Caverns', 'Cave', 'Floating Catacombs',
]

# Where each enemy is reached, following the randomizer's regions. Some areas are split in parts with
# different requirements; enemies not named here are in the area's main part.
REGION_RULES = {
    # Each region: alternatives (any one is enough); within one, comma-separated codes are all needed.
    'Always': [''],
    'Upper Clock Tower': ['$canJump'],
    'Royal Chapel': ['jewelofopen', '$canJump'],
    'Upper Castle Keep': ['$canFly'],
    "Lower Olrox's Quarters": ['$canJump', 'open_are,jewelofopen'],
    "Upper Olrox's Quarters": ['$canFly'],
    'Colosseum': ['$canJump', 'open_are,jewelofopen'],
    'Lower Underground Caverns': ['jewelofopen', 'open_no4'],
    'Upper Underground Caverns': ['jewelofopen', 'open_no4,$canFly'],
    'Succubus Underground Caverns': ['jewelofopen,$canFly', 'open_no4,$canFly'],
    'Abandoned Mine': ['jewelofopen,$canFly', 'jewelofopen,leapstone', 'jewelofopen,$canDash', 'open_no4,$canFly'],
    'Inverted Castle': ['$canAccessInvertedCastle'],
}

ZONE_REGIONS = {
    'NO3': 'Always', 'NP3': 'Always', 'NZ0': 'Always', 'NO0': 'Always', 'NO1': 'Always', 'BO4': 'Always',
    'LIB': 'Always',
    'DAI': 'Royal Chapel', 'BO5': 'Royal Chapel',
    'NO2': "Upper Olrox's Quarters", 'BO0': "Upper Olrox's Quarters",
    'ARE': 'Colosseum', 'BO2': 'Colosseum',
    'NO4': 'Upper Underground Caverns', 'BO3': 'Upper Underground Caverns', 'DRE': 'Upper Underground Caverns',
    'CHI': 'Abandoned Mine', 'BO7': 'Abandoned Mine', 'CAT': 'Abandoned Mine', 'BO1': 'Abandoned Mine',
    'NZ1': 'Upper Clock Tower',
    'TOP': 'Upper Castle Keep',
}

# Enemies the randomizer puts in a different part of their area: (zone, enemy) -> region.
ENEMY_REGIONS = {
    ('NO2', 'Spectral sword'): "Lower Olrox's Quarters",
    ('NO2', 'Blade'): "Lower Olrox's Quarters",
    ('NO2', 'Hammer'): "Lower Olrox's Quarters",
    ('NO4', 'Frozen shade'): 'Lower Underground Caverns',
    ('NO4', 'Succubus'): 'Succubus Underground Caverns',
}

# Extra requirements the randomizer adds for some enemies, in the enemy's first zone only.
SPECIAL_RULES = {
    462: '$canJump',             # Flea armor
    476: 'holysymbol',           # Fishhead
    477: '$canJump',             # Lesser demon
    481: '$canHighJump',         # Gurkha
    488: 'holysymbol',           # Killer fish
    489: '$canFly,$canTransform',  # Olrox
    492: 'demoncard',            # Venus weed
}

# Every enemy check also needs Faerie Scroll when that option is on.
BASE_RULE = '$canCheckEnemies'

# Map geometry, in pixels.
MAP_WIDTH = 1245
MAP_HEIGHT = 985        # one castle; the vertical map is both castles stacked
STRIP_HEIGHT = 90       # one row of labels and squares
SQUARE_SIZE = 40
SQUARE_BORDER = 4
LABEL_FONT_SIZE = 15
LABEL_LINE_HEIGHT = 17

# Each map: the rows of squares on it (top to bottom) and the plain map images below the strip.
MAPS = {
    'normal': {'rows': [NORMAL_AREAS], 'base': ['map_normal.png']},
    'inverted': {'rows': [INVERTED_AREAS], 'base': ['map_inverted.png']},
    'vertical': {'rows': [NORMAL_AREAS, INVERTED_AREAS], 'base': ['map_normal.png', 'map_inverted.png']},
}
AREA_MAPS = {
    **{area: ['normal', 'vertical'] for area in NORMAL_AREAS},
    **{area: ['inverted', 'vertical'] for area in INVERTED_AREAS},
}

ROOT_NAME = 'Enemysanity'


def square_name(area):
    """Location name of an area's square."""
    return area + ' Enemies'


def section_name(enemy_name):
    """Display name for an enemy, e.g. "Merman(red)" -> "Merman (red)"."""
    return enemy_name.replace('(', ' (')


def enemy_areas(zones):
    """Tracker areas an enemy appears in, without duplicates, in zone order."""
    areas = []
    for zone in zones:
        area = ZONE_AREAS[zone]
        if area not in areas:
            areas.append(area)
    return areas


def enemy_region(zone, enemy_name):
    """The randomizer's region for an enemy in a zone."""
    if (zone, enemy_name) in ENEMY_REGIONS:
        return ENEMY_REGIONS[(zone, enemy_name)]
    if zone.startswith('R'):
        return 'Inverted Castle'
    return ZONE_REGIONS[zone]


def section_rules(location_id, enemy_name, zones, area):
    """Access rules for an enemy in one area: its region's requirement plus any enemy-specific one."""
    first_zone = next(zone for zone in zones if ZONE_AREAS[zone] == area)
    extra = [BASE_RULE]
    if location_id in SPECIAL_RULES and area == ZONE_AREAS[zones[0]]:
        extra.insert(0, SPECIAL_RULES[location_id])
    rules = []
    for alternative in REGION_RULES[enemy_region(first_zone, enemy_name)]:
        parts = []
        for part in ','.join([alternative] + extra).split(','):
            if part and part not in parts:
                parts.append(part)
        rule = ','.join(parts)
        if rule not in rules:
            rules.append(rule)
    return rules


def square_position(map_name, area):
    """Center of an area's square on a map."""
    for row_index, row in enumerate(MAPS[map_name]['rows']):
        if area in row:
            slot = MAP_WIDTH / len(row)
            x = slot * row.index(area) + slot / 2
            y = row_index * STRIP_HEIGHT + STRIP_HEIGHT - 4 - SQUARE_SIZE / 2
            return round(x), round(y)
    raise KeyError(f"{area} is not on map {map_name}")


def build_locations():
    """The enemysanity locations, as written to locations/enemysanity.json."""
    sections = {area: [] for area in NORMAL_AREAS + INVERTED_AREAS}
    for location_id, name, zones in ENEMIES:
        for area in enemy_areas(zones):
            sections[area].append({
                'name': section_name(name),
                'item_count': 1,
                'access_rules': section_rules(location_id, name, zones, area),
            })

    children = []
    for area in NORMAL_AREAS + INVERTED_AREAS:
        map_locations = []
        for map_name in AREA_MAPS[area]:
            x, y = square_position(map_name, area)
            map_locations.append({
                'map': map_name,
                'x': x,
                'y': y,
                'size': SQUARE_SIZE,
                'border_thickness': SQUARE_BORDER,
            })
        children.append({
            'name': square_name(area),
            'sections': sections[area],
            'map_locations': map_locations,
        })

    return [{
        'name': ROOT_NAME,
        'visibility_rules': ['enemysanity'],
        'children': children,
    }]


def build_lua_mapping():
    """Text of scripts/autotracking/enemy_mapping.lua."""
    lines = [
        '-- Generated by generate_enemysanity.py script.  DO NOT EDIT MANUALLY!',
        '',
        '-- Enemysanity location ID -> every section that enemy is listed under.',
        'ENEMY_LOCATIONS_MAPPING = {',
    ]
    for location_id, name, zones in ENEMIES:
        codes = ', '.join(f'"@{ROOT_NAME}/{square_name(area)}/{section_name(name)}"' for area in enemy_areas(zones))
        lines.append(f'    [{location_id}] = {{ {codes} }},')
    lines.append('}')
    return '\n'.join(lines) + '\n'


def wrap_label(draw, text, font, width):
    """Split a label into lines that fit the given width."""
    lines = []
    current = ''
    for word in text.split():
        candidate = (current + ' ' + word).strip()
        if current and draw.textlength(candidate, font=font) > width:
            lines.append(current)
            current = word
        else:
            current = candidate
    lines.append(current)
    return lines


def build_map_image(map_name, base_dir):
    """A map image with its strip of area labels on top."""
    from PIL import Image, ImageDraw, ImageFont

    rows = MAPS[map_name]['rows']
    strip = STRIP_HEIGHT * len(rows)
    bases = [Image.open(os.path.join(base_dir, name)).convert('RGBA') for name in MAPS[map_name]['base']]
    img = Image.new('RGBA', (MAP_WIDTH, strip + MAP_HEIGHT * len(bases)), (0, 0, 0, 255))
    for i, base in enumerate(bases):
        img.paste(base, (0, strip + MAP_HEIGHT * i))

    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(LABEL_FONT_SIZE)
    for row_index, row in enumerate(rows):
        slot = MAP_WIDTH / len(row)
        label_area = STRIP_HEIGHT - 4 - SQUARE_SIZE - 4
        for area in row:
            x, _ = square_position(map_name, area)
            lines = wrap_label(draw, area, font, slot - 6)
            y = row_index * STRIP_HEIGHT + (label_area - LABEL_LINE_HEIGHT * len(lines)) / 2 + 2
            for line in lines:
                draw.text((x, y), line, font=font, fill=(255, 255, 255, 255), anchor='mt')
                y += LABEL_LINE_HEIGHT
    return img


def main():
    root = os.path.dirname(os.path.abspath(__file__))

    with open(os.path.join(root, 'locations', 'enemysanity.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(build_locations(), f, indent=4, ensure_ascii=False)
        f.write('\n')

    with open(os.path.join(root, 'scripts', 'autotracking', 'enemy_mapping.lua'), 'w', encoding='utf-8',
              newline='\n') as f:
        f.write(build_lua_mapping())

    if '--no-images' not in sys.argv:
        base_dir = os.path.join(root, 'images', 'maps', 'base')
        for map_name in MAPS:
            build_map_image(map_name, base_dir).save(os.path.join(root, 'images', 'maps', f'map_{map_name}.png'))


if __name__ == '__main__':
    main()
