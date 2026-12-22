"""Shared MQTT client for every HoneyHarvest service.

- Connects in the background and reconnects automatically.
- Re-subscribes after every reconnect.
- Adds the common fields `ts`, `seq` and `device_id` to every message.
- Sends and receives JSON.
"""
import json
import logging
import os
import threading
import time
from typing import Callable

import paho.mqtt.client as mqtt

log = logging.getLogger(__name__)

Handler = Callable[[str, dict], None]


def build_message(payload: dict, device_id: str, seq: int, ts: float | None = None) -> dict:
    """Return a copy of payload with the common fields added (they win over payload keys)."""
    return {**payload, "ts": time.time() if ts is None else ts, "seq": seq, "device_id": device_id}


class FarmClient:
    def __init__(self, client_id: str, user: str | None = None, password: str | None = None,
                 host: str | None = None, port: int | None = None):
        self.client_id = client_id
        self.seq = 0
        self._seq_lock = threading.Lock()
        self._subs: dict[str, tuple[int, Handler]] = {}
        self._connected = threading.Event()
        self.last_connect_rc = None

        self._c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
        user = user if user is not None else os.getenv("MQTT_USER")
        password = password if password is not None else os.getenv("MQTT_PASS")
        if user:
            self._c.username_pw_set(user, password)
        self._c.on_connect = self._on_connect
        self._c.on_disconnect = self._on_disconnect
        self._c.reconnect_delay_set(min_delay=1, max_delay=10)

        self._host = host or os.getenv("MQTT_HOST", "broker")
        self._port = port or int(os.getenv("MQTT_PORT", "1883"))
        self._c.connect_async(self._host, self._port, keepalive=30)
        self._c.loop_start()

    # ---- connection -------------------------------------------------
    def _on_connect(self, client, userdata, flags, reason_code, properties):
        self.last_connect_rc = reason_code
        if reason_code.is_failure:
            log.warning("%s: connect refused: %s", self.client_id, reason_code)
            return
        log.info("%s: connected to %s:%s", self.client_id, self._host, self._port)
        for topic, (qos, _) in self._subs.items():
            client.subscribe(topic, qos)
        self._connected.set()

    def _on_disconnect(self, client, userdata, flags, reason_code, properties):
        self._connected.clear()
        if reason_code != 0:
            log.warning("%s: disconnected: %s", self.client_id, reason_code)

    def wait_connected(self, timeout: float = 10) -> bool:
        return self._connected.wait(timeout)

    @property
    def connected(self) -> bool:
        return self._connected.is_set()

    def close(self) -> None:
        self._c.disconnect()
        self._c.loop_stop()

    # ---- publish / subscribe ----------------------------------------
    def publish(self, topic: str, payload: dict, qos: int = 1, retain: bool = False) -> dict:
        with self._seq_lock:
            self.seq += 1
            msg = build_message(payload, self.client_id, self.seq)
        info = self._c.publish(topic, json.dumps(msg), qos=qos, retain=retain)
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            log.warning("%s: publish to %s failed rc=%s", self.client_id, topic, info.rc)
        return msg

    def subscribe(self, topic: str, handler: Handler, qos: int = 1) -> None:
        self._subs[topic] = (qos, handler)

        def _cb(client, userdata, m):
            try:
                data = json.loads(m.payload)
            except (ValueError, UnicodeDecodeError):
                log.warning("%s: non-JSON message on %s ignored", self.client_id, m.topic)
                return
            if not isinstance(data, dict):
                data = {"value": data}
            try:
                handler(m.topic, data)
            except Exception:  # a bad handler must not kill the network thread
                log.exception("%s: handler for %s failed", self.client_id, m.topic)

        self._c.message_callback_add(topic, _cb)
        if self.connected:
            self._c.subscribe(topic, qos)
