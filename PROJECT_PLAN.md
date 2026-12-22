# 📋 HoneyHarvest: Phase-by-Phase Project Plan

This is the **task plan**: what to build, who builds it, in which week, and how we know it's done.
For the *how* (code snippets, configs, design details), see [IMPLEMENTATION.md](IMPLEMENTATION.md).

**Project home:** `~/projects/HoneyHarvest` (Linux system drive, ext4)
**Team:** Kishore K V (K): networking, security, DevOps, web · Gowtham (G): agriculture, AI prompting, testing, docs
**Rule:** finish and check one phase before starting the next. Nothing is committed without asking first.

**Status key:** ✅ done · 🔄 in progress · ⬜ not started

---

## 🗺️ Phase Overview

| Phase | Name | Weeks | Lead | Depends on | Status |
|---|---|---|---|---|---|
| 0 | Environment setup | 1 | K | – | ✅ |
| 1 | Network range + MQTT broker | 1–2 | K | 0 | ✅ |
| 2 | Farm devices + farm simulator | 3–4 | G (sim) / K (devices) | 1 | ⬜ |
| 3 | LLM honeypots | 5–6 | K (engine) / G (prompts) | 2 | ⬜ |
| 4 | Red Agent | 7–8 | K | 2, 3 | ⬜ |
| 5 | Blue Agent | 9–10 | Both | 2, 3, 4 | ⬜ |
| 6 | Crop Impact Engine | 11 | G | 2 | ⬜ |
| 7 | Dashboard + GenAI narrator | 11–12 | K (dashboard) / G (narrator) | 5, 6 | ⬜ |
| 8 | Experiments, testing, results | 13 | G | 1–7 | ⬜ |
| 9 | Report, PPT, demo | 14 | Both | 8 | ⬜ |

**Milestones**
| Milestone | End of week | Meaning |
|---|---|---|
| M1: Farm is alive | 4 | Devices publish over MQTT and the simulator runs a normal day |
| M2: Deception works | 6 | A honeypot answers believably and logs everything |
| M3: Level 1 complete | 10 | Red attacks, Blue detects (rules + Isolation Forest): the **minimum demo** |
| M4: Level 2 complete | 12 | LLM decisions, crop ₹ impact, dashboard + narrator |
| M5: Final submission | 14 | Results, report, PPT, demo video |

---

## ✅ Phase 0: Environment Setup (Week 1)

**Goal:** a clean, shared project skeleton that everyone can run.

| ID | Task | Owner | Status |
|---|---|---|---|
| 0.1 | Choose project location → `~/projects/HoneyHarvest` (ext4: avoids the NTFS and pendrive problems) | K | ✅ |
| 0.2 | Create folder structure (devices, honeypots, agents, crop_impact, dashboard, …) | K | ✅ |
| 0.3 | `git init`, `.gitignore` (ignores `.env`, `.venv`, `data/`, `*.db`) | K | ✅ |
| 0.4 | `.env.example` with all settings; local `.env` (permissions `600`) | K | ✅ |
| 0.5 | `common/config.py`: loads and validates settings | K | ✅ |
| 0.6 | `requirements.txt`, `pytest.ini`, `.venv`; `tests/test_config.py` (6 tests passing) | K | ✅ |
| 0.7 | Install Docker + Compose (Kali packages `docker.io docker-compose`) | K | ✅ Docker 28.5 installed |
| 0.8 | Verify Docker and Compose work without sudo | K | ✅ Compose 2.40 |
| 0.9 | Create the GitHub repo, add Gowtham as a collaborator, first push (**ask before committing**) | K | ⬜ |
| 0.10 | Gowtham clones the repo and runs `pytest` successfully | G | ⬜ |

**Done when:** both laptops run `pytest` green, and `hello-world` works without sudo.
**Known issue:** the current network's filter (Fortinet, `208.91.112.55`) blocked some downloads. If `docker pull` fails with 403, use the `kali.download` mirror for apt, or another network for image pulls.

---

## ✅ Phase 1: Network Range + MQTT Broker (Weeks 1–2)

**Goal:** an isolated Docker "farm LAN" with a secured Mosquitto broker.

