"""Advisory evidence only. Live probes remain authoritative."""
import json
from pathlib import Path

def lookup(path, *, os, release, arch, provider, salt):
    data=json.loads(Path(path).read_text())
    if data.get('schema')!=1:raise ValueError('Unsupported compatibility schema')
    matches=[row for row in data['entries'] if all(row.get(k)==v for k,v in
        dict(os=os,release=release,arch=arch,provider=provider,salt=salt).items())]
    if len(matches)>1:raise ValueError('Ambiguous compatibility evidence')
    return matches[0] if matches else None

def controller_version():
    """Read the installed controller version without assuming a release."""
    try:
        from salt.version import __version__
        return str(__version__)
    except ImportError:
        return 'unknown'

def preferred_paths(paths, evidence):
    """Reorder only approved paths using exact, verified Thin evidence."""
    import re
    paths=list(paths)
    version=(evidence or {}).get('python')
    if not evidence or evidence.get('thin') is not True or not version:
        return paths
    if not isinstance(version,str) or not re.fullmatch(r'3\.\d+(?:\.\d+)?',version):
        return paths
    prefix='python'+'.'.join(version.split('.')[:2])
    return sorted(paths,key=lambda p:p.rsplit('/',1)[-1]!=prefix)
