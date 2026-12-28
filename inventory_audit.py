"""Bounded read-only observations for enrolled Salt targets."""
import json
import os
import re
import subprocess
from flask import abort, jsonify, render_template_string, request
from discovery import discover, ID
from grains import FIELDS
from salt_transport import ssh_options

MAX_TARGETS = 100
MAX_OUTPUT = 2_000_000

def result_value(raw, target):
    decoder = json.JSONDecoder()
    for match in re.finditer(r"{", raw):
        try:
            obj, _ = decoder.raw_decode(raw[match.start():])
        except ValueError:
            continue
        if isinstance(obj, dict) and target in obj:
            value = obj[target]
            if isinstance(value, dict) and "retcode" in value and "parsed" in value:
                if value["retcode"] != 0:
                    raise ValueError("Salt transport failed")
                return value["parsed"]
            return value
    raise ValueError("No matching Salt result")

def observe(config, target, transport, runner=subprocess.run):
    inv = discover(config)
    if (not isinstance(target,str) or not ID.fullmatch(target) or target in inv.get("duplicates",[])
        or {"id":target,"transport":transport} not in inv["targets"]
        or transport not in ("salt-ssh","salt-minion")):
        raise ValueError("Unknown or ambiguous target")
    cmd = ["salt-ssh" if transport=="salt-ssh" else "salt","-c",str(config),"--out=json"]
    if transport=="salt-ssh": cmd += ssh_options()
    else: cmd += ["-t","10"]
    facts = {}
    for fn, args in (("grains.item",list(FIELDS)),("pkg.list_pkgs",[]),
                     ("service.get_running",[]),("network.netstat",[])):
        try:
            p = runner(cmd+["-L",target,fn,*args],capture_output=True,text=True,
                       timeout=45,stdin=subprocess.DEVNULL)
            if p.returncode or len(p.stdout)>MAX_OUTPUT:
                raise ValueError("Query failed or output exceeds limit")
            facts[fn] = {"value":result_value(p.stdout,target)}
        except (ValueError,OSError,subprocess.TimeoutExpired):
            facts[fn] = {"error":"Unavailable or invalid Salt response"}
    from datetime import datetime, timezone
    return summarize(target,transport,facts,datetime.now(timezone.utc).isoformat())

def summarize(target,transport,facts,checked):
    def value(key,typ):
        v=facts.get(key,{}).get("value")
        return v if isinstance(v,typ) else typ()
    grains={k:v for k,v in value("grains.item",dict).items()
            if k in FIELDS and isinstance(v,(str,int,float,bool))}
    pkgs=value("pkg.list_pkgs",dict)
    packages={k:str(v)[:120] for k,v in sorted(pkgs.items())
              if isinstance(k,str) and re.fullmatch(r"[A-Za-z0-9.+_:-]{1,100}",k)}
    services=sorted({s for s in value("service.get_running",list)
                     if isinstance(s,str) and re.fullmatch(r"[A-Za-z0-9_.@:-]{1,100}",s)})
    allowed={int(p) for p in os.environ.get("ENDERFLEET_AUDIT_TCP_PORTS","").split(",") if p.strip().isdigit() and 0<int(p)<65536}
    ports=set()
    for item in value("network.netstat",list):
        if not isinstance(item,dict) or str(item.get("state","")).upper() not in ("LISTEN","LISTENING"):
            continue
        proto=str(item.get("proto","")).lower()
        addr=str(item.get("local-address",""))
        m=re.search(r":(\d{1,5})$",addr)
        if proto.startswith("tcp") and m and int(m[1]) in allowed:
            ports.add(int(m[1]))
    roles=[]
    for name,pat in (("web",r"nginx|apache2|httpd"),("database",r"postgresql|mysql|mariadb")):
        hits=[p for p in packages if re.search(pat,p,re.I)]
        if hits:
            active=[s for s in services if re.search(pat,s,re.I)]
            roles.append({"suggestion":name,"confidence":"medium" if active else "low",
                          "evidence":{"packages":hits[:8],"running_services":active[:8]},
                          "evidence_type":"package-and-named-service" if active else "installed-package-only",
                          "running_workload_verified":bool(active),
                          "ownership_verified":False,
                          "adoption":"Review only"})
    drafts=[{"role":r["suggestion"],"status":"Needs operator review",
             "proposed_checks":{"packages":r["evidence"]["packages"],
             "services_to_verify":r["evidence"]["running_services"]},
             "note":"Confirm service ownership, configuration and dependencies before writing a state"} for r in roles]
    return {"target":target,"transport":transport,"checked":checked,"grains":grains,
            "packages":dict(list(packages.items())[:200]),"package_count":len(packages),
            "services":services[:200],"listening_tcp_ports":sorted(ports)[:100],
            "port_scope":"Operator-allowlisted TCP ports only; shared namespaces cannot establish ownership",
            "errors":{k:v["error"] for k,v in facts.items() if "error" in v},
            "suggestions":roles,"draft_review":drafts,"policy":"Observations only; no state applied"}

def install(app,config,authorize,token):
    @app.get("/discover-existing")
    def audit_page():
        return render_template_string(PAGE,targets=discover(config)["targets"],token=token)
    @app.post("/api/discover-existing")
    def audit_api():
        authorize()
        d=request.get_json(silent=True)
        if not isinstance(d,dict) or set(d)!={"target","transport"}:
            abort(400)
        try:
            return jsonify(observe(config,d["target"],d["transport"]))
        except (ValueError,TypeError):
            return jsonify(error="Unknown, ambiguous or unsupported target"),400

PAGE=r"""<!doctype html><title>Discover existing</title>
<body style="background:#101b2b;color:#e1ebfa;font:16px system-ui;padding:2rem">
<a style="color:#8dc9ff" href="/">Fleet overview</a><h1>Discover existing</h1>
<p>Read current facts from one enrolled Salt target. Suggestions are hypotheses.
No changes or automatic adoption occur. Installed packages do not establish running workloads. Named running services are separate evidence; custom unit names may be missed. Listening addresses and process arguments are omitted.</p>
<select id="target">{% for t in targets %}<option value="{{loop.index0}}">{{t.id}} · {{t.transport}}</option>{% endfor %}</select>
<button id="read">Collect observations</button><pre id="out" style="white-space:pre-wrap"></pre>
<script>
const targets={{targets|tojson}},token={{token|tojson}},el=id=>document.getElementById(id);
el('read').onclick=async()=>{const t=targets[Number(el('target').value)];if(!t)return;
el('read').disabled=true;el('out').textContent='Collecting '+t.id+'…';
try{const r=await fetch('/api/discover-existing',{method:'POST',headers:{'Content-Type':'application/json','X-Fleet-Token':token},body:JSON.stringify({target:t.id,transport:t.transport})});
if(!r.ok)throw Error('HTTP '+r.status+' · sign in or retry');el('out').textContent=JSON.stringify(await r.json(),null,2)}
catch(e){el('out').textContent=String(e)}finally{el('read').disabled=false}};
</script></body>"""