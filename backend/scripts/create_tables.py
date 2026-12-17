"""
Create all tables in the database.
Run from the backend folder:
    python -m scripts.create_tables
Safe to run again: existing tables are left untouched.
"""
from sqlalchemy import text

from app.db import models  # noqa: F401  (importing registers the tables)
from app.db.base import Base
from app.db.session import engine


def main():
    # Create any table that does not exist yet.
    Base.metadata.create_all(engine)

    # Turn on Row Level Security for every table. Supabase exposes tables
    # through a public web API; with this on and no policies, that API
    # cannot read them. Our backend connects directly as the database
    # owner, so it is not affected.
    with engine.begin() as conn:
        for table in Base.metadata.tables:
            conn.execute(text(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY'))

    print("Tables ready:", ", ".join(Base.metadata.tables))


if __name__ == "__main__":
    main()


