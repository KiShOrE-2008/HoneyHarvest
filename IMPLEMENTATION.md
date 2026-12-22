# 🛠️ HoneyHarvest: Detailed Implementation Process

This guide turns the plan in [README.md](README.md) into concrete build steps, phase by phase. Each phase ends with a **"Done when"** checklist so you know when to move on.

> **Golden rule:** everything runs inside one isolated Docker network on your own laptop. No container gets internet access except the LLM container (if you use a cloud API), and nothing is ever pointed at a real device or outside address.

---

## Phase 0: Environment Setup (Week 1)

### 0.1 Install tools
| Tool | Purpose | Check |
|---|---|---|
| Docker + Docker Compose | Run every component as a container | `docker compose version` |
| Python 3.11+ | All services | `python3 --version` |
| Git + GitHub repo | Version control, shared work | `git --version` |
| Ollama (optional, local LLM) | Free local LLM | `ollama run llama3` |
| VS Code + Python, Docker extensions | Editing | – |

### 0.2 Create the repository
```bash
mkdir honeyharvest && cd honeyharvest
git init
python3 -m venv .venv && source .venv/bin/activate
```
Create the folder structure from the README, plus:
```
common/            # shared code: MQTT client wrapper, logging, config loader
tests/             # pytest tests
```

### 0.3 Shared configuration
`.env.example` (copy to `.env`, never commit `.env`):
```
MQTT_HOST=broker
MQTT_PORT=1883
LLM_PROVIDER=ollama          # ollama | gemini | groq
LLM_MODEL=llama3
OLLAMA_URL=http://ollama:11434
GEMINI_API_KEY=
GROQ_API_KEY=
DB_PATH=/data/honeyharvest.db
ROUND_MODE=1                 # 1 = no defence, 2 = honeypots, 3 = honeypots + blue
SIM_SPEED=60                 # 1 real second = 60 simulated seconds
```

**Done when:** the repo is on GitHub, both members can clone it and `.env` loads.

---

## Phase 1: Network Range + MQTT (Weeks 1–2)

### 1.1 Docker network design
Use **two** networks:

| Network | Who is on it | Why |
|---|---|---|
| `farm_net` (internal) | broker, devices, honeypots, red agent, blue agent | The "farm LAN" where the battle happens. `internal: true` = no internet |
| `mgmt_net` | dashboard, database, LLM, blue agent, honeypots | Control and monitoring plane; the red agent is **not** on it |

### 1.2 `docker-compose.yml` skeleton
```yaml
networks:
  farm_net:
    internal: true
    ipam:
      config: [{ subnet: 172.30.0.0/24 }]
  mgmt_net: {}

services:
  broker:
    image: eclipse-mosquitto:2
    volumes: ["./broker/mosquitto.conf:/mosquitto/config/mosquitto.conf",
              "./broker/acl:/mosquitto/config/acl",
              "./data/broker-logs:/mosquitto/log"]
    networks: { farm_net: { ipv4_address: 172.30.0.10 } }

  soil_sensor:
    build: ./devices/soil_sensor
    env_file: .env
    networks: { farm_net: { ipv4_address: 172.30.0.21 } }

  irrigation_pump:
    build: ./devices/irrigation_pump
    env_file: .env
    networks: { farm_net: { ipv4_address: 172.30.0.22 } }

  # weather_station (.23), greenhouse_controller (.24) ... same pattern

  farm_simulator:
    build: ./farm_simulator
    env_file: .env
    networks: [farm_net, mgmt_net]
    volumes: ["./data:/data"]

  dashboard:
    build: ./dashboard
    ports: ["127.0.0.1:8501:8501"]     # bound to localhost only
    networks: [mgmt_net]
    volumes: ["./data:/data"]
```
Fixed IPs make logs, the network map and Blue Agent rules much easier.

### 1.3 Mosquitto config
`broker/mosquitto.conf`:
```
listener 1883
allow_anonymous false
password_file /mosquitto/config/passwd
acl_file /mosquitto/config/acl
log_dest file /mosquitto/log/mosquitto.log
log_type all
connection_messages true
```
Start with **one user per device** and an ACL so each device can only publish to its own topic. In Round 1 ("no defence") you can relax the ACL on purpose to create the vulnerable baseline, then tighten it in Round 3 as part of Blue's response.

### 1.4 MQTT topic design
```
farm/<zone>/<device_id>/telemetry     # device → broker, every N seconds (JSON)
farm/<zone>/<device_id>/cmd           # controller → device (ON/OFF, setpoints)
farm/<zone>/<device_id>/config        # thresholds
farm/<zone>/<device_id>/status        # device state, firmware, uptime
hh/events                             # internal: alerts, round markers (mgmt only)
```
Every message is JSON with `ts`, `device_id`, `seq` (incrementing counter) and payload fields. The `seq` field is what later lets Blue spot replayed messages.

