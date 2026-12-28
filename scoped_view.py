"""Authenticated, reviewed lifecycle for operator-enrolled local lab resources."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import threading
import time
from flask import abort, jsonify, render_template_string, request, session
from providers.scoped import ScopedProvider

def configured():
    path=os.environ.get("ENDERFLEET_SCOPED_PROVIDERS")
    if not path: return {}
    data=json.loads(Path(path).read_text())
    if not isinstance(data,dict) or len(data)>100: raise ValueError("Invalid inventory")
    return {name:ScopedProvider(**spec) for name,spec in data.items()}

def install(app,authorize,token):
    pending={}
    lock=threading.Lock()
    @app.get("/scoped-providers")
    def scoped_page():
        try: names=sorted(configured())
        except (OSError,ValueError,TypeError): names=[]
        return render_template_string(PAGE,names=names,token=token)

    @app.post("/api/scoped-providers")
    def scoped_api():
        authorize()
        owner=session.get("role_session")
        if not owner: abort(401)
        d=request.get_json(silent=True)
        if not isinstance(d,dict): abort(400)
        try:
            providers=configured()
            name=d.get("target")
            if not isinstance(name,str) or name not in providers: abort(403)
            provider=providers[name]
            if d.get("action")=="preview":
                if set(d)!={"target","action","operation"}: abort(400)
                operation=d["operation"]
                if operation not in ("start","standby","reconcile"): abort(400)
                observed=provider.inspect()
                allowed=(operation in ("standby","reconcile") and observed["state"]=="running"
                         or operation=="start" and observed["state"]=="stopped")
                approval=None
                if allowed:
                    approval=secrets.token_urlsafe(32)
                    with lock:
                        now=time.monotonic()
                        for k in list(pending):
                            if pending[k][0]<now: del pending[k]
                        pending[approval]=(now+180,owner,name,operation,observed)
                return jsonify(observed=observed,allowed=allowed,approval=approval)
            if set(d)!={"target","action","operation","approval","confirm"} or d["action"]!="execute":
                abort(400)
            if d["confirm"]!=name or not isinstance(d["approval"],str): abort(403)
            with lock: entry=pending.pop(d["approval"],None)
            if not entry or entry[0]<time.monotonic() or entry[1:4]!=(owner,name,d["operation"]):
                abort(403)
            return jsonify(result=provider.execute(d["operation"],entry[4]))
        except (ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError):
            return jsonify(error="Provider unavailable or outcome unverified; inspect before retry"),503

PAGE=r"""<!doctype html><title>Scoped providers</title><body style="font:16px system-ui">
<a href="/">Fleet overview</a><h1>Scoped provider lifecycle</h1>
<p>Only operator-enrolled resource identities are eligible. No create or delete.</p>
<select id="target">{% for n in names %}<option>{{n}}</option>{% endfor %}</select>
<select id="operation"><option>reconcile</option><option>start</option><option>standby</option></select>
<button id="preview">Preview</button><input id="confirm" placeholder="Exact target name" hidden>
<button id="execute" hidden>Approve</button><pre id="out"></pre>
<script>
const token={{token|tojson}}, el=id=>document.getElementById(id);let pending=null;
function clear(){pending=null;el('confirm').hidden=el('execute').hidden=true;el('confirm').value=''}
el('target').onchange=el('operation').onchange=clear;
async function post(data){let r=await fetch('/api/scoped-providers',{method:'POST',headers:{'Content-Type':'application/json','X-Fleet-Token':token},body:JSON.stringify(data)});
if(!r.ok)throw Error('HTTP '+r.status+' · inspect before retry');return r.json()}
el('preview').onclick=async()=>{clear();el('out').textContent='Inspecting…';try{
let target=el('target').value,operation=el('operation').value,r=await post({target,operation,action:'preview'});
el('out').textContent=JSON.stringify(r,null,2);if(r.approval){pending={target,operation,approval:r.approval};el('confirm').hidden=el('execute').hidden=false}}
catch(e){el('out').textContent=String(e)}};
el('execute').onclick=async()=>{if(!pending||el('confirm').value!==pending.target)return;
let p=pending,confirm=el('confirm').value;clear();el('out').textContent='Running…';try{
el('out').textContent=JSON.stringify(await post({...p,confirm,action:'execute'}),null,2)}
catch(e){el('out').textContent=String(e)}};
</script></body>"""
