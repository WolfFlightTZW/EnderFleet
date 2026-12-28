"""Read-only effective policy and beacon drafts for a selected enrolled device."""
import json,os,time
from pathlib import Path
from flask import abort,jsonify,request,render_template_string
from discovery import discover
from remediation_lab import decide,MODES
from beacon_policy import beacon_state,beacon_spec

def install(app,config,authorize,token):
    @app.get("/state-policy")
    def state_policy_page():
        return render_template_string(PAGE,token=token,targets=discover(config)["targets"])

    @app.post("/api/state-policy")
    def state_policy_api():
        authorize()
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"target","state","revision","services","interval"}:
            abort(400)
        target=d["target"]
        inv=discover(config)
        if target in inv.get("duplicates",[]) or not any(t["id"]==target for t in inv["targets"]):
            abort(403)
        try:
            path=os.environ.get("ENDERFLEET_REMEDIATION_POLICY")
            policy=json.loads(Path(path).read_text()) if path else {}
            decision=decide(policy,target,d["state"],d["revision"])
            draft=None
            if d["services"]:
                if not any(t=={"id":target,"transport":"salt-minion"} for t in inv["targets"]):
                    raise ValueError("Beacon configuration requires a native minion")
                draft=beacon_state(d["services"],d["interval"])
            return jsonify(target=target,state=d["state"],decision=decision,checked=time.time(),
                source="policy manifest",beacon_draft=draft,actual_condition="Not checked here",
                execution="Disabled; review and register the generated state separately")
        except (ValueError,TypeError,KeyError,OSError):
            return jsonify(error="Invalid policy or beacon request"),400

PAGE=r"""<!doctype html><title>State policy</title><body style="font:16px system-ui;padding:2rem">
<a href="/">Fleet overview</a><h1>State monitoring and policy</h1>
<p>Review the effective policy and generate a Salt-managed service beacon draft.
This page never applies configuration or runs a reactor.</p>
<label>Device <select id="target">{% for t in targets %}<option>{{t.id}}</option>{% endfor %}</select></label>
<label>State ID <input id="state"></label><label>Revision <input id="revision"></label>
<label>Native minion services (comma separated) <input id="services"></label>
<label>Beacon interval seconds <input id="interval" type="number" value="60"></label>
<button id="check">Review policy and draft</button><pre id="out"></pre>
<script>
const token={{token|tojson}},el=id=>document.getElementById(id);
el('check').onclick=async()=>{try{
let r=await fetch('/api/state-policy',{method:'POST',headers:{'Content-Type':'application/json','X-Fleet-Token':token},
body:JSON.stringify({target:el('target').value,state:el('state').value,revision:el('revision').value,
services:el('services').value.split(',').map(s=>s.trim()).filter(Boolean),interval:Number(el('interval').value)})});
el('out').textContent=JSON.stringify(await r.json(),null,2)
}catch(e){el('out').textContent=String(e)}};
</script></body>"""
