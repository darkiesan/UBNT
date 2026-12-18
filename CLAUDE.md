# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

Working directory for operating Ubiquiti (UBNT) Wi-Fi: the UBNT controller and the UBNT access points it manages —
troubleshooting, configuration and related work against live devices. It is an operations repo, not a software
project: there is nothing to build, lint or test.

The directory was empty when this file was written (2026-12-18). Nothing below describes existing code; update
this file as soon as real content exists.

**The GitHub repository is public** (`darkiesan/UBNT`). Everything committed is readable by anyone: keep customer
and site names, internal addresses, SSIDs, MAC addresses and device serials out of committed files unless the user
says a given detail may be published. Commit and push only when asked.

## Not yet recorded — ask the user

These facts are needed for almost every task and were not known when the file was created. Do not guess them.
Record the answers here in general terms; details that must not be public (addresses, site names) go in project
memory instead:

- Which controller (product and version, address, how to log in) and which site/customer it belongs to.
- Which AP models, how many, and how they are reached (SSH, through the controller only, via a jump host).
- Standing rules for changes (what needs the user's yes, reboot/adoption/firmware policy, maintenance windows).

## Tooling available outside this repo

- `~/MCPServers` holds the user's MCP servers. None is specific to the UBNT controller or APs. The generic ones
  (`ssh-password`, `ssh-keys`, `telnet`, `browser`) only reach hosts listed in their own inventory files, so a new
  device must be added there by the user before those tools can talk to it. The `edgeswitch` server is for
  Ubiquiti EdgeSwitch XP switches only, not for the controller or APs.
- `~/.avdenv` is the shared Python/Ansible venv used by the user's other repos. Don't create a repo-local venv.

## Layout convention

The user's other operations repos (`~/Webkom`, `~/MCPServers`) share one layout, and the "bazinga" close-out ritual
writes to it. Follow it here when the first content is added:

| Path | What |
|---|---|
| `reports/roadmap-main.md` | open work (Active) and history (Done) |
| `reports/CHANGELOG.md` | dated record of every change and why (newest first) |
| `scripts/` + `scripts/SCRIPTS.md` | reusable tools, each registered in SCRIPTS.md; check it before writing new inline code |

## Secrets

Controller and AP logins, API tokens and exported controller backups (they contain Wi-Fi keys and device
credentials) must stay out of the repo and out of printed output. `.gitignore` excludes the common patterns
(keys, `.env`, `*.unf` backups); it does not catch secrets pasted into reports or scripts.
