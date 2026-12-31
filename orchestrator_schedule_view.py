"""One schedule registry for fleet, device and Designer review surfaces."""
import os
import json
import secrets
import threading
import time
from pathlib import Path
from flask import abort,jsonify,render_template_string,request,session
from maintenance_facts import inspect
from maintenance_schedule import build_plan,resident_sls
from maintenance_worker import load_policy,verify_revision
from orchestrator_schedules import Schedules
from discovery import discover

def install(app,config,authorize,token):
    pending={};lock=threading.Lock()
    def store():
        path=os.environ.get("ENDERFLEET_ORCHESTRATOR_DB","")
        if not Path(path).is_absolute():abort(403)
        return Schedules(path)
    def policy():
        path=os.environ.get("ENDERFLEET_ORCHESTRATOR_POLICY","")
        if not Path(path).is_absolute():raise ValueError("Private policy required")
        return load_policy(path).get("targets",{})
    def prepare(d):
        target,state,revision=(d[k] for k in ("target","state","revision"))
        rule=policy().get(target,{}).get(state,{})
        if rule.get("revision")!=revision or rule.get("approved") is not True or rule.get("expires",0)<=time.time():
            raise ValueError("State not registered for scheduling")
        if rule.get('revoked') or rule.get('transport') not in ('salt-ssh','salt-minion'):
            raise ValueError('Controller transport not authorized')
        verify_revision(config,dict(target=target,state=state,revision=revision),load_policy(
            os.environ['ENDERFLEET_ORCHESTRATOR_POLICY']))
        facts=inspect(config,target)
        plan=build_plan(target,state,revision,d["schedule"],d["mode"],facts,time.time(),
                        d.get("reboot",False),d.get("prerequisite",False))
        # Reboots require a separate transaction/boot verification adapter.
        if plan["reboot"]:raise ValueError("Reboot adapter not registered")
        if plan["mode"]=="cron":
            raise ValueError("Resident execution requires a verified installation and cancellation adapter")
        plan["created"]=time.time()
        return plan
    @app.get("/orchestrator-schedules")
    def schedules_page():return render_template_string(PAGE,token=token)
    @app.post("/api/orchestrator-schedules")
    def schedules_api():
        authorize()
        session_id=session.get("role_session")
        if not session_id:abort(401)
        import hashlib
        owner='operator-'+hashlib.sha256(session_id.encode()).hexdigest()
        d=request.get_json(silent=True)
        if not isinstance(d,dict):abort(400)
        try:
            q=store()
            try:
                if d.get("action")=="list":
                    rows=q.list()
                    if d.get("target"):rows=[r for r in rows if r["target"]==d["target"]]
                    if d.get('site'):
                        registry=policy()
                        rows=[r for r in rows if registry.get(r['target'],{}).get(r['state'],{}).get('site')==d['site']]
                    from maintenance_worker import Ledger
                    db=os.environ.get('ENDERFLEET_ORCHESTRATOR_RUNS','')
                    if db and Path(db).is_absolute() and Path(db).is_file():
                        ledger=Ledger(db)
                        try:
                            for row in rows:
                                key=row['id']+'-v'+str(row['version'])
                                row['last_result']=ledger.db.execute(
                                    'SELECT at,status,detail FROM runs WHERE id LIKE ? ORDER BY at DESC LIMIT 1',
                                    (key+':%',)).fetchone()
                        finally:ledger.close()
                    return jsonify(schedules=rows)
                if d.get("action")=="preview":
                    plan=prepare(d)
                    key=secrets.token_urlsafe(32)
                    with lock:
                        for k in list(pending):
                            if pending[k][0]<time.monotonic():del pending[k]
                        pending[key]=(time.monotonic()+180,owner,plan,d)
                    return jsonify(plan=plan,approval=key,execution="Requires configured worker or resident runner")
                if d.get("action")=="save":
                    with lock:entry=pending.pop(d.get("approval"),None)
                    if not entry or entry[0]<time.monotonic() or entry[1]!=owner:abort(403)
                    _,_,plan,request_data=entry
                    if d.get("confirm")!=plan["target"]:abort(403)
                    # Revalidate authority and current scheduler facts before save.
                    fresh=prepare(request_data)
                    if any(fresh.get(k)!=plan.get(k) for k in
                           ("target","state","revision","mode","reboot","capabilities","sls")):
                        raise ValueError("Capabilities changed; preview again")
                    ident=q.save(plan,owner,request_data.get("id"),request_data.get("version"))
                    return jsonify(id=ident,schedules=q.list())
                if d.get("action")=="cancel":
                    q.cancel(d["id"],d["version"]);return jsonify(schedules=q.list())
                abort(400)
            finally:q.close()
        except (ValueError,KeyError,TypeError,OSError) as exc:
            return jsonify(error=str(exc) if isinstance(exc,ValueError) else "Schedule unavailable"),400

