"""Run ``arduino-cli upload``, and stop it when it hangs.

arduino-cli can deadlock in its port discovery, before it starts the upload tool or
after the tool has finished, and then never returns.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import signal
import subprocess
import threading
import time
from typing import BinaryIO

import psutil

POLL_INTERVAL = 0.1
STOP_TIMEOUT = 5.0
VERSION_TIMEOUT = 10.0
_INTERPRETERS = ("sh", "bash", "dash", "zsh", "python", "node", "perl", "ruby")


class UploadTimeoutError(RuntimeError):
    """``arduino-cli upload`` stalled or did not return in time, and was stopped.

    ``retry_safe`` is true only when nothing indicates that writing had begun.
    """

    def __init__(self, message: str, *, tool_started: bool, retry_safe: bool) -> None:
        super().__init__(message)
        self.tool_started = tool_started
        self.retry_safe = retry_safe


@dataclass(frozen=True)
class _Member:
    pid: int
    parent: int
    name: str
    command: tuple[str, ...]


def _started_by(leader: int) -> list[psutil.Process]:
    """The processes arduino-cli started, directly or not.

    On POSIX its session is used: that also finds orphans, and arduino-cli may put its
    children in process groups of their own.
    """
    if os.name == "nt":
        try:
            return psutil.Process(leader).children(recursive=True)
        except psutil.Error:
            return []
    processes = []
    for pid in psutil.pids():
        try:
            if pid != leader and os.getsid(pid) == leader:
                processes.append(psutil.Process(pid))
        except (OSError, psutil.Error):
            continue
    return processes


def _describe(process: psutil.Process) -> _Member | None:
    """None for a process that has ended."""
    try:
        if process.status() == psutil.STATUS_ZOMBIE:
            return None
        parent, name = process.ppid(), process.name()
    except psutil.NoSuchProcess:
        return None
    except psutil.AccessDenied:
        return _Member(process.pid, 0, "", ("",))
    try:
        command = tuple(process.cmdline())
    except psutil.NoSuchProcess:
        return None
    except (psutil.AccessDenied, OSError):
        command = ()
    return _Member(process.pid, parent, name, command or ("",))


def _is_discovery(member: _Member) -> bool:
    """Judge by the program, not its arguments: an upload tool may be given a "discovery" board file."""
    program = os.path.basename(member.command[0]).lower()
    names = [member.name.lower(), program]
    if program.startswith(_INTERPRETERS) and len(member.command) > 1:
        names.append(os.path.basename(member.command[1]).lower())
    # The kernel cuts the process name to 15 characters ("serial-discover").
    return any("discover" in name for name in names)


class _ToolWatch:
    """Remember whether anything other than a discovery ever ran under arduino-cli."""

    def __init__(self, leader: int, own_command: tuple[str, ...]) -> None:
        self._leader = leader
        self._own_command = own_command
        self._discoveries: set[int] = set()
        self.started = False

    def poll(self) -> None:
        if self.started:
            return
        for member in self._tools():
            # A child between fork and exec still shows arduino-cli's own command line.
            if member.command != self._own_command:
                self.started = True
                return

    def _tools(self) -> list[_Member]:
        found = []
        for process in _started_by(self._leader):
            if process.pid in self._discoveries:
                continue
            member = _describe(process)
            # Windows gives a console program without a console a conhost.exe child.
            if member is not None and member.name.lower() != "conhost.exe":
                found.append(member)
        self._discoveries.update(member.pid for member in found if _is_discovery(member))
        return [
            member for member in found
            if member.pid not in self._discoveries and member.parent not in self._discoveries
        ]


class _Relay(threading.Thread):
    """Copy a pipe to the descriptor the command would have inherited."""

    def __init__(self, source: BinaryIO, descriptor: int) -> None:
        super().__init__(daemon=True)
        self._source = source
        self._descriptor = descriptor
        self.received = 0

    def run(self) -> None:
        with self._source:
            while data := self._source.read1(65536):
                self.received += len(data)
                try:
                    while data:
                        data = data[os.write(self._descriptor, data):]
                except OSError:
                    pass  # keep draining, or the command would block on a full pipe


def _kill_all(process: subprocess.Popen[bytes]) -> None:
    # List first: on Windows the children cannot be found once their parent is gone.
    started = _started_by(process.pid)
    if process.poll() is None:
        process.kill()
    for child in started:
        try:
            child.kill()
        except psutil.Error:
            pass


def _wait(process: subprocess.Popen[bytes]) -> None:
    try:
        process.wait(timeout=STOP_TIMEOUT)
    except subprocess.TimeoutExpired:
        pass


def _stop(process: subprocess.Popen[bytes], *, interrupted: bool) -> None:
    """Stop arduino-cli and everything it started, so that nothing keeps the port open."""
    if os.name != "nt":
        if interrupted:
            # Ctrl-C no longer reaches the command by itself: it has its own session.
            for child in _started_by(process.pid):
                try:
                    child.send_signal(signal.SIGINT)
                except psutil.Error:
                    pass
            process.send_signal(signal.SIGINT)
        else:
            # A Go program answers SIGQUIT with its goroutines on stderr: where it hung.
            process.send_signal(signal.SIGQUIT)
        _wait(process)
    _kill_all(process)
    _wait(process)


def _version(cli_path: str) -> str:
    try:
        result = subprocess.run(
            [cli_path, "version"], capture_output=True, text=True, timeout=VERSION_TIMEOUT, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return "unknown version"
    return result.stdout.strip() or "unknown version"


def run_upload(
    command: list[str],
    *,
    cwd: Path,
    timeout: float | None = None,
    stall_timeout: float | None = None,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    """Run an upload command; stop it and raise :class:`UploadTimeoutError` when a limit passes.

    ``timeout`` limits the whole run, and ``stall_timeout`` the time without output:
    a tool that needs minutes reports its progress, and a silent one is done well before.
    """
    process = subprocess.Popen(
        command,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    )
    relays = [_Relay(process.stdout, 1), _Relay(process.stderr, 2)]
    for relay in relays:
        relay.start()
    watch = _ToolWatch(process.pid, tuple(command))
    deadline = time.monotonic() + timeout if timeout else float("inf")
    received = 0
    last_output = time.monotonic()
    failure: str | None = None
    output_seen = False
    try:
        while process.poll() is None:
            watch.poll()
            now = time.monotonic()
            if now >= deadline:
                failure = f"did not return within {timeout:g} seconds"
                break
            total = sum(relay.received for relay in relays)
            if total != received:
                received, last_output = total, now
            elif stall_timeout and now - last_output >= stall_timeout:
                failure = f"printed nothing for {stall_timeout:g} seconds"
                break
            try:
                process.wait(timeout=POLL_INTERVAL)
            except subprocess.TimeoutExpired:
                pass
        if failure:
            output_seen = any(relay.received for relay in relays)
            _stop(process, interrupted=False)
    except BaseException:
        _stop(process, interrupted=True)
        raise
    finally:
        # Bounded: a process the tool left running may keep the pipes open.
        for relay in relays:
            relay.join(timeout=1)

    if failure:
        state = {
            True: "the upload tool had started, so the board may be partly or completely written",
            False: "the upload tool had not started",
        }[watch.started]
        if output_seen and not watch.started:
            # A tool that ran for less than the poll interval.
            state = "the upload tool was not seen running, but there was output, so it may have run"
        raise UploadTimeoutError(
            f"arduino-cli upload {failure} and was stopped; {state} "
            f"({_version(command[0])})",
            tool_started=watch.started,
            retry_safe=not watch.started and not output_seen,
        )
    if check and process.returncode:
        raise subprocess.CalledProcessError(process.returncode, command)
    return subprocess.CompletedProcess(command, process.returncode)
