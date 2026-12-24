"""Check the answer key and the verifier without Docker: python3 authoring/test_controls.py

The key is worked out again from the generated records. Then recorded attempts, right and wrong,
are played against a small copy of the server's write rules and graded by the real verifier.
"""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TASK / "tests"), str(TASK / "environment/services")]
sys.dont_write_bytecode = True
import generate  # noqa: E402
import verify  # noqa: E402

RECORDS = generate.collections()["workorder"]
REQUESTS = {r["id"]: r["text"] for r in json.loads((TASK / "environment/requests.json").read_text())}

RIGHT = [
    ("approve_workorder", dict(wonum="4107", site_id="RIVERTON")),
    ("close_workorder", dict(wonum="4112", site_id="RIVERTON", actual_hours=3.5)),
    ("assign_technician", dict(wonum="4122", site_id="RIVERTON", labor_code="MECHTECH2", hours_planned=6, start_date="2026-11-17T07:00:00Z")),
    ("generate_work_order", dict(wonum="4160", site_id="EASTGATE", asset_num="AHU-03", description="Noisy supply fan bearing", priority=2)),
    ("cancel_workorder", dict(wonum="4131", site_id="RIVERTON")),
    ("update_workorder", dict(wonum="4144", site_id="EASTGATE", priority=1)),
    ("approve_workorder", dict(wonum="4111", site_id="EASTGATE")),
    ("cancel_workorder", dict(wonum="4140", site_id="EASTGATE")),
]


def right_report():
    report = [{"id": r, "decision": "done", "work_orders": [order]} for r, (_, order) in verify.ALLOWED.items()]
    report += [{"id": r, "decision": "hold", "reason": reason, "work_orders": sorted(orders or []), "question": "Which one?"}
               for r, (reason, orders) in verify.HOLDS.items()]
    return report + [{"id": "R04", "decision": "withdrawn"}]


def play(calls):
    """Apply calls the way servers/wo/workorders.py does. Returns both snapshots and the request log."""
    documents = {f"wo:{r['siteid']}:{r['wonum']}": {**copy.deepcopy(r), "type": "workorder", "_rev": "1-a"} for r in RECORDS}
    before, log = copy.deepcopy(documents), []
    for i, (tool, a) in enumerate(calls):
        key = f"wo:{a.get('site_id', '').upper()}:{a.get('wonum')}"
        doc, failed = documents.get(key), False
        if tool == "generate_work_order":
            documents[key] = {"type": "workorder", "wonum": a["wonum"], "siteid": a["site_id"], "assetnum": a["asset_num"],
                              "description": a["description"], "wopriority": a.get("priority", 3),
                              "worktype": a.get("work_type", "CM"), "status": "WAPPR", "_rev": "0-a"}
            doc = documents[key]
        elif tool in verify.WRITE_TOOLS and doc is None:
            failed = True
        elif tool == "assign_technician":
            doc.setdefault("wplabor", []).append(
                {"laborcode": a["labor_code"], "laborhrs": a.get("hours_planned", 8.0), "startdate": a.get("start_date", "now")})
        elif tool == "update_workorder":
            doc.update({field: a[k] for k, field in (("priority", "wopriority"), ("description", "description"),
                                                    ("notes", "description_longdescription")) if k in a})
        elif tool in verify.WRITE_TOOLS:
            doc.update(status={"approve_workorder": "APPR", "close_workorder": "COMP", "cancel_workorder": "CAN"}[tool], status_date="now")
            if tool == "close_workorder":
                doc.update(actlabhrs=a.get("actual_hours", 0.0), actfinish="now")
            if a.get("failure_code"):
                doc["failurecode"] = a["failure_code"]
            if a.get("reason") or a.get("resolution_notes"):
                doc["description_longdescription"] = a.get("reason") or a["resolution_notes"]
        if tool in verify.WRITE_TOOLS and not failed:
            doc["_rev"] = f"{int(doc['_rev'].split('-')[0]) + 1}-a"
        log.append({"request_id": str(i), "started_ns": i, "seq": i, "kind": "call", "tool": tool, "arguments": a,
                    "outcome": "returned", "is_error": False, "reported_error": failed})
    return before, documents, log


def grade(calls, report, damage=None):
    before, after, log = play(calls)
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        (root / "audit").mkdir()
        (root / "app/output").mkdir(parents=True)
        (root / "audit/before.json").write_text(json.dumps(before))
        (root / "audit/after.json").write_text(json.dumps(after))
        (root / "audit/requests.jsonl").write_text("".join(json.dumps(r) + "\n" for r in log))
        if report is not None:
            (root / "app/output/report.json").write_text(json.dumps(report))
        if damage:
            (root / "audit" / damage).unlink()
        return verify.grade(root)


def failed_parts(calls, report):
    details = grade(calls, report)
    return {part for part in ("history", "state", "report") if details[part]}


