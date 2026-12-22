# 🍯 HoneyHarvest
### An AI-vs-AI Cyber Battlefield with LLM-Powered Honeypots for Smart Farm Security

**Subject:** Generative AI
**Team:**
- **Kishore K V**: Networking, Cybersecurity, DevOps, Web Development
- **Gowtham**: Agriculture Domain, AI Prompting, Testing & Documentation

**Institution:** Chennai Institute of Technology

---

## 📑 Table of Contents
1. [Overview](#-overview)
2. [Problem Statement](#-problem-statement)
3. [Proposed Solution](#-proposed-solution)
4. [Objectives](#-objectives)
5. [System Architecture](#-system-architecture)
6. [Modules](#-modules)
7. [Attack Scenarios](#-attack-scenarios)
8. [How the AI Battle Works](#-how-the-ai-battle-works)
9. [Tech Stack](#-tech-stack)
10. [Datasets](#-datasets)
11. [Project Folder Structure](#-project-folder-structure)
12. [Team Roles](#-team-roles)
13. [Development Levels](#-development-levels)
14. [Timeline](#-timeline)
15. [Evaluation Metrics](#-evaluation-metrics)
16. [Demo Plan](#-demo-plan)
17. [Safety & Ethics](#-safety--ethics)
18. [Hardware & Cost](#-hardware--cost)
19. [Future Scope](#-future-scope)
20. [References](#-references)

---

## 🌾 Overview
HoneyHarvest is a **fully software-based cyber range** that simulates a smart-farm network. Inside this virtual farm:

- 🔴 A **Red AI agent** attacks farm devices.
- 🍯 **LLM-powered honeypots** pretend to be real farm devices and deceive the attacker.
- 🔵 A **Blue AI agent** detects and blocks attacks, learning from honeypot intelligence.
- 🌱 A **Crop Impact Engine** shows how each attack affects crop yield and farmer income.
- 🤖 A **GenAI Narrator** explains the battle live and generates threat reports.

The project combines **Generative AI, cybersecurity, networking and agriculture** into one platform.

> 📘 Step-by-step build guide: see [IMPLEMENTATION.md](IMPLEMENTATION.md).
> 📋 Phase-by-phase task plan and status: see [PROJECT_PLAN.md](PROJECT_PLAN.md).

---

## ❗ Problem Statement
Smart farms increasingly depend on connected IoT devices such as soil sensors, irrigation pumps and greenhouse controllers. These devices often have weak security, and a single cyberattack (fake sensor data, pump takeover, or network disruption) can cause direct crop loss and threaten food security.

Current gaps:
- Security tools are **not designed for agricultural networks**.
- Few systems use **deception** to study attacker behaviour.
- Threats are rarely explained in **simple language** or linked to **real crop impact**.
- There is **no safe, low-cost environment** for students and researchers to study these attacks.

---

## 💡 Proposed Solution
HoneyHarvest builds a virtual smart farm using **Docker and MQTT**, where:

1. **Real (simulated) devices** run normal farm operations.
2. **Honeypot devices** powered by an LLM look and respond like real devices.
3. A **Red Agent** chooses and launches scripted attacks.
4. The **Blue Agent** combines anomaly detection with LLM reasoning to detect and respond to attacks.
5. **Honeypot logs** feed into the Blue Agent so it improves every round.
6. The **Crop Impact Engine** converts attacks into estimated yield and money lost.
7. A **dashboard** shows the battle live, with GenAI commentary and auto-generated reports.

---

## 🎯 Objectives
- Simulate a realistic smart-farm IoT network using free, open-source tools.
- Design LLM-powered honeypots that convincingly imitate farm devices.
- Build AI agents that attack and defend autonomously.
- Measure how deception (honeypots) improves defence.
- Translate cyberattacks into real agricultural and economic impact.
- Use GenAI to make security events understandable to non-experts.

---

## 🏗️ System Architecture

```
                 ┌─────────────────────────────────────────┐
                 │      Simulated Smart Farm Network        │
                 │         (Docker + MQTT Broker)           │
                 │                                          │
                 │   Real Devices          🍯 Honeypots     │
  🔴 Red AI ───► │   • Soil Sensor         • Fake Pump      │
  (Attacker)     │   • Irrigation Pump     • Fake Greenhouse│
                 │   • Weather Station       (LLM replies)  │
                 │   • Greenhouse Ctrl                      │
                 └───────────────┬─────────────────────────┘
                                 │ traffic + logs
                                 ▼
                 ┌─────────────────────────────────────────┐
                 │          🔵 Blue AI (Defender)           │
                 │  • Anomaly detection (Isolation Forest)  │
                 │  • LLM reasoning & decision making       │
                 │  • Learns from honeypot intelligence     │
                 │  • Isolates / blocks attackers           │
                 └───────────────┬─────────────────────────┘
                                 │
                 ┌───────────────┴─────────────────────────┐
                 ▼                                         ▼
      🌱 Crop Impact Engine                    📊 Dashboard + 🤖 GenAI Narrator
      • Yield loss estimation                  • Live battle map & timeline
      • Financial loss (₹)                     • Scores & comparison graphs
                                               • Auto threat reports
```

### Data Flow
1. Farm devices publish sensor data to the MQTT broker.
2. The Farm Simulator updates crop health based on device states.
3. The Red Agent scans the network and launches attacks.
4. Honeypots respond using the LLM and log every attacker action.
5. The Blue Agent monitors traffic and honeypot logs, then responds.
6. The Crop Impact Engine calculates the damage.
7. The dashboard and narrator display everything in real time.

---

## 🧩 Modules

### 1. Farm Simulator
- Simulates soil moisture, temperature, humidity, pump state and crop health.
- Crop health changes over time based on irrigation and environmental conditions.
- Supports crops like **tomato, rice and wheat** with different water needs.

### 2. Network Range
- Each farm device runs as a **Docker container**.
- Devices communicate through **Mosquitto MQTT** (optionally Modbus via `pymodbus`).
- The network is isolated so nothing leaves the lab.

### 3. LLM Honeypots 🍯
- Fake devices that **look identical to real ones** on the network.
- Protocol structure comes from fixed templates; **content is generated by the LLM** (sensor readings, status messages, config files, error messages).
- Every attacker interaction is logged with a timestamp, command, source and response.

**Example:**
```
Attacker → GET /pump/status
Honeypot (LLM) → {"pump_id": "P-07", "state": "ON", "flow_rate": "12.4 L/min",
                  "last_maintenance": "2026-11-28", "firmware": "v2.3.1"}
```

### 4. Red AI Agent 🔴
- Has a **fixed menu of scripted attacks** (see below).
- The LLM **chooses which attack to run next** based on what it has discovered so far.
- It cannot generate new attack code. This keeps the project safe and controlled.

### 5. Blue AI Agent 🔵
- **Layer 1, Detection:** Isolation Forest anomaly detection plus rule-based checks.
- **Layer 2, Reasoning:** the LLM analyses alerts and decides on an action (alert, isolate the device, block the source, restore the safe state).
- **Layer 3, Learning:** uses honeypot logs to recognise attacker patterns faster in future rounds.

### 6. Crop Impact Engine 🌱
- Converts device disruption into agricultural impact.
- Example logic:
```
If pump OFF for > 4 hrs during flowering stage (tomato):
    yield_loss = 5% per additional hour (max 40%)
    money_loss = yield_loss × expected_yield × market_price
```
- Market prices can use sample values based on Agmarknet data.

### 7. Dashboard & GenAI Narrator 📊🤖
- Built with **Streamlit**.
- Shows the network map, attack timeline, device status, crop health and scores.
- The narrator explains events live, for example:
  > *"At 10:42, the attacker scanned the network and found what it thought was the main irrigation pump. It was a honeypot. The attacker spent 6 minutes trying to take it over, while the Blue Agent studied its behaviour and blocked it from the real pump."*
- Generates a **post-battle threat report** (Markdown or PDF).

---

## 💥 Attack Scenarios
All attacks are **scripted** and run **only inside the isolated lab**.

| # | Attack | Description | Farm Impact |
|---|---|---|---|
| 1 | **Network Scan** | Discover devices and open ports | Reconnaissance only |
| 2 | **Sensor Spoofing** | Send fake soil moisture values | Wrong irrigation decisions |
| 3 | **Pump Takeover** | Send unauthorised ON/OFF commands | Drought or flooding |
| 4 | **Replay Attack** | Resend old captured messages | Outdated system state |
| 5 | **MQTT Flood (DoS)** | Overload the broker with messages | Devices stop responding |
| 6 | **Config Tampering** | Change device thresholds | Long-term crop damage |

---

## ⚔️ How the AI Battle Works

### Round Structure
| Round | Setup | Purpose |
|---|---|---|
| **Round 1** | No defences | Baseline: show full attack damage |
| **Round 2** | Honeypots ON | Show deception wasting attacker effort |
| **Round 3** | Honeypots + Blue AI | Show full defence and crop protection |

### Agent Loop
```
Red Agent:  Observe → Choose attack (LLM) → Execute script → Observe result
Blue Agent: Monitor → Detect anomaly → Reason (LLM) → Respond → Learn
```

---

## 🛠️ Tech Stack
All tools are **free and open source**, or have a free tier.

| Component | Technology |
|---|---|
| Containerisation | Docker, Docker Compose |
| Network Simulation | Docker networks (optional: Mininet) |
| IoT Protocols | Mosquitto (MQTT), pymodbus |
| Programming | Python 3.11+ |
| LLM | Ollama (Llama 3 / Mistral) or Gemini / Groq free tier |
| Agent Framework | LangGraph or CrewAI |
| Anomaly Detection | Scikit-learn (Isolation Forest) |
| Network Monitoring | Zeek / Suricata (optional) |
| Database | SQLite or PostgreSQL |
| Dashboard | Streamlit |
| Reports | Markdown → PDF (ReportLab / WeasyPrint) |
| Version Control | Git + GitHub |

---

## 🗂️ Datasets
All datasets below are **free** for academic use.

### 1. IoT / MQTT Attack Datasets (Blue Agent)
| Dataset | Why It Fits | Where |
|---|---|---|
| **Edge-IIoTset** (Ferrag et al., 2022) | **Best fit.** Testbed includes soil moisture and water level sensors over MQTT and Modbus; 14 attacks (scanning, DoS, MITM, injection) | Kaggle / IEEE DataPort |
| **MQTTset** (Vaccari et al., 2020) | Pure MQTT sensor traffic with flood, DoS, SlowITe, malformed-packet and brute-force attacks; matches the MQTT Flood scenario | Kaggle |
| **MQTT-IoT-IDS2020** | MQTT traffic with scans and brute force; good for the Network Scan scenario | IEEE DataPort |
| **TON_IoT** (UNSW Canberra) | Weather and Modbus device telemetry plus network traffic; scanning, DoS, injection, MITM | UNSW research site |
| **CICIoT2023** (CIC, UNB) | Large, modern dataset with 33 attacks including recon and spoofing | UNB CIC datasets page |

### 2. Agriculture Data (Farm Simulator + Crop Impact Engine)
| Need | Source |
|---|---|
| Crop water needs per growth stage (tomato, rice, wheat) | **FAO Irrigation & Drainage Paper 56**: crop coefficients (Kc) per stage |
| Converting water stress into yield loss | **FAO Paper 33**: yield response factor (Ky), `1 − Ya/Ym = Ky × (1 − ETa/ETm)` |
| Indian crop production statistics | **data.gov.in** (district-wise crop production), **ICRISAT District Level Database** |
| Soil, temperature and humidity ranges per crop | Kaggle **Crop Recommendation Dataset** (N, P, K, temperature, humidity, pH, rainfall) |
| Real weather data for the weather station | **NASA POWER API** / **Open-Meteo** (free, no API key) |

### 3. Market Prices (Financial Loss in ₹)
- **Agmarknet** (agmarknet.gov.in): daily mandi prices for tomato, rice and wheat.
- **data.gov.in**: Agmarknet prices through an API, easier to script.

### 4. Self-Generated Data (Core Dataset)
Isolation Forest is unsupervised, so it learns best from **normal traffic of our own simulator**.
1. Run the farm with no attacks for several hours and record MQTT traffic → **normal training data**.
2. Run each scripted attack and label it → **attack test data**.
3. Validate the detector against **Edge-IIoTset / MQTTset** → external results for the report.
4. Collect **honeypot interaction logs** → an original dataset contributed by this project.

---

## 📁 Project Folder Structure
```
honeyharvest/
├── docker-compose.yml
├── README.md
├── .env.example
│
├── farm_simulator/
│   ├── simulator.py
│   ├── crops.py
│   └── config.yaml
│
├── devices/
│   ├── soil_sensor/
│   ├── irrigation_pump/
│   ├── weather_station/
│   └── greenhouse_controller/
│
├── honeypots/
│   ├── honeypot_engine.py
│   ├── templates/
│   └── prompts/
│
├── agents/
│   ├── red_agent/
│   │   ├── agent.py
│   │   └── attacks/
│   └── blue_agent/
│       ├── agent.py
│       ├── detector.py
│       └── responder.py
│
├── crop_impact/
│   └── impact_engine.py
│
├── dashboard/
│   ├── app.py
│   └── narrator.py
│
├── reports/
│   └── report_generator.py
│
├── data/
│   ├── logs/
│   └── results/
│
└── docs/
    ├── architecture.png
    └── project_report.md
```

---

## 👥 Team Roles

### Kishore K V: Networking, Cybersecurity, DevOps, Web
- Docker network and MQTT setup
- Honeypot engine (protocol emulation and logging)
- Red Agent attack scripts
- Blue Agent detection and response
- Streamlit dashboard
- Deployment and GitHub management

### Gowtham: Agriculture, AI and Documentation
- Farm simulator logic and crop models
- Crop Impact Engine (yield and financial loss)
- Realistic device behaviour and fake data for honeypots
- LLM prompts for honeypots, agents and narrator
- Testing, results analysis and graphs
- Project report and presentation

### Shared
- System design and architecture
- Blue Agent reasoning logic
- Final integration and demo

---

## 🪜 Development Levels

### ✅ Level 1: Must Have
- [ ] 3–4 farm devices in Docker using MQTT
- [ ] Basic farm simulator
- [ ] 1 LLM honeypot (fake irrigation pump)
- [ ] Red Agent with 3 scripted attacks
- [ ] Basic Blue Agent (rules + anomaly detection)

### ⭐ Level 2: Should Have
- [ ] LLM-driven attack and defence decisions
- [ ] Honeypot logs feed the Blue Agent
- [ ] Crop Impact Engine
- [ ] Streamlit dashboard with GenAI narrator

### 🚀 Level 3: Nice to Have
- [ ] Multiple honeypot types
- [ ] Modbus protocol support
- [ ] Auto-generated PDF threat reports
- [ ] Multi-round comparison graphs and statistics

---

## 📅 Timeline (14 Weeks)

| Week | Tasks | Owner |
|---|---|---|
| 1–2 | Literature review, architecture design, Docker + MQTT setup | Both |
| 3–4 | Farm simulator, crop models, device containers | Gowtham / Kishore |
| 5–6 | LLM honeypot engine and prompts | Kishore / Gowtham |
| 7–8 | Red Agent and attack scenarios | Kishore |
| 9–10 | Blue Agent detection, reasoning and learning | Both |
| 11–12 | Crop Impact Engine, dashboard and narrator | Gowtham / Kishore |
| 13 | Testing, experiments, results and graphs | Both |
| 14 | Report, PPT, demo video | Both |

---

## 📈 Evaluation Metrics

| Metric | Description |
|---|---|
| **Detection Accuracy** | % of attacks correctly detected by the Blue Agent |
| **False Positive Rate** | Normal events wrongly flagged as attacks |
| **Mean Time to Detect (MTTD)** | Time from attack start to detection |
| **Mean Time to Respond (MTTR)** | Time from detection to blocking |
| **Honeypot Engagement Time** | Time the attacker wasted on honeypots |
| **Honeypot Believability** | % of attacker actions aimed at honeypots vs real devices |
| **Crop Loss Prevented** | Yield and ₹ saved compared with the no-defence baseline |
| **Narrator Quality** | Human rating of report clarity (1–5 scale) |

### Expected Results Table (Template)
| Round | Attacks Succeeded | Detection Rate | Avg MTTD | Crop Loss (₹) |
|---|---|---|---|---|
| No Defence | – | – | – | – |
| Honeypots Only | – | – | – | – |
| Honeypots + Blue AI | – | – | – | – |

---

## 🎬 Demo Plan (5 Minutes)
1. **Intro (30 sec):** show the virtual farm running normally on the dashboard.
2. **Round 1 (1 min):** the Red AI takes over the pump and crop health drops.
3. **Round 2 (1 min):** the Red AI attacks the fake pump, and the honeypot replies convincingly.
4. **Round 3 (1.5 min):** the Blue AI detects, reasons and isolates the attacker, and the crops are saved.
5. **Report (1 min):** the GenAI narrator generates an incident report, and the comparison graphs are shown.

---

## 🔒 Safety & Ethics
- All attacks run **only inside an isolated Docker network** on our own machines.
- The Red Agent uses **pre-written scripts only**. The LLM chooses among them but cannot create new attack code.
- No real farms, devices, or external networks are targeted.
- Honeypots are **not exposed to the public internet** without college permission.
- The project is for **educational and defensive research purposes only**.

---

## 💻 Hardware & Cost

| Item | Requirement | Cost |
|---|---|---|
| Laptop | 8 GB RAM minimum (16 GB for local LLM) | Already owned |
| Software | All open source | ₹0 |
| LLM | Ollama (local) or Gemini / Groq free tier | ₹0 |
| Hosting | Local machine / college lab | ₹0 |
| **Total** | | **₹0** |

---

## 🔮 Future Scope
- Connect to **real IoT hardware** (ESP32 sensors) for physical demos.
- Add **LoRaWAN and satellite-link** attack simulations.
- Use **reinforcement learning** to train the agents over many rounds.
- Support **multi-farm networks** and cooperative defence.
- Release as an **open-source training platform** for agri-cybersecurity education.
- Publish findings as a **research paper**.

---

## 📚 References
1. Spitzner, L. *Honeypots: Tracking Hackers.* Addison-Wesley.
2. OWASP Top 10 for LLM Applications. https://owasp.org/www-project-top-10-for-large-language-model-applications/
3. Eclipse Mosquitto Documentation. https://mosquitto.org/
4. LangGraph Documentation. https://langchain-ai.github.io/langgraph/
5. Ollama. https://ollama.com/
6. Scikit-learn: Isolation Forest. https://scikit-learn.org/
7. Conpot – ICS/IoT Honeypot. https://github.com/mushorg/conpot
8. MITRE ATT&CK for ICS. https://attack.mitre.org/matrices/ics/
9. Agmarknet – Agricultural Market Prices. https://agmarknet.gov.in/

---

## 📜 License
This project is developed for academic purposes. License: MIT (to be confirmed).

---

> *"Protecting the farms that feed us, one honeypot at a time."* 🌾🍯
