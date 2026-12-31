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

def runtime_requirements(salt_version, bundle_features):
    # Features are detected from the actual controller bundle, not distro names.
    if not salt_version or not isinstance(bundle_features,dict):
        raise ValueError('Unknown Salt bundle requirements')
    return dict(minimum=tuple(bundle_features['minimum']),
                union_required=bundle_features.get('union_types') is True)

def controller_version():
    """Read the installed controller version without assuming a release."""
    try:
        from salt.version import __version__
        return str(__version__)
    except ImportError:
        return 'unknown'
