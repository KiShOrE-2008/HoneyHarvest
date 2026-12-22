import os
import time
import uuid

import pytest

from common.mqtt_client import FarmClient

# These tests need the broker and run inside Docker:
#   docker compose --profile test run --rm tester
# On the host they are skipped (not collected).
if os.getenv("HH_INTEGRATION") != "1":
    collect_ignore_glob = ["test_*.py"]


def password(user: str) -> str:
    return os.environ[f"MQTT_PW_{user.upper()}"]


@pytest.fixture
def connect():
    """connect(user, password=None) -> connected FarmClient; all closed after the test."""
    clients = []

    def _connect(user, pw=None, wait=True):
        c = FarmClient(f"{user}-{uuid.uuid4().hex[:6]}", user=user,
                       password=password(user) if pw is None else pw)
        clients.append(c)
        if wait:
            assert c.wait_connected(10), f"{user} could not connect (rc={c.last_connect_rc})"
        return c

    yield _connect
    for c in clients:
        c.close()


@pytest.fixture
def inbox():
    """Collects (topic, message) pairs from a subscription."""
    class Inbox(list):
        def handler(self, topic, msg):
            self.append((topic, msg))

        def wait(self, n=1, timeout=3.0):
            end = time.time() + timeout
            while len(self) < n and time.time() < end:
                time.sleep(0.05)
            return len(self) >= n
    return Inbox