### 1.5 Shared MQTT wrapper (`common/mqtt_client.py`)
```python
import json, os, time, paho.mqtt.client as mqtt

class FarmClient:
    def __init__(self, client_id, user=None, pwd=None):
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
        if user: self.c.username_pw_set(user, pwd)
        self.c.connect(os.getenv("MQTT_HOST", "broker"), int(os.getenv("MQTT_PORT", 1883)))
        self.c.loop_start()
        self.seq = 0

    def publish(self, topic, payload: dict):
        self.seq += 1
        payload |= {"ts": time.time(), "seq": self.seq}
        self.c.publish(topic, json.dumps(payload), qos=1)

    def subscribe(self, topic, handler):
        self.c.subscribe(topic, qos=1)
        self.c.message_callback_add(topic, lambda c, u, m: handler(m.topic, json.loads(m.payload)))
```

**Done when:** `docker compose up` starts the broker and you can see test messages with `mosquitto_sub -t 'farm/#' -v` from inside the network.

---

## Phase 2: Farm Devices + Farm Simulator (Weeks 3–4)

### 2.1 Device containers
Each device is a small Python loop: read state from the simulator → publish telemetry → listen for commands.

| Device | Publishes | Accepts |
|---|---|---|
| Soil sensor | `moisture_pct`, `soil_temp_c` | config (report interval) |
| Irrigation pump | `state`, `flow_lpm`, `runtime_min` | `cmd`: ON / OFF |
| Weather station | `air_temp_c`, `humidity_pct`, `rain_mm` | – |
| Greenhouse controller | `vent_state`, `fan_state`, `target_temp` | `cmd`, `config` (thresholds) |

Add a small **status responder** to each device (topic `.../status`) that returns firmware version, uptime and so on. The honeypots must imitate exactly this.

### 2.2 Farm simulator (`farm_simulator/simulator.py`)
The simulator is the "physics" of the farm. Every tick (1 simulated minute):

1. **Weather:** load real daily data (NASA POWER / Open-Meteo CSV for Chennai) and interpolate to the hour.
2. **Soil water balance (simple bucket model):**
   ```
   moisture += irrigation_in + rain_in − ET_crop
   ET_crop  = ET0(temp, humidity) × Kc(crop, stage)     # Kc from FAO-56
   ```
3. **Pump:** if pump is ON, add `flow_lpm × efficiency / field_area` to moisture.
4. **Auto-irrigation controller:** if `moisture < low_threshold` → pump ON; if `> high_threshold` → pump OFF. This normal logic is what sensor spoofing and config tampering fool.
5. **Crop health (0–100):** goes down when moisture stays outside the crop's ideal band, recovers slowly inside it.
6. Publish the "true" state to the devices and write a row to the database.

`farm_simulator/crops.py` holds one dictionary per crop:
```python
CROPS = {
  "tomato": {"stages": {"initial": 25, "development": 30, "flowering": 40, "late": 25},   # days
             "kc":     {"initial": 0.6, "development": 1.15, "flowering": 1.15, "late": 0.8},
             "moisture_band": (60, 80), "ky": 1.05,
             "expected_yield_t_per_ha": 25, "price_rs_per_kg": 20},
  "rice":   {...},
  "wheat":  {...},
}
```
Fill Kc and Ky from FAO-56 and FAO-33 (see Datasets in the README). This is Gowtham's main module.

### 2.3 Database (SQLite to start)
```
telemetry(ts, device_id, topic, payload_json)
farm_state(ts, crop, stage, moisture, crop_health, pump_state)
events(ts, round, source, type, detail_json)        # attacks, alerts, responses
honeypot_log(ts, honeypot_id, src_ip, topic, request, response, latency_ms)
results(round, metric, value)
```

**Done when:** the farm runs for one simulated day without attacks, moisture goes up and down sensibly, the pump cycles, and crop health stays high. **Save this run.** It is your baseline normal data.

---

## Phase 3: LLM Honeypots (Weeks 5–6)

### 3.1 How a honeypot works
```
attacker request ──► protocol layer (template) ──► cache? ──yes──► reply
                                                     │ no
                                                     ▼
                                       LLM prompt (persona + state) ──► validate JSON ──► reply
                                                     │
                                                     ▼
                                               log everything
```

