from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import textwrap
import time

import psutil
import pytest

from pytest_embedded_arduino_cli import upload_process
from pytest_embedded_arduino_cli.upload_process import UploadTimeoutError, _is_discovery, _Member, run_upload

# A venv's python.exe on Windows is a launcher with the real Python as its child.
PYTHON = getattr(sys, "_base_executable", sys.executable) if os.name == "nt" else sys.executable
posix_only = pytest.mark.skipif(os.name == "nt", reason="needs an executable script named arduino-cli")


def _cli(directory: Path, upload: str) -> Path:
    """A fake arduino-cli that starts a discovery, then runs ``upload``."""
    for name in ("fake_discovery.py", "tool.py"):
        (directory / name).write_text("import time\ntime.sleep(60)\n", encoding="utf-8")
    cli = directory / "arduino-cli"
    cli.write_text(
        f"#!{PYTHON}\n"
        + textwrap.dedent(
            f"""
            import os, pathlib, subprocess, sys, time
            here = pathlib.Path({str(directory)!r})
            if sys.argv[1] == "version":
                print("arduino-cli  Version: 9.9.9")
                sys.exit()
            if sys.argv[1] == "compile":  # --show-properties
                sys.exit()
            with open(here / "pids", "a") as pids:
                def start(script):
                    # Like arduino-cli, use a process group of its own.
                    group = dict(preexec_fn=os.setpgrp) if os.name != "nt" else dict()
                    child = subprocess.Popen([sys.executable, str(here / script)], **group)
                    print(child.pid, file=pids, flush=True)
                    return child
                discovery = start("fake_discovery.py")
            """
        )
        + textwrap.indent(textwrap.dedent(upload), "    "),
        encoding="utf-8",
    )
    cli.chmod(0o755)
    return cli


def _run(cli: Path, *, timeout: float | None = 5, stall_timeout: float | None = None, check: bool = True):
    command = [PYTHON, str(cli), "upload"] if os.name == "nt" else [str(cli), "upload"]
    return run_upload(command, cwd=cli.parent, timeout=timeout, stall_timeout=stall_timeout, check=check)


def _started(directory: Path) -> list[int]:
    return [int(pid) for pid in (directory / "pids").read_text().split()]


def _running(pid: int) -> bool:
    try:
        return psutil.Process(pid).status() != psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        return False


def _assert_all_stopped(directory: Path) -> None:
    pids = _started(directory)
    assert pids
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline and any(map(_running, pids)):
        time.sleep(0.05)
    assert [pid for pid in pids if _running(pid)] == []


def test_hang_before_the_tool_is_safe_to_retry(tmp_path: Path) -> None:
    cli = _cli(tmp_path, "time.sleep(60)")

    with pytest.raises(UploadTimeoutError, match="within 5 seconds.*had not started") as info:
        _run(cli)

    if os.name != "nt":
        assert "9.9.9" in str(info.value)
    assert info.value.tool_started is False
    assert info.value.retry_safe is True
    _assert_all_stopped(tmp_path)


def test_hang_with_the_tool_running_is_not_retried(tmp_path: Path) -> None:
    cli = _cli(tmp_path, "start('tool.py')\ntime.sleep(60)")

    with pytest.raises(UploadTimeoutError, match="had started") as info:
        _run(cli)

    assert info.value.tool_started is True
    assert info.value.retry_safe is False
    _assert_all_stopped(tmp_path)


def test_hang_after_the_tool_finished_is_not_retried(tmp_path: Path) -> None:
    cli = _cli(tmp_path, "subprocess.run([sys.executable, '-c', 'import time; time.sleep(0.5)'])\ntime.sleep(60)")

    with pytest.raises(UploadTimeoutError) as info:
        _run(cli)

    assert info.value.tool_started is True
    assert info.value.retry_safe is False


