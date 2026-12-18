"""Legal-prefix offline divergence and ACT data-flow test, never physical rescue."""
import io,os,sys,json
from pathlib import Path
import numpy as np,h5py
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.control import JointLayout,Obs
from .state import candidate_hash,SP

def main(candidate):
    sys.path.insert(0,str(candidate));os.chdir(PROJECT/'data/Bench2Dex')
    from controller import Policy
    from geometric_capture import boundary
    results=[]
    for cid in ['R089','R096','R101']:
        c=read(LAB/'studies/reach27/cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'))
        with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
            q=f['robot/qpos'][400];last=f['action/commanded'][399];parent=f['action/commanded'][400];rgb={cam:np.array(Image.open(io.BytesIO(np.asarray(f[f'cameras/{cam}/rgb'][400],np.uint8).tobytes())).convert('RGB')) for cam in f['cameras'].keys()}
        obs=Obs(q=q,rgb=rgb,instruction='Place the ping-pong ball, golf ball, mini soccer ball, and tennis ball into the box, in that order.')
        def prepare():
            p=Policy(layout);p.initial_q=q.copy();p.t=401;p.last_target=last.copy();p.downstream=True;p.bridge_done=True;p.measured_step=0.;return p
        p=prepare();a=p.act(obs)[0];feature=p.capture_replacement.entry_feature
        class Poison:
            def get_action(self,*args,**kwargs):raise AssertionError('ACT proposal leaked into independent segment')
        other=prepare();other.actor=Poison();b=other.act(obs)[0]
        feature2=boundary(p.robot,p.routes.geometry,dict(zip(layout.names,map(float,q))),p.golf_local)
        assert np.array_equal(a,b) and feature==feature2
        results.append(dict(card=cid,input_cutoff_tick=400,parent_command_delta_rad=float(np.max(abs(a-parent))),independent_command_delta_rad=float(np.max(abs(a-last))),ACT_calls=p.act_queries,poison_ACT_invariance=True,feature=feature,legal_inputs_only=True,source='preaction q, RGB400, issued command399; no objects/score/future read'))
    out=dict(candidate_hash=candidate_hash(candidate),legal_inputs_only=True,actual_offline_command_divergence=any(r['parent_command_delta_rad']>.01 for r in results),rows=results,scope='offline original histories, not new physical success')
    write(SP/'geometric_capture_v1_divergence.json',out);print(json.dumps(out,ensure_ascii=False))
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
