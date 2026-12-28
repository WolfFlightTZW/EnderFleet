"""Local first-run authentication."""
import hmac
import os
import secrets
from pathlib import Path
from flask import request, session, redirect, render_template_string, abort
from werkzeug.security import generate_password_hash, check_password_hash

FORM = """<!doctype html><title>EnderFleet access</title>
<h1>EnderFleet · {{ 'Create administrator' if setup else 'Sign in' }}</h1>
<p>{{ error }}</p><form method="post"><input type="hidden" name="csrf" value="{{ csrf }}">
<input type="password" name="password" minlength="12" required autocomplete="{{ 'new-password' if setup else 'current-password' }}">
<button>{{ 'Create administrator' if setup else 'Sign in' }}</button></form>
<p id="status" role="alert"></p>
<script>
// Submit through the normal CSRF-protected endpoint. Fetch sends the
// same-origin Origin header without relaxing the referrer policy.
document.querySelector('form').addEventListener('submit',async e=>{
 e.preventDefault();let form=e.currentTarget,button=form.querySelector('button');
 button.disabled=true;
 try{
  let r=await fetch('/auth',{method:'POST',body:new URLSearchParams(new FormData(form)),
   credentials:'same-origin',redirect:'follow'});
  if(r.redirected && new URL(r.url).origin===location.origin){location.href='/';return}
  if(!r.ok)throw Error('Sign-in failed · HTTP '+r.status);
  document.querySelector('#status').textContent='Sign-in failed. Check your password.';
 }catch(err){document.querySelector('#status').textContent=String(err)}
 finally{button.disabled=false}
});
</script>"""

def install(app, directory, port=8767, token=None):
    root = Path(directory).expanduser()
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    secret = root / "session-key"
    if not secret.exists():
        fd = os.open(secret, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(secrets.token_bytes(48))
    app.secret_key = secret.read_bytes()
    password = root / "admin-hash"

    @app.before_request
    def guard():
        if request.host not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            abort(403)
        if request.endpoint not in ("auth", "static") and not session.get("user"):
            if request.path.startswith("/api/"):
                abort(401)
            return redirect("/auth")

    @app.route("/auth", methods=["GET", "POST"])
    def auth():
        csrf = session.setdefault("csrf", secrets.token_urlsafe(32))
        error = ""
        if request.method == "POST":
            if request.headers.get("Origin") != "http://" + request.host or not hmac.compare_digest(request.form.get("csrf", ""), csrf):
                abort(403)
            value = request.form.get("password", "")
            if not 12 <= len(value) <= 1024:
                error = "Use a password of at least 12 characters."
            elif not password.exists():
                fd = os.open(password, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(fd, "w") as f:
                    f.write(generate_password_hash(value, method="scrypt"))
                session.clear()
                session["user"] = True
                session["role_session"] = secrets.token_urlsafe(32)
                return redirect("/")
            elif check_password_hash(password.read_text(), value):
                session.clear()
                session["user"] = True
                session["role_session"] = secrets.token_urlsafe(32)
                return redirect("/")
            else:
                error = "Sign-in failed."
        return render_template_string(FORM, setup=not password.exists(), csrf=csrf, error=error)

    @app.post("/logout")
    def logout():
        if not token or request.headers.get("Origin") != "http://" + request.host or not hmac.compare_digest(request.headers.get("X-Fleet-Token", ""), token):
            abort(403)
        session.clear()
        return redirect("/auth")