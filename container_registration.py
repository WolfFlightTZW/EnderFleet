"""Explicit owner-only registration for reviewed private Docker fixtures."""
import json,os,stat,subprocess
from pathlib import Path
from container_plans import ContainerPlans
from discovery import discover
from salt_transport import ssh_options

def load(path):
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0))
    with os.fdopen(fd) as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077:
            raise ValueError('Registration must be owner-only')
        return json.load(f)

def configure(path,workspace):
    cfg=load(path)
    if not isinstance(cfg,dict) or not isinstance(cfg.get('sites'),dict):raise ValueError('Invalid registration')
    salt_root=Path(cfg['salt_config']);workspace=Path(workspace)
    if not salt_root.is_absolute() or not workspace.is_absolute() or not workspace.is_dir():
        raise ValueError('Absolute existing paths required')
    s=workspace.stat()
    if workspace.is_symlink() or s.st_uid!=os.getuid() or s.st_mode&0o077:raise ValueError('Unsafe workspace')
    def inventory():
        return {r['id']:dict(transports={r['transport']:str(salt_root)})
                for r in discover(salt_root)['targets']}
    def saltcmd(root,target,transport,function,args):
        if root!=str(salt_root) or target not in inventory() or function!='cmd.run_all':
            raise ValueError('Unregistered Salt request')
        base=['salt-ssh' if transport=='salt-ssh' else 'salt','-c',root,'--out=json']
        if transport=='salt-ssh':base+=ssh_options()
        elif transport!='salt-minion':raise ValueError('Invalid transport')
        return subprocess.run(base+['-L',target,function,*args],capture_output=True,text=True,
                              timeout=180,stdin=subprocess.DEVNULL)
    return ContainerPlans(cfg['sites'],saltcmd,inventory,workspace)
