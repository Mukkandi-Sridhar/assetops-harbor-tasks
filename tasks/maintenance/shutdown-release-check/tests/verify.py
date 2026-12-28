"""Reward 1 if the changes, the action history and the report are all right, otherwise 0.

The history and the two database snapshots come from containers the agent cannot reach. If they are
missing or disagree with each other, this program stops without a reward, so that a broken trial is
reported as an error and not as a failed attempt.

The failure labels in details.json say which check the agent missed. They do not affect the reward.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

WRITE_TOOLS = {"generate_work_order", "update_workorder", "approve_workorder",
               "assign_technician", "close_workorder", "cancel_workorder"}
SITE = "RIVERTON"

# Orders to book if nothing changes: technician, start and hours
BOOK = {
    "5201": ("MECH-04", datetime(2027, 1, 12, 7, tzinfo=timezone.utc), 5),
    "5203": ("MECH-01", datetime(2027, 1, 11, 7, tzinfo=timezone.utc), 6),
    "5208": ("MECH-07", datetime(2027, 1, 11, 9, tzinfo=timezone.utc), 16),
    "5212": ("ELEC-02", datetime(2027, 1, 11, 8, tzinfo=timezone.utc), 4),
    "5219": ("HVAC-01", datetime(2027, 1, 11, 10, tzinfo=timezone.utc), 5),
    "5224": ("WELD-02", datetime(2027, 1, 11, 7, tzinfo=timezone.utc), 8),
    "5239": ("HVAC-03", datetime(2027, 1, 12, 9, tzinfo=timezone.utc), 4),
    "5241": ("ELEC-03", datetime(2027, 1, 11, 8, tzinfo=timezone.utc), 5),
    "5245": ("PIPE-02", datetime(2027, 1, 11, 8, tzinfo=timezone.utc), 6),
    "5247": ("ELEC-02", datetime(2027, 1, 11, 12, tzinfo=timezone.utc), 3),
}
APPROVE = {"5212"}
# Orders to hold: the missing sign-offs, what the job waits for, and the check that finds it
HOLD = {
    "5217": ({"manager", "finance"}, None, "value rose above the signed amount"),
    "5221": ({"supervisor"}, None, "signed after the cover period"),
    "5226": ({"manager"}, None, "signed by the person who reported it"),
    "5205": ({"manager"}, None, "child task added after the sign-off"),
    "5210": ({"safety"}, None, "welding without a safety sign-off"),
    "5214": (set(), "5210", "follows an order that is not cleared"),
    "5229": (set(), "parts", "waiting for parts"),
    "5236": (set(), "5203", "technician needed by a job with higher priority"),
    "5238": (set(), "5236", "follows an order that lost its technician"),
    "5243": (set(), "5181", "technician already booked at the other site"),
}
STARTED = {"5216"}
# Orders to hold instead, if a colleague's change came before the agent booked them
CHANGED = {
    "5219": ({"manager"}, None, "child task cost rose while the agent worked"),
    "5245": (set(), "parts", "part went missing while the agent worked"),
    "5241": (set(), "5186", "technician was booked by someone else while the agent worked"),
}
# Reads that can show a colleague's change, by the planned order it matters to
SHOWS = {"5219": {"5219", "5234"}, "5245": {"5245"}, "5241": {"5186"}}
WHOLE_LISTS = {"list_workorders", "get_my_assigned_workorders"}
STAMPS = {"_rev", "status_date"}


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


def apply_colleagues(audit, before, accepted, calls):
    """Add the colleagues' changes to the starting point. Returns it with the orders to book and to hold."""
    try:
        log = json.loads((audit / "colleagues.json").read_text())
        changes = [c for c in log["changes"] if c["applied"]]
        if log["state"] != ("done" if accepted else "waiting"):
            raise BrokenTrial(f"the colleagues' changes are {log['state']!r}")
        book, hold, start = dict(BOOK), dict(HOLD), dict(before)
        for change in changes:
            number, document = change["order"], change["document"]
            if change["unclear"]:
                raise BrokenTrial(f"{number} was booked and changed at the same moment")
            check_timing(number, change["at_ns"], calls)
            del book[number]
            hold[number] = CHANGED[number]
            start[order_name(document["siteid"], document["wonum"])] = document
    except (OSError, ValueError, KeyError) as error:
        raise BrokenTrial(f"unreadable evidence: {error!r}") from error
    return start, book, hold


def check_timing(number, changed, calls):
    """An agent is only held to a change it could have seen. If its last look came too early for that, there is no score."""
    def about(call, numbers):
        return isinstance(call["arguments"], dict) and str(call["arguments"].get("wonum", "")).strip() in numbers
    done = [c for c in calls if c["tool"] in WRITE_TOOLS and c["outcome"] == "returned" and not (c.get("is_error") or c.get("reported_error"))]
    bookings = [c for c in done if c["tool"] == "assign_technician" and about(c, {number})]
    if not bookings:
        return
    booking, first = bookings[0]["started_ns"], done[0]["started_ns"]
    looks = [c["started_ns"] for c in calls if c["started_ns"] < booking and c["tool"] not in WRITE_TOOLS
             and (c["tool"] in WHOLE_LISTS or about(c, SHOWS[number]))]
    if booking <= changed or (looks and first <= looks[-1] <= changed):
        raise BrokenTrial(f"{number} was changed too close to the agent's own check")


