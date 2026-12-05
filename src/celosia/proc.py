"""The only place where Celosia runs external programs."""

import shutil
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass

DEFAULT_TIMEOUT_S = 5.0


class CommandNotFoundError(Exception):
    pass


class CommandTimeoutError(Exception):
    pass


@dataclass(frozen=True)
class Output:
    returncode: int
    stdout: str
    stderr: str


def run(args: Sequence[str], *, timeout: float = DEFAULT_TIMEOUT_S) -> Output:
    """Run a program without a shell; the binary must be on PATH."""
    if isinstance(args, str) or not args:
        raise TypeError("args must be a non-empty list of arguments")
    executable = shutil.which(args[0])
    if executable is None:
        raise CommandNotFoundError(args[0])
    try:
        completed = subprocess.run(
            [executable, *args[1:]],
            shell=False,
            capture_output=True,
            stdin=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise CommandTimeoutError(args[0]) from exc
    return Output(completed.returncode, completed.stdout, completed.stderr)
