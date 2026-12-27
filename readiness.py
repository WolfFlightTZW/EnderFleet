"""Read-only local prerequisite checks. Does not inspect credential contents."""
import importlib.metadata
import os
import platform
import shutil
from pathlib import Path
from flask import jsonify, render_template_string

GUIDE = "https://docs.saltproject.io/salt/install-guide/en/latest/"

def inspect(config):
    root = Path(config).expanduser()
    packages = {}
    for name in ("Flask", "PyYAML"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    tools = {name: bool(shutil.which(name)) for name in
             ("salt-ssh", "salt", "salt-master", "salt-minion")}
    files = {}
    for name in ("master", "roster"):
        path = root / name
        files[name] = "readable" if path.is_file() and os.access(path, os.R_OK) else "unavailable"
    # Inspect directory metadata only. Never open master, roster or key files here.
    for name in ("states", "pillar"):
        path = root / name
        files[name] = "readable directory" if path.is_dir() and os.access(path, os.R_OK | os.X_OK) else "unavailable"
    advice = []
    if not tools["salt-ssh"] and not tools["salt"]:
        advice.append("Install the required Salt transport using the official guide for your OS.")
    if tools["salt-ssh"] and not tools["salt-master"]:
        advice.append("Standalone Salt-SSH does not require a running salt-master daemon.")
    if files["master"] == "unavailable":
        advice.append("No readable master configuration at the selected directory. Select an existing configuration or prepare one manually.")
    else:
        advice.append("A configuration exists. Review its effective roots and roster in Salt discovery.")
    advice.append("Optional provider tools are checked when a provider is selected.")
    return dict(os=platform.system(), release=platform.release(), python=platform.python_version(),
                packages=packages, tools=tools, selected_directory=files,
                transport_available=bool(tools["salt-ssh"] or tools["salt"]),
                recommendations=advice, installation_guide=GUIDE)

def install(app, config):
    @app.get("/api/readiness")
    def readiness_api():
        return jsonify(inspect(config))

    @app.get("/readiness")
    def readiness_page():
        return render_template_string("""<!doctype html><title>EnderFleet readiness</title>
        <body style="background:#101b2b;color:#e1ebfa;font:16px system-ui;padding:2rem">
        <a href="/">Fleet</a> · <a href="/discovery">Discovery</a>
        <h1>Controller readiness</h1><p>Read-only local checks. No software or trust changes.</p>
        <pre>{{ result|tojson(indent=2) }}</pre>
        <a href="{{ guide }}">Official Salt installation guide</a></body>""",
                                      result=inspect(config), guide=GUIDE)
