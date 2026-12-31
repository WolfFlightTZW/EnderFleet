"""Local-only alpha: discover Salt targets and explicitly request a read-only ping."""
import os
import secrets
import subprocess
from pathlib import Path
from flask import Flask, abort, jsonify, render_template_string, request
from auth import install
from discovery import discover, ping
from grains import install as install_grains
from readiness import install as install_readiness

TOKEN = secrets.token_urlsafe(32)

def create_app(config=None, auth_dir=None, port=8765):
    app = Flask(__name__)
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict",
                      MAX_CONTENT_LENGTH=16384)
    config = Path(config or os.environ.get("ENDERFLEET_SALT_CONFIG", "~/.config/salt")).expanduser()
    install(app, auth_dir or os.environ.get("ENDERFLEET_AUTH_DIR", "~/.config/ender-fleet-alpha"), port, TOKEN)

    def authorize():
        if (request.headers.get("Origin") != "http://" + request.host or not request.is_json
                or not secrets.compare_digest(request.headers.get("X-Fleet-Token", ""), TOKEN)):
            abort(403)
    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return response

    from inventory_audit import install as install_audit
    install_audit(app, config, authorize, TOKEN)
    from vagrant_view import install as install_vagrant
    install_vagrant(app, authorize, TOKEN)
    from docker_lab_view import install as install_docker_lab
    install_docker_lab(app, authorize, TOKEN)
    if os.environ.get('ENDERFLEET_CONTAINER_REGISTRATION'):
        from container_registration import configure
        from container_plan_view import install as install_container_plans
        plans=configure(os.environ['ENDERFLEET_CONTAINER_REGISTRATION'],
                        os.environ['ENDERFLEET_CONTAINER_WORKSPACE'])
        install_container_plans(app,authorize,plans)
    from qemu_lab_view import install as install_qemu_lab
    install_qemu_lab(app, authorize, TOKEN)
    from monitor_view import install as install_monitor
    install_monitor(app, config, authorize, TOKEN)
    from schedule_view import install as install_schedule
    install_schedule(app, config, authorize, TOKEN)
    from orchestrator_schedule_view import install as install_orchestrator_schedules
    install_orchestrator_schedules(app, config, authorize, TOKEN)
    from policy_detail import install as install_policy_detail
    install_policy_detail(app, config, authorize, TOKEN)
    from poll_view import install as install_poll_view
    install_poll_view(app)
    from remediation_diagnostics import install as install_diagnostics
    install_diagnostics(app, config, authorize, TOKEN)
    from insight_view import install as install_insight
    install_insight(app, config, authorize, TOKEN)
    from scoped_view import install as install_scoped
    install_scoped(app, authorize, TOKEN)
    from recovery_view import install as install_recovery
    install_recovery(app, authorize, TOKEN)
    from dr_view import install as install_dr
    install_dr(app)
    install_grains(app, config, authorize, TOKEN)
    install_readiness(app, config)
    from provisioning.minion_roles import install as install_roles
    install_roles(app, config, authorize, TOKEN)
    from console import install as install_console
    install_console(app, config, authorize, TOKEN)
    from direct_lab_view import install as install_direct_labs
    install_direct_labs(app, authorize, TOKEN)
    from provider_view import install as install_provider
    install_provider(app, authorize)

    @app.get("/")
    def index():
        return render_template_string("""<!doctype html><title>EnderFleet Alpha</title>
        <h1>EnderFleet · Salt environment</h1><p>Read-only discovery</p>
        {% for t in inventory.targets %}<p>{{t.id}} · {{t.transport}}
        <button data-id="{{t.id}}" data-transport="{{t.transport}}">Ping</button></p>{% endfor %}
        {% for w in inventory.warnings %}<p>{{w}}</p>{% endfor %}
        <pre id="result"></pre><a href="/api/discovery">Inventory JSON</a> · <a href="/grains">Grain selector</a> · <a href="/state-insight">State evidence &amp; adoption</a> · <a href="/monitoring">Monitoring</a> · <a href="/design-conversation">Design conversation</a> · <a href="/design-new">Design template</a> · <a href="/discover-existing">Discover existing</a> · <a href="/readiness">Readiness</a> · <a href="/roles">Reviewed roles</a> · <a href="/console">Salt console</a> · <a href="/direct-labs">Direct lab providers</a> · <a href="/provider-lab">Provider planning</a> · <a href="/vagrant">Vagrant lab</a> · <a href="/scoped-providers">Scoped providers</a> · <a href="/docker-lab">Disposable Docker lab</a> · <a href="/qemu-lab">QEMU lab</a> · <a href="/recovery-evidence">Recovery evidence</a> · <a href="/recovery-planning">Recovery planning</a>
        <a href="/orchestrator-schedules">Orchestrator schedules</a>
        <button id="logout">Sign out</button>
        <script>
        const token = {{ token|tojson }};
        async function post(path, body) {
          return fetch(path, {method:'POST', headers:{'Content-Type':'application/json','X-Fleet-Token':token},body:JSON.stringify(body)});
        }
        document.querySelectorAll('[data-id]').forEach(b => b.onclick = async () => {
          const r = await post('/api/ping', {target:b.dataset.id,transport:b.dataset.transport});
          document.querySelector('#result').textContent = await r.text();
        });
        document.querySelector('#logout').onclick = async () => {
          await post('/logout', {}); location.href='/auth';
        };
        </script>""", inventory=discover(config), token=TOKEN)

    @app.get("/api/discovery")
    def inventory():
        return jsonify(discover(config))

    @app.post("/api/ping")
    def check():
        if request.headers.get("Origin") != "http://" + request.host or not secrets.compare_digest(
                request.headers.get("X-Fleet-Token", ""), TOKEN):
            abort(403)
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or set(data) != {"target", "transport"} or not all(isinstance(v,str) for v in data.values()):
            abort(400)
        try:
            return jsonify(ping(config, data["target"], data["transport"]))
        except (ValueError, OSError, subprocess.TimeoutExpired):
            return jsonify(error="Target unavailable or not enrolled"), 400
    return app

if __name__ == "__main__":
    port = int(os.environ.get("ENDERFLEET_PORT", "8765"))
    if not 1024 <= port <= 65535:
        raise ValueError("Invalid local port")
    create_app(port=port).run(host="127.0.0.1", port=port, threaded=True)
