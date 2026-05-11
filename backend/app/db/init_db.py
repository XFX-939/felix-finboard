from __future__ import annotations

from app.db.database import init_database


if __name__ == "__main__":
    db_path = init_database()
    print(f"Initialized Felix FinBoard database at {db_path}")
