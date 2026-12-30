"""Reviewed, isolated Docker deployments over the enrolled Salt transport.

The existing DockerLab ownership and lifecycle driver is reused. Images are
pre-approved, digest-pinned local images. No arbitrary commands or host mounts.
"""
import base64,hashlib,json,re,secrets,shlex,subprocess,tempfile,time
from pathlib import Path
from providers.docker_lab import DockerLab

class ContainerPlans:
    def __init__(self, policies, saltcmd, inventory, workspace, enrollment=None):
        self.policies=policies;self.saltcmd=saltcmd;self.inventory=inventory
        self.workspace=Path(workspace);self.pending={}
        self.enrollment=enrollment

    def compile(self,spec):
        if not isinstance(spec,dict) or set(spec)!={'site','name','image','body'}:
            raise ValueError('Exact container specification required')
        site=spec['site']; policy=self.policies.get(site,{})
        if not re.fullmatch(r'ef-[a-z0-9-]{3,48}',str(spec['name'])):raise ValueError('Invalid owned name')
        image=policy.get('images',{}).get(spec['image'])
        if not isinstance(image,str) or not re.fullmatch(r'[a-z0-9./_-]+@sha256:[0-9a-f]{64}',image):
            raise ValueError('Verified local image required')
        if not isinstance(spec['body'],str) or not re.fullmatch(r'[A-Za-z0-9 .,!?_-]{1,160}',spec['body']):
            raise ValueError('Invalid synthetic response')
        target=policy.get('target');tr=policy.get('transport')
        row=self.inventory().get(target,{})
        if tr not in ('salt-ssh','salt-minion') or tr not in row.get('transports',{}):
            raise ValueError('Enrolled site host required')
        plan=dict(spec=dict(spec),target=target,transport=tr,image=image,network='none',
                  memory_mib=128,cpus=0.5,execution_authorized=False)
        plan['sha256']=hashlib.sha256(json.dumps(plan,sort_keys=True).encode()).hexdigest()
        return plan

    def driver(self,plan):
        target=plan['target'];tr=plan['transport'];row=self.inventory().get(target,{})
        cfg=row.get('transports',{}).get(tr);ident=row.get('enrolled_id',target)
        if not cfg:raise ValueError('Target enrollment changed')
        def run(argv,**kwargs):
            # Only DockerLab-generated argv is accepted. Salt executes without a shell.
            if argv[0]!='docker':raise ValueError('Unexpected runtime command')
            p=self.saltcmd(cfg,ident,tr,'cmd.run_all',[shlex.join(argv),'python_shell=False'])
            if p.returncode:raise ValueError('Salt transport failed')
            r=json.loads(p.stdout).get(ident,{})
            return subprocess.CompletedProcess(argv,r.get('retcode',1),r.get('stdout',''),r.get('stderr',''))
        root=self.workspace/plan['spec']['name'];root.mkdir(mode=0o700,parents=True,exist_ok=True)
        encoded=base64.b64encode(plan['spec']['body'].encode()).decode()
        script="while true; do { printf 'HTTP/1.1 200 OK\\r\\nConnection: close\\r\\n\\r\\n'; echo '"+encoded+"' | busybox base64 -d; } | busybox nc -l -p 8080; done"
        return DockerLab(root,runner=run,name=plan['spec']['name'],image=plan['image'],
                         script=script,page=plan['spec']['body'])

    def review(self,spec,owner):
        if not owner:raise ValueError('Operator required')
        plan=self.compile(spec);driver=self.driver(plan)
        if driver.inspect()['state']!='absent':raise ValueError('Name already owned')
        image=json.loads(driver.call(['image','inspect',plan['image']]))
        if len(image)!=1 or not re.fullmatch(r'sha256:[0-9a-f]{64}',image[0].get('Id','')):
            raise ValueError('Pinned image unavailable')
        token=secrets.token_urlsafe(32);self.pending[token]=(time.monotonic()+180,owner,plan)
        return dict(plan=plan,approval=token,image_id=image[0]['Id'])

    def apply(self,token,owner,digest):
        entry=self.pending.pop(token,None)
        if not entry or len(entry)!=3 or entry[0]<time.monotonic() or entry[1]!=owner or entry[2]['sha256']!=digest:
            raise ValueError('Invalid approval')
        plan=entry[2]
        if self.compile(plan['spec'])!=plan:raise ValueError('Policy changed')
        driver=self.driver(plan);before=driver.inspect()
        if before['state']!='absent':raise ValueError('Container appeared')
        result=driver.execute('deploy',before)
        if self.enrollment:
            from managed_guest_inventory import update
            try:update(self.enrollment,plan['spec']['name'],dict(site=plan['spec']['site'],host=plan['target'],
                uuid=result['id'],image_id=result['image_id']))
            except Exception:
                driver.execute('standby',driver.inspect())
                driver.execute('remove',driver.inspect())
                raise
        repeat=driver.execute('reconcile',driver.inspect())
        return dict(result=result,repeat=repeat,proof=driver.proof(),sha256=digest)

    def lifecycle_review(self,spec,operation,owner):
        if not owner or operation not in ('reconcile','standby','start','remove'):
            raise ValueError('Invalid lifecycle request')
        plan=self.compile(spec);observed=self.driver(plan).inspect()
        allowed={'reconcile':'running','standby':'running','start':'stopped','remove':'stopped'}
        if observed['state']!=allowed[operation]:raise ValueError('Unexpected container state')
        token=secrets.token_urlsafe(32)
        self.pending[token]=(time.monotonic()+180,owner,plan,operation,observed)
        return dict(plan=plan,operation=operation,observed=observed,approval=token)

    def lifecycle_apply(self,token,owner,digest):
        entry=self.pending.pop(token,None)
        if not entry or len(entry)!=5 or entry[0]<time.monotonic() or entry[1]!=owner:
            raise ValueError('Invalid lifecycle approval')
        _,_,plan,operation,observed=entry
        if plan['sha256']!=digest or self.compile(plan['spec'])!=plan:raise ValueError('Plan changed')
        result=self.driver(plan).execute(operation,observed)
        if operation=='remove' and self.enrollment:
            from managed_guest_inventory import update
            update(self.enrollment,plan['spec']['name'],expected=observed['id'])
        return result
