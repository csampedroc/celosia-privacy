# Contributing

## Quick path

1. Install [uv](https://docs.astral.sh/uv/) and run `uv sync`.
2. Make your change with its tests.
3. Run the same checks as CI:

```bash
uv run ruff check
uv run ruff format --check
uv run mypy src
uv run pytest
```

## Adding a check

A new check needs only:

| Piece | Where |
|-------|-------|
| Definition (texts in `es` and `en`, metadata, sources) | `src/celosia/catalog/<check_id>.yaml` |
| One collector per OS, added to that module's `COLLECTORS` | `src/celosia/collectors/{windows,macos,linux}.py` |
| Tests with real command output as fixtures | `tests/test_collectors_<os>.py`, `tests/fixtures/<os>/` |

## Rules

- **Read-only.** A collector never changes the system.
- **No shell.** Run programs only through `celosia.proc.run`, with a list of arguments. `eval`, `exec`, `os.system`, `subprocess` outside `proc.py` and any network module are banned (enforced by ruff).
- **Never crash the scan.** If something cannot be read, return `unknown` with a short reason; if it needs admin rights, set `needs_admin`.
- **Untrusted output.** Put captured text in `evidence` or `reason`; models strip control characters and truncate it.
- Conventional commits (`feat:`, `fix:`, `chore:`), one reviewable unit per commit, tests in the same commit.
