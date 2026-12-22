# Case studies: IoT platforms (ThingsBoard and SUPLA) with Any Lock dummy data

A kit for running two open-source IoT platforms on a laptop and showing students what they look like, using the Any Lock smart-lock example from the course.

| Platform | What you get | URL |
|---|---|---|
| **ThingsBoard CE 4.3.1.9** | 12 simulated Any Lock devices in 3 buildings, live MQTT telemetry, alarms, a dashboard, remote lock/unlock (RPC), 2 customers | http://localhost:8080 |
| **SUPLA (supla-docker)** | SUPLA Cloud and SUPLA Server, plus one virtual "Any Lock Hub" device with 6 channels | https://localhost |

A third case study, [any-lock-ai-demo](any-lock-ai-demo/readme.md), builds the Any Lock event pipeline on AWS (IoT Core, Lambda, DynamoDB) with an AI coding agent, step by step. It has its own requirements.

**Requirements:** Linux (or macOS/Windows with Docker Desktop), Docker 24+ with the compose plugin, git, about 4 GB of free RAM, and ports 8080, 1883, 80, 443, 2015 and 2016 free.

> **Why 4.3.1.9?** It is the last ThingsBoard CE release under Apache 2.0. Starting with 4.4, CE uses BUSL 1.1 and needs a license key, which adds friction for a classroom.

---

## 1. ThingsBoard

```bash
cd thingsboard
# first time only: create the schema and the demo tenant (about 1–2 min)
docker compose run --rm -e INSTALL_TB=true -e LOAD_DEMO=true thingsboard-ce
# start ThingsBoard + the Any Lock provisioner/simulator
docker compose up -d --build
docker compose logs -f anylock-sim      # wait for "connected" lines, then Ctrl+C
```

Open http://localhost:8080 and go to **Dashboards → Any Lock overview**.

| Login | Password | Sees |
|---|---|---|
| `tenant@thingsboard.org` | `tenant` | everything (tenant admin) |
| `customer@thingsboard.org` | `customer` | demo customer from ThingsBoard |
| `sysadmin@thingsboard.org` | `sysadmin` | platform admin (tenants, not devices) |

**What the `anylock-sim` container does:**
- `provision.py` (safe to re-run) creates or updates:
  - the **"Any Lock" device profile**;
  - **2 alarm rules**: *Low battery* (< 20 %, MAJOR) and *Forced entry* (CRITICAL);
  - **12 devices**, LK-001…LK-012, across *Office block A*, *Student dorm B* and *Warehouse C*;
  - **Customer A** and **Customer B**, and the **dashboard**.
- `simulator.py` runs **one MQTT client per lock** (the access token is the MQTT username) and publishes every 5 s:
  - telemetry `state, event, method, battery, rssi`;
  - client attributes `model, firmware`.
  - It also answers **RPC** calls: `lock`, `unlock`, `getValue` and `setValue`.
- **Scripted moments:**
  - LK-007's battery drains fast and raises *Low battery* after a few minutes.
  - About 60 s after start, and then every 4 min, a random lock reports `forced` and raises *Forced entry*, which clears on the next `lock`.

**Running without Docker for the simulator** (e.g. to show the code live):
```bash
cd thingsboard/anylock
pip install -r requirements.txt
python provision.py && python simulator.py     # TB_URL / TB_MQTT_HOST default to localhost
```

**Reset everything:** `docker compose down -v` (removes the database volume), then repeat the install step.

### Suggested 15-minute walk-through

1. **Devices (Entities → Devices).** Open LK-001:
   - *Latest telemetry* is time-series data.
   - *Attributes* are client attributes (firmware) and server attributes (building, GPS).
   - *Copy access token* shows the device credentials. Link this to the MQTT part of the course: topic `v1/devices/me/telemetry`.
2. **Dashboard.** Point out:
   - the live table, the battery chart and the map;
   - the alarm table, where LK-007's *Low battery* appears.
3. **Remote control.** Flip the RPC switch for LK-001:
   - ThingsBoard → MQTT `v1/devices/me/rpc/request/+` → simulator → response.
   - The state in the table changes within one tick.
   - This is the same pattern as IoT Hub *direct methods* in Azure.
4. **Alarms.** Wait for *Forced entry* (or restart `anylock-sim`). Show:
   - severity;
   - acknowledge / clear;
   - where the rules live: in 4.3 they are *calculated fields* of type Alarm on the **Any Lock** device profile (see **Calculated fields** in the left menu).
