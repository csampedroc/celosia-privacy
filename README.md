# Celosia

**Your privacy guard, explained in plain language.**

Celosia checks your computer's privacy settings, explains what each one means in plain words, and tells you how to fix what is wrong. It is for anyone, not only security experts, on Windows, macOS and Linux.

> **Status:** proof of concept — #cryptograFREE 2027.

## Quick start

Requires [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/csampedroc/celosia-privacy.git
cd celosia-privacy
uv run celosia scan
```

| Command | What it does |
|---------|--------------|
| `uv run celosia scan` | Table with every check, its explanation and how to fix failures |
| `uv run celosia scan --json` | Machine-readable report |
| `uv run celosia scan --lang es` | Spanish output (default follows your system locale) |
| `uv run celosia scan --only disk_encryption` | Run one check (repeatable) |
| `uv run celosia --version` | Show the version |

### Checks

| Id | Question |
|----|----------|
| `disk_encryption` | Is the system disk encrypted? |
| `firewall_enabled` | Is a firewall active? |
| `screen_lock` | Does the screen lock by itself within 15 minutes of inactivity? |

### Exit codes

| Code | Meaning |
|------|---------|
| `0` | Every check passed or does not apply |
| `1` | At least one check failed |
| `2` | Some checks could not be determined (`unknown`), none failed |
| `3` | Internal error |

A check that needs administrator rights is reported as `unknown` with `needs_admin: true`; it never makes the scan fail.

## Principles

- **Local:** everything runs on your machine; Celosia opens no network connections and sends no telemetry.
- **Read-only:** no check changes your system.
- **Auditable:** detection logic is plain Python; the YAML catalog holds only text and metadata, never commands. No shell is ever used.
- **Open source:** MIT licensed.

## Roadmap

- [x] Proof of concept: CLI with three checks
- [ ] Local AI explanations: local LLM + RAG over privacy guides, with cited sources
- [ ] Browser checks (Firefox and Chrome)
- [ ] Graphical interface
- [ ] Reversible fixes
- [ ] Verifiable binaries

AI comes before the graphical interface because it carries the most technical risk, and the interface will use the same engine.

## Contributing and license

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). Licensed under the [MIT License](LICENSE).

## Resumen en español

Celosia revisa la configuración de privacidad de tu equipo (Windows, macOS y Linux), te la explica en lenguaje sencillo y te dice cómo corregir lo que falla. Es una prueba de concepto para #cryptograFREE 2027: funciona en local, solo lee la configuración, no envía telemetría y es open source (MIT). Para probarla, ejecuta `uv run celosia scan --lang es`.
