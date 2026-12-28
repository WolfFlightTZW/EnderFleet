"""Reviewed local provider lifecycle. Disabled until an operator configures it."""
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import threading
import time
from flask import abort, jsonify, render_template_string, request, session
from providers.qemu_lab import QemuLab
from providers.vmware_direct import VMwareDirect
from providers.scoped import identifier


def configured():
    path = os.environ.get("ENDERFLEET_DIRECT_LABS")
    if not path:
        return {}
    data = json.loads(Path(path).read_text())
    if not isinstance(data, dict) or len(data)>20:
        raise ValueError("Invalid lab configuration")
    labs={}
    for name,spec in data.items():
        identifier(name)
        spec=dict(spec)
        kind=spec.pop("provider")
        if kind=="qemu":
            labs[name]=QemuLab(name=name,**spec)
        elif kind=="vmware":
            labs[name]=VMwareDirect(name=name,**spec)
        else:
            raise ValueError("Unsupported provider")
    return labs


def install(app, authorize, token):
    pending={}
    lock=threading.Lock()

    @app.get("/direct-labs")
    def direct_labs():
        try: names=sorted(configured())
        except (ValueError,TypeError,KeyError,OSError): names=[]
        return render_template_string(PAGE,names=names,token=token)

    @app.post("/api/direct-labs")
    def direct_api():
        authorize()
        owner=session.get("role_session")
        if not owner: abort(401)
        d=request.get_json(silent=True)
        if not isinstance(d,dict): abort(400)
        try:
            labs=configured()
            name=d.get("target")
            if not isinstance(name,str) or name not in labs: abort(403)
            lab=labs[name]
            op=d.get("operation")
            if op not in ("deploy","reconcile","start","standby"): abort(400)
            if d.get("action")=="preview":
                if set(d)!={"target","operation","action"}: abort(400)
                obs=lab.inspect()
                allowed=((op=="deploy" and obs["state"]=="absent") or
                         (op=="reconcile" and obs["state"]=="running") or
                         (op=="start" and obs["state"] in ("stopped","pending-first-start")) or
                         (op=="standby" and obs["state"]=="running"))
                approval=None
                if allowed:
                    approval=secrets.token_urlsafe(32)
                    with lock:
                        now=time.monotonic()
                        for k in list(pending):
                            if pending[k][0]<now: del pending[k]
                        pending[approval]=(now+180,owner,name,op,obs,hashlib.sha256(Path(os.environ["ENDERFLEET_DIRECT_LABS"]).read_bytes()).hexdigest())
                return jsonify(observed=obs,allowed=allowed,approval=approval,
                    provider=type(lab).__name__,operation=op,
                    scope="Configured local lab only. No deletion or external network changes.")
            if set(d)!={"target","operation","action","approval","confirm"} or d["action"]!="execute":
                abort(400)
            if d["confirm"]!=name or not isinstance(d["approval"],str): abort(403)
            with lock: entry=pending.pop(d["approval"],None)
            if not entry or entry[0]<time.monotonic() or entry[1:4]!=(owner,name,op): abort(403)
            # Bind approval to the entire current operator configuration.
            if entry[5]!=hashlib.sha256(Path(os.environ["ENDERFLEET_DIRECT_LABS"]).read_bytes()).hexdigest(): abort(409)
            return jsonify(result=lab.execute(op,entry[4]))
        except (ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError):
            return jsonify(error="Provider outcome unverified. Inspect before retry."),503

PAGE=r"""<!doctype html><title>Direct lab providers</title><body style="font:16px system-ui;padding:2rem">
<a href="/">Fleet overview</a><h1>Direct lab providers</h1>
<p>Operator-configured local resources. Review the exact identity and operation. No deletion is exposed.</p>
<select id="target">{% for n in names %}<option>{{n}}</option>{% endfor %}</select>
<select id="op"><option>reconcile</option><option>deploy</option><option>start</option><option>standby</option></select>
<button id="preview">Preview</button><input id="confirm" hidden placeholder="Exact target">
<button id="execute" hidden>Approve operation</button><pre id="out"></pre>
<script>
const token={{token|tojson}}, el=id=>document.getElementById(id);let pending=null;
function clear(){pending=null;el('confirm').hidden=el('execute').hidden=true;el('confirm').value=''}
async function post(d){let r=await fetch('/api/direct-labs',{method:'POST',headers:{'Content-Type':'application/json','X-Fleet-Token':token},body:JSON.stringify(d)});
if(!r.ok)throw Error('HTTP '+r.status+' · inspect before retry');return r.json()}
el('target').onchange=el('op').onchange=clear;
el('preview').onclick=async()=>{clear();el('out').textContent='Inspecting…';try{
let target=el('target').value,operation=el('op').value,r=await post({target,operation,action:'preview'});
el('out').textContent=JSON.stringify(r,null,2);if(r.approval){pending={target,operation,approval:r.approval};el('confirm').hidden=el('execute').hidden=false}}
catch(e){el('out').textContent=String(e)}};
el('execute').onclick=async()=>{if(!pending||el('confirm').value!==pending.target)return;
let p=pending,confirm=el('confirm').value;clear();el('out').textContent='Running…';try{
el('out').textContent=JSON.stringify(await post({...p,confirm,action:'execute'}),null,2)}
catch(e){el('out').textContent=String(e)}};
</script></body>"""
