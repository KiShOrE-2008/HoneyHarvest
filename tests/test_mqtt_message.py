from common.mqtt_client import build_message


def test_common_fields_added():
    msg = build_message({"moisture_pct": 61.5}, "soil_01", 7, ts=1000.0)
    assert msg == {"moisture_pct": 61.5, "ts": 1000.0, "seq": 7, "device_id": "soil_01"}


def test_common_fields_cannot_be_spoofed_by_payload():
    msg = build_message({"seq": 999, "device_id": "pump_01"}, "soil_01", 3, ts=1.0)
    assert msg["seq"] == 3
    assert msg["device_id"] == "soil_01"


def test_original_payload_not_modified():
    payload = {"state": "ON"}
    build_message(payload, "pump_01", 1)
    assert payload == {"state": "ON"}
