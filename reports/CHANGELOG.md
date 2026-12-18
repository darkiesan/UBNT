# Changelog

Dated record of changes made to the UBNT controller host and to this repo, newest first. Host specifics (addresses,
site names, device names) are kept out of this public file.

## 2026-12-18 — customer site: Wi-Fi clients without an address; outages traced

**Clients stuck on 169.254 (fixed)**
- Some clients on one site joined the Wi-Fi but got no DHCP address. The DHCP pool was far from full. The site's
  own router (a MikroTik run by the customer, reached with a login the user supplied) had `always-broadcast=yes` on
  the LAN DHCP server, so every reply went out as a broadcast, and the site's old UniFi APs (firmware 4.3.x) did not
  deliver those to some clients: one client's lease sat in `offered` while the client kept asking. The guest VLAN's
  DHCP server had no such setting and worked throughout.
- Set to `always-broadcast=no` (user's go): the stuck clients were bound within a minute, none left on 169.254.
- api-ssl enabled on that router the same way as on the operator's other MikroTiks (allow-list, plain API off), at
  the user's request.

**Recurring outages (diagnosed, not fixed)**
- The point-to-point radio link to the site is clean (no errors, 2 % airtime, up 8 days). The outages come from the
  site's router, one AP and the radio restarting together (power), while another AP there stays up.
- The radios' SSH was open to the Internet and under brute force; the user is fixing that in another session.

**Tools**
- New MCP server `airos` in MCPServers (read-only airMAX radio health: link pairs, signal, capacity, uptimes for
  power-vs-RF, stations, logs, SSH brute-force summary, allow-listed commands). The `unifi` server gained `networks`
  and `client_history`; the MikroTik server gained `dhcp_health` (it flags always-broadcast and leases stuck in
  `offered`). After the fix it reports the site router's DHCP as OK.
- The third radio found on the site's segment is a separate 3.5 GHz access point for two other customers, not part
  of the site's path.
- `scripts/airos_probe.py`: find which of a few candidate passwords each airOS radio uses (one login at a time,
  first success wins), record it in a git-ignored inventory, and run read-only commands.
- Report mailed to the operator in Swedish (user's request).

## 2026-12-18 — controller access, host repair, UniFi pinned

**Access**
- The shell login that works is the one admin account created at install (then `sudo`). `root` password login is
  disabled and there is no `ubnt` account; this was found by inspecting the VM's nightly backup offline, read-only,
  without touching the live VM. The user set a new password for that account at the console.
- `scripts/controller_cmd.py`: run a command on the host, optionally as root (the ssh-password MCP server has no sudo).
- `scripts/controller_api.py`: read-only UniFi API client. The UniFi admin password differs from the SSH one and is
  read from `web_api_password` in the inventory.

**Host changes (user's request; backups of every changed file on the host under `/root/claude-backup-20261218`)**
- DNS: NetworkManager's local dnsmasq had stopped answering, so the host and UniFi could not resolve names since at
  least 2026-06 (no firmware/EOL checks, apt lists from 2024). The resolvers used by the rest of the host's network
  are now first in `resolv.conf` (resolvconf `head`), and both NetworkManager profiles list both of them.
- NTP: timesyncd drop-in pointing at the same network's NTP servers by IP; the clock was 130 s behind, now synced.
- journald: the usual limits (250M, 14 days) as a drop-in; the journal is volatile here, so they apply at next boot
  (journald not restarted on systemd 229).
- Old MongoDB 2.6 leftover libraries autoremoved; `apt-get clean`; nightly disk warning in `/etc/cron.daily`.
- Log rotation checked, no change needed.
- **`apt-mark hold unifi`**: the user wants to stay on UniFi Network 7.1.66 for now; the Ubiquiti repo offers 8.2.93.
- UniFi restarted on the user's go so it picks up the resolver change: web back in 23 s, all previously connected
  devices back within 5 minutes, firmware checks work again.

**Decisions**
- Firmware auto-upgrade stays ON on the sites that have it (user). With working DNS the controller now offers new
  firmware, so those sites upgrade at their scheduled hour (03:00).
- Ubuntu upgrade assessed, not done: UniFi 7.1.66 needs MongoDB < 4.0 and Java 8/11, which 18.04 and 20.04 provide
  (MongoDB 3.6) and 22.04/24.04 do not. 18.04/20.04 are themselves out of standard support.
