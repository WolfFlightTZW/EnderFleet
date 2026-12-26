"""Public key fingerprint helper. No enrollment or private key access."""
import base64
import hashlib

def fingerprint(public_key):
    parts = public_key.strip().split()
    if len(parts) < 2 or parts[0] not in ("ssh-ed25519", "ssh-rsa", "ecdsa-sha2-nistp256"):
        raise ValueError("Invalid host public key")
    raw = base64.b64decode(parts[1], validate=True)
    return "SHA256:" + base64.b64encode(hashlib.sha256(raw).digest()).decode().rstrip("=")
