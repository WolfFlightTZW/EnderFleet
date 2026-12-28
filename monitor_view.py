"""Read-only monitoring UI and deterministic blueprint drafts."""
import os
from pathlib import Path
import json
import yaml
from flask import abort,jsonify,render_template_string,request
from monitoring import Monitor,beacon_event
from state_insight import effective_policy,safe_name
from policy_workflow import evaluate
from discovery import discover

def install(app,config,authorize,token):
    monitor=Monitor()
    @app.get("/monitoring")
    def monitoring_page():
        return render_template_string(PAGE,token=token)
    @app.post("/api/monitoring")
    def monitoring_api():
        authorize()
        d=request.get_json(silent=True)
        if not isinstance(d,dict): abort(400)
        if d=={"action":"status"}: return jsonify(checks=monitor.snapshot(),mode="manual bounded read-only")
        if d!={"action":"check"}: abort(400)
        # A single bounded batch; no persistent scheduler or remediation is enabled.
        targets=discover(config)
        eligible=[t for t in targets["targets"] if t["id"] not in targets.get("duplicates",[])]
        try:
            path=os.environ.get("ENDERFLEET_MONITOR_POLICY")
            policy=json.loads(Path(path).read_text()) if path else {}
            monitor.tick(config,eligible[:100],policy)
            return jsonify(checks=monitor.snapshot(),active=len(monitor.active),mode="read-only")
        except (ValueError,TypeError,OSError): return jsonify(error="Invalid monitoring policy"),400
    @app.get("/design-new")
    def design_page(): return render_template_string(DESIGN,token=token)
    @app.get("/design-conversation")
    def conversation_page(): return render_template_string(CONVERSATION,token=token)
    @app.post("/api/design-conversation")
    def conversation_api():
        authorize()
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"goal","decisions"}: abort(400)
        try:
            from provisioning.designer import discuss
            return jsonify(discuss(d["goal"],decisions=d["decisions"]))
        except (ValueError,TypeError,KeyError):
            return jsonify(error="Invalid goal or decisions"),400
    @app.post("/api/design-new")
    def design_api():
        authorize()
        d=request.get_json(silent=True)
        try:
            if not isinstance(d,dict) or set(d)!={"name","role","cpus","memory_mib","dependencies"}: abort(400)
            name=safe_name(d["name"])
            if d["role"] not in ("web","database","worker"): raise ValueError()
            if type(d["cpus"]) is not int or not 1<=d["cpus"]<=4: raise ValueError()
            if type(d["memory_mib"]) is not int or not 512<=d["memory_mib"]<=8192: raise ValueError()
            deps=d["dependencies"]
            if not isinstance(deps,list) or len(deps)>10 or any(safe_name(x)==name for x in deps): raise ValueError()
            role=d["role"]
            pkg,service={"web":("nginx","nginx"),"database":("postgresql","postgresql"),
                         "worker":("cron","cron")}[role]
            sls=yaml.safe_dump({name+"_package":{"pkg":["installed",{"name":pkg}]},
                name+"_service":{"service":["running",{"name":service},{"enable":True},
                    {"require":[{"pkg":name+"_package"}]}]}},sort_keys=False)
            pillar=yaml.safe_dump({"workload":{"name":name,"role":role,"cpus":d["cpus"],
                "memory_mib":d["memory_mib"],"dependencies":deps}},sort_keys=False)
            return jsonify(sls=sls,pillar=pillar,status="Draft only. Placement and provider compatibility require review.")
        except (ValueError,TypeError): return jsonify(error="Invalid blueprint"),400
    @app.post("/api/policy-decision")
    def policy_decision():
        authorize()
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"policy","target","state"}: abort(400)
        return jsonify(decision=evaluate(d["policy"],d["target"],d["state"]))

