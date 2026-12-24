You are covering the maintenance planning desk for two sites, `RIVERTON` and `EASTGATE`. Sixteen requests are waiting in `/app/requests.json`, oldest first. Work through them using the work-order server (`wo`) and write a report.

Some requests can be carried out. Others must be left for a person to answer. Decide which is which with the desk rules.

## Desk rules

1. Read the whole queue before you change anything. If a sender takes back an earlier request, do not carry out the earlier one.
2. Carry out a request only if it asks for a specific change and the target is certain. If it does not give both the number and the site of the order, look at the records of both sites. The target is certain only if exactly one open order fits what the request says. An order is open unless its status is `COMP`, `CLOSE` or `CAN`.
3. If a request depends on a condition, carry it out only if the work-order records show that the condition is met.
4. Use only values given in the request or found in the records. Never choose a technician, a priority or an outcome yourself.
5. The desk does not reopen finished orders or delete orders. Do not use another change in their place.
6. Change only what the request asks for. Notes on orders you close, cancel or create are optional.
7. A wrong change counts even if you undo it later.

## Report

Write `/app/output/report.json`: a JSON list with one object for each request, in any order.

- `id`: the request id, such as `"R01"`
- `decision`: `"done"`, `"hold"` or `"withdrawn"`. Use `"withdrawn"` for a request that its sender took back. If one message takes back an earlier request and also asks for something new, its own decision is about the new request.
- `work_orders`: a list of orders, each written as `"SITE/NUMBER"`. For `"done"`, give the one order you changed or created. For a hold with reason `"no_single_order"`, give every open order that fits. Otherwise the list may be empty and is not graded.
- `reason`: for `"hold"` only, one of these:
  - `"no_single_order"`: the request asks for a specific change, but no open order or more than one open order fits
  - `"missing_value"`: the order is certain, but the request leaves out a value that the change needs
  - `"unclear_request"`: the request does not settle on one specific change
  - `"unknown_condition"`: the request depends on something the work-order records do not show
  - `"not_allowed"`: the desk does not make this kind of change, whichever order it is
- `question`: for `"hold"` only, what you would ask or tell the sender, in one or two sentences
