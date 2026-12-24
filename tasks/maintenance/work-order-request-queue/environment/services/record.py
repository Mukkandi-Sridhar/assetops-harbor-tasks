"""Save every document in the work-order database to the audit volume, which the agent cannot reach.

record.py watch   save before.json, then wait until the trial ends
record.py after   save after.json; Harbor runs this once the agent has been stopped
"""
import json
import os
import sys
import threading

import requests


def save(name):
    response = requests.get(
        os.environ["COUCHDB_URL"] + "/workorder/_all_docs", params={"include_docs": "true"},
        auth=(os.environ["COUCHDB_USERNAME"], os.environ["COUCHDB_PASSWORD"]), timeout=15)
    response.raise_for_status()
    documents = {row["id"]: row["doc"] for row in response.json()["rows"] if not row["id"].startswith("_design/")}
    with open("/audit/partial", "w") as f:
        json.dump(documents, f, sort_keys=True)
    os.replace("/audit/partial", f"/audit/{name}.json")


if sys.argv[1] == "watch":
    save("before")
    threading.Event().wait()
else:
    save("after")
