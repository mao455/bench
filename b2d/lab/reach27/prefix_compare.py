"""Same legal recorded inputs, paired controller execution for unchanged first400."""
import sys,os,io,contextlib,importlib.util
import numpy as np,h5py,yaml
from PIL import Image
from b2d.control import JointLayout,Obs
from .state import PROJECT,SP,LAB,CANDIDATES,read,write,sha,candidate_hash

def validate_shared_runtime(parent,child):
    metadata={'PROVENANCE.md','candidate.yaml'}
    def inventory(root):
        return {str(p.relative_to(root)):sha(p) for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts and str(p.relative_to(root)) not in metadata}
    a,b=inventory(parent),inventory(child)
    if set(a)!=set(b):raise ValueError('Shared runtime file inventory differs; use isolated replay')
    changed=[name for name in a if a[name]!=b[name]]
    if any(name!='controller.py' for name in changed):raise ValueError('Shared runtime artifact differs; use isolated replay: '+str(changed))
    for root in (parent,child):
        cfg=yaml.safe_load((root/'candidate.yaml').read_text())
        if cfg.get('entry')!='controller.py' or set(cfg.get('input_fields',[]))!={'q','rgb','instruction'}:raise ValueError('Controller entry or legal input contract differs')
    return changed

def compare(parent,child,cid,episode,steps=400):
    a=CANDIDATES/parent;b=CANDIDATES/child
    validate_shared_runtime(a,b)
    sys.path.insert(0,str(PROJECT/'data/Bench2Dex'));sys.path.insert(0,str(a));os.chdir(PROJECT/'data/Bench2Dex');classes=[]
    for label,path in [('parent',a),('child',b)]:
        spec=importlib.util.spec_from_file_location('prefix_compare_'+label,path/'controller.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);classes.append(m.Policy)
    card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{episode:06d}.json'));policies=[c(layout) for c in classes];errors=[];path=next((run/'recordings').rglob(f'episode_{episode:06d}.hdf5'))
    with h5py.File(path) as f,(SP/f'{child}_{cid}_{episode}_prefix_compare.log').open('w') as sink:
        for tick in range(steps):
            rgb={k:np.array(Image.open(io.BytesIO(np.asarray(f['cameras/'+k+'/rgb'][tick],np.uint8).tobytes())).convert('RGB')) for k in f['cameras']};obs=Obs(q=f['robot/qpos'][tick],rgb=rgb,instruction='Load the four balls in order');actions=[]
            for policy in policies:
                with contextlib.redirect_stdout(sink):policy.observe(obs);action=policy.act(obs)
                policy.last_target=action[0].copy();actions.append(action)
            errors.append(float(np.max(abs(actions[0]-actions[1]))))
    result=dict(ACT_loaded=[policy.actor is not None for policy in policies],end_modes=[policy.mode for policy in policies],parent=parent,child=child,parent_hash=candidate_hash(a),child_hash=candidate_hash(b),card=cid,episode=episode,steps=steps,bit_equal=all(x==0 for x in errors),maximum_action_difference_rad=max(errors),first_difference=next((t for t,x in enumerate(errors) if x!=0),None),source_sha256=sha(path),scope='two controllers on identical recorded legal RGB/q; proves tested prefix equivalence, not candidate closed-loop success')
    write(SP/f'{child}_{cid}_{episode}_prefix_compare.json',result)
    if not result['bit_equal']:raise AssertionError(result)
    return result
if __name__=='__main__':print(compare(sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4])))
