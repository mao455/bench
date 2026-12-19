"""Check real opening/closure paths for the independently verified endpoint grasps."""
import sys
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.lab.reach27.geometry import Geometry,URDF
from .state import SP
from .grasp_wrench_probe import support

def main():
    sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1'));sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/mesh_capture_v1'))
    from robot import Robot
    from opening_plan import opening
    c=read(SP/'cards/G021.json');run=LAB/'runs'/c['run_id'];layout=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json');q=dict(zip(layout['active_joint_names'],lines(run/'audit/attempt27_layers.jsonl')[0]['q']));robot=Robot(URDF);geometry=Geometry();source=SP/'joint_surface_grasp_probe.json';rows=[]
    for index,plan in enumerate(read(source)['plans']):
        candidate,report=opening(robot,geometry,layout,q,plan,support);rows.append(dict(index=index,plan=candidate,report=report));print(index,report['reason'],flush=True)
    write(SP/'mesh_opening_probe.json',dict(source_sha256=sha(source),rows=rows,accepted=sum(r['plan'] is not None for r in rows),simulation_calls=0,truth_used=False))

if __name__=='__main__':main()
