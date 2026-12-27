from flask import abort, jsonify, render_template_string, request
from providers.fixture import FixtureProvider
from provisioning.adapter import load_inventory, capabilities, classify

def install(app, authorize):
    # Synthetic provider only. No live provider execution is registered.
    @app.get("/provider-lab")
    def provider_lab():
        return render_template_string("""<!doctype html><title>Provider planning</title>
        <a href="/">Fleet</a><h1>Provider planning · synthetic fixture</h1>
        <p>Inspect declared intent and observed state. No deployment is performed.</p>
        <button id="inspect">Inspect fixture</button><pre id="out"></pre>
        <script>document.querySelector('#inspect').onclick=async()=>{
        let r=await fetch('/api/provider-fixture');document.querySelector('#out').textContent=await r.text()}</script>""")
    @app.get("/api/provider-fixture")
    def fixture():
        guest={"id":"demo-guest"}
        observed=FixtureProvider({"demo-guest":{"state":"stopped","provider_available":True}}).call("inspect",guest)
        return jsonify(synthetic=True,guest=guest,observation=observed,
                       status=classify(observed),capabilities=capabilities(observed),
                       execution_supported=False)
