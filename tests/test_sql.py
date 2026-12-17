import sqlite3
from src.database import ROOT, build


def test_queries(tmp_path):
    path=tmp_path/"snapshot.db"
    build(path)
    db=sqlite3.connect(path)
    assert not db.execute("PRAGMA foreign_key_check").fetchall()
    queries=(ROOT/"sql/analytics.sql").read_text().strip().split(";")[:-1]
    results=[db.execute(q).fetchall() for q in queries]
    assert len(results)>=10 and all(results)
    assert len(results[4])==120 and len(results[5])==15
    assert sum(row[1] for row in results[0])==sum(row[3] for row in results[4])
    db.close()
