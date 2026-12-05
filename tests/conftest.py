from collections.abc import Callable
from pathlib import Path

import pytest

from celosia import proc

FIXTURES = Path(__file__).parent / "fixtures"

Response = proc.Output | Exception
FakeCommands = Callable[[dict[str, Response]], list[list[str]]]


def fixture_text(relative: str) -> str:
    return (FIXTURES / relative).read_text(encoding="utf-8")


def ok(stdout: str = "", stderr: str = "", returncode: int = 0) -> proc.Output:
    return proc.Output(returncode, stdout, stderr)


@pytest.fixture
def fake_commands(monkeypatch: pytest.MonkeyPatch) -> FakeCommands:
    """Replace proc.run with canned responses keyed by the joined command line."""

    def install(responses: dict[str, Response]) -> list[list[str]]:
        calls: list[list[str]] = []

        def fake_run(args: list[str], *, timeout: float = proc.DEFAULT_TIMEOUT_S) -> proc.Output:
            calls.append(list(args))
            response = responses[" ".join(args)]
            if isinstance(response, Exception):
                raise response
            return response

        monkeypatch.setattr(proc, "run", fake_run)
        return calls

    return install
