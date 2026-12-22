"""Phase 1 check (task 1.10): containers on farm_net / mgmt_net cannot reach the internet."""
import socket

import pytest

OUTSIDE = [("1.1.1.1", 53), ("8.8.8.8", 53), ("1.1.1.1", 443)]


@pytest.mark.parametrize("host,port", OUTSIDE)
def test_no_route_to_internet(host, port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(3)
    try:
        with pytest.raises(OSError):
            s.connect((host, port))
    finally:
        s.close()


def test_no_public_dns():
    with pytest.raises(OSError):
        socket.getaddrinfo("example.com", 443)


def test_broker_is_reachable():
    # sanity check: the isolation must not cut the lab itself
    with socket.create_connection(("broker", 1883), timeout=3):
        pass
