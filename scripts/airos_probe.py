#!/usr/bin/env python3
"""Find each airOS radio's working password from a short candidate list, and record it in the inventory.

For every radio in ~/MCPServers/.airos_radios.toml this tries the candidate passwords in
~/MCPServers/.airos_passwords, in order, ONE SSH login at a time, stops at the first that works, runs a
read-only identity command, and writes that password back into the radio's `password` field in the inventory
(the file stays 600). Passwords are never printed: output says only which candidate number worked.

Usage (jumphost; ~/.avdenv/bin/python):
  airos_probe.py list                       # the radios and whether a password is already recorded
  airos_probe.py test [--only ALIAS|IP,...] [--retest] [--delay 2]
  airos_probe.py run ALIAS|IP -- CMD...      # run one read-only command using the recorded password

  test    tries candidates (skips a radio that already has a working `password` unless --retest), records the
          working one, and prints a table: radio | host | result | firmware/board. --delay N seconds between
          wrong-password attempts (default 2) to be gentle on the radio.
  --inventory / --passwords override the default file paths. Nothing is ever committed; both files are git-ignored.

Why a candidate list: an operator often uses a small set of airOS passwords and which one a radio has is not
documented. This probes it safely (first success wins, so a radio is never hammered past the right password).
airOS (v6 and v8 tested) accepts ANY username with the admin password, so a wrong `user` still logs in; the
radio's real account is `users.1.name` in /tmp/system.cfg - put that in the inventory.
"""
import argparse
import os
import subprocess
import sys
import tomllib
from datetime import date

INV = os.path.expanduser(os.environ.get("AIROS_INVENTORY", "~/MCPServers/.airos_radios.toml"))
PWF = os.path.expanduser(os.environ.get("AIROS_PASSWORDS", "~/MCPServers/.airos_passwords"))

SSH_OPTS = ["-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null", "-o", "ConnectTimeout=8",
            "-o", "PubkeyAuthentication=no", "-o", "NumberOfPasswordPrompts=1", "-o", "HostKeyAlgorithms=+ssh-rsa",
            "-o", "PubkeyAcceptedAlgorithms=+ssh-rsa",
            "-o", "KexAlgorithms=+diffie-hellman-group14-sha1,diffie-hellman-group1-sha1",
            "-o", "Ciphers=+aes128-cbc,aes256-cbc,3des-cbc", "-o", "LogLevel=ERROR"]
# airOS: /etc/version = firmware, /etc/board.info = model. Marker proves auth, not just a TCP/host-key answer.
IDENT = "cat /etc/version 2>/dev/null; cat /etc/board.info 2>/dev/null | tr '\\n' ';'; echo; echo AIROS_OK"
FIELDS = ("host", "user", "password", "verified", "description")  # written order


def load():
    with open(INV, "rb") as f:
        return tomllib.load(f).get("radios", {})


def candidates():
    if not os.path.exists(PWF):
        sys.exit(f"no candidate-password file: {PWF}")
    out = []
    for ln in open(PWF):
        s = ln.rstrip("\n")
        if s and not s.lstrip().startswith("#"):
            out.append(s)
    real = [c for c in out if not c.startswith("CHANGE_ME")]
    if not real:
        sys.exit(f"{PWF} still has only placeholder lines - put the real passwords there first (one per line).")
    return out


def ssh(host, user, secret, cmd, timeout=25):
    r = subprocess.run(["sshpass", "-e", "ssh", *SSH_OPTS, f"{user}@{host}", cmd],
                       capture_output=True, text=True, timeout=timeout, env=dict(os.environ, SSHPASS=secret))
    return r.returncode, r.stdout, r.stderr


