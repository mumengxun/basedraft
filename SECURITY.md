# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x | Yes |
| Older / unreleased builds | No |

## Threat model

BaseDraft is a **single-user, local-only** application.

- It binds to `127.0.0.1` and rejects requests whose `Host` or `Origin` is not loopback.
- It has **no authentication** by design. Anyone who can run code on the same machine can read the SQLite file.
- It does **not** send data to any server. There is no telemetry, sync or update check.
- The MCP server talks over stdio and reads the same local database.
- Do not expose the HTTP port to a LAN, container network or the public internet.

## Reporting a vulnerability

Please **do not open a public issue** for a security problem.

Use GitHub's private vulnerability reporting on this repository:

1. Open the **Security** tab.
2. Choose **Advisories** → **Report a vulnerability**.
3. Include reproduction steps, affected version and impact.

You can expect an acknowledgement within 7 days. Please give us a reasonable window to ship a fix before public disclosure.

## In scope

- Path traversal or arbitrary file read through the static server.
- `Host` / `Origin` validation bypass (DNS rebinding, cross-site requests).
- XSS through user-supplied context, skill or deliverable content.
- MCP tool input that can escape the database or execute code.
- Backup/restore payload that can write outside the data directory.
- Leakage of data through logs or exports.

## Out of scope

- The lack of login on a loopback-only service.
- An attacker who already has local code execution or filesystem access.
- Denial of service by a local process that can already read the database.
- Vulnerabilities in third-party MCP clients.

## Good practices for users

- Keep the app on loopback.
- Back up `02-产品/data/base.db` regularly; backups contain everything.
- Review `data/` before sharing a screen or a machine.
- Treat exported handoff packs as sensitive documents.
