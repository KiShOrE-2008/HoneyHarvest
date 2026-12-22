# IP Plan

Every container gets a fixed address so logs, the network map and Blue Agent rules stay readable.

## Networks
| Network | Subnet | Internet? | Purpose |
|---|---|---|---|
| `farm_net` | `172.30.0.0/24` | **No** (`internal: true`) | The farm LAN where the battle happens |
| `mgmt_net` | `172.31.0.0/24` | **No** (`internal: true`) | Monitoring/control plane (Blue Agent, simulator, dashboard backend). The Red Agent is never on it |

A separate, non-internal network will be added later **only** for the dashboard's browser port (bound to `127.0.0.1`) and, if a cloud LLM is used, for the LLM gateway.

## farm_net (172.30.0.0/24)
| Range | Role | Assigned |
|---|---|---|
| `.10` | MQTT broker | `broker` |
| `.21–.29` | Real devices | `.21` soil_01 · `.22` pump_01 · `.23` weather_01 · `.24` greenhouse_01 |
| `.31–.39` | Honeypots | `.31` fake pump P-07 · `.32` fake greenhouse G-09 |
| `.40–.49` | Farm simulator / controller | `.40` farm_simulator |
| `.50–.59` | Agents | `.50` red_agent · `.55` blue_agent |
| `.90–.99` | Test containers | `.90` tester |

## mgmt_net (172.31.0.0/24)
| Address | Role |
|---|---|
| `.10` | broker |
| `.40` | farm_simulator |
| `.55` | blue_agent |
| `.60` | dashboard |
| `.70` | LLM (Ollama) |
| `.90` | tester |
