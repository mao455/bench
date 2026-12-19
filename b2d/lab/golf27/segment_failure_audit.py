"""Measured object motion versus observed segment handoff; privileged audit only."""
import sys
from collections import Counter
import numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,sha,lines,LabError
from b2d.lab.reach27.geometry import events,URDF
from .state import SP


def analyze(cid):
    card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];record_path=SP/'records'/f'golf27_{cid}.json'
    if not record_path.exists():raise LabError('Wait for normal harvest; do not read partially written trajectories')
    record=read(record_path);signal_path=SP/'signals'/f'{run.name}_{card["episodes"][0]}.npz';x=np.load(signal_path);ev=events(run,card['episodes'][0]);controls=[e for e in ev if e['skill_event']=='mesh27_control'];domains=[e for e in ev if e['skill_event']=='mesh27_domain'];layout=read(run/f'audit/layout_episode_{card["episodes"][0]:06d}.json');root=PROJECT/'research/work/golf27/B/rep1/mesh_segment_v1';sys.path.insert(0,str(root));from robot import Robot
    robot=Robot(URDF);local=np.array(read(root/'mesh_nominal_grasps.json')['plans'][0]['center_local_m']);q=x['q'];centers=x['C'][:,1];palm=[];expected=[]
    for row in q:
        P=robot.pose(dict(zip(layout['active_joint_names'],row)));palm.append(P[:3,3]);expected.append(P[:3,:3]@local+P[:3,3])
    palm=np.array(palm);expected=np.array(expected);blocks=[]
    for e in controls:
        if not blocks or blocks[-1]['stage']!=e['stage']:blocks.append(dict(stage=e['stage'],start_tick=e['tick'],end_tick=e['tick']))
        else:blocks[-1]['end_tick']=e['tick']
    for b in blocks:
        a=b['start_tick'];end=min(len(q)-1,b['end_tick']+1);s=centers[a:end+1];p=palm[a:end+1];b.update(post_frame=end,object_rise_m=float(s[-1,2]-s[0,2]),object_max_rise_m=float(s[:,2].max()-s[0,2]),object_translation_m=float(np.linalg.norm(s[-1]-s[0])),palm_rise_m=float(p[-1,2]-p[0,2]),capture_reference_error_start_m=float(np.linalg.norm(expected[a]-s[0])),capture_reference_error_end_m=float(np.linalg.norm(expected[end]-s[-1])),capture_reference_error_min_m=float(np.min(np.linalg.norm(expected[a:end+1]-s,axis=1))))
    close=next((b for b in blocks if b['stage']=='close'),None);trial=next((b for b in blocks if b['stage']=='trial_lift'),None);signature='segment_not_reached'
    if trial:
        if trial['palm_rise_m']>=.025 and trial['object_max_rise_m']<.010:signature='palm_lift_without_object_lift'
        elif trial['object_max_rise_m']>=.025:signature='object_lift_observed_holding_identity_still_requires_audit'
        else:signature='trial_lift_motion_insufficient_or_unknown'
    selected=next((e.get('selected_center') for e in domains if e.get('status')=='nominal_route_available'),None)
    report=dict(card=cid,record_sha256=sha(record_path),signals_sha256=sha(signal_path),joint_second=record.get('joint_event_success'),first_formal=record.get('joint60_data',{}).get('first_formal'),blocks=blocks,signature=signature,selected_center=selected,holding_events=dict(Counter(e.get('holding',{}).get('reason') for e in controls)),first_command_tick=controls[0]['tick'] if controls else None,abort_events=[{k:v for k,v in e.items() if k not in ['vision','parent_command','candidate_command']} for e in controls if e.get('status')=='aborted'],scope='offline privileged object positions plus measured q; no contact/force inference; geometric grasp reference is not a possession certificate',clock='frame t is pre-action physics3t-1; stage post frame is min(end_tick+1,last_frame)',thresholds=dict(palm_lift_m=.025,object_no_lift_m=.010,object_lift_m=.025))
    if controls:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        start=max(0,controls[0]['tick']-10);end=min(len(q),controls[-1]['tick']+20);fig,axes=plt.subplots(2,1,sharex=True,figsize=(12,7));t=np.arange(start,end)-1/3
        for arr,label in [(centers,'object'),(palm,'palm')]:axes[0].plot(t,1000*(arr[start:end,2]-arr[start,2]),label=label+' rise')
        axes[1].plot(t,1000*np.linalg.norm(expected[start:end]-centers[start:end],axis=1),label='nominal capture-point / measured object separation')
        for b in blocks:
            for ax in axes:ax.axvline(b['start_tick'],color='gray',alpha=.4)
            axes[0].text(b['start_tick'],0,b['stage'],rotation=90,fontsize=7)
        for ax in axes:ax.set_ylabel('mm');ax.grid(alpha=.2);ax.legend()
        axes[1].set_xlabel('physics step / 3');fig.suptitle(cid+': '+signature);fig.tight_layout();path=SP/'plots'/f'{cid}_segment_actual.png';fig.savefig(path,dpi=140);plt.close(fig);report['plot']=str(path)
        from .media import build
        report['clip']=build(cid,start,end)
    write(SP/'segment_failures'/f'{cid}.json',report);return report

if __name__=='__main__':
    for cid in sys.argv[1:]:
        r=analyze(cid);print(cid,r['signature'],r['blocks'],flush=True)
