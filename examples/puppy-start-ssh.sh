#!/bin/sh
# Isolated QEMU lab only. The verified user-mode gateway is 10.0.2.2.
set -eu
mkdir -p /run/sshd /var/log
chmod 755 /run/sshd
modprobe virtio_pci || true
modprobe virtio_net || true
for n in $(seq 1 45); do
    [ -e /sys/class/net/eth0 ] && break
    sleep 1
done
[ -e /sys/class/net/eth0 ] || { echo "eth0 unavailable" >&2; exit 1; }
ip link set eth0 up
udhcpc -i eth0 -n -q -t 5 || true
for n in $(seq 1 30); do
    ip -4 addr show eth0 | grep -q 'inet ' && break
    sleep 1
done
ip -4 addr show eth0 | grep -q 'inet ' || { echo "No IPv4 lease" >&2; exit 1; }

# Puppy starts rc.services concurrently with rc.local. Its generated firewall
# resets INPUT before adding the tcp_inbound jump. Wait for that active jump.
# The operator must explicitly declare a firewall-free image to use that mode.
mode=$(cat /opt/ef/firewall-mode)
case "$mode" in
    puppy)
        active=false
        for n in $(seq 1 45); do
            if iptables -S INPUT 2>/dev/null | grep -q -- '-j tcp_inbound'; then
                active=true
                break
            fi
            sleep 1
        done
        [ "$active" = true ] || { echo "Puppy firewall not initialized" >&2; exit 1; }
        if ! iptables -C INPUT -i eth0 -s 10.0.2.2/32 -p tcp --dport 22 -j ACCEPT 2>/dev/null; then
            iptables -I INPUT 1 -i eth0 -s 10.0.2.2/32 -p tcp --dport 22 -j ACCEPT
        fi
        iptables -C INPUT -i eth0 -s 10.0.2.2/32 -p tcp --dport 22 -j ACCEPT
        ;;
    none)
        # Only use for an explicitly reviewed firewall-free lab image.
        policy=$(iptables -S INPUT 2>/dev/null | sed -n 's/^-P INPUT //p')
        [ "$policy" = ACCEPT ] || { echo "Firewall-free mode requires INPUT ACCEPT" >&2; exit 1; }
        echo "Firewall-free mode explicitly selected with INPUT ACCEPT" >&2
        ;;
    *) echo "Unrecognized firewall mode" >&2; exit 1 ;;
esac
/usr/sbin/sshd -t -f /etc/ssh/sshd_config.ef
if [ -s /run/sshd.pid ] && kill -0 "$(cat /run/sshd.pid)" 2>/dev/null; then
    echo "Existing sshd process detected; verify its listener"
else
    /usr/sbin/sshd -E /var/log/ef-sshd.log -f /etc/ssh/sshd_config.ef
fi
netstat -lnt | grep -q ':22 ' || { echo "SSH listener missing" >&2; exit 1; }
echo "SSH listener ready; verify pinned key authentication from controller"
