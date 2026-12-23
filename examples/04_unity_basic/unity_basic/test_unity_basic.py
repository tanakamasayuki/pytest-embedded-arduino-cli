def test_unity_basic_executes(dut):
    dut.expect_exact("READY")
    dut.write("\n")
    dut.expect_unity_test_output(timeout=60)
