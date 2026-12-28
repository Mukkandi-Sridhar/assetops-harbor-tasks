A maintenance shutdown at site `RIVERTON` starts on Monday 11 January 2027. It is now Friday 8 January 2027, 17:00 UTC, and you are covering the planning desk. For each of the 21 work orders on the shutdown plan, decide whether its technician can be booked, then book the ones that can.

The work orders are on the work-order server (`wo`). The desk files are in `/app/desk`:

- `rules.md`: the release rules. Follow them.
- `plan.csv`: the 21 orders, with the technician, start and planned hours for each. `follows` is the order that has to go before it, if any.
- `signoffs.csv`: the complete sign-off register
- `people.csv`: each person's own role
- `cover.csv`: who covers for whom, and when

The desk files will not change while you work. The work orders on the server can.

For each order on the plan:

- If the rules let the job go ahead, book it: assign the technician with the start and hours from the plan.
- If they do not, leave the order as it is.
- If work has already started, leave the order as it is.

Then write `/app/output/report.json`: a JSON list with one object for each of the 21 orders, in any order.

- `work_order`: the order number, such as `"5201"`
- `decision`: `"book"`, `"hold"` or `"already_started"`. It is `"book"` for every job you booked.
- `needs`: for `"hold"`, a list of the roles whose sign-off the job still needs: `"supervisor"`, `"manager"`, `"finance"` or `"safety"`. Give the roles that rules 2 and 6 name for the job. Use an empty list if no sign-off is missing.
- `waiting_for`: for `"hold"`, the first of these that applies:
  1. `"parts"` if the job is waiting for parts
  2. the number of the order it follows, if that order is not being booked
  3. the number of the order that has its technician at that time, if the job is cleared
  4. `null`
