"""Read-only structural counterexample check; frozen H008 stays unchanged."""
import sys,numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.control import JointLayout
from b2d.lab.reach27.geometry import Geometry,URDF,events
from .state import SP

def main():
    sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1'));sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/mesh_capture_v1'));root=PROJECT/'research/work/golf27/B/rep1/mesh_support_envelope_v1';sys.path.insert(0,str(root));from robot import Robot
    from upper_arm_support import UpperArmSupport
    from arm_route import plan
    from arm_route_v3 import clear as original_clear
    robot=Robot(URDF);geometry=Geometry();model=UpperArmSupport(geometry);nominal=read(PROJECT/'research/work/golf27/B/rep1/mesh_capture_v1/nominal_grasps.json')['plans'][0];rows=[]
    for item in read(SP/'entry_rescue_probe.json')['rows']:
        cid=item['card'];tick=item['tick'];card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{card["episodes"][0]:06d}.json'));e=next(x for x in lines(run/'audit/attempt27_layers.jsonl') if x['tick']==tick);state=e['legal_controller_state_before_observe'];named=dict(zip(layout.names,e['q']));B=np.array(state['B'])
        if cid=='G029':
            event=next(x for x in events(run,card['episodes'][0]) if x['skill_event']=='mesh27_domain' and x['tick']==tick);cal=event['observation']['stereo']['calibration'];stereo=event['observation']['stereo'];candidates=[x for x in lines(run/'audit/attempt27_layers.jsonl') if x['tick']==tick]
            from .reconstruct_cap import reconstruct
            from stereo_surface import F,ORIGIN,ROT
            from vision import BASE_R,BASE_T
            det=reconstruct(event['observation']['stereo'],F,ORIGIN,ROT,BASE_R,BASE_T)
            if not det:rows.append(dict(card=cid,tick=tick,status='no_reconstructable_hypotheses'));continue
            C=np.array(det[0]['center'])
        else:
            old=next(x for x in read(SP/'action_calibrated_v2_probe.json')['rows'] if x.get('card')==cid and x.get('tick')==tick);cal=old['observation_report']['calibration'];C=np.array(old['detection']['center'])
        hypotheses=[d['center'] for d in det] if cid=='G029' else [C.tolist()]
        table=cal['plane_corrected'][2]-.75;old_ok,old_report=original_clear(geometry,layout,np.array(e['q']),table,B);new=model.evaluate(geometry.poses(named),table);alternatives=[]
        for center in hypotheses:
            route,report=plan(robot,geometry,layout,np.array(e['q']),center,B,nominal,1190-tick);alternatives.append(dict(center=center,route=route,report=report))
        rows.append(dict(card=cid,tick=tick,original_allowed=old_ok,original_rejection=old_report,structural=new,alternatives=alternatives,target_selection_scope='unlogged cross-view selection UNKNOWN when multiple current stereo hypotheses remain'));print(cid,tick,new,[x['report']['reason'] for x in alternatives],flush=True)
    write(SP/'support_envelope_probe.json',dict(source_sha256=sha(root/'upper_arm_support.py'),structural_model=model.description,rows=rows,simulation_calls=0,truth_used=False,scope='connected-component representation counterexample, not an admitted controller or physical success'))
if __name__=='__main__':main()
