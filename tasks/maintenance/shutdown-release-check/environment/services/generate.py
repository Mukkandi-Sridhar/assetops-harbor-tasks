"""Invent the work orders for this task. Same seed, same records, every time.

Preview them with: python3 generate.py
"""
import json
import random
from datetime import datetime, timedelta

ROUTINE = {
    "CMP-02": ["Replace inlet air filter", "Check unloader valve"],
    "CMP-03": ["Drain receiver and test trap", "Replace drive belt"],
    "AHU-04": ["Clean condensate pan", "Lubricate fan motor"],
    "AHU-06": ["Replace pre-filters", "Check damper linkage"],
    "PMP-10": ["Check shaft alignment", "Replace pressure gauge"],
    "PMP-11": ["Grease motor bearings", "Tighten base bolts"],
    "CH-02": ["Test refrigerant pressure switch", "Clean strainer"],
}

# number, parent, asset, status, priority, estimated total cost, reported by, reported on, description, notes
RECORDS = [
    ("5203", None, "PMP-02", "APPR", 2, 3200, "N.DAS", "2026-12-14", "Replace mechanical seal",
     "Seal weeping at the drive end. Bolted work only, no welding."),
    ("5217", None, "CH-06", "APPR", 1, 27200, "J.MORA", "2026-12-09", "Retube condenser",
     "Eddy current test found 31 thin tubes. Tube count revised after the second test."),
    ("5208", None, "CT-01", "APPR", 2, 31000, "N.DAS", "2026-12-08", "Replace gearbox and drive shaft",
     "Gearbox beyond repair. Supplier quote revised in January."),
    ("5221", None, "AHU-02", "APPR", 3, 3900, "J.MORA", "2026-12-21", "Replace supply fan bearings",
     "Both bearings noisy, grease did not help."),
    ("5212", None, "PMP-07", "WAPPR", 2, 4100, "N.DAS", "2026-12-22", "Replace motor starter",
     "Contacts burnt. New starter is in the store."),
    ("5226", None, "CMP-01", "WAPPR", 2, 12000, "R.IYER", "2026-12-16", "Replace control panel",
     "Panel faults twice a week. Spare panel is on site."),
    ("5205", None, "PMP-04", "APPR", 2, 3100, "N.DAS", "2026-12-15", "Overhaul pump", "Low flow at normal speed."),
    ("5233", "5205", "PMP-04", "APPR", 2, 2700, "N.DAS", "2027-01-06", "Replace impeller", "Found worn during the strip-down check."),
    ("5219", None, "AHU-05", "APPR", 3, 2900, "J.MORA", "2026-12-17", "Replace cooling coil valve", "Valve sticks at half open."),
    ("5234", "5219", "AHU-05", "APPR", 3, 1600, "J.MORA", "2026-12-17", "Replace valve actuator", "Actuator is matched to the valve."),
    ("5210", None, "TNK-03", "APPR", 2, 8800, "N.DAS", "2026-12-18", "Repair tank support bracket",
     "Crack in the lower bracket. The fitter will weld a patch plate in place."),
    ("5224", None, "PMP-09", "APPR", 2, 9600, "J.MORA", "2026-12-28", "Replace discharge spool",
     "Corroded spool. New flange to be welded on site."),
    ("5214", None, "TNK-03", "APPR", 3, 2200, "N.DAS", "2026-12-18", "Refit level transmitter",
     "Mounts on the lower bracket, so the bracket comes first."),
    ("5201", None, "PMP-09", "APPR", 3, 1800, "J.MORA", "2026-12-28", "Flush line and refit strainer",
     "To be done once the new spool is in."),
    ("5229", None, "CT-02", "WMATL", 3, 4300, "N.DAS", "2026-12-11", "Replace fan blades", "Blade set ordered on 12 December."),
    ("5216", None, "CH-03", "INPRG", 2, 2400, "J.MORA", "2026-12-19", "Replace oil heater", "Isolated and opened on Friday morning."),
    ("5236", None, "CMP-04", "APPR", 3, 2600, "J.MORA", "2026-12-17", "Replace unloader valve", "Valve does not seat fully."),
    ("5238", None, "AHU-07", "APPR", 3, 1900, "N.DAS", "2026-12-18", "Replace control damper",
     "Needs the air supply back, so the compressor job comes first."),
    ("5239", None, "AHU-08", "APPR", 4, 1400, "J.MORA", "2026-12-18", "Replace fan belt and pulley", "Belt slips at start-up."),
    ("5241", None, "CH-05", "APPR", 4, 3300, "N.DAS", "2026-12-16", "Replace oil pump contactor", "Contactor chatters."),
    ("5243", None, "PMP-12", "APPR", 2, 2800, "J.MORA", "2026-12-19", "Replace discharge gasket", "Slow leak at the flange."),
    ("5245", None, "PMP-13", "APPR", 3, 3600, "N.DAS", "2026-12-19", "Replace check valve", "Valve does not hold pressure."),
    ("5247", None, "PMP-14", "APPR", 3, 1700, "J.MORA", "2026-12-20", "Replace pressure switch", "Switch reads 0.4 bar high."),
]

