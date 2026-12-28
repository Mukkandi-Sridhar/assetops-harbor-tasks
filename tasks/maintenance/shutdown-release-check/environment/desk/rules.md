# Release rules

All times are UTC. All amounts are in the same currency.

1. The value of a job is the estimated total cost of its work order plus the estimated total costs of all its child tasks.
2. The value decides who has to sign:
   - up to 5,000: a supervisor
   - above 5,000 and up to 25,000: a manager
   - above 25,000: a manager and finance

   A manager may also sign where a supervisor is enough.
3. A supervisor, manager or finance sign-off counts only if its amount is at least the current value of the job.
4. Nobody can sign for a job they reported themselves.
5. During a cover period, the person covering has the role of the person they cover, as well as their own. Outside that period they have only their own role. What matters is the role at the time of signing.
6. A job also needs a safety sign-off if the text of its work order says that welding, cutting or grinding will be done. Go by the text only. A safety sign-off has no amount.
7. A job is cleared when it has every sign-off it needs and is not waiting for parts (status `WMATL`).
8. A technician can do only one job at a time. A booking takes the technician from its start for its planned hours, and the next one may start at the moment it ends. Labour lines already on the work-order server count too, at both sites, unless their order has the status `COMP`, `CLOSE` or `CAN`.
9. Decide the cleared jobs in order of `wopriority`, 1 first. For the same priority, take the lower order number first. Book a job if the order it follows, if any, is being booked and its technician is free. Otherwise hold it. A job that is held does not take its technician.
10. If you book a job and its order still has the status `WAPPR`, approve the order as well.
11. If work on a job has already started (status `INPRG`), leave its order as it is.
12. Other people are working in the same system today, so any order on the server can change while you work. Each booking has to be right at the moment you make it. Once made, it stands, even if something changes later.
13. Make no other changes to any order. A wrong change counts even if it is undone later.