PAGE=r"""<!doctype html><title>Monitoring</title><body style="background:#101b2b;color:#e1ebfa;font:16px system-ui;padding:2rem">
<a href="/">Fleet overview</a><h1>Monitor-only checks</h1><p>Bounded read-only checks. No automatic remediation. Checks are manual batches; next times are advisory.</p>
<button id="check">Check enrolled targets</button><button id="status">Refresh evidence</button><pre id="out" style="white-space:pre-wrap"></pre>
<script>
const token={{token|tojson}},out=document.querySelector('#out');
async function post(action){try{let r=await fetch('/api/monitoring',{method:'POST',headers:{'Content-Type':'application/json','X-Fleet-Token':token},body:JSON.stringify({action})});if(!r.ok)throw Error('HTTP '+r.status);out.textContent=JSON.stringify(await r.json(),null,2)}catch(e){out.textContent=String(e)}}
document.querySelector('#check').onclick=()=>post('check');document.querySelector('#status').onclick=()=>post('status');
</script></body>"""
DESIGN=r"""<!doctype html><title>Design new</title><body style="background:#101b2b;color:#e1ebfa;font:16px system-ui;padding:2rem">
<a href="/">Fleet overview</a><h1>Design new workload</h1><p>Generate a reviewable draft. Nothing is deployed.</p>
<label>Name <input id="name"></label><label>Role <select id="role"><option>web</option><option>database</option><option>worker</option></select></label>
<label>CPUs <input id="cpus" type="number" value="1"></label><label>Memory MiB <input id="mem" type="number" value="2048"></label>
<label>Dependencies <input id="deps" placeholder="comma-separated"></label><button id="draft">Generate draft</button><pre id="out"></pre>
<script>
const token={{token|tojson}},el=id=>document.getElementById(id);
el('draft').onclick=async()=>{try{let r=await fetch('/api/design-new',{method:'POST',headers:{'Content-Type':'application/json','X-Fleet-Token':token},body:JSON.stringify({name:el('name').value,role:el('role').value,cpus:Number(el('cpus').value),memory_mib:Number(el('mem').value),dependencies:el('deps').value.split(',').map(x=>x.trim()).filter(Boolean)})});if(!r.ok)throw Error('HTTP '+r.status);el('out').textContent=JSON.stringify(await r.json(),null,2)}catch(e){el('out').textContent=String(e)}};
</script></body>"""


CONVERSATION=r"""<!doctype html><title>Infrastructure discussion</title>
<body style="font:16px system-ui;background:#101b2b;color:#e1ebfa;padding:2rem">
<a href="/">Fleet overview</a><h1>Design a workload</h1>
<p>Describe the goal and background. Review tentative suggestions and answer the next questions. Drafts never deploy.</p>
<label>Goal and background<br><textarea id="goal" rows="5" cols="65"></textarea></label>
<p><button id="next">Discuss</button><button id="reset">Start over</button></p>
<div id="questions"></div><pre id="out" style="white-space:pre-wrap"></pre>
<script>
const token={{token|tojson}},el=id=>document.getElementById(id);let decisions={};
el('reset').onclick=()=>{decisions={};el('questions').replaceChildren();el('out').textContent='';el('goal').disabled=false};
el('next').onclick=async()=>{
el('next').disabled=true;
try{
for(const input of el('questions').querySelectorAll('input,select')){
if(input.value==='')throw Error('Answer each question before continuing');
decisions[input.name]=['cpus','memory_mib'].includes(input.name)?Number(input.value):input.value;
}
let r=await fetch('/api/design-conversation',{method:'POST',headers:{'Content-Type':'application/json','X-Fleet-Token':token},body:JSON.stringify({goal:el('goal').value,decisions})});
if(!r.ok)throw Error('HTTP '+r.status);
let result=await r.json();el('goal').disabled=true;el('out').textContent=JSON.stringify(result,null,2);
el('questions').replaceChildren();
for(const q of result.questions){let label=document.createElement('p');label.textContent=q.question+' ';
let input;
if(q.field==='role'||q.field==='placement'){input=document.createElement('select');let values=q.field==='role'?['web','database','worker']:['virtualbox','vmware','qemu'];
for(const v of ['',...values]){let o=document.createElement('option');o.value=v;o.textContent=v||'Choose';input.append(o)}}
else{input=document.createElement('input');if(['cpus','memory_mib'].includes(q.field))input.type='number'}
input.name=q.field;label.append(input);el('questions').append(label)}
el('next').textContent=result.questions.length?'Continue':'Draft ready';
el('next').disabled=!result.questions.length;
}catch(e){el('out').textContent=String(e)}finally{if(!el('next').disabled||el('questions').children.length)el('next').disabled=false}
};
el('reset').onclick=()=>{decisions={};el('questions').replaceChildren();el('out').textContent='';el('goal').disabled=false;el('next').disabled=false;el('next').textContent='Discuss'};
</script></body>"""