| ID | Task | Owner | Output |
|---|---|---|---|
| 1.1 | Define networks: `farm_net` (internal, `172.30.0.0/24`, no internet) and `mgmt_net` | K | `docker-compose.yml` |
| 1.2 | Fixed IP plan for every container (broker `.10`, devices `.21–.24`, honeypots `.31+`, agents `.50+`) | K | `docs/ip_plan.md` |
| 1.3 | MQTT topic and JSON message schema (`farm/<zone>/<device>/{telemetry,cmd,config,status}`; every message has `ts`, `device_id`, `seq`) | G | `docs/topics.md` |
| 1.4 | Broker image: `eclipse-mosquitto:2` + config + ACL **copied into the image**; password file generated at startup from `.env` | K | `broker/` |
| 1.5 | ACL: each device publishes only its own topics; `controller` user may command; `observer` user read-only | K | `broker/acl` |
| 1.6 | Shared MQTT client (`common/mqtt_client.py`): auto-reconnect, adds `ts`/`seq`, JSON in/out | K | `common/` |
| 1.7 | Generic Python service image (`docker/python.Dockerfile`, Python 3.11-slim, non-root user) | K | `docker/` |
| 1.8 | Named Docker volume for `data/` (database + logs stay on the system drive) | K | compose |
| 1.9 | Test: a client can publish/subscribe with the correct password; wrong password is rejected; a device can't write another device's topic | K | `tests/test_broker.py` |
| 1.10 | Test: a container on `farm_net` **cannot** reach the internet | K | test note in `docs/` |

**Done when:** `docker compose up broker` runs; tests 1.9 and 1.10 pass.
**Risk:** Mosquitto ACL syntax mistakes → test each rule with `mosquitto_pub`/`mosquitto_sub` inside the network.

**Result:** all tasks done. Mosquitto 2.1.4 runs healthy with 6 users; **14/14 integration tests pass** (login, wrong password, anonymous, 6 ACL rules, no internet from either network, broker reachable).

```bash
docker compose up -d broker                       # start the broker
docker compose --profile test run --rm tester     # run the Phase 1 checks inside the network
docker compose down                               # stop (volumes are kept)
```

---

## ⬜ Phase 2: Farm Devices + Farm Simulator (Weeks 3–4)

**Goal:** a farm that behaves realistically with no attacks. This becomes the **baseline "normal" dataset**.

| ID | Task | Owner | Output |
|---|---|---|---|
| 2.1 | Base `Device` class: telemetry loop, retained status, `cmd`/`config` handlers | K | `common/device.py` |
| 2.2 | Soil sensor (moisture %, soil temp) | K | `devices/soil_sensor/` |
| 2.3 | Irrigation pump (ON/OFF, flow, runtime) | K | `devices/irrigation_pump/` |
| 2.4 | Weather station (temp, humidity, rain) from real NASA POWER / Open-Meteo data for Chennai | K / G | `devices/weather_station/`, `data/weather/` |
| 2.5 | Greenhouse controller (vents, fan, target temp, thresholds) | K | `devices/greenhouse_controller/` |
| 2.6 | Crop models: tomato, rice, wheat, with stage lengths, Kc (FAO-56), Ky (FAO-33), moisture band, yield, price | G | `farm_simulator/crops.py` |
| 2.7 | Simulator tick: weather → ET → soil water balance → pump effect → crop health | G | `farm_simulator/simulator.py` |
| 2.8 | Auto-irrigation controller (pump ON below threshold, OFF above) | G | `farm_simulator/controller.py` |
| 2.9 | SQLite schema: `telemetry`, `farm_state`, `events`, `honeypot_log`, `results` | K | `common/db.py` |
| 2.10 | Unit tests: moisture stays 0–100, pump toggles at thresholds, crop stage advances | G | `tests/test_simulator.py` |
| 2.11 | **Baseline run:** 1–3 simulated days with no attacks; save the data | G | `data/baseline/` |

**Done when (M1):** the baseline run shows moisture cycling, the pump switching and crop health staying high; graphs saved.
**Risk:** model too complex → start with a simple bucket model and add detail only if time allows.

---

## ⬜ Phase 3: LLM Honeypots (Weeks 5–6)

**Goal:** fake devices that look and answer exactly like real ones and log every interaction.