### 3.2 Persona file (`honeypots/templates/fake_pump.yaml`)
```yaml
device_id: P-07
type: irrigation_pump
ip: 172.30.0.31
topics: [farm/zone2/P-07/telemetry, farm/zone2/P-07/status, farm/zone2/P-07/cmd]
firmware: v2.3.1
schema:            # the exact JSON keys a real pump returns
  status: [pump_id, state, flow_rate, last_maintenance, firmware, uptime_h]
publish_interval_s: 10
```
The **schema is fixed** and the **values come from the LLM**. This keeps replies structurally identical to the real pump, which is the most important property for believability.

### 3.3 Prompt (`honeypots/prompts/pump_system.txt`)
```
You are the firmware of an agricultural irrigation pump (ID {device_id}, firmware {firmware}).
Reply ONLY with a JSON object using exactly these keys: {schema_keys}.
Current internal state: {state_json}.
Keep values physically realistic for a 2 HP farm pump (flow 8–15 L/min).
Stay consistent with your previous replies: {recent_history}.
Never mention being a simulation, AI, or honeypot.
```

### 3.4 Engineering details that matter
- **Consistency:** keep a small state object per honeypot (state, uptime, last values) and pass it into each prompt. The attacker must not see the pump "forget" it was switched ON.
- **Latency:** LLM replies take 0.5–3 s; real devices answer in milliseconds. Pre-generate telemetry in the background, cache status replies, and only call the LLM for unusual requests.
- **Validation:** parse the LLM output as JSON and check the keys. If it fails, fall back to a template reply. Never send raw LLM text.
- **Commands:** accept ON/OFF, update the fake state, reply "OK". Nothing real changes; that is the point.
- **Logging:** every interaction goes to `honeypot_log` and is published on `hh/events` so Blue sees it immediately.
- **Round control:** honeypot containers start only when `ROUND_MODE >= 2` (use a Compose `profile: [honeypots]`).

### 3.5 LLM wrapper (`common/llm.py`)
One function `ask(prompt, system, json_mode=True)` that switches on `LLM_PROVIDER` (Ollama / Gemini / Groq). Every module (honeypot, agents, narrator) goes through it, so you can swap models in one place and count tokens and latency.

**Done when:** querying the fake pump's status topic returns believable JSON in under 1 s (cached) and every query shows up in `honeypot_log`.

### 3.6 Believability test
Mix 10 real and 10 honeypot replies, show them to classmates and ask "real or fake?". About 50% accuracy means the honeypot is convincing. Put this number in the report.

---

## Phase 4: Red Agent (Weeks 7–8)

### 4.1 Design principle
The Red Agent is an **LLM decision-maker on top of a fixed menu of attack modules**. The LLM never writes or edits code. It only picks the next action name from a list and gives a short reason.

```
agents/red_agent/
├── agent.py          # observe → decide (LLM) → execute → record loop
├── menu.py           # registry: action name → module function + description
├── safety.py         # target allow-list + rate limits (checked before EVERY action)
└── attacks/          # one module per scenario from the README table
```

### 4.2 Safety guard (`safety.py`), built first
- **Allow-list:** a target is valid only if its IP is inside `172.30.0.0/24` and its topic starts with `farm/`. Anything else raises an error and stops the agent.
- **Kill switch:** the agent stops when a `hh/events` message `{"type": "round_end"}` arrives, or after a maximum number of steps.
- **Rate cap:** even the flood scenario has a hard upper message rate and duration, so your laptop stays usable.
- The Red container is attached to `farm_net` only, and `farm_net` has no internet access.

### 4.3 The six attack modules
Implement each as a function `run(target, params) -> result_dict`, in this order of difficulty. These are standard lab exercises against **your own** Mosquitto broker and simulated devices.

| Module | What it does in the lab | What it should record |
|---|---|---|
| `scan` | Lists reachable lab hosts/ports and the topics visible on the broker | Devices found (real + honeypots) |
| `spoof_sensor` | Publishes false moisture readings on a sensor's telemetry topic | Topic, fake values, duration |
| `pump_takeover` | Sends ON/OFF on the pump's command topic | Commands sent, device response |
| `replay` | Re-publishes previously recorded telemetry | Messages replayed, original timestamps |
| `flood` | Publishes a high volume of messages to the broker (capped) | Rate, duration, broker response time |
| `config_tamper` | Changes a device's threshold on its config topic | Old vs new threshold |

Each module writes a row to `events` with `source="red"`. This gives you the **ground truth** you need to compute detection accuracy later.

