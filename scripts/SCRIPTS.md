# Scripts

Reusable tools for this repo. Check here before writing new inline code; register every new script.
Host specifics are in project memory `ubnt-controller-host`.

| Script | What | When | Usage |
|---|---|---|---|
| `controller_cmd.py` | Run one shell command on the controller host over SSH, optionally as root (`--sudo` feeds the inventory's `sudo_password` to `sudo -S`; the ssh-password MCP server has no sudo). Passwords never printed. Exit code = remote exit code. | Anything on the host that needs root, or a multi-line script (`"$(cat file.sh)"`) | `~/.avdenv/bin/python scripts/controller_cmd.py [--sudo] [--device ALIAS] [--timeout N] 'command'` |
| `controller_api.py` | Read-only client for the controller's classic UniFi API: `login`, `sites`, `devices [SITE]`, `offline [SITE]` (not connected + days since last seen; lost at a controller restart), `upgrades [SITE]` (newer firmware offered + each site's auto-upgrade hour), `get PATH` (raw JSON, `x_*` secrets removed). Uses `api_user`/`api_password` (or `web_api_password`) from the inventory entry, else the SSH login; one login per run. | Live device state, AP troubleshooting, before/after firmware runs | `~/.avdenv/bin/python scripts/controller_api.py [--base URL] login\|sites\|devices\|offline\|upgrades [SITE]\|get PATH` |
| `controller_health.sh` | Read-only Linux + UniFi health check: load, memory, disks, fs, failed units, time sync, DNS, NIC errors, listening sockets, updates/holds, logins, log sizes, UniFi service/log errors/autobackup/cert. | Before and after any change on the host; periodic check | `~/.avdenv/bin/python scripts/controller_cmd.py --sudo --timeout 180 "$(cat scripts/controller_health.sh)"` |
