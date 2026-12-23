import os
import re

import pexpect
import pytest


def wait_ready(dut, attempts=40, interval=0.5):
    """Ask until the sketch answers: what is sent while the board is starting is lost."""
    for _ in range(attempts):
        dut.write("?\n")
        try:
            dut.expect_exact("READY", timeout=interval)
            return
        except pexpect.TIMEOUT:
            continue
    pytest.fail(f"device did not become ready within {attempts * interval:g} seconds")


def test_env_define_gets_ip_address(dut):
    wait_ready(dut)
    dut.write("connect\n")
    match = dut.expect(
        [
            re.compile(rb"WIFI_OK ((\d{1,3}\.){3}\d{1,3})\r?\n"),
            re.compile(rb"WIFI_ERROR ([^\r\n]+)\r?\n"),
        ],
        timeout=90,  # longer than all the attempts of the sketch
    )

    if match.re.pattern.startswith(b"WIFI_ERROR"):
        ssid = os.environ.get("TEST_WIFI_SSID", "")
        pytest.fail(f"could not join the access point {ssid!r}: {match.group(1).decode()}")
