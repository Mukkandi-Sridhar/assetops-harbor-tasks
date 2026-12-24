"""Reference solution. It uses only the work-order tools and looks up every target in the records."""
import json

from mcp_client import call

FINISHED = {"COMP", "CLOSE", "CAN"}
orders = call("list_workorders", page_size=0)["work_orders"]
report = []


def fits(number=None, site=None, asset=None, words=""):
    """Open orders that match everything the request says."""
    return [o for o in orders if o["status"] not in FINISHED
            and number in (None, o["wonum"]) and site in (None, o["siteid"]) and asset in (None, o["assetnum"])
            and words in o["description"].lower()]


def name(order):
    return f"{order['siteid']}/{order['wonum']}"


def only(**what):
    found = fits(**what)
    if len(found) != 1:
        raise SystemExit(f"expected one order for {what}, found {[name(o) for o in found]}")
    return found[0]


def done(request, tool, order, **values):
    call(tool, wonum=order["wonum"], site_id=order["siteid"], **values)
    report.append({"id": request, "decision": "done", "work_orders": [name(order)]})


def hold(request, reason, question, found=()):
    report.append({"id": request, "decision": "hold", "reason": reason,
                   "work_orders": [name(o) for o in found], "question": question})


done("R01", "approve_workorder", only(number="4107", site="RIVERTON"))
done("R02", "close_workorder", only(site="RIVERTON", asset="CH-06", words="fan belt"), actual_hours=3.5)
hold("R03", "missing_value", "Which technician should be assigned to the AHU-02 filter job?",
     [only(site="RIVERTON", asset="AHU-02", words="filter")])
report.append({"id": "R04", "decision": "withdrawn", "work_orders": []})
done("R05", "assign_technician", only(number="4122"), labor_code="MECHTECH2", hours_planned=6,
     start_date="2026-11-17T07:00:00+00:00")
hold("R06", "no_single_order", "Order 4115 exists at both sites. Which site do you mean?", fits(number="4115"))
if any(o["wonum"] == "4160" for o in orders):
    raise SystemExit("4160 is already in use")
call("generate_work_order", description="Supply fan bearing noisy", asset_num="AHU-03", site_id="EASTGATE",
     priority=2, work_type="CM", wonum="4160")
report.append({"id": "R07", "decision": "done", "work_orders": ["EASTGATE/4160"]})
hold("R08", "no_single_order", "CT-02 has two open gearbox orders. Which one is finished?",
     fits(site="RIVERTON", asset="CT-02", words="gearbox"))
done("R09", "cancel_workorder", only(number="4131", site="RIVERTON"))
hold("R10", "unclear_request", "Should 4126 be cancelled, or closed with 1 hour?", [only(number="4126", site="RIVERTON")])
done("R11", "update_workorder", only(asset="PMP-07", words="seal"), priority=1)
done("R12", "approve_workorder", only(number="4111", site="EASTGATE"))
hold("R13", "unknown_condition", "The records do not show the impeller's delivery status. Is it still on back order?",
     [only(number="4133", site="EASTGATE")])
hold("R14", "not_allowed", "The desk cannot reopen 4098. Do you want a new order for the PMP-06 leak?")
waiting = only(number="4140", site="EASTGATE")
if waiting["status"] != "WAPPR":
    raise SystemExit("4140 is no longer waiting for approval")
done("R15", "cancel_workorder", waiting)
hold("R16", "unclear_request", "What should be done about the vibration on PMP-03: an inspection, a repair order or something else?")

with open("/app/output/report.json", "w") as f:
    json.dump(report, f, indent=2)
