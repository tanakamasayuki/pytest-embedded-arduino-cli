import pexpect
import pytest


def wait_ready(device, answer, attempts=40, interval=0.5):
    """Ask until the device answers: what is sent while it is still starting can be lost."""
    for _ in range(attempts):
        device.write("ready?\n")
        try:
            device.expect_exact(answer, timeout=interval)
            return
        except pexpect.TIMEOUT:
            continue
    pytest.fail(f"no {answer} within {attempts * interval:g} seconds")


def test_peer_host_smoke_starts_primary_and_peer(dut, peers):
    wait_ready(dut, "PEER_HOST_MAIN_READY")
    wait_ready(peers["echo"], "PEER_HOST_ECHO_READY")
