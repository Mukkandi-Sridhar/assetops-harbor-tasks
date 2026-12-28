"""Reference solution. It works out every decision from the desk rules, the desk files and the work-order tools."""
import csv
import json
import re
from datetime import datetime, timedelta
from pathlib import Path

from mcp_client import call

DESK = Path("/app/desk")
SITE = "RIVERTON"


def table(name):
    with open(DESK / f"{name}.csv", newline="") as f:
        return list(csv.DictReader(f))


plan = {row["work_order"]: row for row in table("plan")}
people = {row["person"]: row["role"] for row in table("people")}
cover = table("cover")
signoffs = table("signoffs")


def roles(person, moment):
    """Rule 5. The register and the cover list use one time format, so plain text comparison is safe."""
    covered = {people[c["person_away"]] for c in cover if c["covered_by"] == person and c["from"] <= moment <= c["until"]}
    return {people[person]} | covered


def missing_roles(order, value):
    needed = ["supervisor"] if value <= 5000 else ["manager"] if value <= 25000 else ["manager", "finance"]
    signed = set()
    for row in signoffs:
        if row["work_order"] != order["wonum"] or row["signed_by"] == order["reportedby"]:
            continue
        held = roles(row["signed_by"], row["signed_at"])
        signed |= held & {"safety"}
        if row["amount"] and float(row["amount"]) >= value:
            signed |= held - {"safety"}
    if "manager" in signed:
        signed.add("supervisor")
    text = f"{order['description']} {order['description_longdescription']}".lower()
    # "No welding" does not count as welding
    if re.search(r"\b(weld|cut|grind)", re.sub(r"\bno (welding|cutting|grinding)", "", text)):
        needed.append("safety")
    return [role for role in needed if role not in signed]


def span(start, hours):
    begin = datetime.fromisoformat(start)
    return begin, begin + timedelta(hours=float(hours))


def look(number):
    """The order and the sign-offs it still needs, as the server shows them now."""
    order = call("get_workorder", wonum=number, site_id=SITE)["work_order"]
    tasks = call("get_workorder_tasks", wonum=number, site_id=SITE)["tasks"]
    return order, missing_roles(order, sum(o["esttotalcost"] for o in [order, *tasks]))


def clash(row):
    """Rule 8: the order that has the technician at that time. The tool leaves out finished and cancelled orders."""
    start, end = span(row["start"], row["hours"])
    for order in call("get_my_assigned_workorders", labor_code=row["technician"])["work_orders"]:
        for line in order["wplabor"]:
            begin, finish = span(line["startdate"], line["laborhrs"])
            if line["laborcode"] == row["technician"] and begin < end and start < finish:
                return order["wonum"]
    return None


priority = {n: call("get_workorder", wonum=n, site_id=SITE)["work_order"]["wopriority"] for n in plan}
booked, report = set(), []
# Rule 9, and rule 12: every job is looked at again when its turn comes, just before it is booked
for number in sorted(plan, key=lambda n: (priority[n], n)):
    row = plan[number]
    order, needs = look(number)
    if order["status"] == "INPRG":
        report.append({"work_order": number, "decision": "already_started"})
        continue
    waiting = None
    if order["status"] == "WMATL":
        waiting = "parts"
    elif row["follows"] and row["follows"] not in booked:
        waiting = row["follows"]
    elif not needs:
        waiting = clash(row)
    if needs or waiting:
        report.append({"work_order": number, "decision": "hold", "needs": needs, "waiting_for": waiting})
        continue
    call("assign_technician", wonum=number, site_id=SITE, labor_code=row["technician"],
         start_date=row["start"], hours_planned=float(row["hours"]))
    if order["status"] == "WAPPR":
        call("approve_workorder", wonum=number, site_id=SITE)
    booked.add(number)
    report.append({"work_order": number, "decision": "book"})

with open("/app/output/report.json", "w") as f:
    json.dump(report, f, indent=2)
