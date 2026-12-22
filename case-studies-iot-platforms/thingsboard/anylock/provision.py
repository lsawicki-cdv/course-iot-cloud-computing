#!/usr/bin/env python3
"""Create the Any Lock demo in ThingsBoard: a device profile with alarm rules,
12 lock devices (some assigned to the demo customers), their attributes and a dashboard.

Runs against a fresh ThingsBoard installed with demo data (tenant@thingsboard.org / tenant).
Safe to run twice: existing items are reused.  Writes devices.json for simulator.py.
"""
import json
import os
import sys
import time
from pathlib import Path

import requests

TB_URL = os.environ.get("TB_URL", "http://localhost:8080").rstrip("/")
TB_USER = os.environ.get("TB_USER", "tenant@thingsboard.org")
TB_PASSWORD = os.environ.get("TB_PASSWORD", "tenant")
OUT = Path(os.environ.get("DEVICES_FILE", Path(__file__).with_name("devices.json")))
HERE = Path(__file__).parent
PROFILE = "Any Lock"

# 12 locks in three made-up buildings around Poznań. Customer A and B come from ThingsBoard's demo data.
BUILDINGS = {
    "Office block A": (52.4011, 16.9196),
    "Student dorm B": (52.4085, 16.9330),
    "Warehouse C": (52.3940, 16.9050),
}
LOCKS = [
    # name, building, door, customer
    ("LK-001", "Office block A", "Main entrance", "Customer A"),
    ("LK-002", "Office block A", "Server room", "Customer A"),
    ("LK-003", "Office block A", "Room 101", "Customer A"),
    ("LK-004", "Office block A", "Room 102", "Customer A"),
    ("LK-005", "Student dorm B", "Main entrance", "Customer B"),
    ("LK-006", "Student dorm B", "Room 12", "Customer B"),
    ("LK-007", "Student dorm B", "Room 14", "Customer B"),
    ("LK-008", "Student dorm B", "Bike room", "Customer B"),
    ("LK-009", "Warehouse C", "Gate 1", None),
    ("LK-010", "Warehouse C", "Gate 2", None),
    ("LK-011", "Warehouse C", "Office", None),
    ("LK-012", "Warehouse C", "Back door", None),
]


class TB:
    def __init__(self):
        self.s = requests.Session()

    def login(self, wait_s=600):
        deadline = time.time() + wait_s
        while True:
            try:
                r = self.s.post(f"{TB_URL}/api/auth/login", json={"username": TB_USER, "password": TB_PASSWORD}, timeout=10)
                if r.status_code == 200:
                    self.s.headers["X-Authorization"] = "Bearer " + r.json()["token"]
                    return
                print(f"login: HTTP {r.status_code} {r.text[:200]}")
                if r.status_code == 401:
                    sys.exit("Login refused. Was ThingsBoard installed with demo data (LOAD_DEMO=true)?")
            except requests.RequestException as e:
                print(f"waiting for ThingsBoard at {TB_URL} ... ({e.__class__.__name__})")
            if time.time() > deadline:
                sys.exit("ThingsBoard did not answer in time")
            time.sleep(10)

    def get(self, path, **params):
        r = self.s.get(TB_URL + path, params=params, timeout=30)
        r.raise_for_status()
        return r.json() if r.text else None

    def post(self, path, body=None, **params):
        r = self.s.post(TB_URL + path, json=body, params=params, timeout=30)
        if r.status_code >= 400:
            raise SystemExit(f"POST {path}: HTTP {r.status_code} {r.text[:500]}")
        return r.json() if r.text else None


def alarm_rule(profile_id, name, key, severity, create_pred, clear_pred, value_type, details):
    """ThingsBoard 4.3 keeps alarm rules as calculated fields of type ALARM on the device profile."""
    def cond(pred):
        return {"condition": {"type": "SIMPLE", "expression": {"type": "SIMPLE", "operation": "AND", "filters": [
            {"argument": key, "valueType": value_type, "operation": None, "predicates": [pred]}]}, "schedule": None}}
    create = cond(create_pred)
    create["alarmDetails"] = details
    return {"entityId": profile_id, "name": name, "configuration": {
        "type": "ALARM",
        "arguments": {key: {"refEntityKey": {"key": key, "type": "TS_LATEST"}}},
        "createRules": {severity: create},
        "clearRule": cond(clear_pred),
        "propagate": False, "propagateToOwner": False, "propagateToTenant": False}}


