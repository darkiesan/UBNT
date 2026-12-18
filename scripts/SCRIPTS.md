# Scripts

Reusable tools for this repo. Check here before writing new inline code; register every new script.

| Script | What | Usage |
|---|---|---|
| `controller_cmd.py` | Run one shell command on the controller host over SSH, optionally as root (`--sudo` feeds the inventory's `sudo_password` to `sudo -S`; the ssh-password MCP server has no sudo). Login from `~/MCPServers/.ssh_hosts.toml`, passwords never printed. Exit code = remote exit code. | `~/.avdenv/bin/python scripts/controller_cmd.py [--sudo] [--device ALIAS] [--timeout N] 'command'` |
| `controller_api.py` | Read-only client for the controller's classic UniFi API: `login` (version, sites), `sites`, `devices [SITE]` (state, firmware, uptime, clients per device), `get PATH` (raw JSON, `x_*` secrets removed). Uses `api_user`/`api_password` (or `web_api_password`) from the inventory entry if set, else the SSH login; one login per run. | `~/.avdenv/bin/python scripts/controller_api.py [--base URL] login\|sites\|devices [SITE]\|get PATH` |
