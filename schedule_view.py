"""Review-only scheduled policy queue. No live executor is installed by default."""
import os
from pathlib import Path
import json
from flask import abort, jsonify, request, render_template_string, session
from scheduled_policy import Queue, due_time
from state_insight import safe_name
from discovery import discover
import time

def install(app, config, authorize, token):
    def queue():
        path=os.environ.get("ENDERFLEET_SCHEDULE_DB")
        if not path or not Path(path).is_absolute():
            abort(403)
        return Queue(path)

    @app.get("/scheduled-policy")
    def page():
        return render_template_string(PAGE,token=token)

    @app.post("/api/scheduled-policy")
    def scheduled_policy_api():
        authorize()
        d=request.get_json(silent=True)
        if not isinstance(d,dict): abort(400)
        q=queue()
        try:
            if d=={"action":"list"}: return jsonify(jobs=q.list(),execution="disabled")
            if d.get("action")=="cancel" and set(d)=={"action","id"}:
                q.cancel(d["id"],"local-admin")
                return jsonify(jobs=q.list())
            if set(d)!={"action","target","state","revision","schedule","confirm"} or d["action"]!="enqueue":
                abort(400)
            target,state,revision=(safe_name(d[k]) for k in ("target","state","revision"))
            # The operator-owned manifest enumerates approved exact scopes.
            manifest=os.environ.get("ENDERFLEET_SCHEDULE_POLICY")
            rules=json.loads(Path(manifest).read_text()) if manifest else {}
            rule=rules.get(target,{}).get(state,{})
            if (d["confirm"]!=target or rule.get("revision")!=revision or
                rule.get("mode")!="scheduled" or rule.get("revoked") or
                rule.get("expires",0)<=time.time() or
                not any(t["id"]==target for t in discover(config)["targets"])):
                abort(403)
            ident=q.enqueue(target,state,revision,"local-admin",d["schedule"])
            return jsonify(id=ident,jobs=q.list(),execution="disabled")
        except (ValueError,TypeError,KeyError,OSError):
            return jsonify(error="Invalid schedule or unavailable private policy"),400
        finally: q.close()

PAGE=r"""<!doctype html><title>Scheduled policy</title>
<body style="font:16px system-ui;padding:2rem"><a href="/">Fleet overview</a>
<h1>Scheduled remediation</h1>
<p>Queue approved exact scopes for review. Live execution is disabled in this alpha.
The operator must configure a private queue and policy manifest.</p>
<label>Target <input id="target"></label><label>State ID <input id="state"></label>
<label>Revision <input id="revision"></label>
<label>Schedule <select id="kind"><option value="delay">Relative delay</option><option value="at">Exact time</option><option value="weekly">Weekly window</option></select></label>
<label>Delay seconds <input id="seconds" type="number" value="3600"></label>
<label>Exact ISO time with offset <input id="at" placeholder="2026-12-30T02:00:00+00:00"></label>
<label>IANA timezone <input id="zone" value="UTC"></label>
<label>Weekday (Monday = 0) <input id="day" type="number" min="0" max="6" value="0"></label>
<label>Hour <input id="hour" type="number" min="0" max="23" value="2"></label>
<label>Minute <input id="minute" type="number" min="0" max="59" value="0"></label>
<label>Confirm exact target <input id="confirm"></label>
<button id="add">Queue</button><button id="list">List</button>
<label>Job ID <input id="id"></label><button id="cancel">Cancel</button><pre id="out"></pre>
<script>
const token={{token|tojson}}, el=id=>document.getElementById(id);
async function post(d){let r=await fetch('/api/scheduled-policy',{method:'POST',
headers:{'Content-Type':'application/json','X-Fleet-Token':token},body:JSON.stringify(d)});
el('out').textContent=r.ok?JSON.stringify(await r.json(),null,2):'Request denied or unavailable · HTTP '+r.status}
function schedule(){let kind=el('kind').value;
if(kind==='delay')return {kind,seconds:Number(el('seconds').value)};
if(kind==='at')return {kind,time:el('at').value};
return {kind,zone:el('zone').value,weekday:Number(el('day').value),hour:Number(el('hour').value),minute:Number(el('minute').value)}}
function show(){let k=el('kind').value;
for(const id of ['seconds','at','zone','day','hour','minute'])
el(id).parentElement.hidden=!(k==='delay'?id==='seconds':k==='at'?id==='at':['zone','day','hour','minute'].includes(id))}
el('kind').onchange=show;show();
el('add').onclick=()=>post({action:'enqueue',target:el('target').value,state:el('state').value,
revision:el('revision').value,schedule:schedule(),confirm:el('confirm').value}).catch(e=>el('out').textContent=String(e));
el('list').onclick=()=>post({action:'list'}).catch(e=>el('out').textContent=String(e));
el('cancel').onclick=()=>post({action:'cancel',id:el('id').value}).catch(e=>el('out').textContent=String(e));
</script></body>"""