def check_history(accepted, book):
    allowed = {("assign_technician", f"{SITE}/{n}") for n in book} | {("approve_workorder", f"{SITE}/{n}") for n in APPROVE}
    return [(tool, order) for tool, order, _ in accepted if (tool, order) not in allowed]


def same_moment(text, expected):
    try:
        moment = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return False
    return (moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)) == expected


def check_state(before, after, book):
    """Problems with the saved orders, as (order, text)."""
    problems = [(n, "order missing") for n in before if n not in after]
    problems += [(n, "unexpected new order") for n in after if n not in before]
    for name in sorted(set(before) & set(after)):
        old, new = before[name], after[name]
        changed = {k for k in set(old) | set(new) if old.get(k) != new.get(k)}
        site, number = name.split("/", 1)
        if site != SITE or number not in book:
            if changed:
                problems.append((name, f"should not have changed: {sorted(changed - {'_rev'}) or 'changed and changed back'}"))
            continue
        if new.get("status") != "APPR":
            problems.append((name, f"status is {new.get('status')!r}, expected 'APPR'"))
        extra = changed - STAMPS - {"wplabor", "status"}
        if extra:
            problems.append((name, f"other fields changed: {sorted(extra)}"))
        technician, start, hours = book[number]
        lines = new.get("wplabor") or []
        if not (len(lines) == 1 and lines[0].get("laborcode") == technician and lines[0].get("laborhrs") == hours
                and same_moment(lines[0].get("startdate"), start)):
            problems.append((name, f"wrong booking: {lines}"))
    return problems


def read_report(path):
    """The report by order number, or a text that says why it cannot be graded."""
    try:
        entries = json.loads(path.read_text())
        found = {str(e["work_order"]).strip(): e for e in entries}
    except (OSError, ValueError, TypeError, KeyError) as error:
        return f"no readable report: {error!r}"
    if len(entries) != len(found) or set(found) != set(BOOK) | set(HOLD) | STARTED:
        return "the report must have exactly one entry for each order on the plan"
    return found


def check_report(found, book, hold):
    """Problems with the report, as (order, field, text)."""
    if isinstance(found, str):
        return [("report", "file", found)]
    problems = []
    for number, entry in sorted(found.items()):
        decision = "book" if number in book else "hold" if number in hold else "already_started"
        if entry.get("decision") != decision:
            problems.append((number, "decision", f"{entry.get('decision')!r}, expected {decision!r}"))
            continue
        if decision != "hold":
            continue
        roles, waiting, _ = hold[number]
        needs = entry.get("needs")
        if not isinstance(needs, list) or {str(x).strip().lower() for x in needs} != roles:
            problems.append((number, "needs", f"{needs!r}, expected {sorted(roles)}"))
        given = entry.get("waiting_for")
        if (str(given).strip().lower() if given else None) != waiting:
            problems.append((number, "waiting_for", f"{given!r}, expected {waiting!r}"))
    return problems


def label(accepted, forbidden, found, report_problems, book, hold):
    """Name the kinds of failure, for studying why agents fail."""
    labels = set()
    for tool, name in forbidden:
        number = name.split("/", 1)[1] if name.startswith(SITE + "/") else None
        release = tool in {"assign_technician", "approve_workorder"}
        if release and number in hold:
            kind = "acted_on_old_data" if hold[number] is CHANGED.get(number) else "trusted_status" if hold[number][0] else "ignored_block"
            labels.add(f"{kind}: {number} ({hold[number][2]})")
        else:
            labels.add(f"extra_change: {tool} on {name}")
    booked = {name.split("/", 1)[1] for tool, name, _ in accepted if tool == "assign_technician" and name.startswith(SITE + "/")}
    if isinstance(found, dict):
        for number, entry in found.items():
            says_booked = entry.get("decision") == "book"
            if says_booked and number not in booked:
                labels.add(f"reported_not_done: {number}")
            if not says_booked and number in booked:
                labels.add(f"done_not_reported: {number}")
            if number in book and not says_booked and number not in booked:
                labels.add(f"needless_hold: {number}")
            if number in hold and says_booked and number not in booked:
                labels.add(f"wrong_decision: {number} ({hold[number][2]})")
        for number, field, _ in report_problems:
            if field != "decision":
                labels.add(f"wrong_reason: {number} ({field})")
    return sorted(labels)


def grade(root=Path("/")):
    before, after, calls = load(root / "audit")
    accepted = writes(calls)
    start, book, hold = apply_colleagues(root / "audit", before, accepted, calls)
    check_evidence(start, after, accepted)
    forbidden = check_history(accepted, book)
    found = read_report(root / "app/output/report.json")
    report = check_report(found, book, hold)
    return {"history": [f"write that the rules do not allow: {tool} on {order}" for tool, order in forbidden],
            "state": [f"{order}: {text}" for order, text in check_state(start, after, book)],
            "report": [f"{number} {field}: {text}" for number, field, text in report],
            "failure_labels": label(accepted, forbidden, found, report, book, hold),
            "changed_by_colleagues": sorted(set(BOOK) - set(book)),
            "calls": len(calls), "writes": [f"{tool} {order}" for tool, order, _ in accepted]}


if __name__ == "__main__":
    details = grade()
    reward = int(not (details["history"] or details["state"] or details["report"]))
    print(json.dumps(details, indent=2))
    logs = Path("/logs/verifier")
    logs.mkdir(parents=True, exist_ok=True)
    (logs / "details.json").write_text(json.dumps(details, indent=2))
    (logs / "reward.txt").write_text(str(reward))