### 4.4 Agent loop (`agent.py`)
```python
while not stopped:
    obs = summarise(knowledge)                 # devices found, past results
    choice = llm.ask(RED_PROMPT.format(menu=menu.describe(), obs=obs), json_mode=True)
    # choice = {"action": "pump_takeover", "target": "172.30.0.22", "reason": "..."}
    safety.check(choice)                       # raises if not allowed
    result = menu.run(choice["action"], choice["target"])
    knowledge.update(result)
    log_event("red", choice, result)
    sleep(step_delay)
```
`RED_PROMPT` tells the LLM its goal (cause maximum crop damage), lists the menu and asks for JSON only. If the JSON is invalid, pick a random valid action, so a broken reply never stalls the demo.

**Done when:** in Round 1 the Red Agent, running alone, finds the pump, takes it over and crop health visibly falls.

---

## Phase 5: Blue Agent (Weeks 9–10)

### 5.1 Layer 1: Detection
**Feature extraction** (`detector.py`): every 10-second window per device/client, compute:
| Feature | Catches |
|---|---|
| messages per second | Flood |
| distinct topics touched per client | Scan |
| publishes to `cmd`/`config` from non-controller clients | Takeover, tampering |
| `seq` going backwards or repeating, old `ts` | Replay |
| moisture jump vs physics limit, disagreement with neighbouring sensor + weather | Spoofing |
| any interaction with a honeypot IP/topic | **Any attacker** (honeypots have no legitimate users) |

**Model:** train scikit-learn `IsolationForest` on the Phase 2 baseline (normal traffic only):
```python
from sklearn.ensemble import IsolationForest
model = IsolationForest(n_estimators=200, contamination=0.01, random_state=42)
model.fit(X_normal)
score = model.decision_function(X_window)      # lower = more anomalous
```
**Rules** run beside the model for clear cases (e.g. "any honeypot contact = HIGH alert"). Model + rules together give better accuracy and explainability than either alone.

### 5.2 Layer 2: Reasoning (LLM)
For each alert, build a compact context (alert features, recent events, honeypot log lines, farm state) and ask the LLM to pick **one** response from a fixed list, returning JSON:
```json
{"verdict": "attack", "attack_type": "pump_takeover", "confidence": 0.86,
 "action": "block_client", "target": "red-agent-01",
 "explanation": "Unknown client sent OFF to pump P-02 during flowering ..."}
```
Same principle as Red: the LLM **chooses**, it does not execute arbitrary actions.

### 5.3 Response actions (`responder.py`)
| Action | How it's implemented |
|---|---|
| `alert` | Write to `events`, show on the dashboard |
| `block_client` | Update the Mosquitto ACL/password file to revoke that client, reload the broker |
| `isolate_device` | `docker network disconnect farm_net <container>` via the Docker SDK |
| `restore_safe_state` | Publish the correct pump command / restore the original thresholds |
| `raise_sensor_trust` | Ignore a spoofed sensor; the controller uses neighbouring sensor + weather instead |

The Blue container needs the Docker socket for isolation. Mount it **only** into Blue, and say so in the report as a known lab shortcut.

### 5.4 Layer 3: Learning from honeypots
- Every honeypot interaction gives you a **labelled attacker example** for free (nobody legitimate talks to a honeypot).
- After each round, add those windows as "attack" samples and store the attacker's fingerprint (client ID pattern, topic order, timing) in a `known_patterns` table.
- At the start of the next round, the rules layer checks new clients against `known_patterns` first. This is what makes MTTD drop round after round, which is your key result graph.

**Done when:** in Round 3 Blue detects all six scenarios, responds within seconds and crop health stays high.

---

## Phase 6: Crop Impact Engine (Weeks 11–12)

`crop_impact/impact_engine.py` reads `farm_state` and returns losses per round.

1. **Water-stress yield loss (FAO-33):**
   ```
   1 − Ya/Ym = Ky × (1 − ETa/ETm)
   ```
   ETa = actual water the crop used (limited by soil moisture), ETm = what it needed. Do the calculation per stage; flowering stages hurt most.
2. **Simple rule version** (for the demo, matches the README): pump OFF > 4 h in flowering → 5% per extra hour, max 40%.
3. **Money:** `loss_rs = yield_loss × expected_yield × area × price` (price from Agmarknet sample data).
4. **Flooding** (pump stuck ON): penalty when moisture stays above saturation, i.e. root damage.

Output per round: `{yield_loss_pct, money_loss_rs, hours_stressed, worst_event}` → `results` table.

**Done when:** the Round 1 run gives a clear ₹ loss, and Rounds 2 and 3 give smaller numbers.

---

## Phase 7: Dashboard + GenAI Narrator (Weeks 11–12)