def write_inv(radios):
    tmp = INV + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write("# Ubiquiti airMAX (airOS) radios (git-ignored, chmod 600). NOT managed by UniFi.\n"
                "# `password` is written by scripts/airos_probe.py (UBNT repo) once a candidate logs in.\n\n")
        for name, e in radios.items():
            f.write(f"[radios.{name}]\n")
            for k in FIELDS:
                if e.get(k) is not None:
                    f.write(f'{k} = "{str(e[k])}"\n')
            for k, v in e.items():  # keep any other keys we did not know about
                if k not in FIELDS:
                    f.write(f'{k} = "{v}"\n')
            f.write("\n")
    os.replace(tmp, INV)


def select(radios, only):
    if not only:
        return list(radios)
    want = set(only.split(","))
    out = [n for n, e in radios.items() if n in want or e.get("host") in want]
    if not out:
        sys.exit(f"--only matched no radio: {only}")
    return out


def cmd_list(_):
    radios = load()
    print(f"{'radio':20} {'host':16} {'user':8} password")
    for n, e in radios.items():
        print(f"{n:20} {e.get('host',''):16} {e.get('user','ubnt'):8} "
              f"{'recorded ('+e['verified']+')' if e.get('password') else 'not set'}")


def cmd_test(a):
    radios = load()
    cands = candidates()
    rows = []
    for name in select(radios, a.only):
        e = radios[name]; host = e["host"]; user = e.get("user", "ubnt")
        if e.get("password") and not a.retest:
            rc, out, err = ssh(host, user, e["password"], IDENT)
            if rc == 0 and "AIROS_OK" in out:
                rows.append((name, host, "already recorded", fw(out))); continue
        hit = None; info = ""; reached = False
        for i, pw in enumerate(cands, 1):
            if pw.startswith("CHANGE_ME"):
                continue
            rc, out, err = ssh(host, user, pw, IDENT)
            low = (err or "").lower()
            if rc == 0 and "AIROS_OK" in out:
                hit = i; info = fw(out); e["password"] = pw; e["verified"] = f"candidate {i} {date.today()}"; break
            if "permission denied" in low or "authentication" in low:
                reached = True
            elif "connection" in low or "route to host" in low or "timed out" in low or "refused" in low:
                info = err.strip().splitlines()[-1][:40] if err.strip() else "no SSH answer"
            if i < len(cands):
                import time; time.sleep(a.delay)
        if hit:
            rows.append((name, host, f"candidate {hit} works", info))
        elif reached:
            rows.append((name, host, "no candidate worked", ""))
        else:
            rows.append((name, host, "unreachable", info))
    write_inv(radios)
    print(f"\n{'radio':20} {'host':16} {'result':22} firmware / board")
    for n, h, r, i in rows:
        print(f"{n:20} {h:16} {r:22} {i}")
    print(f"\nInventory updated: {INV}")


def fw(out):
    lines = [l for l in out.splitlines() if l and "AIROS_OK" not in l]
    return "; ".join(lines)[:70]


def cmd_run(a):
    radios = load()
    sel = select(radios, a.target)
    e = radios[sel[0]]
    if not e.get("password"):
        sys.exit(f"{sel[0]} has no recorded password yet - run 'test' first.")
    rc, out, err = ssh(e["host"], e.get("user", "ubnt"), e["password"], " ".join(a.cmd))
    sys.stdout.write(out); sys.stderr.write(err); sys.exit(rc)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="mode", required=True)
    sub.add_parser("list")
    t = sub.add_parser("test"); t.add_argument("--only"); t.add_argument("--retest", action="store_true")
    t.add_argument("--delay", type=float, default=2.0)
    r = sub.add_parser("run"); r.add_argument("target"); r.add_argument("cmd", nargs=argparse.REMAINDER)
    ap.add_argument("--inventory"); ap.add_argument("--passwords")
    a = ap.parse_args()
    global INV, PWF
    if a.inventory: INV = os.path.expanduser(a.inventory)
    if a.passwords: PWF = os.path.expanduser(a.passwords)
    {"list": cmd_list, "test": cmd_test, "run": cmd_run}[a.mode](a)


if __name__ == "__main__":
    main()
