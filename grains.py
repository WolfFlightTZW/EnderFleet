"""Read-only, bounded grain selection for discovered Salt targets."""
import json
import os
import re
import subprocess
from flask import abort, jsonify, render_template_string, request
from discovery import discover

FIELDS = ("os", "os_family", "osrelease", "kernel", "kernelrelease",
          "cpuarch", "num_cpus", "mem_total", "virtual")

def parse_grains(stdout, target):
    # Salt JSON may be preceded by a diagnostic line.
    decoder = json.JSONDecoder()
    for match in re.finditer(r"\{", stdout):
        try:
            obj, _ = decoder.raw_decode(stdout[match.start():])
        except ValueError:
            continue
        if isinstance(obj, dict) and isinstance(obj.get(target), dict):
            return {k: obj[target][k] for k in FIELDS if k in obj[target]
                    and isinstance(obj[target][k], (str, int, float, bool))}
    raise ValueError("No matching grain result")

def query(config, target, transport, runner=subprocess.run):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}", target):
        raise ValueError("Invalid target")
    found = discover(config)["targets"]
    if {"id": target, "transport": transport} not in found:
        raise ValueError("Unknown target or transport")
    if transport not in ("salt-ssh", "salt-minion"):
        raise ValueError("Unsupported transport")
    cli = ["salt-ssh" if transport == "salt-ssh" else "salt",
           "-c", str(config), "--out=json"]
    if transport == "salt-ssh":
        cli += ["--rand-thin-dir", "--ssh-option=PreferredAuthentications=publickey",
                "--ssh-option=ControlPath=none", "--ssh-option=BatchMode=yes",
                "--ssh-option=StrictHostKeyChecking=yes"]
        if os.environ.get("ENDERFLEET_SALT_SSH_SUDO") == "1":
            cli += ["--sudo"]
    else:
        cli += ["-t", "10"]
    p = runner(cli + ["-L", target, "grains.item", *FIELDS],
               capture_output=True, text=True, timeout=45, stdin=subprocess.DEVNULL)
    if p.returncode:
        raise ValueError("Salt query failed")
    return parse_grains(p.stdout, target)

def install(app, config, authorize, token):
    @app.get("/grains")
    def grains_page():
        return render_template_string(PAGE, token=token, targets=discover(config)["targets"],
                                      fields=FIELDS)

    @app.post("/api/grains")
    def grains_query():
        authorize()
        d = request.get_json(silent=True)
        if not isinstance(d, dict) or not isinstance(d.get("target"), str) or not isinstance(d.get("transport"), str):
            abort(400)
        try:
            return jsonify(grains=query(config, d["target"], d["transport"]))
        except ValueError:
            return jsonify(error="Target or Salt result unavailable"), 400
        except (OSError, subprocess.TimeoutExpired):
            return jsonify(error="Salt unavailable or timed out"), 503

PAGE = r"""<!doctype html><title>EnderFleet · Grains</title>
<body style="background:#101b2b;color:#e1ebfa;font:16px system-ui;padding:2rem">
<a href="/fleet" style="color:#8dc9ff">Fleet overview</a> · <a href="/discovery" style="color:#8dc9ff">Salt discovery</a><h1>Grain selector</h1>
<p>Query one discovered transport at a time. Results are live and limited to safe fields.</p>
<select id="target">{% for t in targets %}<option value="{{ loop.index0 }}">{{ t.id }} · {{ t.transport }}</option>{% endfor %}</select>
<button id="query">Read grains</button> <button id="all">Read all Salt targets</button><pre id="result"></pre>
<label>Match <select id="field">{% for f in fields %}<option>{{ f }}</option>{% endfor %}</select></label>
<select id="value"><option value="">Read targets first</option></select><button id="filter">Filter collected results</button><pre id="matches"></pre><p>Read all targets, choose a grain and select an observed value. Unavailable targets are excluded from the collected matches.</p>
<script>
const targets={{ targets|tojson }}, token={{ token|tojson }}, collected=new Map();
const el=id=>document.getElementById(id);
el('query').onclick=async()=>{let t=targets[Number(el('target').value)];if(!t)return;
el('query').disabled=true;el('result').textContent='Checking '+t.id;
try{let r=await fetch('/api/grains',{method:'POST',headers:{'Content-Type':'application/json','X-Fleet-Token':token},body:JSON.stringify({target:t.id,transport:t.transport})});
if(!r.ok)throw Error('HTTP '+r.status);let data=await r.json();
collected.set(t.id+' · '+t.transport,{...data.grains,checked:new Date().toISOString()});
el('result').textContent=JSON.stringify(collected.get(t.id+' · '+t.transport),null,2)}
catch(e){el('result').textContent=String(e)}finally{el('query').disabled=false}};
el('all').onclick=async()=>{el('all').disabled=true;el('query').disabled=true;
let next=0,failed=[],done=0;
async function worker(){while(next<targets.length){let t=targets[next++],key=t.id+' · '+t.transport;
try{let r=await fetch('/api/grains',{method:'POST',headers:{'Content-Type':'application/json','X-Fleet-Token':token},body:JSON.stringify({target:t.id,transport:t.transport})});
if(!r.ok)throw Error('HTTP '+r.status);let d=await r.json();collected.set(key,{...d.grains,checked:new Date().toISOString()})}
catch(e){collected.delete(key);failed.push(key+' '+e)}finally{el('result').textContent=(++done)+' / '+targets.length+' checked; unavailable: '+failed.join(', ')}}}
try{await Promise.all(Array.from({length:Math.min(4,targets.length)},worker))}
finally{el('all').disabled=false;el('query').disabled=false;values()}};
function values(){let f=el('field').value,counts=new Map();for(const g of collected.values()){if(g[f]!=null){let v=String(g[f]);counts.set(v,(counts.get(v)||0)+1)}}el('value').replaceChildren(new Option('Choose observed value',''));for(const [v,n] of [...counts].sort())el('value').add(new Option(v+' · '+n+' targets',v));}
el('field').onchange=values;
el('filter').onclick=()=>{let f=el('field').value,v=el('value').value;
let matches=[...collected].filter(([,g])=>String(g[f])===v);
el('matches').textContent=matches.length+' collected matches\n'+JSON.stringify(matches,null,2)};
</script>"""
