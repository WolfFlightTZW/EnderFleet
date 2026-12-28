"""Opt-in authenticated disposable Docker acceptance fixture."""
import os
import secrets
import subprocess
import threading
import time
from flask import abort,jsonify,render_template_string,request,session
from providers.docker_lab import DockerLab,IMAGE

def configured():
    root=os.environ.get("ENDERFLEET_DOCKER_LAB_ROOT")
    if not root: raise ValueError("Docker lab disabled")
    return DockerLab(root,sudo=os.environ.get("ENDERFLEET_DOCKER_LAB_SUDO")=="1")

def install(app,authorize,token):
    pending={}; lock=threading.Lock()
    @app.get("/docker-lab")
    def docker_lab_page():
        return render_template_string(PAGE,token=token)
    @app.post("/api/docker-lab")
    def docker_lab_api():
        authorize()
        owner=session.get("role_session")
        if not owner: abort(401)
        data=request.get_json(silent=True)
        if not isinstance(data,dict): abort(400)
        try:
            lab=configured()
            if data=={"action":"proof"}: return jsonify(lab.proof())
            if set(data)=={"action","operation"} and data["action"]=="preview":
                op=data["operation"]
                if op not in ("deploy","reconcile","standby","start","remove"): abort(400)
                obs=lab.inspect()
                allowed=(op=="deploy" and obs["state"]=="absent" or
                         op in ("reconcile","standby") and obs["state"]=="running" or
                         op in ("start","remove") and obs["state"]=="stopped")
                approval=None
                if allowed:
                    approval=secrets.token_urlsafe(32)
                    with lock:
                        now=time.monotonic()
                        for k in list(pending):
                            if pending[k][0]<now: del pending[k]
                        pending[approval]=(now+180,owner,op,obs)
                return jsonify(observed=obs,operation=op,allowed=allowed,approval=approval,
                               image=IMAGE,network="none",memory="128 MiB",cpus=0.5)
            if set(data)!={"action","operation","approval","confirm"} or data["action"]!="execute":
                abort(400)
            if data["confirm"]!="ef-v02-disposable-web" or not isinstance(data["approval"],str): abort(403)
            with lock: entry=pending.pop(data["approval"],None)
            if not entry or entry[0]<time.monotonic() or entry[1:3]!=(owner,data["operation"]):
                abort(403)
            return jsonify(result=lab.execute(data["operation"],entry[3]))
        except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError):
            return jsonify(error="Lab unavailable or outcome unverified; inspect before retry"),503

PAGE=r"""<!doctype html><title>Disposable Docker lab</title><body style="font:16px system-ui">
<a href="/">Fleet overview</a><h1>Disposable Docker lab</h1>
<p>Fixed synthetic target. Review each operation. Removal requires a stopped owned container.</p>
<select id="op"><option>deploy</option><option>reconcile</option><option>standby</option><option>start</option><option>remove</option></select>
<button id="preview">Preview</button><input id="confirm" hidden placeholder="Exact target name">
<button id="execute" hidden>Approve</button><button id="proof">HTTP proof</button><pre id="out"></pre>
<script>
const token={{token|tojson}}, el=id=>document.getElementById(id);let pending=null;
function clear(){pending=null;el('confirm').hidden=el('execute').hidden=true;el('confirm').value=''}
async function post(data){let r=await fetch('/api/docker-lab',{method:'POST',headers:{'Content-Type':'application/json','X-Fleet-Token':token},body:JSON.stringify(data)});return r.text()}
el('op').onchange=clear;
el('preview').onclick=async()=>{clear();try{let operation=el('op').value;
let raw=await post({action:'preview',operation});el('out').textContent=raw;let r=JSON.parse(raw);
if(r.approval){pending={operation,approval:r.approval};el('confirm').hidden=el('execute').hidden=false}}
catch(e){el('out').textContent=String(e)}};
el('execute').onclick=async()=>{if(!pending)return;let p=pending,confirm=el('confirm').value;clear();
el('out').textContent=await post({...p,confirm,action:'execute'})};
el('proof').onclick=async()=>{el('out').textContent=await post({action:'proof'})};
</script></body>"""
