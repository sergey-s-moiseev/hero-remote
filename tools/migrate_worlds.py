"""Copy a portable SQLite backup into the configured PostgreSQL database."""

import argparse
from pathlib import Path

from hero_remote.postgres import configured_dsn
from hero_remote.session import SessionStore


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    dsn = configured_dsn()
    if not dsn:
        parser.error("Укажите подключение PostgreSQL")
    store = SessionStore(postgres_dsn=dsn)
    try:
        print(f"Перенесено сохранений: {store.import_sqlite(args.source)}")
    finally:
        store.close()


if __name__ == "__main__":
    main()
