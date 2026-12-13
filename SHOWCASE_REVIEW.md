# Cafeteria POS showcase — pre-publication review

## Source inventory

- Source: 78 files (75 Python source files, an original Arabic README, requirements and .gitignore).
- No production `.env`, SQL backups, SQLite files, pictures, or customer content were included.
- The old `requirements.txt` used UTF-16 encoding, which has been normalized to UTF-8.
- Original `tests/unit` and `tests/integration` contained only package `__init__.py` files, not runnable tests.
- The original archive included no MariaDB schema; the README assumed that a database already existed.
- Application connections read environment variables directly; `.env` is not loaded by the application.

## Showcase additions

- `database/schema.sql`: eight empty tables inferred from application models and repository SQL statements, no data inserts.
- `scripts/init_database.py`: safeguards against creating tables in a non-showcase or nonempty database.
- `tests/unit/test_showcase_contract.py`: dependency-free unit and SQL structure tests.
- Updated `README.md` (English) describing developer setup and data entry, with clear runtime limitations.
- Normalized the DB name default to `cafeteria_pos_showcase`, leaving original code behavior otherwise intact.
- Expanded `.gitignore` to exclude local credentials, backups, outputs and local databases.

## Findings / limitations

1. No obvious real credentials, tokens, email addresses or personal phone numbers were detected in the source archive by static pattern scanning. This cannot rule out all secrets.
2. The original application used `root` with a blank password as fallback; the showcase removes that fallback. Set `CAFETERIA_DB_USER` and `CAFETERIA_DB_PASSWORD` explicitly for a dedicated local user. Never use production credentials.
3. The inferred schema and GUI application have not been executed against a live MariaDB/Windows Qt environment in this review. Reconcile schema differences if actual runtime testing reveals them.
4. Printing, receipt PDF rendering and backup/restore need manual end-to-end testing on the developer's machine.
5. Confirm authorization to publish the training project's source code before making a GitHub repository public.
6. Static tests only verify essential model, formatting, validation and schema contracts; they do not replace database integration tests.