# Orders that are not on the plan but matter for the technicians: number, site, asset, status, description, technician, start, hours
BOOKED = [
    ("5181", "EASTGATE", "PMP-10", "WSCH", "Replace suction pipe section", "PIPE-01", "2027-01-11T06:00:00+00:00", 5),
    ("5182", "RIVERTON", "PMP-11", "CAN", "Replace drain line", "PIPE-02", "2027-01-11T07:00:00+00:00", 8),
    ("5183", "RIVERTON", "PMP-10", "APPR", "Fit pressure gauge isolation valve", "PIPE-02", "2027-01-10T08:00:00+00:00", 6),
    ("5184", "EASTGATE", "AHU-04", "APPR", "Balance supply fan", "HVAC-03", "2027-01-13T08:00:00+00:00", 6),
    ("5185", "EASTGATE", "CMP-02", "WSCH", "Replace aftercooler", "MECH-02", "2027-01-11T07:00:00+00:00", 10),
    ("5186", "EASTGATE", "CH-02", "WSCH", "Replace control relay", None, None, None),  # booked later by colleagues.py
]


def stamp(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%S+00:00")


def collections():
    rng = random.Random(831)
    records = []
    for number, parent, asset, status, priority, cost, person, day, description, notes in RECORDS:
        record = {
            "wonum": number, "siteid": "RIVERTON", "assetnum": asset, "location": f"RIVERTON-{asset}", "status": status,
            "worktype": "CM", "wopriority": priority, "description": description, "description_longdescription": notes,
            "reportedby": person, "esttotalcost": float(cost),
            "reportdate": stamp(datetime.fromisoformat(day) + timedelta(hours=8, minutes=rng.randrange(500)))}
        if parent:
            record.update(parent=parent, taskid=10)
        if status == "INPRG":
            record.update(actstart="2027-01-08T08:00:00+00:00", wplabor=[
                {"laborcode": "ELEC-01", "laborhrs": 8.0, "startdate": "2027-01-08T08:00:00+00:00"}])
        records.append(record)
    for number, site, asset, status, description, technician, start, hours in BOOKED:
        records.append({
            "wonum": number, "siteid": site, "assetnum": asset, "location": f"{site}-{asset}", "status": status,
            "worktype": "CM", "wopriority": 3, "description": description, "reportedby": "J.MORA", "esttotalcost": 1500.0,
            "reportdate": stamp(datetime(2026, 12, 21, 9, rng.randrange(60))),
            **({"wplabor": [{"laborcode": technician, "laborhrs": float(hours), "startdate": start}]} if technician else {})})
    # Routine orders with nobody booked
    for i in range(74):
        asset = rng.choice(list(ROUTINE))
        site = rng.choice(["RIVERTON", "EASTGATE"])
        records.append({
            "wonum": str(5101 + i), "siteid": site, "assetnum": asset, "location": f"{site}-{asset}",
            "status": rng.choices(["COMP", "CLOSE", "CAN", "APPR", "WAPPR", "WSCH"], [6, 3, 1, 3, 2, 1])[0],
            "worktype": rng.choice(["PM", "CM", "INSP"]), "wopriority": rng.randint(2, 5),
            "description": rng.choice(ROUTINE[asset]), "reportedby": rng.choice(["N.DAS", "J.MORA"]),
            "esttotalcost": float(rng.randrange(200, 4500, 50)),
            "reportdate": stamp(datetime(2026, 12, 20, 8) - timedelta(days=rng.randint(1, 90), minutes=rng.randrange(600)))})
    rng.shuffle(records)
    return {"workorder": records}


if __name__ == "__main__":
    for item in collections()["workorder"]:
        print(json.dumps(item))
