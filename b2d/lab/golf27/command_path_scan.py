"""Offline attribution of stationary measured motion to the actual command path.

No card, object name or phase tick participates in detection. These are measured
anomaly signatures, not inferred ACT intent or proof of physical causation.
"""
import numpy as np
from b2d.lab.core import LAB, read, write, lines, sha, LabError
from .state import SP
from .progress_scan import scan_arrays


def inspect_window(rows, arm_indices, fraction=.8, command_rad=.03, stationary_rad=.01):
    if not rows or not arm_indices:return dict(status='unknown')
    q=np.array([e['q'] for e in rows]);issued=np.array([e['issued'] for e in rows]);last=np.array([e['last_command'] for e in rows]);names=rows[0]['names'];valid=[i for i,e in enumerate(rows) if e.get('layers')]
    override=[]
    if len(valid)>=len(rows)*fraction:
        upstream=np.array([rows[i]['layers'][0]['command'] for i in valid]);desired=abs(upstream-last[valid]);erased=abs(upstream-issued[valid]);static=np.ptp(issued,axis=0)<stationary_rad;following=np.max(abs(q-issued),axis=0)<.02
        joints=np.flatnonzero((np.mean((desired>=command_rad)&(erased>=command_rad),axis=0)>=fraction)&static&following)
        for j in joints:
            sources=[]
            for i in valid:
                previous=rows[i]['layers'][0]['command'][j]
                for layer in rows[i]['layers'][1:]:
                    current=layer['command'][j]
                    if abs(current-previous)>=command_rad:sources.append(layer['layer'])
                    previous=current
            override.append(dict(joint=names[j],later_layers=sorted(set(sources)),upstream_requested_rad=float(np.median(desired[:,j])),actual_target_range_rad=float(np.ptp(issued[:,j])),measured_range_rad=float(np.ptp(q[:,j])),maximum_tracking_error_rad=float(np.max(abs(q[:,j]-issued[:,j])))))
    target_range=float(np.max(np.ptp(issued[:,arm_indices],axis=0)));measured_range=float(np.max(np.ptp(q[:,arm_indices],axis=0)));error=float(np.max(abs(q[:,arm_indices]-issued[:,arm_indices])))
    return dict(status='observed',postprocessing_overrides=override,arm_target_range_rad=target_range,arm_measured_range_rad=measured_range,arm_max_tracking_error_rad=error,stationary_issued_arm_reference=bool(target_range<.02 and measured_range<.02 and error<.02),tracking_failure_signature=bool(error>.08),scope='current issued commands and actual measurements; no ACT intention inferred')


def scan(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];record_path=SP/'records'/f'golf27_{cid}.json';r=read(record_path);log=run/'audit/attempt27_layers.jsonl';rows=lines(log);by={e['tick']:e for e in rows};signals=SP/'signals'/f'{run.name}_{c["episodes"][0]}.npz';x=np.load(signals);layout=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json');names=layout['active_joint_names'];arms=[names.index(n) for side in ['left_arm','right_arm'] for n in layout['groups'][side]]
    progress=scan_arrays(x['C'],x['gap'],r['confirmations']);found=[]
    for event in progress:
        candidates=[]
        for end in range(event['first_detectable_tick'],event['end_tick']+1,20):
            window=[by[t] for t in range(end-39,end+1) if t in by]
            if len(window)<40:continue
            report=inspect_window(window,arms)
            if report.get('postprocessing_overrides') or report.get('stationary_issued_arm_reference') or report.get('tracking_failure_signature'):candidates.append(dict(start_tick=end-39,end_tick=end,**report))
        if candidates:found.append(dict(physical_event=event,first=candidates[0],last=candidates[-1],sampled_windows=len(candidates)))
    result=dict(card=cid,source_sha256=sha(log),record_sha256=sha(record_path),signal_sha256=sha(signals),thresholds=dict(window_ticks=40,upstream_command_rad=.03,stationary_target_rad=.01,following_rad=.02),events=found,scope='offline physical-progress and command-source audit; targets already issued, object labels never policy inputs')
    dest=SP/'anomalies'/f'{cid}_command_path.json'
    if dest.exists() and read(dest)!=result:raise LabError('Command scan drift; explicit revision required')
    if not dest.exists():write(dest,result)
    return result

if __name__=='__main__':
    import sys
    cards=sys.argv[1:] or [c['id'] for c in lines(SP/'experiments.jsonl') if (SP/'records'/f'golf27_{c["id"]}.json').exists()]
    for cid in cards:
        r=scan(cid);print(cid,[(e['first']['start_tick'],e['last']['end_tick'],bool(e['first']['postprocessing_overrides']),e['first']['stationary_issued_arm_reference']) for e in r['events']],flush=True)
