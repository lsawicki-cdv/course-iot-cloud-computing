#!/usr/bin/env python3
"""Simulate Any Lock devices over MQTT for ThingsBoard.

Each lock connects with its own access token (from devices.json), publishes telemetry
to v1/devices/me/telemetry and answers RPC commands (lock, unlock, getValue, setValue)
on v1/devices/me/rpc/request/+.

Scripted moments for the lecture:
  * LK-007 starts with a weak battery and drains fast -> "Low battery" alarm after a few minutes
  * every few minutes a random lock reports event "forced" -> "Forced entry" alarm,
    cleared when the lock locks again
"""
import json
import os
import random
import signal
import sys
import threading
import time
from pathlib import Path

import paho.mqtt.client as mqtt

HOST = os.environ.get("TB_MQTT_HOST", "localhost")
PORT = int(os.environ.get("TB_MQTT_PORT", "1883"))
PERIOD = float(os.environ.get("PERIOD_S", "5"))          # one simulation tick per lock
FORCED_EVERY = float(os.environ.get("FORCED_EVERY_S", "240"))
DEVICES = Path(os.environ.get("DEVICES_FILE", Path(__file__).with_name("devices.json")))

METHODS = ["app", "keypad", "nfc", "app", "keypad"]


class Lock:
    def __init__(self, d):
        self.name = d["name"]
        self.token = d["token"]
        self.locked = True
        self.battery = 92.0 - random.random() * 30
        self.drain = 0.02
        if self.name == "LK-007":          # the one that will raise a low-battery alarm
            self.battery, self.drain = 26.0, 0.6
        self.lock = threading.Lock()
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"anylock-{self.name}")
        self.client.username_pw_set(self.token)
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.reconnect_delay_set(1, 30)

    # --- MQTT callbacks -------------------------------------------------------------
    def on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            print(f"{self.name}: connect refused ({reason_code}); is the token right?")
            return
        client.subscribe("v1/devices/me/rpc/request/+", qos=1)
        client.publish("v1/devices/me/attributes", json.dumps(
            {"model": "Any Lock S2", "firmware": "1.4.2", "protocol": "MQTT"}), qos=1)
        self.send(event="online", method="auto")

    def on_message(self, client, userdata, msg):
        req_id = msg.topic.rsplit("/", 1)[-1]
        try:
            req = json.loads(msg.payload or b"{}")
        except ValueError:
            req = {}
        method, params = req.get("method"), req.get("params")
        if method == "getValue":                # switch widget asks: is it on (= locked)?
            reply = self.locked
        elif method in ("setValue", "lock", "unlock"):
            want = params if method == "setValue" else (method == "lock")
            if isinstance(want, str):
                want = want.lower() in ("true", "1", "locked")
            with self.lock:
                self.locked = bool(want)
            self.send(event="lock" if self.locked else "unlock", method="remote")
            reply = {"state": "locked" if self.locked else "unlocked"}
        else:
            reply = {"error": f"unknown method {method}"}
        client.publish(f"v1/devices/me/rpc/response/{req_id}", json.dumps(reply), qos=1)
        print(f"{self.name}: RPC {method}({params}) -> {reply}")

    # --- simulation -----------------------------------------------------------------
    def send(self, event, method):
        with self.lock:
            payload = {"state": "locked" if self.locked else "unlocked", "event": event, "method": method,
                       "battery": round(self.battery), "rssi": random.randint(-82, -48)}
        self.client.publish("v1/devices/me/telemetry", json.dumps(payload), qos=1)

    def tick(self):
        with self.lock:
            self.battery = max(0.0, self.battery - self.drain * random.uniform(0.5, 1.5))
        r = random.random()
        if r < 0.12:                                   # someone opens the door
            with self.lock:
                self.locked = False
            self.send(event="unlock", method=random.choice(METHODS))
        elif r < 0.30 and not self.locked:             # auto-lock after a while
            with self.lock:
                self.locked = True
            self.send(event="lock", method="auto")
        elif r < 0.33:
            self.send(event="denied", method=random.choice(["keypad", "nfc"]))
        else:
            self.send(event="heartbeat", method="auto")

    def forced(self):
        with self.lock:
            self.locked = False
        self.send(event="forced", method="none")
        print(f"{self.name}: forced entry!")

    def start(self):
        self.client.connect_async(HOST, PORT, keepalive=60)
        self.client.loop_start()

    def stop(self):
        self.client.loop_stop()
        self.client.disconnect()


def main():
    if not DEVICES.exists():
        sys.exit(f"{DEVICES} not found: run provision.py first")
    locks = [Lock(d) for d in json.loads(DEVICES.read_text())]
    for lk in locks:
        lk.start()
    print(f"simulating {len(locks)} locks against mqtt://{HOST}:{PORT}, one message per lock every {PERIOD:g} s")
    running = True

    def stop(*_):
        nonlocal running
        running = False
    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)

    next_forced = time.time() + 60
    while running:
        for lk in locks:
            lk.tick()
        if time.time() >= next_forced:
            random.choice(locks).forced()
            next_forced = time.time() + FORCED_EVERY
        time.sleep(PERIOD)
    for lk in locks:
        lk.stop()
    print("stopped")


if __name__ == "__main__":
    main()
