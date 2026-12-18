#!/usr/bin/env python3
"""Run one shell command on the UniFi controller host, optionally as root.

  scripts/controller_cmd.py [--sudo] [--device ALIAS] [--timeout N] 'command'

The login comes from [hosts.<ALIAS>] in ~/MCPServers/.ssh_hosts.toml (default alias: ubntcontroller): host, user,
password. --sudo runs the command under `sudo -S` and feeds it sudo_password (else su_password, else password) on
stdin. Passwords are never printed and never appear on a command line. The ssh-password MCP server has no sudo
support, which is why this exists; without --sudo it does the same as the MCP `run` tool.
Run it with the shared venv: ~/.avdenv/bin/python scripts/controller_cmd.py ...
Exit code = the remote command's exit code (255 = could not connect or log in).
"""
import argparse
import os
import shlex
import sys
import tomllib

import paramiko

INVENTORY = os.path.expanduser(os.environ.get("SSH_HOSTS_FILE", "~/MCPServers/.ssh_hosts.toml"))
KNOWN_HOSTS = os.path.expanduser("~/.ssh/known_hosts")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--sudo", action="store_true", help="run as root via sudo -S")
    ap.add_argument("--device", default="ubntcontroller")
    ap.add_argument("--timeout", type=int, default=120)
    ap.add_argument("command")
    a = ap.parse_args()

    with open(INVENTORY, "rb") as f:
        e = tomllib.load(f).get("hosts", {}).get(a.device)
    if not e or not e.get("password"):
        sys.exit(f"{a.device}: no entry with a password in {INVENTORY}")

    c = paramiko.SSHClient()
    if os.path.exists(KNOWN_HOSTS):
        c.load_host_keys(KNOWN_HOSTS)          # a CHANGED key is refused; a new host is added (first use)
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        c.connect(e["host"], port=int(e.get("port", 22)), username=e["user"], password=e["password"],
                  look_for_keys=False, allow_agent=False, timeout=20, auth_timeout=20, banner_timeout=20)
    except Exception as x:                      # one attempt only: never loop logins
        print(f"{a.device}: {type(x).__name__}: {x}", file=sys.stderr)
        sys.exit(255)

    cmd = "/bin/sh -c " + shlex.quote(a.command)
    if a.sudo:
        cmd = "sudo -S -p '' " + cmd
    stdin, stdout, stderr = c.exec_command(cmd, timeout=a.timeout)
    if a.sudo:
        stdin.write((e.get("sudo_password") or e.get("su_password") or e["password"]) + "\n")
        stdin.flush()
    stdin.channel.shutdown_write()
    out, err = stdout.read().decode(errors="replace"), stderr.read().decode(errors="replace")
    rc = stdout.channel.recv_exit_status()
    c.close()
    sys.stdout.write(out)
    sys.stderr.write(err)
    sys.exit(rc)


if __name__ == "__main__":
    main()