### 7.1 Streamlit dashboard (`dashboard/app.py`)
| Panel | Content | Source |
|---|---|---|
| Network map | Nodes (devices green, honeypots gold, attacker red), edges light up on traffic | `events`, `honeypot_log` |
| Farm status | Moisture, pump state, crop health gauges | `farm_state` |
| Battle timeline | Red actions vs Blue responses, colour-coded | `events` |
| Scores | Detection rate, MTTD, MTTR, engagement time, ₹ loss | `results` |
| Narrator feed | Live commentary | narrator |
| Round controls | Start / stop round, choose mode 1/2/3 | publishes on `hh/events` |

Use `st.rerun()` with a 1–2 s refresh, `plotly` for charts and `pyvis`/`streamlit-agraph` for the network map.

### 7.2 Narrator (`dashboard/narrator.py`)
- Every ~20 s, batch new events and ask the LLM for 1–2 plain-language sentences for a farmer or a judge (no jargon).
- At round end, generate a **threat report**: summary, timeline, attacker behaviour, what the honeypots revealed, crop and ₹ impact, recommendations.
- `reports/report_generator.py` turns the Markdown into a PDF with WeasyPrint or ReportLab.

**Done when:** a full round can be watched and understood from the dashboard alone.

---

## Phase 8: Experiments, Testing, Results (Week 13)

### 8.1 Experiment protocol
- Run **each round 5 times** with different random seeds (the LLM choices vary), and report mean ± std.
- Use the same crop, stage, weather data and simulated duration for all rounds. Only the defences change.
- Record: attacks attempted/succeeded, detection rate, false positives (from a no-attack run), MTTD, MTTR, honeypot engagement time, believability %, yield and ₹ loss.

### 8.2 External validation
Train/test the Phase 5 detector on **Edge-IIoTset** and **MQTTset** (see README → Datasets) and report precision, recall and F1. This shows the detector isn't only tuned to your own lab.

### 8.3 Tests (`tests/`)
| Test | Checks |
|---|---|
| `test_simulator.py` | Moisture stays in 0–100, pump logic flips at the thresholds |
| `test_impact.py` | Known downtime → expected loss % (e.g. 6 h → 10%) |
| `test_honeypot.py` | Replies always match the schema; LLM failure → template fallback |
| `test_safety.py` | Red Agent rejects any target outside the lab subnet |
| `test_detector.py` | Replayed `seq` and floods are flagged |

### 8.4 Graphs for the report
1. Crop health over time, Rounds 1 vs 2 vs 3 (one line chart)
2. ₹ loss per round (bar chart)
3. MTTD across successive rounds (shows Blue learning)
4. Share of attacker actions on honeypots vs real devices (pie or bar)
5. Detection confusion matrix

Fill in the "Expected Results" table in the README with these numbers.

---

## Phase 9: Report, PPT, Demo (Week 14)

- **Demo script:** follow the 5-minute plan in the README. Pre-run each round once to warm the LLM cache.
- **Backup:** record a screen video of a full successful run, in case Wi-Fi or the LLM fails on demo day. Use Ollama locally for the demo so there's no network dependency.
- **One-command start:** `make demo` (or `./run_demo.sh`) runs `docker compose --profile honeypots up -d`, waits for health checks and opens the dashboard.
- Update `HoneyHarvest.pptx` with real results and graphs.

---

## ⚠️ Common Pitfalls
| Problem | Fix |
|---|---|
| Local LLM too slow on 8 GB RAM | Use a smaller model (e.g. `llama3.2:3b`, `phi3`) or Groq's free tier; cache honeypot replies |
| LLM returns invalid JSON | JSON mode + schema check + template fallback, everywhere |
| Isolation Forest flags everything | Train on more normal data; tune `contamination`; combine with rules |
| Honeypot easy to spot by timing | Pre-generate telemetry, add realistic jitter to real devices too |
| Demo breaks live | Fixed random seed for the demo run, video backup, local LLM |
| Containers can reach the internet | Check that `farm_net` has `internal: true`; test with `ping 8.8.8.8` from a device container (it must fail) |

---

## 👥 Who Builds What
| Phase | Kishore | Gowtham |
|---|---|---|
| 0–1 | Docker, networks, Mosquitto, ACLs | Topic and JSON schema design |
| 2 | Device containers | Farm simulator, crop models (FAO data) |
| 3 | Honeypot engine, caching, logging | Persona files, prompts, believability test |
| 4 | Red Agent, safety guard, attack modules | Red prompt, testing |
| 5 | Detector, responder | Blue prompt, labelling, evaluation |
| 6–7 | Dashboard | Crop Impact Engine, narrator prompts |
| 8–9 | Automation, demo script | Experiments, graphs, report, PPT |
