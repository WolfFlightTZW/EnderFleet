"""Read-only durable guest disk identity for Linux provider recovery.

Enroll only after operator review of the existing VM manifest. Device numbers
are diagnostic only because Linux may renumber a filesystem at boot.
"""
import hashlib
import json
from pathlib import Path
import stat
import subprocess
import uuid


def identity(path, vm_uuid, launch_args, mount_probe=None):
    p=Path(path)
    if not p.is_absolute() or p.is_symlink() or p.resolve()!=p:
        raise ValueError('Canonical regular file path required')
    s=p.stat()
    if not stat.S_ISREG(s.st_mode):raise ValueError('Regular file required')
    uuid.UUID(vm_uuid)
    if not isinstance(launch_args,list) or not launch_args or not all(isinstance(x,str) for x in launch_args):
        raise ValueError('Reviewed launch arguments required')
    if mount_probe is None:
        def mount_probe(path):
            proc=subprocess.run(['findmnt','-J','-T',str(path),'-o','TARGET,FSTYPE,UUID,FSROOT'],
                check=True,capture_output=True,text=True,timeout=10)
            return json.loads(proc.stdout)['filesystems'][0]
    mount=mount_probe(p)
    if not all(isinstance(mount.get(k),str) and mount[k] for k in ('target','fstype','uuid','fsroot')):
        raise ValueError('Stable filesystem identity unavailable')
    return dict(path=str(p),inode=s.st_ino,uid=s.st_uid,filesystem_uuid=mount['uuid'],
        filesystem_type=mount['fstype'],mount=mount['target'],fsroot=mount['fsroot'],
        vm_uuid=vm_uuid,launch_sha256=hashlib.sha256(json.dumps(launch_args,separators=(',',':')).encode()).hexdigest())


def verify(record,current):
    if not isinstance(record,dict) or not isinstance(current,dict) or record!=current:
        raise ValueError('Guest disk, filesystem or launch identity changed')
    return True
