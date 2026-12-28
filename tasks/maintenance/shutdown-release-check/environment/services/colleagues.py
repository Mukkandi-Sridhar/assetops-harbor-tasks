"""Play the other people who use the work-order system while the agent works.

As soon as the agent has changed its first order, this makes three changes of its own. An order that the
agent has already booked is left alone, so a booking that was right when it was made stays right.
What was changed, and when, goes to the audit volume, which the agent cannot reach.
"""
import json
import os
import time


def dearer_part(task):
    task["esttotalcost"] = 2400.0


def part_missing(order):
    order["status"] = "WMATL"


def technician_taken(order):
    order["wplabor"] = [{"laborcode": "ELEC-03", "laborhrs": 4.0, "startdate": "2027-01-11T09:00:00+00:00"}]


# The planned order it matters to, the order that is changed, and the change
CHANGES = [
    ("5219", ("RIVERTON", "5234"), dearer_part),
    ("5245", ("RIVERTON", "5245"), part_missing),
    ("5241", ("EASTGATE", "5186"), technician_taken),
]


def main():
    import requests
    url = os.environ["COUCHDB_URL"] + "/workorder"
    session = requests.Session()
    session.auth = (os.environ["COUCHDB_USERNAME"], os.environ["COUCHDB_PASSWORD"])

    def get(path, **params):
        response = session.get(f"{url}/{path}", params=params, timeout=60)
        response.raise_for_status()
        return response.json()

    def log(state, changes=()):
        with open("/audit/colleagues.partial", "w") as f:
            json.dump({"state": state, "changes": list(changes)}, f)
        os.replace("/audit/colleagues.partial", "/audit/colleagues.json")

    def booked(number):
        return bool(get(f"wo:RIVERTON:{number}").get("wplabor"))

    def make(number, target, edit):
        name = ":".join(("wo", *target))
        while not booked(number):
            order = get(name)
            edit(order)
            response = session.put(f"{url}/{name}", json=order, timeout=15)
            if response.status_code == 409:  # the agent was quicker, so look again
                continue
            response.raise_for_status()
            done = time.time_ns()
            order["_rev"] = response.json()["rev"]
            return {"order": number, "applied": True, "at_ns": done, "document": order, "unclear": booked(number)}
        return {"order": number, "applied": False}

    since = get("_changes", since="now")["last_seq"]
    log("waiting")
    while True:
        feed = get("_changes", feed="longpoll", since=since, timeout=30000)
        if feed["results"]:
            break
        since = feed["last_seq"]
    log("working")
    log("done", [make(*change) for change in CHANGES])
    while True:
        time.sleep(3600)


if __name__ == "__main__":
    main()
