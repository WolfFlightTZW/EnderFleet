"""Attach read-only insight to an existing fleet with multiple Salt configurations."""
import json
import subprocess
import time
from flask import abort,jsonify,render_template_string,request
from fleet_state_core import compare,draft,effective_policy

import re

def result_value(raw, target):
    decoder=json.JSONDecoder()
    for match in re.finditer(r"{",raw):
        try: obj,_=decoder.raw_decode(raw[match.start():])
        except ValueError: continue
        if isinstance(obj,dict) and target in obj:
            value=obj[target]
            if isinstance(value,dict) and "retcode" in value and "parsed" in value:
                if value["retcode"]!=0: raise ValueError("Salt failed")
                return value["parsed"]
            return value
    raise ValueError("No target result")

def install(app,authorize,token,inventory,execute):
    @app.get("/fleet-insight")
    def fleet_insight_page():
        targets=[{"id":k,"transport":tr} for k,v in inventory().items()
                 for tr in v.get("transports",{}) if tr in ("salt-ssh","salt-minion")]
        return render_template_string(PAGE.replace("/api/state-insight","/api/fleet-insight"),targets=targets,token=token)
    @app.post("/api/fleet-insight")
    def fleet_insight_api():
        authorize()
        d=request.get_json(silent=True)
        if not isinstance(d,dict): abort(400)
        try:
            if d.get("action")=="draft" and set(d)=={"action","package","service","install","run","enable","version"}:
                return jsonify(draft=draft(**{k:v for k,v in d.items() if k!="action"}))
            if d.get("action")!="inspect" or set(d)!={"action","target","transport"}: abort(400)
            target,transport=d["target"],d["transport"]
            row=inventory().get(target)
            if not row or transport not in ("salt-ssh","salt-minion") or transport not in row["transports"]: abort(403)
            cfg=row["transports"][transport]; enrolled=row.get("enrolled_id",target)
            facts={}; errors={}
            for fn in ("state.show_top","state.show_lowstate","pkg.list_pkgs","service.get_running"):
                try:
                    p=execute(cfg,enrolled,transport,fn)
                    if p.returncode or len(p.stdout)>2_000_000: raise ValueError()
                    facts[fn]=result_value(p.stdout,enrolled)
                except (ValueError,OSError,subprocess.SubprocessError) as exc: errors[fn]=type(exc).__name__
            checked=time.time()
            comp=None if errors else compare(facts["state.show_lowstate"],facts["pkg.list_pkgs"],facts["service.get_running"])
            return jsonify(target=target,transport=transport,checked=checked,top=facts.get("state.show_top"),
                           comparison=comp,errors=errors,monitor={"mode":"notify only","source":"manual read-only",
                           "intervals_seconds":effective_policy(),"next_check":None,
                           "states":[] if not comp else [{**s,"remediation":"notify","checked":checked} for s in comp["managed"]]})
        except (ValueError,TypeError,KeyError): return jsonify(error="Invalid or unavailable evidence"),400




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
async function post(d){let r=await fetch('/api/fleet-insight',{method:'POST',headers:{'Content-Type':'application/json','X-Fleet-Token':token},body:JSON.stringify(d)});if(!r.ok)throw Error('HTTP '+r.status+' · check session and scope');return r.json()}
el('inspect').onclick=async()=>{let t=targets[Number(el('target').value)];if(!t)return;el('inspect').disabled=true;el('out').textContent='Reading compiled state and observations…';try{let result=await post({action:'inspect',target:t.id,transport:t.transport});el('out').textContent=JSON.stringify(result,null,2);let box=el('states');box.replaceChildren();let heading=document.createElement('h2');heading.textContent='Declared states and monitoring';box.append(heading);if(!result.comparison){box.append(document.createTextNode('Unknown · compiled state or observations unavailable'));return}for(let st of result.monitor.states){let row=document.createElement('p');row.textContent=st.sls+' / '+st.id+' · '+st.state+' · '+st.name+' · '+st.remediation+' · '+(st.evidence||'declared');box.append(row)}}catch(e){el('out').textContent=String(e)}finally{el('inspect').disabled=false}};
el('draft').onclick=async()=>{try{el('draftout').textContent=JSON.stringify(await post({action:'draft',package:el('package').value,service:el('service').value,version:el('version').value,install:el('install').checked,run:el('run').checked,enable:el('enable').checked}),null,2)}catch(e){el('draftout').textContent=String(e)}};
</script></body>"""



