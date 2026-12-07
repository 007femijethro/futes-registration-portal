import csv, sqlite3, sys
from app import db
with open(sys.argv[1],encoding="utf-8-sig",newline="") as f:
    rows=list(csv.DictReader(f))
keys=["id","name","category","faculty","department","day"]
assert rows and all(all(r.get(k,"").strip() for k in keys) for r in rows), "Missing required data"
assert len({r["id"] for r in rows})==len(rows), "Duplicate IDs"
assert all(r["category"] in ("Staff","Student") for r in rows), "Invalid category"
with db() as c:
    c.executemany("INSERT INTO people(id,name,category,faculty,department,day) VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,category=excluded.category,faculty=excluded.faculty,department=excluded.department,day=excluded.day",[tuple(r[k] for k in keys) for r in rows])
print("Imported",len(rows),"participants")
