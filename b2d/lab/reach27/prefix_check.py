"""Offline identical-input equivalence, not a simulation or replay rescue."""
import sys,os,io,contextlib,json
from pathlib import Path
import h5py,numpy as np
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.control import JointLayout,Obs

def main():
    candidate=(PROJECT/sys.argv[1]).resolve();run=LAB/'runs'/sys.argv[2];ep=int(sys.argv[3]);recording=next((run/'recordings').rglob(f'episode_{ep:06d}.hdf5'));layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'))
    os.chdir(PROJECT/'data/Bench2Dex');sys.path.insert(0,str(candidate));from first_ball import Policy as Parent
    import importlib.util
    spec=importlib.util.spec_from_file_location('handoff_candidate',candidate/'controller.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    a=Parent(layout);b=mod.Policy(layout);maximum=0.;equal=0
    with h5py.File(recording) as f, (LAB/f'studies/reach27/prefix_equivalence_{candidate.name}_events.log').open('w') as sink:
        for t in range(400):
            rgb={cam:np.array(Image.open(io.BytesIO(np.asarray(f['cameras/'+cam+'/rgb'][t],dtype=np.uint8).tobytes())).convert('RGB')) for cam in f['cameras']};obs=Obs.from_remote(dict(joint_action={'qpos':f['robot/qpos'][t]},observation={k:{'rgb':v} for k,v in rgb.items()},language='Load the four balls in order'))
            with contextlib.redirect_stdout(sink):
                a.observe(obs);b.observe(obs);aa=a.act(obs);bb=b.act(obs)
            maximum=max(maximum,float(np.max(abs(aa-bb))));equal+=bool(np.array_equal(aa,bb));a.last_target=aa[-1].copy();b.last_target=bb[-1].copy()
    out=dict(candidate=str(candidate.relative_to(PROJECT)),recording_sha256=sha(recording),ticks=400,bit_equal_ticks=equal,max_command_difference_rad=maximum,ACT_loaded_before_handoff=b.actor is not None,first_ball_source_sha256=sha(candidate/'first_ball.py'),reference_source_sha256=sha(PROJECT/'research/work/reach27/B/rep1/route_v1/policy.py'),scope='same legally recorded but JPEG-compressed observations supplied to both controllers; equivalence only, no physical outcome claim')
    write(LAB/f'studies/reach27/prefix_equivalence_{candidate.name}.json',out);print(json.dumps(out));assert equal==400 and b.actor is None and out['first_ball_source_sha256']==out['reference_source_sha256']
if __name__=='__main__':main()
