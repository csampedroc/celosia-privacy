# Security policy

## Reporting a vulnerability

Please **do not open a public issue**. Report it privately through
[GitHub private vulnerability reporting](https://docs.github.com/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability)
on this repository ("Security" tab → "Report a vulnerability").

Include the affected version (`celosia --version`), your OS and version, and steps to reproduce.
You will get an acknowledgement within 7 days.

## Scope

Especially relevant reports:

- Any way to make Celosia run a command through a shell, run code from the catalog, or modify the system.
- Any network connection opened by Celosia.
- Text captured from the system that escapes truncation or alters the terminal output.

## Supported versions

Only the latest commit on `main` is supported during the proof-of-concept phase.