def test_output_alone_prevents_a_retry(tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    cli = _cli(tmp_path, "print('writing', flush=True)\ntime.sleep(60)")

    with pytest.raises(UploadTimeoutError, match="may have run") as info:
        _run(cli)

    assert info.value.retry_safe is False
    assert "writing" in capfd.readouterr().out


def test_a_slow_upload_that_prints_is_not_stalled(tmp_path: Path) -> None:
    cli = _cli(
        tmp_path,
        """
        for _ in range(10):
            print(".", end="", flush=True)
            time.sleep(0.5)
        discovery.kill()
        """,
    )

    assert _run(cli, timeout=None, stall_timeout=3).returncode == 0


def test_stall_is_stopped_whatever_the_total_limit(tmp_path: Path) -> None:
    cli = _cli(tmp_path, "time.sleep(60)")

    with pytest.raises(UploadTimeoutError, match="printed nothing for 2 seconds") as info:
        _run(cli, timeout=30, stall_timeout=2)

    assert info.value.retry_safe is True
    _assert_all_stopped(tmp_path)


def test_normal_exit_relays_output_and_status(tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    cli = _cli(tmp_path, "print('out'); print('err', file=sys.stderr); sys.exit(3)")

    assert _run(cli, timeout=30, check=False).returncode == 3
    captured = capfd.readouterr()
    assert "out" in captured.out
    assert "err" in captured.err
    with pytest.raises(subprocess.CalledProcessError):
        _run(cli, timeout=30)
    for pid in _started(tmp_path):
        psutil.Process(pid).kill()


def test_interrupt_stops_everything(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cli = _cli(tmp_path, "start('tool.py')\ntime.sleep(60)")

    def poll(self):
        if (tmp_path / "pids").exists() and len(_started(tmp_path)) == 2:
            raise KeyboardInterrupt

    monkeypatch.setattr(upload_process._ToolWatch, "poll", poll)
    with pytest.raises(KeyboardInterrupt):
        _run(cli, timeout=30)

    _assert_all_stopped(tmp_path)


@pytest.mark.parametrize(
    ("name", "command", "expected"),
    [
        ("serial-discover", ("/x/serial-discovery",), True),
        ("sh", ("/bin/sh", "/x/fake_discovery.sh"), True),
        ("python3", ("/usr/bin/python3", "/x/my_discovery.py"), True),
        ("Serial-Discovery.exe", ("C:/x/Serial-Discovery.exe",), True),
        ("openocd", ("/x/openocd", "board/stm32f4discovery.cfg"), False),
        ("esptool", ("/x/discovery/esptool", "write_flash"), False),
        ("sh", ("/bin/sh", "/x/upload.sh", "discovery.bin"), False),
    ],
)
def test_discovery_is_judged_by_the_program(name: str, command: tuple[str, ...], expected: bool) -> None:
    assert _is_discovery(_Member(2, 1, name, command)) is expected


def _project(pytester: pytest.Pytester, upload: str) -> tuple[Path, dict[str, str]]:
    sketch = pytester.path / "sample_app"
    (sketch / "build" / "uno").mkdir(parents=True)
    (sketch / "sample_app.ino").write_text("void setup() {}\nvoid loop() {}\n", encoding="utf-8")
    (sketch / "sketch.yaml").write_text("default_profile: uno\nprofiles:\n  uno: {}\n", encoding="utf-8")
    (sketch / "test_sample.py").write_text("def test_it():\n    pass\n", encoding="utf-8")
    (sketch / "test_z_lock.py").write_text(
        """
from pathlib import Path
from pytest_embedded_arduino_cli.device_lock import DeviceLock, DeviceLockInfo


def test_lock_is_free():
    lock = DeviceLock(DeviceLockInfo(key="/dev/ttyUSB0", port="/dev/ttyUSB0"),
                      lock_dir=Path(__file__).parent.parent / "locks", timeout=0.01)
    lock.acquire()
    lock.release()
""",
        encoding="utf-8",
    )
    binaries = pytester.path / "bin"
    binaries.mkdir()
    _cli(binaries, upload)
    return sketch, binaries


def _run_pytest(pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch, sketch: Path, binaries: Path, *args: str):
    monkeypatch.setenv("PATH", f"{binaries}{os.pathsep}{os.environ['PATH']}")
    return pytester.runpytest_subprocess(
        str(sketch / "test_sample.py"), "--run-mode=test", "--port=/dev/ttyUSB0", "--upload-timeout=5",
        f"--device-lock-dir={pytester.path / 'locks'}", *args,
    )


@posix_only
def test_plugin_retries_once_and_warns(pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch) -> None:
    sketch, binaries = _project(
        pytester,
        """
        marker = here / "second"
        if not marker.exists():
            marker.touch()
            time.sleep(60)
        discovery.kill()
        """,
    )
    result = _run_pytest(pytester, monkeypatch, sketch, binaries)

    result.assert_outcomes(passed=1, warnings=1)
    result.stdout.fnmatch_lines(["*upload (port /dev/ttyUSB0): arduino-cli upload did not return*retrying once*"])


@posix_only
def test_plugin_fails_after_the_tool_started_and_releases_the_lock(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    sketch, binaries = _project(pytester, "start('tool.py')\ntime.sleep(60)")
    # The second module, in the same process, takes the lock before its own upload.
    (sketch / "test_z_lock.py").rename(pytester.path / "test_z_lock.py")
    lock_test = pytester.path / "test_z_lock.py"
    lock_test.write_text(lock_test.read_text().replace(".parent.parent", ".parent"), encoding="utf-8")
    result = _run_pytest(pytester, monkeypatch, sketch, binaries, str(lock_test))

    result.assert_outcomes(errors=1, passed=1)
    result.stdout.fnmatch_lines(["*UploadTimeoutError*the upload tool had started*"])
    assert len(_started(binaries)) == 2  # one attempt


def test_upload_timeout_rejects_a_negative_value(pytester: pytest.Pytester) -> None:
    result = pytester.runpytest_subprocess("--upload-timeout=-1")
    assert result.ret == pytest.ExitCode.USAGE_ERROR
