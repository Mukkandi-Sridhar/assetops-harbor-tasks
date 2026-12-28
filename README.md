# Harbor tasks for AssetOpsBench

Tasks proposed for [AssetOpsBench](https://github.com/ibm-foundation/AssetOpsBench) in [issue 701](https://github.com/ibm-foundation/AssetOpsBench/issues/701), following on from [SemanticDrift](https://github.com/Mukkandi-Sridhar/SemanticDrift).

| Task | Servers | What it tests |
|---|---|---|
| [work-order-request-queue](tasks/maintenance/work-order-request-queue/README.md) | `wo` | Acting on requests the records settle, and leaving the rest for a person |
| [shutdown-release-check](tasks/maintenance/shutdown-release-check/README.md) | `wo` | Checking the sign-offs behind an approved order, and checking again when records change |

![The grader gets the report from the agent, the call log from the work-order server, and snapshots from the database.](docs/evidence.png)

All records and requests are invented. Nothing here comes from a real plant.

## Run it

You need Docker and Python 3.12.

```sh
python3.12 -m venv .venv
.venv/bin/pip install harbor==0.25.0
.venv/bin/harbor run -p tasks/maintenance/work-order-request-queue -a oracle --jobs-dir jobs
```

This runs the reference solution and uses no model. The images are built from a pinned AssetOpsBench commit, so nothing has to be prepared first.

If Harbor says that `no-network` is not supported, the Docker engine's kernel lacks `NFT_FIB_INET`. I had this with Docker Desktop 4.81 on a Mac, and Colima worked.

## License

[Apache 2.0](LICENSE)
