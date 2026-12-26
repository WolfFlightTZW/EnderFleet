"""Validate post-restore Salt results without reseeding data."""

def summarize(states):
    if not isinstance(states,dict) or not states:
        return dict(valid=False,changes=None)
    valid=all(s.get("result") in (True,None) for s in states.values())
    return dict(valid=valid,changes=sum(bool(s.get("changes")) or s.get("result") is None for s in states.values()))

def converged(states):
    result=summarize(states)
    return result["valid"] and result["changes"]==0