5. **Rule chains.** Open the Root Rule Chain to show the message flow: save telemetry → alarm rules → RPC. Compare it to IoT Hub routing plus Azure Functions.
6. **Multitenancy.** Log in as a Customer A user:
   - Create one first: *Customers → Customer A → Users*.
   - Customer A only sees LK-001…LK-004.
   - Same platform, isolated data: this is the SaaS model from the lecture.

---

## 2. SUPLA

```bash
cd supla
./setup-supla.sh        # clones supla-docker, generates .env, starts it, creates the demo user
cd virtual-device
docker compose up -d --build      # builds sd4linux from source (~3–5 min the first time)
docker compose logs -f            # look for "Registered and ready"
```

Open https://localhost (the certificate is self-signed, so accept the warning). Log in as `student@anylock.local` / `anylock123`.

**The virtual "Any Lock Hub (virtual)" device** (`virtual-device/conf/supla-device.yaml`):

| # | Channel | Type | Dummy data |
|---|---|---|---|
| 0 | Front door lock | relay, *door lock* | controllable from the web/app |
| 1 | Corridor light | relay, *light switch* | controllable |
| 2 | Front door contact | binary, *opening sensor (door)* | opens/closes every 30 s |
| 3 | Hallway climate | thermometer + hygrometer | ~21 °C / ~45 % with noise |
| 4 | Outdoor temperature | thermometer | slow sine wave, 0–10 °C |
| 5 | Lock controller energy | impulse counter, *electricity meter* | kWh growing with time |

Each sensor value comes from a one-line shell command (`source: type: Cmd`). Students can read and change them easily: replace a command with `cat value.txt` and edit the file live.

**If the device does not show up:**
- New accounts accept new devices for **one week**. After that, use *My SUPLA → Enable I/O device registration*.
- `mail:` in the YAML must match the account e-mail.
- `security_level: 2` turns off certificate checking. That is acceptable only for this local, self-signed setup; a real device uses `0`.
- Never change the **order** of channels after the first registration. SUPLA rejects it as a "channel conflict". To start over, delete the device in the Cloud and `virtual-device/state/`.

**Port 80/443 already used?** Change `PORT_HTTP`/`PORT_HTTPS` in `supla/supla-docker/.env`, then run `./supla-docker/supla.sh restart`.

**Stop / reset:** `./supla-docker/supla.sh stop`. To wipe everything, stop it, delete `supla-docker/var`, and remove the device in `virtual-device/state`.

### Suggested 10-minute walk-through

1. **Smartphone-first UI.** Show the channel tiles; toggle the lock and light, and watch `docker compose logs` print `Relay[0] turn ON`.
2. **Architecture.** Use `docker ps` to show the three containers and link them to the Part 6 slides:
   - `supla-server` is the C++ server that devices connect to (2016, the SRPC protocol);
   - `supla-cloud` is the PHP/Symfony web app + REST API;
   - `supla-db` is MariaDB.
3. **Measurement history.** Open the climate or energy channel and its charts; logs are stored in MariaDB by the server.
4. **Configuration from the cloud.** Change a channel's function or caption in the web UI. The device receives it over SRPC; no reflashing.
5. **Compare with ThingsBoard.** Contrast the two platforms:
   - SUPLA is a fixed set of channel *functions*, end-user oriented, and a monolith that scales by copies;
   - ThingsBoard is a generic telemetry and rules engine, integrator oriented, with a microservices option.

---

## What was tested

- **Tested end to end** against a real ThingsBoard CE 4.3.1.9 with PostgreSQL:
  - `provision.py` and `simulator.py`;
  - the dashboard import;
  - alarms created and cleared;
  - RPC unlock/getValue.
- **Built and run:** the SUPLA virtual device (`sd4linux`, current `main`) with this exact YAML. All 6 channels parse and start.
- **Checked with `docker compose config` only:** the compose files. Images could not be pulled in the build environment, so do one dry run before class.

## Files

```
thingsboard/docker-compose.yml        ThingsBoard + Postgres + anylock-sim
thingsboard/anylock/provision.py      REST provisioning (profile, alarm rules, devices, customers, dashboard)
thingsboard/anylock/simulator.py      MQTT simulator for 12 locks (telemetry, attributes, RPC)
thingsboard/anylock/anylock_dashboard.json
supla/setup-supla.sh                  supla-docker setup + demo account
supla/virtual-device/                 sd4linux Dockerfile, compose, Any Lock channel config
any-lock-ai-demo/                     prompts for the AI agent demo and an example result
```

All passwords here are demo defaults for a local laptop. Do not expose these ports on a public network.
