"""Static targeted joint tables, shared-time plots and frozen provenance, offline only."""
import csv, difflib
import numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,sha
from b2d.lab.golf27.joints import load,SP


def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from scipy.spatial.transform import Rotation
    summary=read(SP/'targeted_summary.json');rows=[];context=[]
    for cid in summary['focus']+summary['controls']:
        r,run,layout,x,m=load(cid);report=read(SP/'joint_records'/f'{cid}.json');s=dict(np.load(SP/'joint_records'/f'{cid}.npz'));names=layout['active_joint_names'];j=names.index('right_finger1_joint2');lo=layout['lower'][j]
        first=report['first_formal'];t=first['issued_policy_tick'];trigger=next((e['tick'] for e in report['ownership'] if e['skill_event']=='choice27_preshape_trigger'),None)
        bridge=next((e['tick'] for e in report['ownership'] if e['skill_event']=='bridge_measured_arrival'),None)
        bound=np.flatnonzero((x['a'][:,j]-lo<2e-5)&(np.arange(len(x['a']))>(bridge or 0)))
        near=None if not len(bound) else int(bound[0]);k=report['joints'][j]
        item=dict(card=cid,version=r['version'],layout=r['layout'],ACT_entry=None if bridge is None else bridge+1,preshape=trigger,thumb_near_lower_command_tick=near,first_formal_step=first['physics_step'],first_formal_joint=first['joint'],formal_tick=t,global_diagnostic_step=report['first_global_diagnostic_step'],thumb_diagnostic_step=None if k['first_diagnostic'] is None else k['first_diagnostic']['physics_step'],first_command_margin_rad=first['command_margin_rad'],first_following_error_rad=first['following_error_rad'],first_velocity_rad_s=first['velocity_rad_s'],nominal_golf_gap_mm=1000*x['gap'][t,1,0],nominal_table_clearance_mm=1000*x['finger_min'][t,0,2],sample_table_clearance_mm=1000*(x['finger_min'][t,0,2]-m['sample']['spatial']['table_height']['height_offset_m']),golf_approach_tick=r['physical_stages'][1].get('entry'),closure_proxies=r['physical_stages'][1].get('closure_command_proxies'),carry_lift_proxies=r['physical_stages'][1].get('measured_carry_lift_spans'),golf_confirm=report['confirmation_tick'],confirmation_end_step=report['confirmation_end_physics_step'],first_retained=r['first_ball_retained_through_second'],joint_event=r['joint_event_success'],early_palm_m=x['palm'][near or t,0,:3,3].tolist(),early_arm_q_rad=[float(x['q'][near or t,names.index(n)]) for n in layout['groups']['right_arm']])
        context.append(item)
        for v in report['joints']:
            for phase in ['before_confirmation','after_confirmation','whole']:
                z=v[phase]
                if z and z['outside_seconds']:
                    rows.append(dict(card=cid,joint=v['joint'],window=phase,first_formal_step=None if v['first_formal'] is None else v['first_formal']['physics_step'],first_diagnostic_step=None if v['first_diagnostic'] is None else v['first_diagnostic']['physics_step'],**{k:z[k] for k in ['peak_excess_rad','peak_step','direction','outside_seconds','diagnostic_seconds']},spans=str(z['spans'])))
        fig,ax=plt.subplots(5,1,figsize=(13,12),sharex=True);ticks=s['physics_steps']/3;qt=np.arange(len(x['q']))
        ax[0].plot(ticks,s['q60'][:,j],label='measured thumb j2');ax[0].plot(ticks,s['a60'][:,j],label='issued thumb j2',alpha=.6);ax[0].axhline(lo,color='k',linestyle='--',label='original lower bound');ax[0].set_ylabel('rad');ax[0].legend()
        ax[1].plot(ticks,s['ex60'][:,j],label='thumb j2');direct=[i for i,n in enumerate(names) if n in {f'right_finger{k}_joint{j}' for k in range(2,6) for j in (3,4)}];ax[1].plot(ticks,s['ex60'][:,direct].max(1),label='8 direct distals max');ax[1].axhline(.0001,color='k',linestyle=':');ax[1].axhline(.005,color='r',linestyle='--');ax[1].set_ylabel('excess rad');ax[1].legend()
        ax[2].plot(qt,1000*x['gap'][:,1,0],label='nominal hand/golf gap');ax[2].plot(qt,1000*(x['finger_min'][:,0,2]-m['sample']['spatial']['table_height']['height_offset_m']),label='sample table clearance');ax[2].axhline(0,color='k');ax[2].set_ylabel('mm (not force)');ax[2].legend()
        ax[3].plot(qt,1000*(x['C'][:,1,2]-x['C'][0,1,2]),label='golf center rise');ax[3].plot(qt,1000*np.linalg.norm(x['C'][:,1,:2]-x['C'][0,1,:2],axis=1),label='golf XY displacement');ax[3].set_ylabel('mm');ax[3].legend()
        delta=Rotation.from_matrix(x['palm'][:,0,:3,:3]).inv()*Rotation.from_matrix(np.broadcast_to(x['palm'][0,0,:3,:3],(len(qt),3,3)));ax[4].plot(qt,delta.magnitude(),label='wrist rotation from initial');ax[4].set_ylabel('rad');ax[4].set_xlabel('20 Hz policy tick; physical step / 3');ax[4].legend()
        for a in ax:
            for mark,label in [(trigger,'shape'),(near,'thumb target near lower'),(first['physics_step']/3,'formal'),(report['confirmation_tick'],'golf strict confirm')]:
                if mark is not None:a.axvline(mark,alpha=.35,label=label)
            a.grid(alpha=.2)
        fig.suptitle(f'{cid} / layout {r["layout"]}: historical recording, no candidate dynamics');fig.tight_layout();dest=SP/'plots';dest.mkdir(exist_ok=True);fig.savefig(dest/f'{cid}_timeline.png',dpi=140);plt.close(fig)
    with (SP/'joint_windows.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
    matches=[]
    for ref in context[:3]:
        for alt in context[3:]:
            matches.append(dict(reference=ref['card'],control=alt['card'],at='each first near-lower thumb command after ACT entry',arm_L2_rad=float(np.linalg.norm(np.array(ref['early_arm_q_rad'])-alt['early_arm_q_rad'])),palm_distance_mm=float(np.linalg.norm(np.array(ref['early_palm_m'])-alt['early_palm_m'])*1000),same_version=ref['version']==alt['version'],causal_comparability=False))
    write(SP/'focused_context.json',dict(records=context,pose_comparisons=matches,unexpected_counterexample='A013/A014 strict golf confirmation exists but measured_carry_lift proxy returns no span; absence now maps to unknown possession, never empty-hand failure'))
    parent=PROJECT/'research/work/attempt27/B/rep1/support_source_v1';child=PROJECT/'research/work/handoff27/B/rep1/shape_entry_ablation_v1';files=lambda p:{str(x.relative_to(p)):sha(x) for x in p.rglob('*') if x.is_file() and '__pycache__' not in x.parts};a,b=files(parent),files(child);diff={k:dict(A=a.get(k),B=b.get(k)) for k in a.keys()|b.keys() if a.get(k)!=b.get(k)};write(SP/'candidate_difference.json',diff)
    (SP/'candidate_preshape.diff').write_text(''.join(difflib.unified_diff((parent/'preshape.py').read_text().splitlines(True),(child/'preshape.py').read_text().splitlines(True),fromfile='A/preshape.py',tofile='B/preshape.py')))
    print('context',[(r['card'],r['golf_confirm'],r['sample_table_clearance_mm']) for r in context]);print('candidate differences',sorted(diff));print('closest pose controls',[(r['reference'],r['control'],r['arm_L2_rad'],r['palm_distance_mm']) for r in sorted(matches,key=lambda v:v['arm_L2_rad'])[:5]])

if __name__=='__main__':main()
