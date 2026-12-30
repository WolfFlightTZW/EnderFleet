"""Authenticated reviewed container operations, disabled without registration."""
from flask import abort,jsonify,request,session

def install(app,authorize,plans):
    @app.post('/api/designer-container-review')
    def review():
        authorize();owner=session.get('role_session') if session.get('user') else None;d=request.get_json(silent=True)
        if not owner or not isinstance(d,dict):abort(403)
        try:
            if set(d)=={'spec'}:return jsonify(plans.review(d['spec'],owner))
            if set(d)=={'spec','operation'}:return jsonify(plans.lifecycle_review(d['spec'],d['operation'],owner))
            abort(400)
        except (ValueError,KeyError,TypeError,OSError) as e:return jsonify(error=str(e)[:160]),409
    @app.post('/api/designer-container-apply')
    def apply():
        authorize();owner=session.get('role_session') if session.get('user') else None;d=request.get_json(silent=True)
        if not owner or not isinstance(d,dict) or set(d)!={'approval','sha256','confirm','lifecycle'} or d['confirm']!=d['sha256']:abort(403)
        try:
            fn=plans.lifecycle_apply if d['lifecycle'] is True else plans.apply
            return jsonify(fn(d['approval'],owner,d['sha256']))
        except (ValueError,KeyError,TypeError,OSError) as e:return jsonify(error=str(e)[:160]),409
