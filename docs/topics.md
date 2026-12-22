# MQTT Topics and Message Schema

## Topic layout
```
farm/<zone>/<device_id>/telemetry   device → broker   periodic readings
farm/<zone>/<device_id>/status      device → broker   retained: firmware, uptime, state
farm/<zone>/<device_id>/cmd         controller → device   commands (e.g. pump ON/OFF)
farm/<zone>/<device_id>/config      controller → device   thresholds, report interval
hh/events                           internal              round markers, alerts, responses
```
- `<zone>`: `zone1`, `zone2`, …
- `<device_id>`: the same as the device's MQTT username (e.g. `soil_01`). The broker ACL relies on this.

## Common fields (every message)
| Field | Type | Meaning |
|---|---|---|
| `ts` | float | Unix time the message was sent |
| `seq` | int | Per-sender counter, +1 on every publish. Going backwards or repeating = replay suspicion |
| `device_id` | str | Sender ID |

Added automatically by `common/mqtt_client.py`.

## Payloads
| Device | Topic | Fields |
|---|---|---|
| soil_01 | telemetry | `moisture_pct` (0–100), `soil_temp_c` |
| pump_01 | telemetry | `state` (`ON`/`OFF`), `flow_lpm`, `runtime_min` |
| pump_01 | cmd | `{"action": "ON" \| "OFF"}` |
| weather_01 | telemetry | `air_temp_c`, `humidity_pct`, `rain_mm` |
| greenhouse_01 | telemetry | `vent_state`, `fan_state`, `target_temp_c`, `inside_temp_c` |
| greenhouse_01 | config | `{"target_temp_c": float, "report_interval_s": int}` |
| any | status | `firmware`, `uptime_s`, `state` |

## Broker users and permissions
| User | Can write | Can read |
|---|---|---|
| each device (`soil_01`, `pump_01`, …) | its own `telemetry`, `status` | its own `cmd`, `config` |
| `controller` (farm simulator) | `farm/#`, `hh/events` | `farm/#`, `hh/events` |
| `observer` (Blue Agent, dashboard) | – | `farm/#`, `hh/events`, `$SYS/#` |

Anonymous connections are refused.
