#!/usr/bin/env python3
"""Read-only client for the UniFi Network controller API (classic /api, UniFi Network 5.x-7.x, self-hosted).

  scripts/controller_api.py [--device ALIAS] [--base URL] login            log in, print version/sites count, log out
  scripts/controller_api.py [...] sites                                     sites: name (API id), description, devices
  scripts/controller_api.py [...] devices [SITE]                            per device: site, name, model, IP, state,
                                                                            firmware, uptime, clients (all sites if none)
  scripts/controller_api.py [...] get PATH                                  raw GET, e.g. /api/s/default/stat/health

Login: [hosts.<ALIAS>] in ~/MCPServers/.ssh_hosts.toml (default alias ubntcontroller); uses api_user and
api_password (or web_api_password) if present, else user/password (the same account as SSH). The URL defaults to https://<host>:8443, or the entry's
api_url. The controller's self-signed certificate is not verified. Only GET requests besides login/logout. One login
per run; a failed login is not retried. Secret fields (x_*) are removed from raw output.
Run with the shared venv: ~/.avdenv/bin/python scripts/controller_api.py ...
"""
import argparse
import json
import os
import sys
import tomllib

import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
INVENTORY = os.path.expanduser(os.environ.get("SSH_HOSTS_FILE", "~/MCPServers/.ssh_hosts.toml"))
STATE = {0: "offline", 1: "connected", 2: "pending", 4: "upgrading", 5: "provisioning", 6: "heartbeat-missed",
         7: "adopting", 9: "adopt-failed", 10: "managed-by-other", 11: "isolated"}


def scrub(o):
    if isinstance(o, dict):
        return {k: scrub(v) for k, v in o.items() if not k.startswith("x_")}
    if isinstance(o, list):
        return [scrub(v) for v in o]
    return o


class Controller:
    def __init__(self, alias, base=None):
        with open(INVENTORY, "rb") as f:
            e = tomllib.load(f).get("hosts", {}).get(alias)
        if not e:
            sys.exit(f"{alias}: no entry in {INVENTORY}")
        self.user = e.get("api_user") or e["user"]
        self.pw = e.get("api_password") or e.get("web_api_password") or e["password"]
        self.base = (base or e.get("api_url") or f"https://{e['host']}:8443").rstrip("/")
        self.s = requests.Session()
        self.s.verify = False

    def __enter__(self):
        r = self.s.post(f"{self.base}/api/login", json={"username": self.user, "password": self.pw}, timeout=20)
        if r.status_code != 200:
            msg = r.json().get("meta", {}).get("msg", r.text[:200]) if r.headers.get("content-type", "").startswith("application/json") else r.text[:200]
            sys.exit(f"login as {self.user} at {self.base} failed: HTTP {r.status_code} {msg}")
        return self

    def __exit__(self, *a):
        try:
            self.s.post(f"{self.base}/api/logout", timeout=10)
        except requests.RequestException:
            pass

    def get(self, path):
        r = self.s.get(f"{self.base}{path}", timeout=60)
        r.raise_for_status()
        return r.json()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--device", default="ubntcontroller")
    ap.add_argument("--base", help="controller URL, e.g. https://10.0.0.1:8443")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("login")
    sub.add_parser("sites")
    d = sub.add_parser("devices")
    d.add_argument("site", nargs="?")
    g = sub.add_parser("get")
    g.add_argument("path")
    a = ap.parse_args()

    with Controller(a.device, a.base) as c:
        if a.cmd == "login":
            info = c.get("/api/s/default/stat/sysinfo")["data"][0]
            sites = c.get("/api/self/sites")["data"]
            print(f"logged in as {c.user} at {c.base}: UniFi Network {info.get('version')}, {len(sites)} sites visible")
        elif a.cmd == "sites":
            for s in sorted(c.get("/api/self/sites")["data"], key=lambda s: s.get("desc", "")):
                print(f"{s['name']:10s} {s.get('desc', ''):30s} role={s.get('role', '')}")
        elif a.cmd == "devices":
            sites = c.get("/api/self/sites")["data"]
            if a.site:
                sites = [s for s in sites if a.site in (s["name"], s.get("desc"))]
                if not sites:
                    sys.exit(f"no site {a.site!r}")
            for s in sorted(sites, key=lambda s: s.get("desc", "")):
                for dv in sorted(c.get(f"/api/s/{s['name']}/stat/device")["data"], key=lambda x: x.get("name", "")):
                    up = dv.get("uptime") or 0
                    print(f"{s.get('desc', s['name'])[:22]:22s} {dv.get('name', dv.get('mac', ''))[:24]:24s} "
                          f"{dv.get('model', ''):10s} {dv.get('ip', ''):15s} {STATE.get(dv.get('state'), dv.get('state')):16s} "
                          f"{dv.get('version', ''):14s} up={up // 86400}d clients={dv.get('num_sta', '')}")
        elif a.cmd == "get":
            print(json.dumps(scrub(c.get(a.path)), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
