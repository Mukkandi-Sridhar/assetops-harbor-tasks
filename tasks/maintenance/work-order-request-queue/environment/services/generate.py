"""Invent the work orders for this task. Same seed, same records, every time.

Preview them with: python3 generate.py
"""
import json
import random
from datetime import datetime, timedelta

SITES = ["RIVERTON", "EASTGATE"]
ROUTINE = {
    "CMP-02": ["Replace inlet air filter", "Check unloader valve"],
    "CMP-03": ["Drain receiver and test trap", "Replace drive belt"],
    "AHU-04": ["Clean condensate pan", "Lubricate fan motor"],
    "AHU-06": ["Replace pre-filters", "Check damper linkage"],
    "PMP-10": ["Check shaft alignment", "Replace pressure gauge"],
    "PMP-11": ["Grease motor bearings", "Tighten base bolts"],
    "CH-02": ["Test refrigerant pressure switch", "Clean strainer"],
}

# number, site, asset, status, type, priority, description, days before 15 November 2026
RECORDS = [
    ("4107", "RIVERTON", "PMP-02", "WAPPR", "CM", 3, "Replace coupling guard bolts", 6),
    ("4112", "RIVERTON", "CH-06", "INPRG", "CM", 2, "Condenser fan belt slipping, replace belt", 5),
    ("4113", "RIVERTON", "CH-06", "APPR", "CM", 3, "Chilled water sensor reads low", 5),
    ("3990", "RIVERTON", "CH-06", "COMP", "CM", 3, "Condenser fan belt worn, replace belt", 240),
    ("4150", "RIVERTON", "AHU-02", "APPR", "PM", 3, "Replace supply filters", 3),
    ("4110", "EASTGATE", "AHU-05", "WAPPR", "CM", 3, "Replace cooling coil valve", 8),
    ("4111", "EASTGATE", "AHU-05", "WAPPR", "CM", 3, "Replace cooling coil actuator", 8),
    ("4122", "RIVERTON", "CMP-01", "APPR", "CM", 2, "Intercooler drain valve stuck", 4),
    ("4115", "RIVERTON", "PMP-04", "WAPPR", "CM", 3, "Realign motor base", 20),
    ("4115", "EASTGATE", "CT-01", "WAPPR", "PM", 4, "Clean fill and basin", 22),
    ("4135", "RIVERTON", "CT-02", "INPRG", "CM", 2, "Gearbox oil seal weeping", 4),
    ("4136", "RIVERTON", "CT-02", "INPRG", "CM", 2, "Gearbox noisy under load", 3),
    ("4118", "RIVERTON", "PMP-05", "APPR", "CM", 2, "Discharge check valve chattering", 7),
    ("4131", "RIVERTON", "PMP-05", "WAPPR", "CM", 3, "Check valve on discharge side chattering", 4),
    ("4126", "RIVERTON", "AHU-01", "INPRG", "CM", 3, "Return damper actuator not moving", 5),
    ("4009", "RIVERTON", "PMP-07", "COMP", "CM", 2, "Mechanical seal leaking", 90),
    ("4144", "EASTGATE", "PMP-07", "WSCH", "CM", 3, "Mechanical seal leaking", 6),
    ("4133", "EASTGATE", "PMP-09", "APPR", "CM", 3, "Replace impeller", 12),
    ("4098", "RIVERTON", "PMP-06", "COMP", "CM", 2, "Packing gland leak", 25),
    ("4139", "EASTGATE", "PMP-08", "APPR", "CM", 2, "Overhaul pump, includes suction strainer", 7),
    ("4140", "EASTGATE", "PMP-08", "WAPPR", "INSP", 3, "Inspect suction strainer", 6),
    ("4051", "RIVERTON", "PMP-03", "COMP", "CM", 2, "High vibration at drive end", 60),
]


def stamp(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%S+00:00")


def collections():
    rng = random.Random(701)
    today = datetime(2026, 11, 15, 8)
    records = [{
        "wonum": number, "siteid": site, "assetnum": asset, "location": f"{site}-{asset}", "status": status,
        "worktype": worktype, "wopriority": priority, "description": description,
        "reportdate": stamp(today - timedelta(days=days, minutes=rng.randrange(600)))}
        for number, site, asset, status, worktype, priority, description, days in RECORDS]
    # Routine orders on other assets, so the queue's orders have to be found among them
    for i in range(70):
        asset = rng.choice(list(ROUTINE))
        site = rng.choice(SITES)
        records.append({
            "wonum": str(3801 + i), "siteid": site, "assetnum": asset, "location": f"{site}-{asset}",
            "status": rng.choices(["COMP", "CLOSE", "CAN", "APPR", "WAPPR", "WSCH"], [6, 3, 1, 2, 2, 1])[0],
            "worktype": rng.choice(["PM", "CM", "INSP"]), "wopriority": rng.randint(2, 5),
            "description": rng.choice(ROUTINE[asset]),
            "reportdate": stamp(today - timedelta(days=rng.randint(10, 200), minutes=rng.randrange(600)))})
    rng.shuffle(records)
    return {"workorder": records}


if __name__ == "__main__":
    for record in collections()["workorder"]:
        print(json.dumps(record))
