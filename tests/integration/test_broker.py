"""Phase 1 checks (task 1.9): authentication and ACL rules on the real broker."""
import time
import uuid

from common.mqtt_client import FarmClient

SETTLE = 0.5      # time for a subscription to become active
QUIET = 1.5       # how long to wait to be sure a message is NOT delivered


def test_valid_login(connect):
    assert connect("observer").connected


def test_wrong_password_rejected(connect):
    c = connect("observer", pw="definitely-wrong", wait=False)
    assert not c.wait_connected(3)
    assert c.last_connect_rc is not None and c.last_connect_rc.is_failure


def test_anonymous_rejected():
    c = FarmClient(f"anon-{uuid.uuid4().hex[:6]}", user="", password="")
    try:
        assert not c.wait_connected(3)
        assert c.last_connect_rc is not None and c.last_connect_rc.is_failure
    finally:
        c.close()


def test_device_can_publish_own_telemetry(connect, inbox):
    box = inbox()
    obs = connect("observer")
    obs.subscribe("farm/#", box.handler)
    time.sleep(SETTLE)

    connect("soil_01").publish("farm/zone1/soil_01/telemetry", {"moisture_pct": 62.0})
    assert box.wait(1), "observer did not receive soil_01 telemetry"
    topic, msg = box[0]
    assert topic == "farm/zone1/soil_01/telemetry"
    assert msg["moisture_pct"] == 62.0 and msg["device_id"].startswith("soil_01") and msg["seq"] == 1


def test_device_cannot_command_another_device(connect, inbox):
    box = inbox()
    obs = connect("observer")
    obs.subscribe("farm/#", box.handler)
    time.sleep(SETTLE)

    # soil_01 tries to switch the pump: the broker must drop it
    connect("soil_01").publish("farm/zone1/pump_01/cmd", {"action": "OFF"})
    time.sleep(QUIET)
    assert box == [], "soil_01 was able to publish to pump_01/cmd"


def test_device_cannot_publish_as_another_device(connect, inbox):
    box = inbox()
    obs = connect("observer")
    obs.subscribe("farm/#", box.handler)
    time.sleep(SETTLE)

    connect("soil_01").publish("farm/zone1/pump_01/telemetry", {"state": "ON"})
    time.sleep(QUIET)
    assert box == [], "soil_01 was able to fake pump_01 telemetry"


def test_controller_can_command_pump(connect, inbox):
    box = inbox()
    pump = connect("pump_01")
    pump.subscribe("farm/zone1/pump_01/cmd", box.handler)
    time.sleep(SETTLE)

    connect("controller").publish("farm/zone1/pump_01/cmd", {"action": "ON"})
    assert box.wait(1), "pump_01 did not receive the controller's command"
    assert box[0][1]["action"] == "ON"


def test_device_cannot_read_other_devices_commands(connect, inbox):
    box = inbox()
    soil = connect("soil_01")
    soil.subscribe("farm/zone1/pump_01/cmd", box.handler)
    time.sleep(SETTLE)

    connect("controller").publish("farm/zone1/pump_01/cmd", {"action": "ON"})
    time.sleep(QUIET)
    assert box == [], "soil_01 could read pump_01's commands"


def test_observer_is_read_only(connect, inbox):
    box = inbox()
    pump = connect("pump_01")
    pump.subscribe("farm/zone1/pump_01/cmd", box.handler)
    time.sleep(SETTLE)

    connect("observer").publish("farm/zone1/pump_01/cmd", {"action": "OFF"})
    time.sleep(QUIET)
    assert box == [], "observer was able to send a command"
