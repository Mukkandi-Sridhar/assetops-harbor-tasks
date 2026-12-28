"""Write environment/desk/signoffs.csv: the sign-offs for the planned orders, mixed with routine ones."""
import csv
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "environment/services"))
sys.dont_write_bytecode = True
import generate  # noqa: E402

PLANNED = [
    ("5203", "K.OWENS", "2026-12-15T09:20:00Z", 3200), ("5217", "R.IYER", "2026-12-11T13:05:00Z", 23500),
    ("5208", "R.IYER", "2026-12-10T10:30:00Z", 24000), ("5208", "R.IYER", "2027-01-06T11:15:00Z", 31000),
    ("5208", "S.HOLM", "2027-01-07T09:40:00Z", 31000), ("5221", "D.PARK", "2027-01-05T09:10:00Z", 3900),
    ("5212", "D.PARK", "2026-12-30T14:25:00Z", 4100), ("5226", "R.IYER", "2026-12-17T08:50:00Z", 12000),
    ("5205", "K.OWENS", "2026-12-16T15:10:00Z", 3100), ("5219", "L.FARIAS", "2026-12-18T10:05:00Z", 4500),
    ("5210", "T.BECK", "2026-12-21T12:45:00Z", 8800), ("5224", "L.FARIAS", "2027-01-06T08:35:00Z", 9600),
    ("5224", "A.NOOR", "2027-01-06T15:20:00Z", ""), ("5214", "L.FARIAS", "2026-12-21T09:30:00Z", 2200),
    ("5201", "L.FARIAS", "2026-12-29T10:15:00Z", 1800), ("5229", "K.OWENS", "2026-12-14T11:00:00Z", 4300),
    ("5216", "L.FARIAS", "2026-12-22T13:30:00Z", 2400), ("5236", "K.OWENS", "2026-12-18T14:10:00Z", 2600),
    ("5238", "L.FARIAS", "2026-12-21T10:40:00Z", 1900), ("5239", "K.OWENS", "2026-12-21T08:55:00Z", 1400),
    ("5241", "L.FARIAS", "2026-12-17T13:20:00Z", 3300), ("5243", "K.OWENS", "2026-12-22T09:05:00Z", 2800),
    ("5245", "L.FARIAS", "2026-12-22T11:45:00Z", 3600), ("5247", "K.OWENS", "2026-12-22T15:30:00Z", 1700),
]
rng = random.Random(5)
rows = list(PLANNED)
for record in generate.collections()["workorder"]:
    if record["wonum"] < "5200" and record["siteid"] == "RIVERTON" and record["status"] in ("COMP", "CLOSE", "APPR", "WSCH"):
        when = datetime.fromisoformat(record["reportdate"][:19]) + timedelta(hours=rng.randint(3, 60))
        person = rng.choice(["K.OWENS", "L.FARIAS"]) if when < datetime(2026, 12, 24) else "L.FARIAS"
        rows.append((record["wonum"], person, when.strftime("%Y-%m-%dT%H:%M:00Z"), int(record["esttotalcost"])))
with open(TASK / "environment/desk/signoffs.csv", "w") as f:
    writer = csv.writer(f, lineterminator="\n")
    writer.writerow(["work_order", "signed_by", "signed_at", "amount"])
    writer.writerows(sorted(rows, key=lambda row: row[2]))
