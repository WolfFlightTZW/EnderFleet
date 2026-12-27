"""Explicit operator-selected Salt SSH options. Host verification is mandatory."""
import os

def ssh_options():
    opts = ["--rand-thin-dir", "--ssh-option=PreferredAuthentications=publickey",
            "--ssh-option=ControlPath=none", "--ssh-option=BatchMode=yes",
            "--ssh-option=StrictHostKeyChecking=yes"]
    known = os.environ.get("ENDERFLEET_SSH_KNOWN_HOSTS")
    if known:
        from pathlib import Path
        path = Path(known).expanduser()
        if not path.is_absolute() or not path.is_file() or any(c in str(path) for c in "\r\n "):
            raise ValueError("Known-hosts file must be an existing absolute path without spaces")
        opts.append("--ssh-option=UserKnownHostsFile=" + str(path))
    if os.environ.get("ENDERFLEET_SALT_SSH_SUDO") == "1":
        opts.append("--sudo")
    return opts