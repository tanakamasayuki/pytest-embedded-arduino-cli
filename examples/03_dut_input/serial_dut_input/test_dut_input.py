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


def test_dut_input_round_trip(dut):
    payload = "hello from pytest"

    wait_ready(dut)
    dut.write(f"{payload}\n")
    dut.expect_exact(f"RECEIVED {payload}")
    dut.expect_exact("OK")