PAGE=r"""<!doctype html><title>Orchestrator schedules</title>
<body style="font:16px system-ui;padding:2rem"><a href="/">Fleet overview</a>
<h1>Orchestrator schedules</h1><p>Review exact registered states before saving. Device filtering uses the same records.</p>
<label>Target <input id="target"></label> <label>State <input id="state"></label>
<label>Revision <input id="revision"></label>
<label>Execution <select id="mode"><option>controller</option></select></label>
<label>Schedule <select id="kind"><option value="at">Once</option><option value="weekly">Weekly</option></select></label>
<label>ISO time with offset <input id="at" placeholder="2026-12-31T23:00:00-09:00"></label>
<label>Timezone <input id="zone" value="UTC"></label>
<label>Weekday (Monday 0) <input id="day" type="number" min="0" max="6" value="0"></label>
<label>Hour <input id="hour" type="number" min="0" max="23" value="23"></label>
<label>Minute <input id="minute" type="number" min="0" max="59" value="0"></label>
<label><input type="checkbox" id="prereq">Approve cron prerequisite</label>
<button id="preview">Preview</button><button id="new">New schedule</button><input id="confirm" placeholder="Confirm target" hidden>
<button id="save" hidden>Save reviewed schedule</button><button id="list">List all / target</button>
<pre id="out"></pre><div id="rows"></div>
<script>
const token={{token|tojson}}, el=id=>document.getElementById(id);let approval=null,editing=null;
async function post(data){let r=await fetch('/api/orchestrator-schedules',{method:'POST',
headers:{'Content-Type':'application/json','X-Fleet-Token':token},body:JSON.stringify(data)});
let v=await r.json();if(!r.ok)throw Error(v.error||'Request denied');return v}
function rows(data){el('rows').replaceChildren();for(const s of data){let p=document.createElement('p');
p.textContent=s.target+' · '+s.state+' · '+s.mode+' · '+new Date(s.due*1000).toISOString()+' · '+(s.schedule.zone||'explicit offset')+' · '+(s.enabled?'enabled':'cancelled')+' · '+(s.last_result? s.last_result[1]:'no recorded result');
let edit=document.createElement('button');edit.textContent='Edit';edit.disabled=!s.enabled;edit.onclick=()=>{
editing={id:s.id,version:s.version};for(const k of ['target','state','revision','mode'])el(k).value=s[k];
el('kind').value=s.schedule.kind;if(s.schedule.kind==='at')el('at').value=s.schedule.time;
if(s.schedule.kind==='weekly'){el('zone').value=s.schedule.zone;el('day').value=s.schedule.weekday;el('hour').value=s.schedule.hour;el('minute').value=s.schedule.minute}
approval=null;el('save').hidden=el('confirm').hidden=true;el('out').textContent='Editing '+s.id+' · preview required';};
let b=document.createElement('button');b.textContent='Cancel';b.disabled=!s.enabled;b.onclick=async()=>{try{rows((await post({action:'cancel',id:s.id,version:s.version})).schedules)}catch(e){el('out').textContent=String(e)}};p.append(edit,b);el('rows').append(p)}}
el('new').onclick=()=>{editing=null;approval=null;el('save').hidden=el('confirm').hidden=true;el('out').textContent='New schedule'};
el('preview').onclick=async()=>{approval=null;el('save').hidden=el('confirm').hidden=true;try{
let schedule=el('kind').value==='weekly'?{kind:'weekly',zone:el('zone').value,weekday:Number(el('day').value),hour:Number(el('hour').value),minute:Number(el('minute').value)}:{kind:'at',time:el('at').value};
let v=await post({action:'preview',target:el('target').value,state:el('state').value,revision:el('revision').value,
mode:el('mode').value,schedule,prerequisite:el('prereq').checked,...(editing||{})});
approval=v.approval;el('out').textContent=JSON.stringify(v.plan,null,2);el('save').hidden=el('confirm').hidden=false
}catch(e){el('out').textContent=String(e)}};
el('save').onclick=async()=>{try{let v=await post({action:'save',approval,confirm:el('confirm').value});rows(v.schedules);editing=null}
catch(e){el('out').textContent=String(e)}finally{approval=null;el('save').hidden=el('confirm').hidden=true}};
el('list').onclick=async()=>{try{rows((await post({action:'list',target:el('target').value})).schedules)}
catch(e){el('out').textContent=String(e)}};
</script></body>"""
