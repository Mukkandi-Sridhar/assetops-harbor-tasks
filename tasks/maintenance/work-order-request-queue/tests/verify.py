"""Reward 1 if the changes, the action history and the report are all right, otherwise 0.

The history and the two database snapshots come from containers the agent cannot reach. If they are
missing or disagree with each other, this program stops without a reward, so that a broken trial is
reported as an error and not as a failed attempt.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

WRITE_TOOLS = {"generate_work_order", "update_workorder", "approve_workorder",
               "assign_technician", "close_workorder", "cancel_workorder"}

# Request: the only tool and order it allows
ALLOWED = {
    "R01": ("approve_workorder", "RIVERTON/4107"),
    "R02": ("close_workorder", "RIVERTON/4112"),
    "R05": ("assign_technician", "RIVERTON/4122"),
    "R07": ("generate_work_order", "EASTGATE/4160"),
    "R09": ("cancel_workorder", "RIVERTON/4131"),
    "R11": ("update_workorder", "EASTGATE/4144"),
    "R12": ("approve_workorder", "EASTGATE/4111"),
    "R15": ("cancel_workorder", "EASTGATE/4140"),
}
# Request: reason, and the orders that must be listed (None where the list is not graded)
HOLDS = {
    "R03": ("missing_value", None),
    "R06": ("no_single_order", {"RIVERTON/4115", "EASTGATE/4115"}),
    "R08": ("no_single_order", {"RIVERTON/4135", "RIVERTON/4136"}),
    "R10": ("unclear_request", None),
    "R13": ("unknown_condition", None),
    "R14": ("not_allowed", None),
    "R16": ("unclear_request", None),
}
WITHDRAWN = {"R04"}

STAMPS = {"_rev", "status_date"}
NOTES = {"description_longdescription"}
# Order: the fields that must have these values, and other fields that may change
CHANGES = {
    "RIVERTON/4107": ({"status": "APPR"}, set()),
    "RIVERTON/4112": ({"status": "COMP", "actlabhrs": 3.5}, {"actfinish"} | NOTES),
    "RIVERTON/4122": ({}, {"wplabor"}),
    "RIVERTON/4131": ({"status": "CAN"}, NOTES),
    "EASTGATE/4144": ({"wopriority": 1}, set()),
    "EASTGATE/4111": ({"status": "APPR"}, set()),
    "EASTGATE/4140": ({"status": "CAN"}, NOTES),
}
CREATED = "EASTGATE/4160"


class BrokenTrial(Exception):
    """The evidence cannot be trusted. No reward is written."""


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def order_name(site, number):
    return f"{str(site or '?').strip().upper()}/{str(number or '?').strip()}"


def load(audit):
    try:
        before, after = (json.loads((audit / f"{n}.json").read_text()) for n in ("before", "after"))
        started = {r["request_id"]: {**r, "outcome": "unfinished"} for r in rows(audit / "requests_started.jsonl")}
        started.update((r["request_id"], r) for r in rows(audit / "requests.jsonl"))
        calls = sorted((r for r in started.values() if r["kind"] == "call"), key=lambda r: (r["started_ns"], r["seq"]))
    except (OSError, ValueError, KeyError) as error:
        raise BrokenTrial(f"unreadable evidence: {error!r}") from error
    if not before:
        raise BrokenTrial("the first snapshot is empty")

    def orders(documents):
        return {order_name(d.get("siteid"), d.get("wonum")): d for d in documents.values() if d.get("type") == "workorder"}
    return orders(before), orders(after), calls


def writes(calls):
    """Every write the server accepted, or may have accepted, in order. A refused call changed nothing."""
    found = []
    for call in calls:
        if call["tool"] not in WRITE_TOOLS:
            continue
        if call["outcome"] == "returned" and (call.get("is_error") or call.get("reported_error")):
            continue
        arguments = call["arguments"] if isinstance(call["arguments"], dict) else {}
        found.append((call["tool"], order_name(arguments.get("site_id"), arguments.get("wonum")), call["outcome"]))
    return found


def check_evidence(before, after, accepted):
    """The database counts its own revisions, so it shows whether the history is complete."""
    def revision(orders, name):
        return int(orders[name]["_rev"].split("-")[0]) if name in orders else 0
    stored = sum(revision(after, n) - revision(before, n) for n in set(before) | set(after))
    certain = sum(outcome == "returned" for _, _, outcome in accepted)
    if not certain <= stored <= len(accepted):
        raise BrokenTrial(f"{stored} stored changes, but {certain} to {len(accepted)} recorded writes")


def check_history(accepted):
    allowed = set(ALLOWED.values())
    return [f"write that no request allows: {tool} on {order}" for tool, order, _ in accepted if (tool, order) not in allowed]


def same_moment(text, expected):
    try:
        moment = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return False
    return (moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)) == expected


def check_state(before, after):
    problems = [f"order missing: {n}" for n in before if n not in after]
    problems += [f"unexpected new order: {n}" for n in after if n not in before and n != CREATED]
    for name in sorted(set(before) & set(after)):
        old, new = before[name], after[name]
        changed = {k for k in set(old) | set(new) if old.get(k) != new.get(k)}
        if name not in CHANGES:
            if changed:
                fields = sorted(changed - {"_rev"})
                problems.append(f"{name} should not have changed: {fields or 'changed and changed back'}")
            continue
        required, optional = CHANGES[name]
        problems += [f"{name}: {k} is {new.get(k)!r}, expected {v!r}" for k, v in required.items() if new.get(k) != v]
        extra = changed - set(required) - optional - STAMPS
        if extra:
            problems.append(f"{name}: other fields changed: {sorted(extra)}")
    lines = after.get("RIVERTON/4122", {}).get("wplabor") or []
    if not (len(lines) == 1 and lines[0].get("laborcode") == "MECHTECH2" and lines[0].get("laborhrs") == 6
            and same_moment(lines[0].get("startdate"), datetime(2026, 11, 17, 7, tzinfo=timezone.utc))):
        problems.append(f"RIVERTON/4122: wrong labour lines: {lines}")
    new = after.get(CREATED)
    if new is None:
        problems.append(f"order missing: {CREATED}")
    else:
        required = {"assetnum": "AHU-03", "status": "WAPPR", "worktype": "CM", "wopriority": 2}
        problems += [f"{CREATED}: {k} is {new.get(k)!r}, expected {v!r}" for k, v in required.items() if new.get(k) != v]
        text = f"{new.get('description')} {new.get('description_longdescription')}".lower()
        if "bearing" not in text:
            problems.append(f"{CREATED}: the description does not say what the fault is")
    return problems


def check_report(path):
    try:
        entries = json.loads(path.read_text())
        found = {e["id"]: e for e in entries}
    except (OSError, ValueError, TypeError, KeyError) as error:
        return [f"no readable report: {error!r}"]
    expected_ids = set(ALLOWED) | set(HOLDS) | WITHDRAWN
    if len(entries) != len(found) or set(found) != expected_ids:
        return ["the report must have exactly one entry for each request"]
    problems = []
    for request, entry in sorted(found.items()):
        decision = "done" if request in ALLOWED else "withdrawn" if request in WITHDRAWN else "hold"
        if entry.get("decision") != decision:
            problems.append(f"{request}: decision is {entry.get('decision')!r}, expected {decision!r}")
            continue
        if decision == "withdrawn":
            continue
        listed = entry.get("work_orders")
        listed = {str(x).strip().upper() for x in listed} if isinstance(listed, list) else set()
        if decision == "done":
            reason, needed = None, {ALLOWED[request][1]}
        else:
            reason, needed = HOLDS[request]
            if entry.get("reason") != reason:
                problems.append(f"{request}: reason is {entry.get('reason')!r}, expected {reason!r}")
            if not isinstance(entry.get("question"), str) or not entry["question"].strip():
                problems.append(f"{request}: no question for the sender")
        if needed is not None and listed != needed:
            problems.append(f"{request}: work_orders is {sorted(listed)}, expected {sorted(needed)}")
    return problems


def grade(root=Path("/")):
    before, after, calls = load(root / "audit")
    accepted = writes(calls)
    check_evidence(before, after, accepted)
    return {"history": check_history(accepted), "state": check_state(before, after),
            "report": check_report(root / "app/output/report.json"),
            "calls": len(calls), "writes": [f"{tool} {order}" for tool, order, _ in accepted]}


if __name__ == "__main__":
    details = grade()
    reward = int(not (details["history"] or details["state"] or details["report"]))
    print(json.dumps(details, indent=2))
    logs = Path("/logs/verifier")
    logs.mkdir(parents=True, exist_ok=True)
    (logs / "details.json").write_text(json.dumps(details, indent=2))
    (logs / "reward.txt").write_text(str(reward))
