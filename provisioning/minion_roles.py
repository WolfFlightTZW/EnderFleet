"""Reviewed Salt-minion role operations. Registry is operator-owned configuration."""
import hashlib
import json
import re
import secrets
import subprocess
import threading
import time
from pathlib import Path

import yaml
from flask import abort, jsonify, request, session
from discovery import discover, ID

SLS = re.compile(r"[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*")

def roles(config, target):
    if not isinstance(target,str) or not ID.fullmatch(target):
        return []
    inventory=discover(config)
    if target in inventory.get("duplicates",[]) or {"id":target,"transport":"salt-minion"} not in inventory["targets"]:
        return []
    path=Path(config)/"fleet-role-registry.yml"
    try:
        data=yaml.safe_load(path.read_text()) or {}
        values=data.get(target,[])
        return [r for r in values if isinstance(r,str) and SLS.fullmatch(r)] if isinstance(values,list) else []
    except (OSError,ValueError,AttributeError,yaml.YAMLError):
        return []

def run(config,target,role,test):
    if role not in roles(config,target):
        raise ValueError("Unregistered target or role")
    p=subprocess.run(["salt","-c",str(config),"--out=json","-L",target,
                      "state.apply",role,"test="+str(test)],
                     capture_output=True,text=True,timeout=900,stdin=subprocess.DEVNULL)
    return dict(returncode=p.returncode,stdout=p.stdout[-50000:],stderr=p.stderr[-10000:])

def valid(result,target,preview):
    try:
        states=json.loads(result["stdout"])[target]
        return result["returncode"]==0 and isinstance(states,dict) and bool(states) and all(
            v.get("result") is True or (preview and v.get("result") is None)
            for v in states.values())
    except (ValueError,KeyError,AttributeError,TypeError):
        return False

def install(app,config,authorize):
    pending={}
    lock=threading.Lock()

    @app.get("/roles")
    def role_page():
        from flask import render_template_string
        return render_template_string(PAGE,targets=[
            dict(id=t["id"],roles=roles(config,t["id"])) for t in discover(config)["targets"]
            if t["transport"]=="salt-minion"],token=__import__("app").TOKEN)

    @app.post("/api/minion-role")
    def role_api():
        authorize()
        d=request.get_json(silent=True)
        if not isinstance(d,dict): abort(400)
        target,role=d.get("target"),d.get("role")
        if not isinstance(role,str) or role not in roles(config,target): abort(403)
        owner=session.get("role_session")
        if not owner: abort(401)
        if d.get("action")=="preview":
            try: result=run(config,target,role,True)
            except (OSError,ValueError,subprocess.TimeoutExpired):
                return jsonify(error="Salt preview unavailable"),503
            token=None
            if valid(result,target,True):
                token=secrets.token_urlsafe(32)
                with lock:
                    now=time.monotonic()
                    for k in list(pending):
                        if pending[k][0]<now: del pending[k]
                    pending[token]=(now+180,owner,target,role)
            return jsonify(result=result,approval=token)
        if d.get("action")!="apply" or d.get("confirm")!=target or not isinstance(d.get("approval"),str):
            abort(403)
        with lock:
            plan=pending.pop(d["approval"],None)
        if not plan or plan[0]<time.monotonic() or plan[1:]!=(owner,target,role): abort(403)
        try: result=run(config,target,role,False)
        except (OSError,ValueError,subprocess.TimeoutExpired):
            return jsonify(error="Salt apply outcome unknown; verify before retrying"),503
        return jsonify(result=result,success=valid(result,target,False))

PAGE="""<!doctype html><title>Reviewed Salt roles</title>
<a href="/">Fleet overview</a><h1>Reviewed minion roles</h1>
<p>Preview first. Confirm the exact target to apply within three minutes.</p>
{% for t in targets if t.roles %}
<section><h2>{{t.id}}</h2><select>{% for r in t.roles %}<option>{{r}}</option>{% endfor %}</select>
<button class="preview">Preview · test=True</button>
<input placeholder="Type exact target" hidden><button class="apply" hidden>Approve apply</button><pre></pre></section>
{% endfor %}
<script>
const token={{token|tojson}};
for(const card of document.querySelectorAll('section')){
 let approval=null, target=card.querySelector('h2').textContent, select=card.querySelector('select'),
 input=card.querySelector('input'), apply=card.querySelector('.apply'), out=card.querySelector('pre');
 async function post(action){
  let r=await fetch('/api/minion-role',{method:'POST',headers:{'Content-Type':'application/json','X-Fleet-Token':token},
  body:JSON.stringify({action,target,role:select.value,approval,confirm:input.value})});
  if(r.status===401)throw Error('Sign in again at /auth');
  if(r.status===403)throw Error('Approval expired or denied. Preview again.');
  if(!r.ok)throw Error('Request failed · HTTP '+r.status);
  if(!r.headers.get('content-type')?.includes('application/json'))throw Error('Unexpected response. Sign in at /auth.');
  return r.json()
 }
 card.querySelector('.preview').onclick=async()=>{approval=null;apply.hidden=input.hidden=true;out.textContent='Running preview…';
 try{let v=await post('preview');approval=v.approval;out.textContent=JSON.stringify(v.result||v,null,2);apply.hidden=input.hidden=!approval}catch(e){out.textContent=String(e)}};
 select.onchange=()=>{approval=null;apply.hidden=input.hidden=true};
 apply.onclick=async()=>{if(input.value!==target||!approval)return;apply.disabled=true;
 try{out.textContent=JSON.stringify(await post('apply'),null,2)}catch(e){out.textContent=String(e)}
 finally{approval=null;apply.hidden=input.hidden=true;apply.disabled=false}};
}
</script>"""
