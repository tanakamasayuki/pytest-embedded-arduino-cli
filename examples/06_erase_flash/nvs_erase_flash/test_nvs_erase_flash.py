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


def test_nvs_erase_flash_counter_resets(dut):
    wait_ready(dut)
    dut.write("count\n")
    match = dut.expect(re.compile(rb"RUN_COUNT (\d+)\r?\n"))
    assert int(match.group(1)) == 1
