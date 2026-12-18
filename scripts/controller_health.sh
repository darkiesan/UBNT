#!/bin/sh
# Read-only Linux health check of the UniFi controller host (also fine on any Ubuntu/Debian host; UniFi parts are skipped
# when UniFi is absent). Run it as root on the host, from the repo root on the jumphost:
#   ~/.avdenv/bin/python scripts/controller_cmd.py --sudo --timeout 180 "$(cat scripts/controller_health.sh)"
# Changes nothing. Sections: load/memory/OOM, disks/inodes/fs state, failed units, top processes, time sync, DNS,
# network errors, listening sockets, updates/reboot, last logins, logrotate/journal, UniFi service/logs/backups/cert.
echo "=== host"; hostname; . /etc/os-release; echo "$PRETTY_NAME, kernel $(uname -r)"; uptime; echo "cpus: $(nproc)"
echo "=== memory (MB)"; free -m | sed -n 1,3p; echo "OOM kills in kernel log: $(dmesg 2>/dev/null | grep -ciE 'out of memory|oom-killer')"
echo "=== disks"; df -hT -x tmpfs -x devtmpfs -x squashfs; df -i / | tail -1
echo "kernel disk/fs errors: $(dmesg 2>/dev/null | grep -ciE 'ext4-fs error|i/o error|remount.*read-only')"
R=$(findmnt -no SOURCE /); tune2fs -l "$R" 2>/dev/null | grep -E 'Filesystem state|Last checked'
echo "=== systemd"; systemctl is-system-running; systemctl --failed --no-legend --no-pager | head -10
echo "=== top memory"; ps -eo pid,user,pcpu,pmem,rss,etime,comm --sort=-rss | head -6
echo "=== time"; date; timedatectl | grep -E 'NTP|synchronized|Time zone'; cat /etc/systemd/timesyncd.conf.d/*.conf 2>/dev/null | grep -E '^(NTP|FallbackNTP)='
echo "=== DNS"; grep -E '^(nameserver|search)' /etc/resolv.conf; for n in archive.ubuntu.com fw-update.ubnt.com; do printf '%-22s %s\n' $n "$(getent ahostsv4 $n | head -1 | awk '{print $1}')"; done
echo "=== network"; ip -4 -o addr show scope global | awk '{print $2,$4}'; ip route | grep default
ip -s link show | awk '/^[0-9]+:/{i=$2} /RX:/{getline; rx="rx_err="$3" rx_drop="$4} /TX:/{getline; print i, rx, "tx_err="$3" tx_drop="$4}'
echo "=== listening"; ss -tulnp | awk 'NR>1{split($NF,a,"\""); print $1,$5,a[2]}' | sort -u
echo "=== updates"; /usr/lib/update-notifier/apt-check --human-readable 2>/dev/null | head -3; [ -f /var/run/reboot-required ] && echo "REBOOT REQUIRED" || echo "no reboot pending"
echo "held packages: $(apt-mark showhold | tr '\n' ' ')"
echo "apt lists newest: $(ls -t /var/lib/apt/lists/*InRelease 2>/dev/null | head -1 | xargs -r stat -c %y | cut -c1-16)"
echo "=== logins"; last -n 5 | head -5; echo "failed SSH passwords in auth.log: $(grep -c 'Failed password' /var/log/auth.log 2>/dev/null)"
echo "=== logs"; echo "logrotate last run: $(stat -c %y /var/lib/logrotate/status 2>/dev/null | cut -c1-16)"; journalctl --disk-usage 2>/dev/null; du -sh /var/log 2>/dev/null
if [ -d /usr/lib/unifi ]; then
  echo "=== UniFi"; echo "package: $(dpkg-query -W -f '${Version}' unifi 2>/dev/null), service $(systemctl is-active unifi), web: $(curl -sk -m 5 https://127.0.0.1:8443/status | grep -o '"up":[a-z]*')"
  L=/usr/lib/unifi/logs/server.log; echo "server.log: $(grep -c ' ERROR ' $L) ERROR lines, $(grep -c UnknownHost $L) name lookup failures"
  grep ' ERROR ' $L | sed -E 's/^\[[^]]*\] //; s/[0-9a-f]{2}(:[0-9a-f]{2}){5}/MAC/g; s/[0-9]+s ago/Ns ago/; s/last_seen=[0-9]+/last_seen=N/g' | cut -c1-110 | sort | uniq -c | sort -rn | head -5
  echo "latest autobackup: $(ls -t /usr/lib/unifi/data/backup/autobackup/*.unf 2>/dev/null | head -1 | xargs -r stat -c '%y %s bytes' | cut -c1-16,36-)"
  du -sh /usr/lib/unifi/data/db 2>/dev/null
  echo | timeout 8 openssl s_client -connect 127.0.0.1:8443 2>/dev/null | openssl x509 -noout -enddate 2>/dev/null | sed 's/^/web cert /'
fi
