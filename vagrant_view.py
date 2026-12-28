"""Authenticated, explicitly reviewed local Vagrant operations."""
import json
import os
from pathlib import Path
import secrets
import threading
import time
from flask import abort, jsonify, render_template_string, request, session
from provisioning.blueprint import Guest
from providers.vagrant_local import LocalVagrant

def configured():
    path=os.environ.get("ENDERFLEET_VAGRANT_CONFIG")
    if not path: return {}
    data=json.loads(Path(path).read_text())
    if not isinstance(data,dict) or set(data)!={"root","guests"}:
        raise ValueError("Invalid provider configuration")
    root=Path(data["root"]).expanduser()
    if not root.is_absolute() or not root.is_dir():
        raise ValueError("Existing absolute lab root required")
    guests={}
    for name, spec in data["guests"].items():
        g=Guest(name=name,**spec)
        marker=root/g.name/".ef-identity.json"
        expected=json.loads(marker.read_text())["uuid"] if marker.is_file() else None
        guests[name]=(g,expected)
    return root,guests

def install(app,authorize,token):
    pending={}
    lock=threading.Lock()
    @app.get("/vagrant")
    def vagrant_lab_page():
        try:
            cfg=configured()
            names=sorted(cfg[1]) if cfg else []
        except (ValueError,OSError,TypeError,KeyError): names=[]
        return render_template_string(PAGE,names=names,token=token)
    @app.post("/api/vagrant")
    def api():
        authorize()
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or not isinstance(d.get("target"),str): abort(400)
        owner=session.get("role_session")
        if not owner: abort(401)
        try:
            cfg=configured()
            if not cfg or d["target"] not in cfg[1]: abort(403)
            root,guests=cfg
            g,expected=guests[d["target"]]
            if os.environ.get("ENDERFLEET_VAGRANT_WINDOWS_WSL") == "1":
                from providers.windows_wsl import run_windows
                provider=LocalVagrant(root, run_windows)
            else:
                provider=LocalVagrant(root)
            action=d.get("action")
            if action=="preview":
                if set(d)!={"target","action","operation"}: abort(400)
                observed=provider.inspect(g,expected)
                operation=d["operation"]
                valid=((operation=="deploy" and observed["state"]=="absent") or
                       (operation=="start" and observed["state"]=="stopped") or
                       (operation=="recover" and observed["state"]=="partial") or
                       (operation in ("standby","reconcile") and observed["state"]=="running"))
                approval=None
                if valid:
                    approval=secrets.token_urlsafe(32)
                    with lock:
                        now=time.monotonic()
                        for k in list(pending):
                            if pending[k][0]<now: del pending[k]
                        pending[approval]=(now+180,owner,g.digest(),expected,operation,observed)
                return jsonify(observed=observed,operation=operation,approval=approval,
                               allowed=valid,blueprint=g.digest())
            if action!="execute" or set(d)!={"target","action","operation","approval","confirm"}:
                abort(400)
            if d["confirm"]!=g.name or not isinstance(d["approval"],str): abort(403)
            with lock: entry=pending.pop(d["approval"],None)
            if (not entry or entry[0]<time.monotonic() or
                entry[1:5]!=(owner,g.digest(),expected,d["operation"])): abort(403)
            if provider.inspect(g,expected)!=entry[5]: abort(409)
            result=provider.execute(g,d["operation"],expected,g.digest())
            return jsonify(result=result)
        except (ValueError,OSError,KeyError,TypeError,TimeoutError,RuntimeError):
            return jsonify(error="Provider unavailable or identity unverified; inspect before retry"),503
        except __import__("subprocess").SubprocessError:
            return jsonify(error="Provider outcome unknown; inspect before retry"),503

PAGE=r"""<!doctype html><title>Vagrant lifecycle</title>
<body style="background:#101b2b;color:#e1ebfa;font:16px system-ui;padding:2rem">
<a href="/" style="color:#8dc9ff">Fleet overview</a><h1>Vagrant lab lifecycle</h1>
<p>Only operator-declared local projects are eligible. Preview and confirm the exact target.
Halt requests ACPI shutdown and verifies stopped state. No destroy is available.</p>
<select id="target">{% for n in names %}<option>{{n}}</option>{% endfor %}</select>
<select id="op"><option>deploy</option><option>recover</option><option>start</option><option>standby</option><option>reconcile</option></select>
<button id="preview">Preview</button><input id="confirm" placeholder="Type exact target" hidden>
<button id="execute" hidden>Approve operation</button><pre id="out"></pre>
<script>
const token={{token|tojson}}, el=id=>document.getElementById(id);let approval=null,scope=null;
function clear(){approval=null;scope=null;el('confirm').hidden=el('execute').hidden=true}
el('target').onchange=el('op').onchange=clear;
async function post(data){let r=await fetch('/api/vagrant',{method:'POST',headers:{'Content-Type':'application/json','X-Fleet-Token':token},body:JSON.stringify(data)});
if(!r.ok)throw Error('HTTP '+r.status+' · inspect before retry');return r.json()}
el('preview').onclick=async()=>{clear();el('out').textContent='Inspecting…';try{
let s={target:el('target').value,operation:el('op').value};let r=await post({...s,action:'preview'});
el('out').textContent=JSON.stringify(r,null,2);approval=r.approval;scope=s;
el('confirm').hidden=el('execute').hidden=!approval
}catch(e){el('out').textContent=String(e)}};
el('execute').onclick=async()=>{if(!approval||el('confirm').value!==scope.target)return;
let a=approval,s=scope;clear();el('out').textContent='Running…';
try{el('out').textContent=JSON.stringify(await post({...s,action:'execute',approval:a,confirm:el('confirm').value}),null,2)}
catch(e){el('out').textContent=String(e)}};</script></body>"""