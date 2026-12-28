"""Read-only plan review from operator-provided synthetic or protected metadata."""
import json
import os
from pathlib import Path
from flask import abort, jsonify, render_template_string, request
from provisioning.replica_plan import plan as replica_plan
from provisioning.controller_plan import plan as controller_plan

def install(app,authorize,token):
    @app.get("/recovery-planning")
    def planning_page():
        return render_template_string(PAGE,token=token)

    @app.post("/api/recovery-planning")
    def planning_api():
        authorize()
        data=request.get_json(silent=True)
        if not isinstance(data,dict): abort(400)
        try:
            if set(data)=={"kind","policy","backup"} and data["kind"]=="replica":
                return jsonify(replica_plan(data["policy"],data["backup"]))
            if set(data)=={"kind","manifest"} and data["kind"]=="controller":
                return jsonify(controller_plan(data["manifest"]))
            abort(400)
        except (ValueError,TypeError,KeyError):
            return jsonify(error="Invalid recovery metadata"),400

PAGE=r"""<!doctype html><title>Recovery planning</title>
<body style="font:16px system-ui"><a href="/">Fleet overview</a>
<h1>Recovery planning</h1><p>Review metadata only. No restore or cutover is performed.
Enter references and checksums only, never credentials or backup contents.</p>
<textarea id="data" rows="15" cols="85">{"kind":"replica","policy":{"primary":"demo-primary","destination":"demo-replica","revision":"example","max_backup_age_seconds":3600},"backup":{"sha256":"","restore_verified":false,"client_proof":"not-tested","created_at":"2026-01-01T00:00:00Z"}}</textarea>
<p><button id="review">Review plan</button></p><pre id="result"></pre>
<script>
const token={{token|tojson}};
document.getElementById('review').onclick=async()=>{
let out=document.getElementById('result');
try{let data=JSON.parse(document.getElementById('data').value);
let r=await fetch('/api/recovery-planning',{method:'POST',headers:{'Content-Type':'application/json','X-Fleet-Token':token},body:JSON.stringify(data)});
out.textContent=await r.text()}catch(e){out.textContent=String(e)}};
</script></body>"""
