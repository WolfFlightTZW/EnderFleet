"""Authenticated, bounded service diagnostics for enrolled Salt targets."""
import re
import json
import os
import shlex
import subprocess
from datetime import datetime, timezone
from flask import abort, jsonify, render_template_string, request
from discovery import discover
from salt_transport import ssh_options
from remediation_evidence import recent_evidence


def inspect_service(config, target, transport, service):
    if not isinstance(service,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.@-]{0,79}",service):
        raise ValueError("Invalid service")
    inv=discover(config)
    if (transport not in ("salt-minion","salt-ssh") or target in inv.get("duplicates",[])
        or {"id":target,"transport":transport} not in inv["targets"]):
        raise ValueError("Unknown or ambiguous target")
    cmd=["salt-ssh" if transport=="salt-ssh" else "salt","-c",str(config),"--out=json"]
    if transport=="salt-ssh": cmd+=ssh_options()
    else: cmd+=["-t","10"]
    def query(fn,*args):
        p=subprocess.run(cmd+["-L",target,fn,*args],capture_output=True,text=True,
                         timeout=45,stdin=subprocess.DEVNULL)
        try: value=json.loads(p.stdout).get(target)
        except (ValueError,AttributeError): value=None
        if isinstance(value,dict) and "parsed" in value and "retcode" in value:
            return dict(returncode=value["retcode"],value=value["parsed"])
        return dict(returncode=p.returncode,value=value)
    status=query("service.status",service)
    if status["returncode"] != 0 or not isinstance(status["value"],bool):
        return dict(target=target,transport=transport,service=service,
            checked=datetime.now(timezone.utc).isoformat(),status=status,
            journal=None,warning="Status unavailable; inspect the Salt job before retrying.")
    # Fixed read-only journal command. Service is validated above and the
    # remote command is passed with python_shell=False.
    journal=query("cmd.run_all",shlex.join(["journalctl","-u",service,"-n","30",
                  "--no-pager","-o","short-iso"]),"python_shell=False")
    value=journal.get("value")
    if isinstance(value,dict):
        journal["value"]={k:str(value.get(k,""))[-6000:] for k in ("stdout","stderr")}
        journal["value"]["retcode"]=value.get("retcode")
    else: journal["value"]=None
    return dict(target=target,transport=transport,service=service,
        checked=datetime.now(timezone.utc).isoformat(),status=status,
        journal=journal, warning="Journal excerpts may contain sensitive information.")


def install(app, config, authorize, token):
    @app.get("/service-diagnostics")
    def service_diagnostics_page():
        inv=discover(config)
        targets=[t for t in inv["targets"] if t["id"] not in inv.get("duplicates",[])]
        return render_template_string(PAGE,token=token,targets=targets)

    @app.post("/api/service-diagnostics")
    def service_diagnostics_api():
        authorize()
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"target","transport","service"}: abort(400)
        try:
            result=inspect_service(config,**d)
            directory=os.environ.get("ENDERFLEET_REMEDIATION_EVIDENCE")
            result["history"]=recent_evidence(directory,d["target"]) if directory else []
            return jsonify(result)
        except (ValueError,TypeError,OSError,TimeoutError,subprocess.SubprocessError):
            return jsonify(error="Diagnostic unavailable or target not enrolled"),400


PAGE="""<!doctype html><title>Service diagnostics</title><a href="/">Fleet</a>
<h1>Service diagnostics</h1><p>Read-only status on one enrolled target. Journal output may contain sensitive data.</p>
<label>Enrolled target <select id="target">{% for t in targets %}<option value="{{loop.index0}}">{{t.id}} · {{t.transport}}</option>{% endfor %}</select></label>
<label>Service <input id="service"></label><button id="run">Check service</button>
<pre id="out" aria-live="polite"></pre><a href="/console">Scoped Salt console</a>
<script>
const token={{token|tojson}},targets={{targets|tojson}},el=id=>document.getElementById(id);
const params=new URLSearchParams(location.search);
let ix=targets.findIndex(t=>t.id===params.get('target')&&t.transport===params.get('transport'));
if(ix>=0)el('target').value=String(ix);
el('service').value=params.get('service')||'';
el('run').onclick=async()=>{el('run').disabled=true;el('out').textContent='Checking…';
try{let r=await fetch('/api/service-diagnostics',{method:'POST',headers:{'Content-Type':'application/json',
'X-Fleet-Token':token},body:JSON.stringify({target:targets[Number(el('target').value)]?.id,transport:targets[Number(el('target').value)]?.transport,service:el('service').value})});
if(!r.ok)throw Error('HTTP '+r.status);el('out').textContent=JSON.stringify(await r.json(),null,2)}
catch(e){el('out').textContent=String(e)}finally{el('run').disabled=false}};
</script>"""
