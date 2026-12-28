"""Opt-in WSL bridge to locally installed Windows lab providers.

Only the provider's fixed command shapes are accepted. No user command shell,
remote credentials, automatic installation or network transport is involved.
"""
import base64
from pathlib import Path
import re
import subprocess
import tempfile

TOOLS = {
    "VBoxManage": r"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe",
    "vagrant": r"C:\Program Files\Vagrant\bin\vagrant.exe",
}
POWERSHELL = "/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"

def windows_path(path):
    p = str(Path(path).resolve())
    m = re.fullmatch(r"/mnt/([a-z])(/.*)", p)
    if not m or any(c in m[2] for c in "\r\n"):
        raise ValueError("Provider project must be on a Windows drive")
    return m[1].upper()+":" + m[2].replace("/", "\\")

def allowed(args):
    if args == ["VBoxManage","list","vms"] or args == ["vagrant","box","list","--machine-readable"]:
        return True
    if len(args)==4 and args[:2]==["VBoxManage","showvminfo"] and args[3]=="--machinereadable":
        return bool(re.fullmatch(r"[0-9a-f-]{36}",args[2]))
    if len(args)==3 and args[:2]==["VBoxManage","controlvm"] and args[2]=="acpipowerbutton":
        return False
    if len(args)==4 and args[:2]==["VBoxManage","startvm"] and args[3]=="--type=headless":
        return bool(re.fullmatch(r"[0-9a-f-]{36}",args[2]))
    if len(args)==4 and args[:2]==["VBoxManage","controlvm"] and args[3]=="acpipowerbutton":
        return bool(re.fullmatch(r"[0-9a-f-]{36}",args[2]))
    return args == ["vagrant","up","--provider=virtualbox","--no-provision"]

def run_windows(args, **kwargs):
    import json
    if not allowed(args):
        raise ValueError("Unsupported provider invocation")
    cwd=kwargs.pop("cwd",None)
    # All values are serialized as data. The executable is selected from a fixed map.
    payload={"exe":TOOLS[args[0]],"args":args[1:],"cwd":windows_path(cwd) if cwd else None}
    data=base64.b64encode(json.dumps(payload).encode()).decode()
    script=(
        "$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';"
        "[Console]::OutputEncoding=New-Object System.Text.UTF8Encoding($false);"
        "$p=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('"+data+"'))|ConvertFrom-Json;"
        "if($p.cwd){Set-Location -LiteralPath $p.cwd};"
        "$a=@($p.args); & $p.exe @a; exit $LASTEXITCODE"
    )
    encoded=base64.b64encode(script.encode("utf-16le")).decode()
    # VirtualBox children can inherit pipe handles on Windows. Files avoid
    # waiting for EOF from a long-running VM after the launcher exits.
    timeout=kwargs.pop("timeout",300)
    kwargs.pop("capture_output",None)
    kwargs.pop("text",None)
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        p=subprocess.run([POWERSHELL,"-NoProfile","-NonInteractive","-EncodedCommand",encoded],
                         stdout=out,stderr=err,timeout=timeout,**kwargs)
        out.seek(0); err.seek(0)
        return subprocess.CompletedProcess(p.args,p.returncode,
                   out.read(2_000_001).decode("utf-8",errors="replace"),
                   err.read(2_000_001).decode("utf-8",errors="replace"))
