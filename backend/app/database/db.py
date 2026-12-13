import os
from collections.abc import Generator
from contextlib import closing, contextmanager
from pathlib import Path

import sqlite3


@contextmanager
def connect(database: Path = None) -> Generator[sqlite3.Connection, None, None]:
    DB_DEFAULT_PATH = Path(__file__).resolve().parents[1] / "homekeep.sqlite3"
    DB_DATABASE = Path(os.environ.get("HOMEKEEP_DB_PATH", DB_DEFAULT_PATH))

    with closing(sqlite3.connect(database or DB_DATABASE)) as connection, connection:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        yield connection
