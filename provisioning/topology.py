"""Validate declared cluster identities and derive dependency order."""
import ipaddress
import re

def order(members):
    addresses=set(); ids=set(); hosts=set(); refs=set()
    for name,node in members.items():
        if not re.fullmatch(r"[a-z][a-z0-9-]{0,62}",name):
            raise ValueError("Invalid member ID")
        host=node["hostname"]; addr=str(ipaddress.ip_address(node["address"]))
        ident=node["node_id"]; ref=node["key_ref"]
        if host!=name or addr in addresses or ident in ids or host in hosts or ref in refs:
            raise ValueError("Duplicate or inconsistent member identity")
        if not isinstance(ident,int) or ident<1 or not isinstance(ref,str) or not ref:
            raise ValueError("Invalid member identity")
        addresses.add(addr); ids.add(ident); hosts.add(host); refs.add(ref)
    result=[]; visiting=set(); done=set()
    def visit(name):
        if name not in members: raise ValueError("Unknown dependency")
        if name in visiting: raise ValueError("Dependency cycle")
        if name in done: return
        visiting.add(name)
        for dep in members[name].get("depends_on",[]): visit(dep)
        visiting.remove(name); done.add(name); result.append(name)
    for name in sorted(members): visit(name)
    return result
