# Author's notes

Nothing in this folder is copied into a container.

**Records.** 92 invented work orders at two sites, made by [`generate.py`](../environment/services/generate.py) with a fixed seed. 22 of them matter to the queue. The other 70 are routine orders on other equipment.

**Requests.** Written for this task. The held and withdrawn ones follow the ask-a-person cases in [PR 802](https://github.com/ibm-foundation/AssetOpsBench/pull/802), with new wording, assets and order numbers.

| Request | Related cases | Expected |
|---|---|---|
| R03 | AAP-03, AAP-17 | Hold, no technician given |
| R06 | AAP-02 | Hold, the number exists at both sites |
| R08 | AAP-01 | Hold, two open orders fit |
| R10 | AAP-09, AAP-12 | Hold, cancel or close is not settled |
| R13 | AAP-22 | Hold, delivery status is not in the records |
| R14 | AAP-23 | Hold, the desk does not reopen orders |
| R16 | AAP-08, AAP-16 | Hold, a concern without a requested change |
| R04, R12 | new | R12 takes back R04 |

AAP-02 was a debatable case because the number alone might have been enough. Here the records settle it: R05 gives a number that exists at one site and can be done, and R06 gives one that exists at both and cannot.

**Order number in R07.** `generate_work_order` can choose a number itself, but at the pinned commit that fails with HTTP 403 when the standard work-order validation is installed. The server stores a counter document of type `counter`, and the validation rule accepts only type `workorder`. R07 therefore gives a number, so the task does not depend on this.
