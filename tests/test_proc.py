import subprocess
import sys

import pytest

from celosia import proc


@pytest.mark.parametrize(
    ("args", "kwargs"),
    [
        ("echo hi", {}),
        ([], {}),
        (["echo", "hi"], {"shell": True}),
    ],
    ids=["string-command", "empty", "shell-true"],
)
def test_rejects_anything_but_an_argument_list(args: object, kwargs: dict[str, object]) -> None:
    with pytest.raises(TypeError):
        proc.run(args, **kwargs)


def test_does_not_execute_when_binary_is_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    executed = []
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: executed.append(a))

    with pytest.raises(proc.CommandNotFoundError):
        proc.run(["celosia-no-such-binary"])

    assert executed == []


def test_applies_timeout() -> None:
    with pytest.raises(proc.CommandTimeoutError):
        proc.run([sys.executable, "-c", "import time; time.sleep(5)"], timeout=0.2)


def test_returns_output_of_the_resolved_binary_without_shell() -> None:
    output = proc.run([sys.executable, "-c", "print('a;b && c')"])

    assert output == proc.Output(0, "a;b && c\n", "")
