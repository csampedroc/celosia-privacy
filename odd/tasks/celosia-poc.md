# Celosia Phase 0 — proof of concept

Objective: read-only Python CLI `celosia scan` with 3 privacy checks and CI on Windows/macOS/Linux.
Branch: `feat/phase0-poc` · Delivery: `ask-on-risk` (commit plan proposed to the user before any commit) · Runner: `uv run pytest`.

## Specs

Source: "SPEC — Celosia: prueba de concepto (Fase 0)" pasted by the user (English translation delivered in chat).

- S1 Repo: MIT `LICENSE`, `README.md` (English + Spanish summary), `SECURITY.md`, `CONTRIBUTING.md`, `pyproject.toml`, committed `uv.lock`, layout of spec §5.
- S2 Principles §3: read-only; YAML "describes metadata and text, **never commands**"; `subprocess.run` with list args, `shell=False`, `shutil.which`, `timeout` (5 s default); no `eval`/`exec`/`os.system`; no network/telemetry; a failing check returns `unknown` with reason; captured text untrusted and truncated; missing admin → `unknown` + `needs_admin: true`.
- S3 Stack §4: Python 3.12, `uv`; runtime deps only `typer`, `rich`, `pydantic` v2, `pyyaml`; dev `pytest`, `ruff`, `mypy` strict on `src/`.
- S4 Catalog §6: YAML per check validated by Pydantic: required fields, both languages, every declared platform has `how_to_fix` and a registered collector.
- S5 Result model §6: `Status` pass/fail/unknown/not_applicable; `CheckResult` fields; evidence "máx. 200 caracteres"; `ScanReport` with Celosia version, OS, OS version, UTC ISO 8601 date.
- S6 `disk_encryption` §7 (Windows/macOS/Linux).
- S7 `firewall_enabled` §7.
- S8 `screen_lock` §7; pass = lock enabled and idle ≤ 15 min, as a constant; other Linux desktops → `unknown` "unsupported desktop".
- S9 CLI §8: `celosia scan [--json] [--lang es|en] [--only CHECK_ID ...]`, `celosia --version`; locale default; table ✔/✘/?; summary "2 de 3 bien, 1 por revisar"; exit codes `0` pass/n.a., `1` any fail, `2` unknown + pass only, `3` internal error.
- S10 Tests §9: collector fixtures + mocked `proc`; catalog; `proc`; CLI JSON + exit codes; coverage ≥ 85 %.
- S11 CI §10: push + PR; 3 OS × 3.12; `uv sync --frozen` → `ruff check` → `ruff format --check` → `mypy src` → `pytest --cov` → smoke `celosia scan --json`; actions pinned by SHA.
- S12 README §11 content.

## Tasks

| ID | Specs | Route | Status | Commit |
|----|-------|-------|--------|--------|
| T1 | S1, S3, S11 | inline | done (uncommitted) | — |
| T2 | S4, S5 | inline | done (uncommitted) | — |
| T3 | S2 | inline | done (uncommitted) | — |
| T4 | S6–S8 | inline | done (uncommitted) | — |
| T5 | S9, S10 | inline | done (uncommitted) | — |
| T6 | S1, S12 | inline | done (uncommitted) | — |

Route evidence: no Writer trigger (units are sequential and depend on T2/T3 models), so all inline.

## Log

- L1 (2026-12-05) User: "pasalo a ingles" (the spec), then "dale pero vamos hacer esto".
- L2 Decisions: Windows firewall read from registry (netsh output is localized); Windows BitLocker via `Get-BitLockerVolume` JSON (locale-independent); Linux ufw counts only when `ENABLED=yes` in `/etc/ufw/ufw.conf` (ufw.service stays active when disabled); macOS lock time = min(screensaver idle, display sleep) + `sysadminctl` delay.
- L3 (2026-12-05) Implemented T1–T6 inline. Evidence: `uv run pytest` 89 passed, 1 skipped (Windows-only registry test), coverage 95 %; `ruff check`, `ruff format --check`, `mypy src` (also `--platform win32` and `--platform linux`) clean; grep finds no `shell=True`/`eval`/`exec`/`os.system`; real `celosia scan` on macOS 27.2.1 → disk pass, firewall fail, screen lock fail (35 min), exit 1; wheel ships the YAML catalog. Tests written after the code (no RED observed). Linux/Windows fixtures are representative, not captured on real machines. CI not yet run (nothing pushed).
- L4 Decisions: `--only` with an unknown id is a Typer usage error (exit 2, collides with the "unknown" exit code); Windows `screen_lock` returns only pass/unknown because sleep settings may still lock; stdout forced to UTF-8 for Windows consoles.
- Next: user approves the commit plan, then push and watch CI on the three OSes.
