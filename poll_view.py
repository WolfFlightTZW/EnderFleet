"""Read-only view of the independently running polling worker."""
import os
import sqlite3
from flask import jsonify, render_template_string
from poll_worker import persisted

def install(app):
    @app.get("/polling")
    def polling_page():
        return render_template_string(PAGE)

    @app.get("/api/polling")
    def polling_status():
        path=os.environ.get("ENDERFLEET_POLL_DB")
        try: return jsonify(checks=persisted(path) if path else [],configured=bool(path),mode="read-only")
        except (OSError,ValueError,sqlite3.Error):
            return jsonify(error="Polling evidence unavailable"),503

PAGE="""<!doctype html><title>Background monitoring</title><a href="/">Fleet</a>
<h1>Background monitoring</h1><p>Stored observations only. Refreshing this page never runs Salt.</p>
<button id="refresh">Refresh stored evidence</button><pre id="out" aria-live="polite"></pre>
<script>
async function read(){let out=document.querySelector('#out');try{
let r=await fetch('/api/polling');if(!r.ok)throw Error('HTTP '+r.status);
out.textContent=JSON.stringify(await r.json(),null,2)}catch(e){out.textContent=String(e)}}
document.querySelector('#refresh').onclick=read;read();
</script>"""
