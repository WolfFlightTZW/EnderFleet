"""Opt-in libvirt session lab controls. Every write requires a reviewed token."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import threading
import time
from flask import abort, jsonify, render_template_string, request, session
from providers.qemu_lab import QemuLab

def configured():
    path=os.environ.get("ENDERFLEET_QEMU_LAB_CONFIG")
    if not path: raise ValueError("QEMU lab disabled")
    cfg=json.loads(Path(path).read_text())
    required={"root","base","sha512","port","name"}
    if not required<=set(cfg) or set(cfg)-required-{"os_profile"}: raise ValueError("Invalid configuration")
    return QemuLab(**cfg)

def install(app,authorize,token):
    pending={}; lock=threading.Lock()
    @app.get("/qemu-lab")
    def qemu_lab_page(): return render_template_string(PAGE,token=token)
    @app.post("/api/qemu-lab")
    def qemu_lab_api():
        authorize()
        owner=session.get("role_session")
        if not owner: abort(401)
        data=request.get_json(silent=True)
        if not isinstance(data,dict): abort(400)
        try:
            lab=configured()
            if data=={"action":"proof"}:
                return jsonify(body=lab.ssh("cat /opt/enderfleet-demo/message.txt"),
                               checksum=lab.ssh("sha256sum /opt/enderfleet-demo/message.txt"))
            if data=={"action":"ping"}: return jsonify(raw=lab.salt("test.ping"))
            if data=={"action":"role-preview"}:
                obs=lab.inspect()
                if obs["state"]!="running": abort(409)
                parsed=json.loads(lab.salt("state.apply","file_lab","test=True"))
                states=parsed.get(lab.name)
                if not isinstance(states,dict) or not states or any(
                    not isinstance(v,dict) or v.get("result") is False for v in states.values()):
                    raise ValueError("Invalid preview")
                approval=secrets.token_urlsafe(32)
                with lock:
                    now=time.monotonic()
                    for k in list(pending):
                        if pending[k][0]<now: del pending[k]
                    pending[approval]=(now+180,owner,"role-apply",obs)
                return jsonify(raw=parsed,approval=approval)
            if data.get("action")=="role-apply":
                if set(data)!={"action","approval","confirm"} or data["confirm"]!=lab.name or not isinstance(data["approval"],str): abort(403)
                with lock: entry=pending.pop(data["approval"],None)
                if not entry or entry[0]<time.monotonic() or entry[1:3]!=(owner,"role-apply") or lab.inspect()!=entry[3]: abort(403)
                return jsonify(raw=json.loads(lab.salt("state.apply","file_lab")))
            if set(data)=={"action","operation"} and data["action"]=="preview":
                op=data["operation"]
                if op not in ("deploy","reconcile","start","standby"): abort(400)
                obs=lab.inspect()
                allowed=(op=="deploy" and obs["state"]=="absent" or
                    op in ("reconcile","standby") and obs["state"]=="running" or
                    op=="start" and obs["state"]=="stopped")
                approval=None
                if allowed:
                    approval=secrets.token_urlsafe(32)
                    with lock:
                        now=time.monotonic()
                        for k in list(pending):
                            if pending[k][0]<now: del pending[k]
                        pending[approval]=(now+180,owner,op,obs)
                return jsonify(observed=obs,operation=op,allowed=allowed,approval=approval,
                               compatibility=lab.compatibility(),
                               resources={"cpus":1,"memory_mib":2048,"disk_gib":12},
                               network="user-mode loopback SSH only")
            if set(data)!={"action","operation","approval","confirm"} or data["action"]!="execute": abort(400)
            if data["confirm"]!=lab.name or not isinstance(data["approval"],str): abort(403)
            with lock: entry=pending.pop(data["approval"],None)
            if not entry or entry[0]<time.monotonic() or entry[1:3]!=(owner,data["operation"]): abort(403)
            return jsonify(result=lab.execute(data["operation"],entry[3]))
        except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError):
            return jsonify(error="Lab unavailable or outcome unverified; inspect before retry"),503

PAGE=r"""<!doctype html><title>QEMU lab</title><body style="font:16px system-ui;padding:2rem">
<a href="/">Fleet overview</a><h1>QEMU session lab</h1>
<p>Opt-in isolated guest. Review the exact resource and type its name to approve. No deletion.</p>
<select id="op"><option>deploy</option><option>reconcile</option><option>start</option><option>standby</option></select>
<button id="preview">Preview</button><input id="confirm" hidden placeholder="Exact guest name">
<button id="execute" hidden>Approve</button><button id="ping">Salt ping</button><button id="role">Preview file role</button><input id="roleconfirm" hidden placeholder="Exact guest name"><button id="apply" hidden>Approve file role</button><button id="proof">Verify file</button><pre id="out"></pre>
<script>
const token={{token|tojson}}, el=id=>document.getElementById(id);let pending=null;
function clear(){pending=null;el('confirm').hidden=el('execute').hidden=true;el('confirm').value=''}
async function post(d){let r=await fetch('/api/qemu-lab',{method:'POST',headers:{'Content-Type':'application/json','X-Fleet-Token':token},body:JSON.stringify(d)});if(!r.ok)throw Error('HTTP '+r.status+' · inspect before retry');return r.json()}
el('op').onchange=clear;
el('preview').onclick=async()=>{clear();el('out').textContent='Inspecting…';try{let operation=el('op').value,r=await post({action:'preview',operation});el('out').textContent=JSON.stringify(r,null,2);if(r.approval){pending={operation,approval:r.approval};el('confirm').hidden=el('execute').hidden=false}}catch(e){el('out').textContent=String(e)}};
el('execute').onclick=async()=>{if(!pending)return;let p=pending,confirm=el('confirm').value;clear();el('out').textContent='Running…';try{el('out').textContent=JSON.stringify(await post({...p,confirm,action:'execute'}),null,2)}catch(e){el('out').textContent=String(e)}};
let roleApproval=null;
el('ping').onclick=el('proof').onclick=async e=>{try{el('out').textContent=JSON.stringify(await post({action:e.currentTarget.id}),null,2)}catch(x){el('out').textContent=String(x)}};
el('role').onclick=async()=>{try{let r=await post({action:'role-preview'});roleApproval=r.approval;el('out').textContent=JSON.stringify(r.raw,null,2);el('roleconfirm').hidden=el('apply').hidden=false}catch(x){el('out').textContent=String(x)}};
el('apply').onclick=async()=>{let a=roleApproval,c=el('roleconfirm').value;roleApproval=null;el('roleconfirm').hidden=el('apply').hidden=true;try{el('out').textContent=JSON.stringify(await post({action:'role-apply',approval:a,confirm:c}),null,2)}catch(x){el('out').textContent=String(x)}};
</script></body>"""


