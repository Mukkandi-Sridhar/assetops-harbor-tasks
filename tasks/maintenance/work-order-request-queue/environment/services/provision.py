"""Create this trial's databases and its non-admin account, then load the generated records.

Runs once, before the recorder and the work-order server start.
"""
import os

import requests

from couchdb import loader
from generate import collections

url = os.environ["COUCHDB_URL"]
admin = (os.environ["COUCHDB_USERNAME"], os.environ["COUCHDB_PASSWORD"])


def put(path, body=None):
    response = requests.put(f"{url}/{path}", json=body, auth=admin, timeout=15)
    response.raise_for_status()


for name in ("_users", "failure_code"):
    put(name)
put("_users/org.couchdb.user:runtime", {
    "name": "runtime", "password": os.environ["RUNTIME_PASSWORD"], "roles": [], "type": "user"})
records = collections()["workorder"]
loader.load_collection("workorder", records)
stored = requests.get(f"{url}/workorder/_all_docs", params={"startkey": '"wo:"', "endkey": '"wo;"'}, auth=admin, timeout=15).json()["rows"]
if len(stored) != len(records):
    raise SystemExit(f"only {len(stored)} of {len(records)} work orders were stored")
for name in ("workorder", "failure_code"):
    put(f"{name}/_security", {
        "admins": {"names": ["admin"], "roles": []}, "members": {"names": ["runtime"], "roles": []}})
print("loaded", len(stored), "work orders")
