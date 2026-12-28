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
