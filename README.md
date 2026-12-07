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

### Local AI models (in progress)

Plain-language explanations from a local AI are being built. Their models download once, and only when you ask:

| Command | What it does |
|---------|--------------|
| `uv run --extra ai celosia models pull` | Shows each model, its license, size and folder, asks before downloading about 3.1 GB, and keeps a file only if its SHA-256 matches the pinned value |
| `uv run --extra ai celosia models status` | Shows which models are installed |

`models pull` is the only command that uses the network. `scan` never does.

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

The guides in `src/celosia/corpus/eff/` are not MIT: they come from the Electronic Frontier Foundation's [Surveillance Self-Defense](https://ssd.eff.org/), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). They were converted from HTML to Markdown, and each file records its source URL.

## Resumen en español

Celosia revisa la configuración de privacidad de tu equipo (Windows, macOS y Linux), te la explica en lenguaje sencillo y te dice cómo corregir lo que falla. Es una prueba de concepto para #cryptograFREE 2027: funciona en local, solo lee la configuración, no envía telemetría y es open source (MIT). Para probarla, ejecuta `uv run celosia scan --lang es`. Las guías de `src/celosia/corpus/eff/` son de la Electronic Frontier Foundation (Surveillance Self-Defense), con licencia CC BY 4.0, convertidas de HTML a Markdown.