| ID | Task | Owner | Output |
|---|---|---|---|
| 3.1 | LLM wrapper: one `ask()` for Ollama / Gemini / Groq, JSON mode, timeout, token and latency logging | K | `common/llm.py` |
| 3.2 | Pull and test a local model sized for 16 GB RAM (`llama3.2:3b` first) | K | `docs/llm_setup.md` |
| 3.3 | Persona files: fake pump `P-07`, fake greenhouse `G-09` (ID, IP, topics, firmware, **fixed reply schema**) | G | `honeypots/templates/*.yaml` |
| 3.4 | Prompts per persona (stay in character, JSON only, consistent with state) | G | `honeypots/prompts/` |
| 3.5 | Honeypot engine: MQTT topics like a real device → cache → LLM → schema check → template fallback | K | `honeypots/honeypot_engine.py` |
| 3.6 | Per-honeypot state memory (keeps replies consistent over time) | K | engine |
| 3.7 | Background telemetry pre-generation (hides LLM latency) | K | engine |
| 3.8 | Interaction logging to `honeypot_log` and live alert on `hh/events` | K | engine |
| 3.9 | Compose profile `honeypots` (only started in Rounds 2 and 3) | K | compose |
| 3.10 | Tests: reply always matches schema; LLM down → fallback reply | G | `tests/test_honeypot.py` |
| 3.11 | **Believability study:** 10 real + 10 fake replies shown to ≥10 classmates; record % correct | G | `docs/believability.md` |

**Done when (M2):** status replies in < 1 s (cached), 100% schema-valid, every interaction logged; study result recorded.
**Risk:** slow LLM on 16 GB RAM → smaller model, more caching, or the Groq free tier.

---

## ⬜ Phase 4: Red Agent (Weeks 7–8)

**Goal:** an attacker whose LLM **chooses** from a fixed menu of pre-written lab scenarios. It never writes code.

| ID | Task | Owner | Output |
|---|---|---|---|
| 4.1 | **Safety guard first:** lab-subnet/topic allow-list, step limit, rate cap, kill switch on `round_end` | K | `agents/red_agent/safety.py` |
| 4.2 | Red container attached to `farm_net` only (no internet, no management network) | K | compose |
| 4.3 | Scenario menu registry: name → description → module | K | `agents/red_agent/menu.py` |
| 4.4 | The six scenario modules from the README table (scan, sensor spoofing, pump takeover, replay, broker flood, config tampering), each running only against our own lab broker and simulated devices | K | `agents/red_agent/attacks/` |
| 4.5 | Ground-truth logging: every action written to `events` (`source="red"`) | K | agent |
| 4.6 | Red prompt: goal, menu, observations → JSON choice; invalid reply → random valid choice | G | `agents/red_agent/prompts/` |
| 4.7 | Agent loop: observe → choose → safety check → execute → record | K | `agents/red_agent/agent.py` |
| 4.8 | Tests: the guard rejects any out-of-lab target; kill switch stops the agent | K | `tests/test_safety.py` |
| 4.9 | **Round 1 dry run:** Red alone causes visible crop damage | Both | `data/round1_dry/` |

**Done when:** the safety tests pass, and Round 1 shows Red finding the pump and crop health dropping.
**Risk:** LLM picks the same action repeatedly → give it its past results and a "try something different" hint.

---

## ⬜ Phase 5: Blue Agent (Weeks 9–10)

**Goal:** detect → reason → respond → learn.

| ID | Task | Owner | Output |
|---|---|---|---|
| 5.1 | Traffic tap: Blue subscribes as the read-only `observer` user and reads broker logs | K | `agents/blue_agent/tap.py` |
| 5.2 | Feature extraction per 10-s window (msg rate, topics per client, unexpected cmd/config writers, `seq` anomalies, physics-impossible readings, honeypot contact) | K | `agents/blue_agent/features.py` |
| 5.3 | Rules layer (honeypot contact = high alert, etc.) | K | `agents/blue_agent/rules.py` |
| 5.4 | Train Isolation Forest on the Phase 2 baseline; save the model | G | `agents/blue_agent/detector.py`, `models/` |
| 5.5 | LLM reasoning: alert context → JSON verdict + action from a fixed list + explanation | G | `agents/blue_agent/prompts/` |
| 5.6 | Responder actions: alert, block client (ACL update + reload), isolate container, restore safe state, distrust sensor | K | `agents/blue_agent/responder.py` |
| 5.7 | Learning: honeypot interactions → labelled samples + `known_patterns`, checked first next round | Both | `agents/blue_agent/learner.py` |
| 5.8 | Tests: each scenario's features trigger detection; no-attack run gives few false positives | G | `tests/test_detector.py` |
| 5.9 | **Round 3 dry run:** all six scenarios detected and answered | Both | `data/round3_dry/` |

**Done when (M3 / Level 1):** Blue detects each scenario, responds within seconds, and crop health stays high.
**Risk:** too many false positives → more baseline data, tune `contamination`, lean on rules.

---

## ⬜ Phase 6: Crop Impact Engine (Week 11)