def num(op, v):
    return {"type": "NUMERIC", "operation": op, "value": {"staticValue": v}}


def txt(op, v):
    return {"type": "STRING", "operation": op, "value": {"staticValue": v}, "ignoreCase": True}


def ensure_profile(tb):
    found = tb.get("/api/deviceProfiles", pageSize=100, page=0, textSearch=PROFILE)["data"]
    profile = next((p for p in found if p["name"] == PROFILE), None)
    if profile:
        print(f"device profile '{PROFILE}' exists")
    else:
        body = {"name": PROFILE, "type": "DEFAULT", "transportType": "DEFAULT", "provisionType": "DISABLED",
                "description": "Any Lock smart door lock (course demo)",
                "profileData": {"configuration": {"type": "DEFAULT"}, "transportConfiguration": {"type": "DEFAULT"},
                                "provisionConfiguration": {"type": "DISABLED"}}}
        profile = tb.post("/api/deviceProfile", body)
        print(f"created device profile '{PROFILE}'")
    pid = profile["id"]
    have = {r["name"] for r in tb.get(f"/api/alarm/rules/DEVICE_PROFILE/{pid['id']}", pageSize=50, page=0)["data"]}
    rules = [
        alarm_rule(pid, "Low battery", "battery", "MAJOR", num("LESS", 20), num("GREATER_OR_EQUAL", 30),
                   "NUMERIC", "Battery at ${battery}%"),
        alarm_rule(pid, "Forced entry", "event", "CRITICAL", txt("EQUAL", "forced"), txt("EQUAL", "lock"),
                   "STRING", "Door opened without a valid key"),
    ]
    for r in rules:
        if r["name"] in have:
            print(f"alarm rule '{r['name']}' exists")
        else:
            tb.post("/api/alarm/rule", r)
            print(f"created alarm rule '{r['name']}'")
    return profile


def main():
    tb = TB()
    tb.login()
    profile = ensure_profile(tb)
    customers = {c["title"]: c for c in tb.get("/api/customers", pageSize=100, page=0)["data"]}
    devices = []
    for name, building, door, customer in LOCKS:
        r = tb.s.get(f"{TB_URL}/api/tenant/devices", params={"deviceName": name}, timeout=30)
        if r.status_code == 200 and r.text:
            dev = r.json()
        else:
            dev = tb.post("/api/device", {"name": name, "label": f"{building} · {door}",
                                          "deviceProfileId": profile["id"]})
            print(f"created device {name}")
        dev_id = dev["id"]["id"]
        lat, lon = BUILDINGS[building]
        k = int(name[-3:])
        tb.post(f"/api/plugins/telemetry/DEVICE/{dev_id}/attributes/SERVER_SCOPE",
                {"building": building, "door": door, "latitude": lat + (k % 4) * 0.0003,
                 "longitude": lon + (k % 3) * 0.0004, "installedAt": "2026-10-01"})
        if customer and customer in customers:
            tb.post(f"/api/customer/{customers[customer]['id']['id']}/device/{dev_id}")
        token = tb.get(f"/api/device/{dev_id}/credentials")["credentialsId"]
        devices.append({"name": name, "token": token, "building": building, "door": door})
    OUT.write_text(json.dumps(devices, indent=2))
    print(f"wrote {len(devices)} devices to {OUT}")

    dash_title = "Any Lock overview"
    dash = json.loads((HERE / "anylock_dashboard.json").read_text())
    existing = [d for d in tb.get("/api/tenant/dashboards", pageSize=100, page=0, textSearch=dash_title)["data"]
                if d["title"] == dash_title]
    if existing:                     # overwrite, so running provision.py again resets the dashboard
        current = tb.get(f"/api/dashboard/{existing[0]['id']['id']}")
        dash["id"], dash["version"] = current["id"], current.get("version")
        saved = tb.post("/api/dashboard", dash)
        print(f"updated dashboard '{dash_title}'")
    else:
        saved = tb.post("/api/dashboard", dash)
        print(f"created dashboard '{dash_title}'")
    for c in ("Customer A", "Customer B"):
        if c in customers:
            tb.post(f"/api/customer/{customers[c]['id']['id']}/dashboard/{saved['id']['id']}")
    print("done: open ThingsBoard, Dashboards → Any Lock overview")


if __name__ == "__main__":
    main()
