"""Export a deterministic, read-only catalog from an installed Civ VI gameplay cache.

The catalog contains factual native definitions, never a native game state or a
promise that Python reproduces native modifier and turn semantics.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3

SCHEMA = "civ6-headless-rules-catalog-v1"
TABLES = (
    "Technologies", "TechnologyPrereqs", "TechnologyModifiers",
    "Civics", "CivicPrereqs", "CivicModifiers", "Boosts",
    "Yields", "Terrains", "Features", "Resources", "Improvements",
    "Terrain_YieldChanges", "Feature_YieldChanges", "Resource_YieldChanges", "Improvement_YieldChanges",
    "Feature_AdjacentYields", "Improvement_Adjacencies", "Improvement_BonusYieldChanges",
    "Improvement_ValidTerrains", "Improvement_ValidFeatures", "Improvement_ValidResources",
    "Resource_Harvests", "Buildings", "Building_YieldChanges", "BuildingModifiers",
    "Units", "UnitOperations", "TypeTags", "UnitAbilities", "UnitAbilityModifiers",
    "Routes", "Feature_UnitMovements", "Projects", "Districts", "Adjacency_YieldChanges",
    "Governments", "GovernmentModifiers", "Policies", "PolicyModifiers",
    "Governors", "Governors_XP2", "GovernorPromotions", "GovernorPromotionSets",
    "GovernorPromotionPrereqs", "GovernorPromotionModifiers", "GovernorPromotionConditions",
    "Eras", "Eras_XP1", "Eras_XP2", "Moments", "CommemorationTypes", "CommemorationModifiers",
    "Beliefs", "BeliefModifiers", "Religions",
    "DynamicModifiers", "Modifiers", "ModifierArguments",
    "Requirements", "RequirementArguments", "RequirementSets", "RequirementSetRequirements",
    "GameSpeeds", "GameSpeed_Scalings", "GameSpeed_Turns", "GameSpeed_Durations", "GlobalParameters",
)
REQUIRED = frozenset(("Technologies", "TechnologyPrereqs", "Civics", "CivicPrereqs",
                      "Yields", "GameSpeeds", "Eras_XP2", "Governors", "Modifiers"))
LIMITS = (
    "Native definitions only: no save state, installed-mod fingerprint or game engine behavior proof.",
    "Raw Cost and GameSpeed columns are not guaranteed effective cost for a particular player.",
    "Modifier and requirement rows are metadata until their effects and conditions are explicitly supported.",
)


def stable_json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def file_identity(path):
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    stat = path.stat()
    return digest, stat.st_size, stat.st_mtime_ns


def reject_wal(path):
    wal = path.with_name(path.name + "-wal")
    if wal.exists() and wal.stat().st_size:
        raise ValueError("nonempty SQLite WAL; export from a stable native cache snapshot")


def export_catalog(database):
    path = Path(database).resolve(strict=True)
    reject_wal(path)
    before = file_identity(path)
    uri = path.as_uri() + "?mode=ro&immutable=1"
    with sqlite3.connect(uri, uri=True) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA query_only=ON")
        found = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if missing := sorted(REQUIRED - found):
            raise ValueError("not a compatible Gathering Storm gameplay cache; missing " + ", ".join(missing))
        tables = {}
        for name in TABLES:
            if name in found:
                raw = [dict(r) for r in db.execute(f'SELECT * FROM "{name}"')]
                tables[name] = sorted(raw, key=stable_json)
    reject_wal(path)
    if file_identity(path) != before:
        raise ValueError("source database changed during export")
    online = next((r for r in tables["GameSpeeds"] if r.get("GameSpeedType") == "GAMESPEED_ONLINE"), None)
    if not online or type(online.get("CostMultiplier")) not in (int, float):
        raise ValueError("missing native Online game speed record")
    provenance = {
        "database_sha256": before[0], "database_bytes": before[1],
        "source": "local_installed_debug_gameplay_cache", "profile_hint": "gathering_storm_tables_present",
        "active_mod_set_verified": False, "online_cost_multiplier_raw": online["CostMultiplier"],
    }
    return {"schema": SCHEMA, "provenance": provenance, "limitations": LIMITS,
            "table_counts": {k: len(v) for k, v in tables.items()},
            "optional_tables_missing": sorted(set(TABLES) - found), "tables": tables}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--database", type=Path, required=True)
    p.add_argument("--output", type=Path, help="new JSON file; does not overwrite an existing file")
    args = p.parse_args()
    try:
        catalog = export_catalog(args.database)
        if args.output:
            content = stable_json(catalog)
            with args.output.open("x", encoding="utf-8") as f:
                f.write(content + "\n")
    except (OSError, sqlite3.Error, ValueError, TypeError) as exc:
        p.error(str(exc))
    print(stable_json({k: v for k, v in catalog.items() if k != "tables"}))


if __name__ == "__main__":
    main()
