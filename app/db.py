import os
from pathlib import Path
import psycopg
from psycopg.rows import dict_row


def connect():
    return psycopg.connect(os.getenv("DATABASE_URL","postgresql://marketplace:marketplace_dev@localhost:5433/marketplace"),
                           row_factory=dict_row,connect_timeout=5)


def migrate():
    with connect() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(9042026)")
        conn.execute(Path(__file__).with_name("schema.sql").read_text())
