"""Legal nominal hand proposal search; no simulation or object state."""
import sys
from b2d.lab.core import PROJECT,LAB,read,write,lines
from b2d.control import JointLayout
from b2d.lab.reach27.geometry import Geometry,URDF
from .state import SP

def main():
    root=PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1';sys.path.insert(0,str(root));sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/calibrated_golf_observer_v1'))
    from robot import Robot
    from grasp_search import search
    c=read(SP/'cards/G021.json');run=LAB/'runs'/c['run_id'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));q=lines(run/'audit/attempt27_layers.jsonl')[0]['q'];prior=read(PROJECT/'research/work/reach27/B/rep1/golf_goalset_v6/golf_prior.json')
    plans,report=search(Robot(URDF),Geometry(),layout,q,prior)
    write(SP/'grasp_search_probe.json',dict(plans=plans,report=report,simulation_calls=0,truth_used=False))
    print('accepted',len(plans),flush=True)
    for r in report['records']:print(r['center_id'],r['reason'],r['max_tip_error_m'],r.get('best_orientation',{}).get('clearance_m'),flush=True)

if __name__=='__main__':main()
