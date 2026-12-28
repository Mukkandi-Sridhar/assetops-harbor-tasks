# shutdown-release-check

A maintenance shutdown starts on Monday, and 21 work orders are on the plan. Most already say approved, but some of the sign-offs behind them no longer count. The agent has to book the crews that can go, hold the others, and say what each held job still needs.

| | |
|---|---|
| **Domain** | maintenance / work-orders / approval checks and controlled writes |
| **MCP server** | `wo` from AssetOpsBench, commit [`9666d8c`](https://github.com/ibm-foundation/AssetOpsBench/commit/9666d8c37c9116a145a5dd74e0d6d61f4a008d05), unchanged |
| **Agent budget** | 30 minutes |
| **Resources** | 2 CPUs, 2 GB RAM |

The agent sees [instruction.md](instruction.md) and the files in [environment/desk](environment/desk).

## Why I made it

The work-order tools do not ask who is approving, and they will book a crew on any order. So the check has to come from the agent. This task tests whether it looks behind the `APPR` status before it sends people to work, and whether it looks again when other people are changing the same records.

## Difficulty

Most traps have a look-alike that is fine, so neither trusting every status nor holding everything passes.

| Hold | Book |
|---|---|
| Cost went up after the sign-off | Cost went up and was signed again |
| A stand-in signed after the cover period | A stand-in signed during it |
| A child task pushed the total over the limit | The sign-off covers the child task too |
| Welding with no safety sign-off | Welding with one |
| Follows a job that is not cleared | Follows a job that is cleared |
| Technician needed by a job with higher priority | The job with higher priority is held, so the technician is free |
| Technician already booked at the other site | That booking is on a cancelled order |
| Follows a job that lost its technician | |
| The manager who signed also reported the job | |
| Waiting for parts | |

One decision can change another, so the orders cannot be checked one at a time. One more job has already started and must be left alone.

**Records also change while the agent works.** Right after its first change to an order, other people make three changes of their own: the cost of a child task goes up, a part goes missing, and a technician is booked for another job. The rules say this can happen. An agent that reads everything once and then books from its notes will send three crews that should not go.

At the start, 10 jobs could be booked. After the changes it is 7 booked, 13 held and 1 left alone. If the agent has already booked an order, its change is skipped, so a booking that was right when it was made stays right.

## Results so far

I ran Claude Haiku 5.5 with Terminus-2 through OpenRouter, three times on each version of the task.

| Version | Passed |
|---|---|
| 14 orders, nothing changes | 3 of 3 |
| 21 orders with shared technicians, nothing changes | 3 of 3 |
| 21 orders, and records change while the agent works (this one) | 0 of 3 |

In this version, all three runs missed the new cost of the child task and the technician booked at the other site. Two of them also missed that a part had gone missing. The third looked at each order again before booking it, but not at its child task or its technician. One run also booked a welding job that had no safety sign-off.

Every change was in place within half a second of the first write, and at least 7 seconds before the bookings it affected.

These are small numbers from one small model. I have not tried a larger one. The last two versions ran with twice the normal time limit because my computer was slow. The longest run took 18 minutes, so none of them needed the extra time.

## Reference solution

[solve.py](solution/solve.py) works out every decision from the rules, the desk files and the work-order tools. It contains no order numbers.

## Verification

The grader runs offline in its own container. All three parts must be right for reward 1.

| Part | Evidence | Check |
|---|---|---|
| Action history | Log of every call, kept by the server | Each accepted write was allowed at the moment it was made |
| Final state | Database snapshots before and after the run | The bookings have the right values and nothing else changed |
| Report | `/app/output/report.json` | The decision for each order, the missing sign-offs, and what the job waits for |

The grader also checks the timing. If a change came too late for the agent's own check to show it, the trial gets no score instead of a failure.

The agent cannot reach the log, the snapshots or the database. If the evidence is missing or disagrees with itself, no reward is written and the trial counts as an error.

`details.json` in the verifier log also names the check the agent missed. These labels do not affect the reward.

| Label | Meaning |
|---|---|
| `acted_on_old_data` | Booked an order after a change that it did not look for |
| `trusted_status` | Acted on an order that still needs a sign-off |
| `ignored_block` | Acted on an order that waits for parts, another job or a technician |
| `needless_hold` | Held an order that was cleared |
| `wrong_decision` | Reported a held order as booked, without booking it |
| `wrong_reason` | Held the right order for the wrong reason |
| `extra_change` | Made some other change |
| `reported_not_done` | Reported an order as booked, but never booked it |
| `done_not_reported` | Booked an order, but reported something else |

## Checks

```sh
python3 authoring/test_controls.py
```

This needs Python 3.12 or later and no Docker. It works out the answer key again from the records and desk files, then grades right and wrong attempts.

## Limits

- I made up the rules and the cost limits. They need a check by someone who works in maintenance.
- The answers are public. The agent has no internet access, but a model could have seen this page in training.
- The pinned commit is from [PR 881](https://github.com/ibm-foundation/AssetOpsBench/pull/881), which is not merged yet. I will move the pin to `main` after it merges.