**Goal:** turn every round into yield % and ₹ lost.

| ID | Task | Owner | Output |
|---|---|---|---|
| 6.1 | FAO-33 water-stress yield model per growth stage | G | `crop_impact/impact_engine.py` |
| 6.2 | Simple demo rule (pump OFF > 4 h in flowering → 5%/h, max 40%) | G | same |
| 6.3 | Flooding penalty (pump stuck ON) | G | same |
| 6.4 | ₹ loss from Agmarknet sample prices | G | `data/prices/` |
| 6.5 | Write per-round results to `results` | G | same |
| 6.6 | Tests with known inputs (e.g. 6 h OFF → 10%) | G | `tests/test_impact.py` |

**Done when:** Round 1 shows a clear ₹ loss and Rounds 2–3 show smaller losses.

---

## ⬜ Phase 7: Dashboard + GenAI Narrator (Weeks 11–12)

**Goal:** a judge can follow the whole battle from one screen.

| ID | Task | Owner | Output |
|---|---|---|---|
| 7.1 | Streamlit app skeleton, served on `127.0.0.1:8501` only | K | `dashboard/app.py` |
| 7.2 | Network map (devices, honeypots, attacker; live edges) | K | dashboard |
| 7.3 | Farm panel: moisture, pump, crop health | K | dashboard |
| 7.4 | Battle timeline: Red actions vs Blue responses | K | dashboard |
| 7.5 | Scoreboard: detection rate, MTTD, MTTR, engagement time, ₹ loss | K | dashboard |
| 7.6 | Round controls: start/stop, mode 1/2/3 | K | dashboard |
| 7.7 | Narrator: plain-language commentary every ~20 s | G | `dashboard/narrator.py` |
| 7.8 | Post-round threat report (Markdown → PDF) | G | `reports/report_generator.py` |

**Done when (M4 / Level 2):** a full round can be watched and understood from the dashboard, and the PDF report generates.

---

## ⬜ Phase 8: Experiments, Testing, Results (Week 13)

**Goal:** evidence for the report.

| ID | Task | Owner | Output |
|---|---|---|---|
| 8.1 | Run each round 5× with different seeds; same crop, weather and duration | G | `data/results/` |
| 8.2 | No-attack run for the false-positive rate | G | same |
| 8.3 | External validation on Edge-IIoTset and MQTTset (precision, recall, F1) | G | `docs/validation.md` |
| 8.4 | Graphs: crop health per round, ₹ loss per round, MTTD over rounds, honeypot vs real targeting, confusion matrix | G | `docs/figures/` |
| 8.5 | Fill in the README results table | G | README |
| 8.6 | Full test suite green; fix the bugs found | Both | `tests/` |

**Done when:** every metric in the README has a measured value (mean ± std).

---

## ⬜ Phase 9: Report, PPT, Demo (Week 14)

| ID | Task | Owner | Output |
|---|---|---|---|
| 9.1 | One-command start (`./run_demo.sh`): compose up, health checks, open dashboard | K | `run_demo.sh` |
| 9.2 | Fixed-seed demo run + local LLM (no network dependency) | K | – |
| 9.3 | Record a backup demo video | Both | `docs/demo.mp4` |
| 9.4 | Update the PPT with real results and graphs | G | `HoneyHarvest.pptx` |
| 9.5 | Project report (architecture, method, results, safety, future scope) | G | `docs/project_report.md` / PDF |
| 9.6 | Rehearse the 5-minute demo twice | Both | – |

**Done when (M5):** report, PPT, video and live demo are ready.

---

## ⚠️ Project-Level Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Network filter blocks apt/Docker downloads | Setup delays | `kali.download` mirror, phone hotspot, pull images early |
| 16 GB RAM is not enough for a big local LLM | Slow honeypots and agents | `llama3.2:3b`, caching, Groq free tier |
| LLM returns invalid JSON | Crashes, stalled demo | JSON mode + schema check + fallback everywhere |
| Scope creep | Level 1 not finished | Level 1 first (M3 by week 10); Level 3 only if time remains |
| One person blocked | Timeline slips | Phases split so the simulator/prompts (G) and infrastructure (K) proceed in parallel |
| Demo-day failure | Bad impression | Video backup, fixed seed, local LLM, rehearsals |

---

## 🔁 Weekly Routine
- **Monday:** pick this week's task IDs and update the status column.
- **Mid-week:** a quick sync on blockers.
- **Friday:** run `pytest`, demo the phase's "done when" check to each other, then decide (and ask) about committing.
