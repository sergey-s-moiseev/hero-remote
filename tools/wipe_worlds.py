"""Сохранить резервную копию и удалить миры при остановленном сервере."""

import argparse
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if not __package__:
    sys.path.insert(0, str(ROOT))

from hero_remote.postgres import configured_dsn
from hero_remote.session import SessionStore


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup", type=Path, help="новый путь для SQLite-копии")
    parser.add_argument("--sqlite", type=Path, help="явный путь к исходной SQLite-базе")
    args = parser.parse_args(argv)
    try:
        dsn = configured_dsn() if args.sqlite is None else None
        source = args.sqlite or ROOT / ".bench" / "worlds.sqlite3"
        if not dsn and not source.is_file():
            parser.error(f"Исходная база SQLite не найдена: {source}")
        with closing(SessionStore(source, postgres_dsn=dsn)) as store:
            deleted = store.wipe(args.backup)
    except (OSError, RuntimeError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"Сброс прерван. {error}\n")
    print(f"Копия: {args.backup}. Удалено миров: {deleted}. Осталось миров: 0.")


if __name__ == "__main__":
    main()
