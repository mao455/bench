"""Compare old whole-envelope stall predicate with earlier encoder evidence; offline only."""
import sys,h5py,numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,lines
from b2d.lab.reach27.geometry import Geometry
from .state import SP

def main():
 sys.path.insert(0,str(PROJECT/'research/work/reach27/B/rep1/bilateral_feedback_v35'));from finger_feedback import FingerFeedback
 G=Geometry();out=[]
 for cid in ['R089','R090','R096','R101']:
  c=read(LAB/'studies/reach27/cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];ep=c['episodes'][0];l=read(run/f'audit/layout_episode_{ep:06d}.json');names=l['active_joint_names'];ids=[i for i,n in enumerate(names) if n.startswith('right_finger')];lo=np.array(l['lower']);hi=np.array(l['upper']);old=FingerFeedback();records=[]
  with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:]
  for t in range(400,min(510,len(q))):
   P=G.poses(dict(zip(names,map(float,q[t]))));cmd=G.poses(dict(zip(names,map(float,a[t]))));low=min(float((v@P[n][:3,:3].T+P[n][:3,3])[:,2].min()) for n,(v,_) in zip(G.names,G.meshes) if n.startswith('right_finger'));err=np.max(abs(q[t,ids]-a[t-1,ids]));e=old.update(t,float(P['right_palm_link'][2,3]),low,float(cmd['right_palm_link'][2,3]),float(err));resid=abs(q[t,ids]-a[t-1,ids]);prior=abs(q[t-1,ids]-a[t-2,ids]);j=int(np.argmax(resid));unexpected=bool(resid[j]>.03 and resid[j]-prior[j]>.01 and np.max(abs(a[t-1,ids]-a[t-2,ids]))<.02 and cmd['right_palm_link'][2,3]<P['right_palm_link'][2,3]-.001)
   ex=float(np.maximum(np.maximum(lo-q[t],q[t]-hi),0)[ids].max());records.append(dict(tick=t,old=e,new_unexpected_tracking=unexpected,joint=names[ids[j]],error_rad=float(resid[j]),error_growth_rad=float(resid[j]-prior[j]),palm_command_error_mm=float((P['right_palm_link'][2,3]-cmd['right_palm_link'][2,3])*1000),excess_rad=ex))
  first_new=next((r['tick'] for r in records if r['new_unexpected_tracking']),None);first_old=next((r['tick'] for r in records if r['old']['triggered']),None);first_ex=next((r['tick'] for r in records if r['excess_rad']>.005),None);row=dict(card=cid,first_earlier_trigger=first_new,first_old_trigger=first_old,first_excess_tick=first_ex,lead_ticks=None if first_new is None or first_ex is None else first_ex-first_new,first_evidence=next((r for r in records if r['new_unexpected_tracking']),None),records=records);out.append(row);print({k:v for k,v in row.items() if k!='records'})
 write(SP/'finger_trigger_comparison.json',dict(rows=out,scope='same historical commands and measured q; old whole-hand envelope versus new diagnostic; neither causal intervention nor prospective validation'))
if __name__=='__main__':main()
