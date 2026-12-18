"""Call the production post-parent controller on identical legal recorded actions/q."""
import sys,os,contextlib
import numpy as np,h5py
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.control import JointLayout,Obs
from .state import SP,CANDIDATES,candidate_hash

def main():
 candidate=CANDIDATES/'residual_brake_v5';sys.path.insert(0,str(candidate));sys.path.insert(1,str(PROJECT/'data/Bench2Dex'));os.chdir(PROJECT/'data/Bench2Dex');from controller import Policy
 rows=[];development=read(SP/'residual_boundary_development.json')
 for cid in ['R089','R090','R096','R101','C006']:
  c=read((SP if cid.startswith('C') else LAB/'studies/reach27')/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{ep:06d}.json'));p=Policy(layout);path=next((run/'recordings').rglob('*.hdf5'));warning=next(r['first_prediction']['input_cutoff_tick'] for r in development['rows'] if r['card']==cid);actions=[];differences=[]
  with h5py.File(path) as f,open(SP/f'{cid}_residual_brake_replay.log','w') as sink:
   for tick in range(400,warning+2):
    p.t=tick+1;p.last_target=f['action/commanded'][tick-1];obs=Obs(q=f['robot/qpos'][tick],rgb={},instruction='');nominal=f['action/commanded'][tick].astype(float)
    with contextlib.redirect_stdout(sink):target=p.early_brake.step(p,obs,nominal)
    differences.append(float(np.max(abs(target-nominal))));actions.append(target)
  first=next((i+400 for i,d in enumerate(differences) if d>1e-6),None);row=dict(card=cid,first_warning_tick=warning,first_command_difference_tick=first,prefix_equal=first==warning,first_command_difference_rad=differences[warning-400],maximum_command_difference_rad=max(differences),ACT_extra_calls=p.act_queries,source_sha256=sha(path),legal_channels=['measured q','previous issued target','current frozen ACT proposal','URDF FK']);rows.append(row);print(row)
  assert first==warning and p.act_queries==0
 write(SP/'residual_brake_v5_divergence.json',dict(candidate_hash=candidate_hash(candidate),legal_inputs_only=True,actual_offline_command_divergence=all(r['first_command_difference_rad']>1e-6 for r in rows),rows=rows,scope='actual EarlyBrake.step used by Policy.act after original ACT proposal; numerical replay, after fork recorded parent feedback is not physical child feedback'))
if __name__=='__main__':main()
