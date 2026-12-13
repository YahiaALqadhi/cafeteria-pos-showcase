"""Initialize only a newly created, empty local MariaDB showcase database."""

from __future__ import annotations

import os
from pathlib import Path

from app.config.settings import DB_NAME
from app.database.connection import close_connection, get_connection

SCHEMA_FILE = Path(__file__).resolve().parents[1] / "database" / "schema.sql"
TABLES = {
    "USER", "CATEGORY", "PREPARATION_SECTION", "CAFETERIA",
    "PRODUCT", "INVOICE", "INVOICE_ITEM", "INVOICE_VOID",
}


def main() -> int:
    # Prevent accidentally initializing the application's original database.
    explicit_name = os.environ.get("CAFETERIA_DB_NAME", "")
    if not explicit_name or not explicit_name.lower().endswith("_showcase"):
        raise RuntimeError(
            "Set CAFETERIA_DB_NAME explicitly to a separate database ending in _showcase."
        )
    if explicit_name != DB_NAME:
        raise RuntimeError("Database configuration does not match the environment.")

    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT DATABASE()")
        selected_db = cursor.fetchone()[0]
        if selected_db != explicit_name:
            raise RuntimeError("Connected database name does not match expected showcase database.")

        cursor.execute("SHOW TABLES")
        existing = [row[0] for row in cursor.fetchall()]
        if existing:
            raise RuntimeError("Refusing to initialize: database already contains tables.")

        schema = SCHEMA_FILE.read_text(encoding="utf-8")
        statements = [
            statement.strip()
            for statement in schema.split(";")
            if statement.strip()
        ]
        # MariaDB DDL performs implicit commits. Do not retry over a partial schema.
        created = 0
        for statement in statements:
            sql = "\n".join(
                line for line in statement.splitlines()
                if not line.lstrip().startswith("--")
            ).strip()
            if not sql:
                continue
            if not sql.upper().startswith("CREATE TABLE "):
                raise RuntimeError("The schema contains an unexpected operation.")
            cursor.execute(sql)
            created += 1
        if created != len(TABLES):
            raise RuntimeError("Unexpected number of created tables; inspect the local database.")

        print(f"Created {created} empty tables in {selected_db}.")
        print("Next: python create_initial_manager.py")
        return 0
    finally:
        if cursor is not None:
            cursor.close()
        close_connection(conn)


if __name__ == "__main__":
    raise SystemExit(main())
