#!/usr/bin/env bash
# Prepare a private, disposable Packer input. Requires Debian archive keyring,
# gpgv, curl, xorriso, squashfs-tools, e2fsprogs (including debugfs), qemu-img, ssh-keygen, Python 3.
set -euo pipefail
if [[ $# != 3 ]]; then echo "usage: $0 ISO EXPECTED_SHA256 NEW_PRIVATE_DIRECTORY" >&2; exit 2; fi
iso=$(realpath "$1")
expected=$2
out=$3
[[ $expected =~ ^[a-f0-9]{64}$ && ! -e $out ]] || exit 2
printf '%s  %s\n' "$expected" "$iso" | sha256sum -c -
umask 077
mkdir -m 700 "$out"
out=$(realpath "$out")
mkdir -p "$out"/{media,root,save/upper,save/work,deb,extract}
xorriso -osirrox on -indev "$iso" -extract / "$out/media" >"$out/extract.log" 2>&1
cp "$out/media/"*.sfs "$out/root/"
mkdir -p "$out/root/boot"
cp "$out/media/"{vmlinuz,initrd.gz} "$out/root/boot/"
curl -fsSL https://deb.debian.org/debian/dists/trixie/InRelease -o "$out/InRelease"
gpgv --keyring /usr/share/keyrings/debian-archive-keyring.gpg "$out/InRelease"
curl -fsSL https://deb.debian.org/debian/dists/trixie/main/binary-amd64/Packages.xz -o "$out/Packages.xz"
hash=$(awk '$3=="main/binary-amd64/Packages.xz" && length($1)==64 {print $1}' "$out/InRelease")
[[ $hash =~ ^[a-f0-9]{64}$ ]] || exit 1
printf '%s  %s\n' "$hash" "$out/Packages.xz" | sha256sum -c -
python3 - "$out" <<'PY'
import hashlib, lzma, pathlib, subprocess, sys
d=pathlib.Path(sys.argv[1])
needed={"openssh-server","libwtmpdb0"}
for paragraph in lzma.open(d/"Packages.xz","rt").read().split("\n\n"):
    fields=dict(line.split(": ",1) for line in paragraph.splitlines()
                if ": " in line and not line.startswith(" "))
    if fields.get("Package") not in needed: continue
    p=d/"deb"/(fields["Package"]+".deb")
    subprocess.run(["curl","-fsSL","https://deb.debian.org/debian/"+fields["Filename"],"-o",str(p)],check=True)
    if hashlib.sha256(p.read_bytes()).hexdigest()!=fields["SHA256"]: raise ValueError("Package checksum mismatch")
    subprocess.run(["dpkg-deb","-x",str(p),str(d/"extract")],check=True)
    needed.remove(fields["Package"])
if needed: raise ValueError("Missing packages")
PY
u="$out/save/upper"
mkdir -p "$u"/{etc/rc.d,etc/ssh,root/.ssh,usr/sbin,usr/lib/openssh,usr/lib/x86_64-linux-gnu,opt/ef}
# Preserve the distribution's TCP-wrapper policy and add only the lab gateway.
unsquashfs -cat "$out/media/puppy_trixiepup64_11.4.sfs" etc/hosts.allow > "$u/etc/hosts.allow"
printf '\nsshd: 10.0.2.2\n' >> "$u/etc/hosts.allow"
cp "$out/extract/usr/sbin/sshd" "$u/usr/sbin/"
cp "$out/extract/usr/lib/openssh/"sshd-{auth,session} "$u/usr/lib/openssh/"
cp -a "$out/extract/usr/lib/x86_64-linux-gnu/"libwtmpdb* "$u/usr/lib/x86_64-linux-gnu/"
ssh-keygen -q -t ed25519 -N '' -f "$out/client"
ssh-keygen -q -t ed25519 -N '' -f "$u/etc/ssh/ssh_host_ed25519_key"
chmod 700 "$u/root/.ssh"
cp "$out/client.pub" "$u/root/.ssh/authorized_keys"
chmod 600 "$u/root/.ssh/authorized_keys"
printf 'us\n' > "$u/etc/keymap"
cat > "$u/etc/ssh/sshd_config.ef" <<'EOF'
HostKey /etc/ssh/ssh_host_ed25519_key
Port 22
PermitRootLogin prohibit-password
PasswordAuthentication no
KbdInteractiveAuthentication no
UsePAM no
PubkeyAuthentication yes
AuthorizedKeysFile .ssh/authorized_keys
StrictModes yes
PidFile /run/sshd.pid
Subsystem sftp internal-sftp
EOF
cat > "$u/etc/rc.d/rc.local" <<'EOF'
#!/bin/sh
/opt/ef/start-ssh >/var/log/ef-bootstrap.log 2>&1 &
EOF
script_dir=$(cd -- "$(dirname -- "$0")" && pwd)
cp "$script_dir/puppy-start-ssh.sh" "$u/opt/ef/start-ssh"
printf 'puppy\n' > "$u/opt/ef/firewall-mode"
chmod 755 "$u/etc/rc.d/rc.local" "$u/opt/ef/start-ssh"
# Puppy 1.46 e2fsck cannot read newer ext4 feature flags.
truncate -s 512M "$out/save.4fs"
mkfs.ext4 -q -F -O '^orphan_file,^metadata_csum_seed' -d "$out/save" "$out/save.4fs"
# mkfs -d preserves the builder UID. StrictModes requires root ownership.
{ printf 'set_inode_field / uid 0\nset_inode_field / gid 0\n';
  find "$out/save" -mindepth 1 -printf '/%P\n' | while IFS= read -r p; do
    printf 'set_inode_field %s uid 0\nset_inode_field %s gid 0\n' "$p" "$p"
  done
} > "$out/ownership.commands"
debugfs -w -f "$out/ownership.commands" "$out/save.4fs" > "$out/ownership.log" 2>&1
debugfs -R 'stat /upper/root/.ssh/authorized_keys' "$out/save.4fs" 2>/dev/null | grep -q 'User:     0   Group:     0' || exit 1
cp "$out/save.4fs" "$out/root/trixiepup64save.4fs"
truncate -s 6G "$out/base.raw"
mkfs.ext4 -q -F -O '^orphan_file,^metadata_csum_seed' -d "$out/root" "$out/base.raw"
qemu-img convert -f raw -O qcow2 "$out/base.raw" "$out/base.qcow2"
sha256sum "$out/base.qcow2" > "$out/base.sha256"
echo "Prepared private input. SSH and Salt acceptance are still required."
