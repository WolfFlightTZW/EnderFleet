"""Read-only display of operator-protected DR verification records."""
import os
from flask import jsonify, render_template_string
from provisioning.dr_evidence import read_records, readiness

def install(app):
    @app.get("/recovery-evidence")
    def dr_evidence_page():
        path=os.environ.get("ENDERFLEET_DR_RECORDS")
        try:
            records=read_records(path) if path else []
            rows=[dict(record=r,readiness=readiness(r,30*86400)) for r in records]
        except (OSError,ValueError,TypeError):
            return "Recovery evidence unavailable",503
        return render_template_string("""<!doctype html><title>Recovery evidence</title>
        <body style="background:#101b2b;color:#e1ebfa;font:16px system-ui;padding:2rem">
        <a href="/" style="color:#8dc9ff">Fleet overview</a><h1>Recovery verification</h1>
        <p>Health and backup presence do not establish tested recovery. Records are
        operator-supplied evidence, not an automatic recovery guarantee.</p>
        {% for row in rows %}<section><h2>{{row.record.target}} · {{row.readiness}}</h2>
        <pre>{{row.record|tojson(indent=2)}}</pre></section>{% else %}<p>No verification records.</p>{% endfor %}</body>""",rows=rows)