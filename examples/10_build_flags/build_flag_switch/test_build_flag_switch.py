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


def test_build_flags_are_applied(dut):
    wait_ready(dut)
    dut.write("flags?\n")
    dut.expect_exact("PYTEST_BUILD enabled")
    dut.expect_exact("TEST_HOOKS enabled")
    dut.expect_exact("DISABLED_FLAG disabled")
