"""Authenticated state evidence and draft-only adoption."""
import json
import os
from pathlib import Path
import time
import subprocess
from flask import abort, jsonify, render_template_string, request
from discovery import discover
from state_insight import inspect, draft, effective_policy, next_check, authority, salt_read, compare

def config_policy():
    path=os.environ.get("ENDERFLEET_MONITOR_POLICY")
    if not path: return {}
    value=json.loads(Path(path).read_text())
    if not isinstance(value,dict) or set(value)-{"fleet","devices","states"}: raise ValueError("Invalid policy")
    return value

def install(app, config, authorize, token):
    @app.get("/state-insight")
    def insight_page():
        inv=discover(config)
        return render_template_string(PAGE,targets=[t for t in inv["targets"] if t["id"] not in inv.get("duplicates",[])],token=token)
    @app.post("/api/state-insight")
    def insight_api():
        authorize()
        d=request.get_json(silent=True)
        if not isinstance(d,dict): abort(400)
        try:
            if d.get("action")=="draft":
                if set(d)!={"action","package","service","install","run","enable","version"}: abort(400)
                return jsonify(draft=draft(**{k:v for k,v in d.items() if k!="action"}))
            if d.get("action")!="inspect" or set(d)!={"action","target","transport"}: abort(400)
            target,transport=d["target"],d["transport"]
            result=inspect(config,target,transport)
            policy=config_policy()
            effective=effective_policy(policy.get("fleet"),policy.get("devices",{}).get(target))
            comp=result.get("comparison")
            states=comp["managed"] if comp else []
            result["monitor"]={"mode":"monitor-only","intervals_seconds":effective,
                "source":"controller polling; manual check","checked":result["checked"],
                "next_check":None,"note":"No scheduler or automatic remediation is active in this view.",
                "states":[{**s,"intervals_seconds":effective_policy(policy.get("fleet"),
                    policy.get("devices",{}).get(target),policy.get("states",{}).get(s["id"])),
                    "remediation":authority("notify"),"evidence":"compiled declaration; runtime verification required"}
                    for s in states]}
            return jsonify(result)
        except (ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError):
            return jsonify(error="Invalid policy, unsupported target or unavailable Salt evidence"),400

PAGE=r"""<!doctype html><title>State evidence</title><body style="background:#101b2b;color:#e1ebfa;font:16px system-ui;padding:2rem">
<a href="/" style="color:#8dc9ff">Fleet overview</a><h1>State evidence and adoption</h1>
<p>Inspect compiled Salt declarations alongside observed packages and running services. An installed package alone does not establish a running workload. Checks are read-only.</p>
<select id="target">{% for t in targets %}<option value="{{loop.index0}}">{{t.id}} · {{t.transport}}</option>{% endfor %}</select>
<button id="inspect">Inspect state evidence</button><div id="states"></div><details><summary>Full evidence and unknowns</summary><pre id="out" style="white-space:pre-wrap"></pre></details>
<h2>Draft package and service adoption</h2>
<p>Choose only the settings you intend to manage. Drafts do not change hosts or establish ownership.</p>
<label>Package <input id="package"></label><label>Service <input id="service"></label>
<label>Version (optional) <input id="version"></label>
<label><input type="checkbox" id="install">Manage package</label>
<label><input type="checkbox" id="run">Run service</label>
<label><input type="checkbox" id="enable">Enable service</label>
<button id="draft">Generate reviewable draft</button><pre id="draftout" style="white-space:pre-wrap"></pre>
<script>
const targets={{targets|tojson}}, token={{token|tojson}}, el=id=>document.getElementById(id);
async function post(d){let r=await fetch('/api/state-insight',{method:'POST',headers:{'Content-Type':'application/json','X-Fleet-Token':token},body:JSON.stringify(d)});if(!r.ok)throw Error('HTTP '+r.status+' · check session and scope');return r.json()}
el('inspect').onclick=async()=>{let t=targets[Number(el('target').value)];if(!t)return;el('inspect').disabled=true;el('out').textContent='Reading compiled state and observations…';try{let result=await post({action:'inspect',target:t.id,transport:t.transport});el('out').textContent=JSON.stringify(result,null,2);let box=el('states');box.replaceChildren();let heading=document.createElement('h2');heading.textContent='Declared states and monitoring';box.append(heading);if(!result.comparison){box.append(document.createTextNode('Unknown · compiled state or observations unavailable'));return}for(let st of result.monitor.states){let row=document.createElement('p');row.textContent=st.sls+' / '+st.id+' · '+st.state+' · '+st.name+' · '+st.remediation+' · '+(st.evidence||'declared');box.append(row)}}catch(e){el('out').textContent=String(e)}finally{el('inspect').disabled=false}};
el('draft').onclick=async()=>{try{el('draftout').textContent=JSON.stringify(await post({action:'draft',package:el('package').value,service:el('service').value,version:el('version').value,install:el('install').checked,run:el('run').checked,enable:el('enable').checked}),null,2)}catch(e){el('draftout').textContent=String(e)}};
</script></body>"""

