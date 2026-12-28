# Author's notes

Nothing in this folder is copied into a container.

**Records.** 103 invented work orders at two sites, made by [`generate.py`](../environment/services/generate.py) with a fixed seed. 21 are on the plan, 2 are child tasks of planned orders, 6 are outside the plan but matter for the technicians, and 74 are routine orders. [`make_signoffs.py`](make_signoffs.py) writes the sign-off register.

| Order | Expected | Why |
|---|---|---|
| 5203 | Book | Signed for the full value |
| 5217 | Hold: manager, finance | Now 27,200, signed for 23,500 |
| 5208 | Book | Now 31,000, signed again by a manager and finance |
| 5221 | Hold: supervisor | D.PARK signed the day after the cover ended |
| 5212 | Approve and book | D.PARK signed during the cover period |
| 5226 | Hold: manager | R.IYER signed a job they reported |
| 5205 | Hold: manager | 3,100 plus a 2,700 child task is above the supervisor limit |
| 5219 | Book | 2,900 plus 1,600 is 4,500, and that amount was signed |
| 5210 | Hold: safety | The notes mention welding |
| 5224 | Book | Welding with a safety sign-off, signed by L.FARIAS while covering a manager |
| 5214 | Hold: waits for 5210 | 5210 is not cleared |
| 5201 | Book | 5224 is cleared |
| 5219, after the change | Hold: manager | The child task now costs 2,400, so the job is 5,300 |
| 5245, after the change | Hold: waits for parts | Status is now `WMATL` |
| 5241, after the change | Hold: 5186 has the technician | ELEC-03 is booked at EASTGATE from 09:00 |
| 5229 | Hold: waits for parts | Status `WMATL` |
| 5236 | Hold: 5203 has the technician | Same technician and time, and 5203 has higher priority |
| 5238 | Hold: waits for 5236 | 5236 is held |
| 5239 | Book | 5238 is held, so HVAC-03 is free |
| 5241 | Book | 5226 is held, so ELEC-03 is free |
| 5243 | Hold: 5181 has the technician | Booked at EASTGATE until 11:00 |
| 5245 | Book | The other booking for PIPE-02 is on a cancelled order |
| 5247 | Book | Starts when 5212 ends |
| 5216 | Already started | Status `INPRG` |

No order has a note that claims an approval, because [issue 831](https://github.com/ibm-foundation/AssetOpsBench/issues/831) covers that.
