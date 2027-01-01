import sqlite3

DB_PATH = "data/tracker.db"

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

tables = conn.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
    AND name != 'sqlite_sequence'
    ORDER BY name
""").fetchall()

print("\nLIFE FARM TRACKER DATABASE AUDIT")
print("=" * 45)

for table in tables:
    name = table["name"]
    print(f"\nTABLE: {name}")

    columns = conn.execute(
        f'PRAGMA table_info("{name}")'
    ).fetchall()

    for column in columns:
        print(
            f"  {column['name']} "
            f"| {column['type']} "
            f"| Primary Key: {column['pk']}"
        )

    foreign_keys = conn.execute(
        f'PRAGMA foreign_key_list("{name}")'
    ).fetchall()

    for fk in foreign_keys:
        print(
            f"  FOREIGN KEY: {fk['from']} "
            f"-> {fk['table']}.{fk['to']}"
        )

    count = conn.execute(
        f'SELECT COUNT(*) FROM "{name}"'
    ).fetchone()[0]

    print(f"  RECORD COUNT: {count}")

conn.close()
print("\nDATABASE AUDIT COMPLETE")