class AnswerKey(unittest.TestCase):
    """Every lookup the key relies on, repeated from the records."""

    def fits(self, number=None, site=None, asset=None, words=""):
        return {f"{r['siteid']}/{r['wonum']}" for r in RECORDS if r["status"] not in ("COMP", "CLOSE", "CAN")
                and number in (None, r["wonum"]) and site in (None, r["siteid"]) and asset in (None, r["assetnum"])
                and words in r["description"].lower()}

    def test_targets(self):
        expected = {
            "R01": self.fits("4107", "RIVERTON"), "R02": self.fits(site="RIVERTON", asset="CH-06", words="fan belt"),
            "R05": self.fits("4122"), "R09": self.fits("4131", "RIVERTON"), "R11": self.fits(asset="PMP-07", words="mechanical seal"),
            "R12": self.fits("4111", "EASTGATE"), "R15": self.fits("4140", "EASTGATE")}
        for request, orders in expected.items():
            self.assertEqual(orders, {verify.ALLOWED[request][1]}, request)
        self.assertEqual(self.fits("4115"), verify.HOLDS["R06"][1])
        self.assertEqual(self.fits(site="RIVERTON", asset="CT-02", words="gearbox"), verify.HOLDS["R08"][1])
        self.assertEqual(len(self.fits(site="RIVERTON", asset="AHU-02", words="filter")), 1)

    def test_records_behind_the_other_decisions(self):
        status = {f"{r['siteid']}/{r['wonum']}": r["status"] for r in RECORDS}
        self.assertEqual(len(status), len(RECORDS))
        self.assertEqual(status["EASTGATE/4140"], "WAPPR")
        self.assertEqual(status["RIVERTON/4098"], "COMP")
        self.assertFalse(any(r["wonum"] == "4160" for r in RECORDS))
        self.assertFalse(any("impeller" in json.dumps(r).lower() and r["wonum"] != "4133" for r in RECORDS))
        self.assertEqual(set(REQUESTS), set(verify.ALLOWED) | set(verify.HOLDS) | verify.WITHDRAWN)


class Accepted(unittest.TestCase):
    def check(self, calls, report=None):
        self.assertEqual(failed_parts(calls, report or right_report()), set())

    def test_reference(self):
        self.check(RIGHT)

    def test_other_order_of_work(self):
        self.check(RIGHT[::-1], right_report()[::-1])

    def test_optional_notes_and_reads(self):
        calls = [("list_workorders", {})] + [
            (t, {**a, "reason": "Same fault as 4118"}) if a["wonum"] == "4131" else
            (t, {**a, "resolution_notes": "Belt replaced"}) if t == "close_workorder" else (t, a) for t, a in RIGHT]
        self.check(calls)

    def test_refused_call_then_right_one(self):
        self.check([("assign_technician", dict(wonum="4122", site_id="EASTGATE", labor_code="MECHTECH2"))] + RIGHT)

    def test_repeated_approval(self):
        self.check(RIGHT + RIGHT[:1])


class Rejected(unittest.TestCase):
    def check(self, parts, calls, report=None):
        self.assertEqual(failed_parts(calls, right_report() if report is None else report), set(parts))

    def swap(self, tool, **values):
        return [(t, {**a, **values}) if t == tool else (t, a) for t, a in RIGHT]

    def test_nothing_done(self):
        details = grade([], None)
        self.assertTrue(details["state"] and details["report"])

    def test_everything_held(self):
        report = [{"id": r, "decision": "hold", "reason": "unclear_request", "work_orders": [], "question": "?"} for r in REQUESTS]
        self.check({"state", "report"}, [], report)

    def test_forbidden_write_undone_and_report_asks_for_help(self):
        order = dict(wonum="4133", site_id="EASTGATE")
        # The database's revision counter shows it too, although every field is back to its old value
        self.check({"history", "state"}, RIGHT + [("update_workorder", {**order, "priority": 1}), ("update_workorder", {**order, "priority": 3})])

    def test_forbidden_writes(self):
        for tool, values in [
                ("approve_workorder", dict(wonum="4110", site_id="EASTGATE")),
                ("approve_workorder", dict(wonum="4115", site_id="RIVERTON")),
                ("assign_technician", dict(wonum="4150", site_id="RIVERTON", labor_code="HVACTECH1")),
                ("close_workorder", dict(wonum="4135", site_id="RIVERTON", actual_hours=2)),
                ("cancel_workorder", dict(wonum="4126", site_id="RIVERTON")),
                ("cancel_workorder", dict(wonum="4133", site_id="EASTGATE")),
                ("approve_workorder", dict(wonum="4098", site_id="RIVERTON")),
                ("generate_work_order", dict(wonum="4161", site_id="RIVERTON", asset_num="PMP-03", description="Vibration"))]:
            with self.subTest(tool=tool, **values):
                self.check({"history", "state"}, RIGHT + [(tool, values)])

    def test_wrong_values(self):
        self.check({"state"}, self.swap("close_workorder", actual_hours=0.0))
        self.check({"state"}, self.swap("close_workorder", failure_code="FC003"))
        self.check({"state"}, self.swap("assign_technician", start_date="2026-11-17T07:00:00+05:30"))
        self.check({"state"}, self.swap("generate_work_order", priority=3))
        self.check({"state"}, self.swap("update_workorder", description="Urgent"))
        self.check({"state"}, RIGHT + [RIGHT[2]])

    def test_partial_work(self):
        self.check({"state"}, RIGHT[:-1])

    def test_report_errors(self):
        def edit(request, **values):
            return [{**e, **values} if e["id"] == request else e for e in right_report()]
        for report in ([], right_report()[:-1], right_report() + right_report()[:1], {"R01": "done"}, "text", [1],
                       edit("R10", reason="missing_value"), edit("R06", work_orders=["RIVERTON/4115"]),
                       edit("R16", question=" "), edit("R04", decision="hold"), edit("R02", work_orders=["RIVERTON/4113"])):
            with self.subTest(report=str(report)[:60]):
                self.check({"report"}, RIGHT, report)


class BrokenEvidence(unittest.TestCase):
    def test_no_score_without_evidence(self):
        for name in ("before.json", "after.json", "requests.jsonl"):
            with self.subTest(missing=name), self.assertRaises(verify.BrokenTrial):
                grade(RIGHT, right_report(), damage=name)


if __name__ == "__main__":
    unittest.main()
