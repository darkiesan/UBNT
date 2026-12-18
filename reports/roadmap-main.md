# Roadmap (main)

## Active

- **Check the first firmware auto-upgrade run** (night of 2026-12-18/19, 03:00): every upgraded device back online on
  its new firmware (`scripts/controller_api.py upgrades` should list none left on those sites; `devices SITE`).
- **Offline devices (31 of 85 on 2026-12-18):** about a third stopped within the last two months (one whole site at
  once: uplink/power?); the rest have no last-seen time and may be stale entries to forget. Troubleshoot or remove,
  per site, with the user.
- **One AP repeatedly reported "isolated"** in the UniFi log (no uplink/mesh path): find out which site and why.
- **Host security:** no host firewall; desktop services (cups-browsed, avahi) listen on the public interface; a full
  desktop is installed on a server. Proposal needed: remove the desktop/cups/avahi, and/or a host firewall.
- **OS end of life (Ubuntu 16.04):** options — stay and firewall tightly; in-place to 20.04 (keeps UniFi 7.1.66, still
  unsupported OS without Ubuntu Pro); or a new 24.04 VM with a newer UniFi once the user leaves 7.1. User decides.
- **Leftovers:** NetworkManager still runs dnsmasq (now unused, 3rd resolver line); the install ISO is still mounted
  from the VM's CD drive; the default `java` alternative points at an early-access OpenJDK 9 build (UniFi uses Java 8).
- **Clean up after the user is happy:** the change backups under `/root/claude-backup-20261218` on the host.

## Done

- 2026-12-18 — Controller shell, root and API access working; DNS, NTP, journald, disk warning fixed; UniFi pinned at
  7.1.66 and restarted; Ubuntu upgrade assessed (see CHANGELOG).
