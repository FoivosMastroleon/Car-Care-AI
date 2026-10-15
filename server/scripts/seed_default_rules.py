"""Adds a starter set of default (system) maintenance rules.

The intervals are common manufacturer guidelines; the admin can change any of them in Admin -> Rules,
and owners can customize them per car. A rule whose name already exists (ignoring case) is skipped,
so running this twice changes nothing and existing rules are never overwritten.

Run from the server folder, after migrate_rule_fuel_types.py:
    python scripts/seed_default_rules.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import inspect  # noqa: E402

import src.main  # noqa: E402,F401  (loads every model, so their tables are known)
from src.database import SessionLocal, engine  # noqa: E402
from src.models.maintenance_rule import MaintenanceRule, RuleScope  # noqa: E402

COMBUSTION = ["diesel", "hybrid", "lpg", "petrol"]
SPARK_IGNITION = ["hybrid", "lpg", "petrol"]

# (name, category, km, months, fuel types or None for every fuel)
DEFAULT_RULES = [
    ("Oil Change", "engine", 10000, 12, COMBUSTION),
    ("Engine air filter", "engine", 30000, 24, COMBUSTION),
    ("Spark plugs", "engine", 40000, 48, SPARK_IGNITION),
    ("Timing belt", "engine", 100000, 72, COMBUSTION),
    ("Fuel filter", "engine", 30000, 24, ["diesel"]),
    ("LPG system service", "engine", 15000, 12, ["lpg"]),
    ("Coolant", "engine", 60000, 48, None),
    ("Brake pads & discs check", "brakes", 20000, 12, None),
    ("Brake fluid", "brakes", None, 24, None),
    ("Tyre rotation & check", "tyres", 10000, 6, None),
    ("Cabin air filter", "comfort", 15000, 12, None),
    ("Battery check", "electrical", None, 12, None),
    ("Wiper blades", "visibility", None, 12, None),
    ("Vehicle inspection (KTEO)", "inspection", None, 24, None),
]


def main() -> None:
    columns = {column["name"] for column in inspect(engine).get_columns("maintenance_rules")}
    if "fuel_types" not in columns:
        sys.exit("Run scripts/migrate_rule_fuel_types.py first.")

    db = SessionLocal()
    try:
        existing = {rule.rule_name.strip().lower(): rule for rule in db.query(MaintenanceRule).filter(MaintenanceRule.scope == RuleScope.system)}
        added = 0
        for name, category, km, months, fuel_types in DEFAULT_RULES:
            if name.lower() in existing:
                current = existing[name.lower()]
                print(f"  skipped  {name} (already exists, applies to: {', '.join(current.fuel_types or ['every fuel type'])})")
                continue
            db.add(MaintenanceRule(
                scope=RuleScope.system,
                rule_name=name,
                category=category,
                interval_km=km,
                interval_months=months,
                fuel_types=fuel_types,
            ))
            added += 1
            print(f"  added    {name}")
        db.commit()
        print(f"Done: {added} rules added.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
