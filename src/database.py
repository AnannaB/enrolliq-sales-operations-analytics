from contextlib import closing
from pathlib import Path
import sqlite3
import pandas as pd
from .generation import generate, DATES
from .validation import validate

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data/synthetic.db"


def build(path=DB):
    path.parent.mkdir(parents=True, exist_ok=True)
    raw, targets = generate()
    clean, issues = validate(raw)
    for name, frame in [("leads", raw), ("targets", targets)]:
        frame.to_csv(path.parent / f"synthetic_{name}.csv", index=False)
    with closing(sqlite3.connect(path)) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript("""
        DROP TABLE IF EXISTS issues;
        DROP TABLE IF EXISTS leads;
        DROP TABLE IF EXISTS targets;
        DROP TABLE IF EXISTS representatives;
        DROP TABLE IF EXISTS raw;
        CREATE TABLE raw(raw_row INTEGER PRIMARY KEY, id TEXT, customer TEXT, enquiry TEXT,
        source TEXT, course TEXT, rep TEXT, stage TEXT, contact TEXT, conversion TEXT,
        price REAL, discount REAL, payment TEXT, paid REAL, cost REAL, reason TEXT, follow_up TEXT, reached TEXT);
        CREATE TABLE representatives(rep TEXT PRIMARY KEY);
        CREATE TABLE targets(month TEXT, rep TEXT REFERENCES representatives, target REAL CHECK(target>0),
        PRIMARY KEY(month,rep));
        CREATE TABLE leads(id TEXT PRIMARY KEY, customer TEXT NOT NULL, enquiry TEXT NOT NULL,
        source TEXT, course TEXT, rep TEXT REFERENCES representatives, stage TEXT, contact TEXT,
        conversion TEXT, price REAL, discount REAL, payment TEXT, paid REAL CHECK(paid>=0),
        cost REAL, reason TEXT, follow_up TEXT, reached TEXT, overdue INTEGER,
        raw_row INTEGER UNIQUE REFERENCES raw);
        CREATE TABLE issues(raw_row INTEGER REFERENCES raw, id TEXT, issue TEXT, field TEXT, original TEXT, action TEXT);
        """)
        raw.insert(0, "raw_row", raw.index + 1)
        for name, frame in [("raw",raw), ("representatives",targets[["rep"]].drop_duplicates()),
                            ("targets",targets), ("leads",clean), ("issues",issues)]:
            frame.to_sql(name, db, index=False, if_exists="append")


def load(path=DB):
    if not path.exists():
        build(path)
    with closing(sqlite3.connect(path)) as db:
        return (pd.read_sql("SELECT * FROM leads", db, parse_dates=DATES),
                pd.read_sql("SELECT * FROM targets", db),
                pd.read_sql("SELECT * FROM issues", db),
                pd.read_sql("SELECT * FROM raw", db))


if __name__ == "__main__":
    build()
    print("Synthetic snapshot created", DB)
