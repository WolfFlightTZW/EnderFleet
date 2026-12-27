"""Read-only, explicitly registered Salt queries."""
import json
import re
import subprocess
from flask import abort, jsonify, render_template_string, request
from discovery import discover
from grains import FIELDS

FUNCTIONS={"test.ping":0,"status.uptime":0,"grains.item":1,"pkg.version":1}

def invoke(config,targets,transport,function,args):
    inv=discover(config)
    if transport not in ("salt-ssh","salt-minion") or not isinstance(targets,list) or not 1<=len(targets)<=100:
        raise ValueError("Invalid selection")
    if any(not isinstance(t,str) or t in inv.get("duplicates",[]) or {"id":t,"transport":transport} not in inv["targets"] for t in targets):
        raise ValueError("Unknown or ambiguous target")
    if len(set(targets))!=len(targets) or function not in FUNCTIONS or not isinstance(args,list) or len(args)!=FUNCTIONS[function]:
        raise ValueError("Invalid query")
    if any(not isinstance(a,str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]{0,79}", a) for a in args):
        raise ValueError("Invalid argument")
    if function=="grains.item" and args[0] not in FIELDS:
        raise ValueError("Grain is outside the safe field list")
    cmd=["salt-ssh" if transport=="salt-ssh" else "salt","-c",str(config),"--out=json"]
    if transport=="salt-ssh":cmd+=["--ssh-option=BatchMode=yes","--ssh-option=StrictHostKeyChecking=yes"]
    cmd+=["-L",",".join(targets),function,*args]
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=60,stdin=subprocess.DEVNULL)
    return dict(returncode=p.returncode,stdout=p.stdout[-50000:],stderr=p.stderr[-10000:])

def install(app,config,authorize,token):
    @app.get("/console")
    def console_page():return render_template_string(PAGE,token=token,functions=FUNCTIONS)
    @app.post("/api/console")
    def console_query():
        authorize()
        d=request.get_json(silent=True)
        if not isinstance(d,dict):abort(400)
        try:return jsonify(invoke(config,d.get("targets"),d.get("transport"),d.get("function"),d.get("args",[])))
        except (ValueError,TypeError,OSError,subprocess.TimeoutExpired):
            return jsonify(error="Query invalid or unavailable"),400

PAGE="""<!doctype html><title>Salt query console</title><a href="/">Fleet</a>
<h1>Read-only Salt console</h1><p>Enter exact enrolled IDs separated by commas.</p>
<select id="transport"><option>salt-ssh</option><option>salt-minion</option></select>
<input id="targets" placeholder="node-a,node-b">
<select id="fn">{% for f in functions %}<option>{{f}}</option>{% endfor %}</select>
<input id="arg" placeholder="Optional grain or package name">
<button id="run">Run read-only query</button><pre id="out"></pre>
<script>
const token={{token|tojson}},el=id=>document.getElementById(id);
el('run').onclick=async()=>{el('run').disabled=true;el('out').textContent='Running…';
try{let f=el('fn').value,a=['grains.item','pkg.version'].includes(f)?[el('arg').value]:[];
let r=await fetch('/api/console',{method:'POST',headers:{'Content-Type':'application/json','X-Fleet-Token':token},body:JSON.stringify({targets:el('targets').value.split(',').map(x=>x.trim()),transport:el('transport').value,function:f,args:a})});
if(!r.ok)throw Error('HTTP '+r.status+' · refresh or sign in');el('out').textContent=JSON.stringify(await r.json(),null,2)}
catch(e){el('out').textContent=String(e)}finally{el('run').disabled=false}};
</script>"""
