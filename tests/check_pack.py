"""Headless sanity checks for a PopTracker pack.

Run from the repo root:

    python tests/check_pack.py . --ignore-code never

Exit code 0 means no errors (warnings may still be printed). Standard library only, so it runs
anywhere Python 3.10+ does, CI included.

What it checks:
  1. Every .json file in the pack parses. PopTracker accepts // and /* */ comments and trailing
     commas, so those are allowed (reported as a warning, since stricter tools choke on them).
  2. manifest.json exists and has the fields PopTracker needs.
  3. Every image path an item, map or layout points at exists in the pack.
  4. Every item code used in a layout's itemgrid exists in some items file.
  5. Every layout "key" reference points at a layout that exists.
  6. Every map named in a location's map_locations exists.
  7. Every plain item code in access_rules / visibility_rules exists (functions "$x", location
     references "@x" and the codes passed in --ignore-code are skipped). Unknown codes are a
     warning, not an error: PopTracker treats them as "not owned", which is sometimes intended.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

MANIFEST_REQUIRED = ("name", "game_name", "package_version", "package_uid")
IMAGE_KEYS = ("img", "disabled_img", "image", "inherit_img")
SKIP_DIRS = {"node_modules", "__pycache__", "tests"}  # hidden folders (.git etc.) are skipped too


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    @property
    def ok(self) -> bool:
        return not self.errors


# ---------------------------------------------------------------- lenient JSON

_COMMENT_RE = re.compile(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/', re.S)
_TRAILING_COMMA_RE = re.compile(r'"(?:\\.|[^"\\])*"|,(\s*[}\]])', re.S)


def _strip_comments(text: str) -> str:
    return _COMMENT_RE.sub(lambda m: m.group(0) if m.group(0).startswith('"') else "", text)


def _strip_trailing_commas(text: str) -> str:
    return _TRAILING_COMMA_RE.sub(lambda m: m.group(1) if m.group(1) is not None else m.group(0), text)


def load_json(path: Path) -> tuple[object, bool]:
    """Return (data, strict). strict is False when comments/trailing commas had to be removed."""
    text = path.read_text(encoding="utf-8-sig")
    try:
        return json.loads(text), True
    except json.JSONDecodeError:
        return json.loads(_strip_trailing_commas(_strip_comments(text))), False


# ---------------------------------------------------------------- helpers

def _walk(obj):
    """Yield every dict nested anywhere in obj."""
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from _walk(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk(v)


def _split_codes(value) -> list[str]:
    if not isinstance(value, str):
        return []
    return [c.strip() for c in value.split(",") if c.strip()]


def _rule_codes(rule) -> list[str]:
    """Plain item codes in one access rule ("a,b,[c],{d},$f|x,@loc,code:2")."""
    if isinstance(rule, list):
        rule = ",".join(str(r) for r in rule)
    codes = []
    for token in str(rule).split(","):
        token = token.strip().strip("[]{}").strip()
        if not token or token[0] in "$@^":
            continue
        codes.append(token.split(":", 1)[0])
    return codes


def _json_files(pack: Path) -> list[Path]:
    return sorted(
        p for p in pack.rglob("*.json")
        if not any(part in SKIP_DIRS or part.startswith(".") for part in p.relative_to(pack).parts)
    )


def _top_folder(pack: Path, path: Path) -> str:
    parts = path.relative_to(pack).parts
    return parts[0] if len(parts) > 1 else ""


# ---------------------------------------------------------------- the check

def check_pack(pack: Path, ignore_codes: set[str] | None = None) -> Report:
    pack = Path(pack)
    ignore_codes = set(ignore_codes or ())
    report = Report()
    if not pack.is_dir():
        report.error(f"pack folder not found: {pack}")
        return report

    docs: dict[Path, object] = {}
    for path in _json_files(pack):
        rel = path.relative_to(pack).as_posix()
        try:
            data, strict = load_json(path)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            report.error(f"{rel}: does not parse: {exc}")
            continue
        if not strict:
            report.warn(f"{rel}: uses comments or trailing commas (PopTracker accepts them)")
        docs[path] = data

    # 2. manifest
    manifest = docs.get(pack / "manifest.json")
    if manifest is None:
        if not (pack / "manifest.json").exists():
            report.error("manifest.json is missing")
    elif not isinstance(manifest, dict):
        report.error("manifest.json is not an object")
    else:
        for key in MANIFEST_REQUIRED:
            if not manifest.get(key):
                report.error(f"manifest.json: missing '{key}'")
        variants = manifest.get("variants")
        if variants is not None and not isinstance(variants, dict):
            report.error("manifest.json: 'variants' must be an object")

    by_folder: dict[str, list[tuple[str, object]]] = {}
    for path, data in docs.items():
        by_folder.setdefault(_top_folder(pack, path), []).append((path.relative_to(pack).as_posix(), data))

    def _variant_roots() -> list[Path]:
        roots = [pack]
        if isinstance(manifest, dict) and isinstance(manifest.get("variants"), dict):
            roots += [pack / v for v in manifest["variants"]]
        return roots

    # 3. images (a variant folder may override a file, so look there too)
    for path, data in docs.items():
        rel = path.relative_to(pack).as_posix()
        for d in _walk(data):
            for key in IMAGE_KEYS:
                img = d.get(key)
                if isinstance(img, str) and img and not img.startswith("$"):
                    if not any((root / img).is_file() for root in _variant_roots()):
                        report.error(f"{rel}: image not found: {img}")

    # item codes
    codes: set[str] = set()
    for _, data in by_folder.get("items", []):
        for d in _walk(data):
            codes.update(_split_codes(d.get("codes")))
    known_codes = codes | ignore_codes

    # 4/5. layouts
    layout_keys: set[str] = set()
    for _, data in by_folder.get("layouts", []):
        if isinstance(data, dict):
            layout_keys.update(data.keys())
    for rel, data in by_folder.get("layouts", []):
        for d in _walk(data):
            if d.get("type") == "itemgrid":
                for row in d.get("rows", []):
                    for code in row if isinstance(row, list) else []:
                        if isinstance(code, str) and code and code not in known_codes:
                            report.error(f"{rel}: itemgrid uses unknown item code '{code}'")
            if d.get("type") == "layout" and isinstance(d.get("key"), str):
                if d["key"] not in layout_keys:
                    report.error(f"{rel}: unknown layout key '{d['key']}'")

    # 6. maps
    map_names: set[str] = set()
    for _, data in by_folder.get("maps", []):
        for d in data if isinstance(data, list) else []:
            if isinstance(d, dict) and isinstance(d.get("name"), str):
                map_names.add(d["name"])

    # 7. locations
    unknown_rule_codes: dict[str, set[str]] = {}
    for rel, data in by_folder.get("locations", []):
        for d in _walk(data):
            for ml in d.get("map_locations", []) or []:
                if isinstance(ml, dict) and ml.get("map") not in map_names:
                    report.error(f"{rel}: '{d.get('name')}' uses unknown map '{ml.get('map')}'")
            for key in ("access_rules", "visibility_rules"):
                for rule in d.get(key, []) or []:
                    for code in _rule_codes(rule):
                        if code not in known_codes:
                            unknown_rule_codes.setdefault(code, set()).add(rel)
    for code, files in sorted(unknown_rule_codes.items()):
        report.warn(f"rule code '{code}' is not an item code (in {', '.join(sorted(files))})")

    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("pack", type=Path, help="folder holding manifest.json")
    parser.add_argument("--ignore-code", action="append", default=[],
                        help="rule code to accept even though no item defines it (repeatable)")
    parser.add_argument("--quiet", action="store_true", help="print errors only")
    args = parser.parse_args(argv)

    report = check_pack(args.pack, set(args.ignore_code))
    if not args.quiet:
        for w in report.warnings:
            print(f"warning: {w}")
    for e in report.errors:
        print(f"ERROR: {e}")
    print(f"{len(report.errors)} error(s), {len(report.warnings)} warning(s)")
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
