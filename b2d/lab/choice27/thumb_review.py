"""First-approach thumb forecasts, physical response, capture and full-task loss."""
import sys,time
from collections import Counter
import h5py,numpy as np
from b2d.lab.core import LAB,read,write,lines,append,sha
from .state import SP
from .preshape_review import review as preshape_review
from .thumb_cutoff import audit


def review(selection):
    base=preshape_review(selection)
    if not base.get('complete'):return base
    target=SP/'batch_reviews'/f'{selection}_thumb.json'
    if target.exists():return read(target)
    rows=[]
    for r in base['rows']:
        cid=r['card_id'];c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];preds=lines(run/'audit/choice27_thumb_predictions.jsonl');pred=preds[0] if preds else None
        result=dict(card=cid,method=r['version'],prediction=pred,cutoff=audit(cid),G100=None if r['window'] is None else r['window']['G_owned'],final_golf=r['final_golf_delivered'],retained=r['retained_stages'],native=r['native'],strict_status=r['strict_status'],J400=r['J400'],Jfull=r['Jfull'],path_rejections=r['path_rejections'],command_frames=r['command_frames'])
        if pred:
            tick=pred['input_cutoff_tick'];layout=read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json');names=layout['active_joint_names'];ids=[i for i,n in enumerate(names) if n.startswith('right_finger1_')];distal=[names.index(f'right_finger1_joint{j}') for j in [3,4]]
            trace=[v for v in lines(run/'audit/action_trace.jsonl') if v['episode']==c['episodes'][0]];q=np.asarray([v['qpos_post_step'] for v in trace]);a=np.asarray([v['full_target'] for v in trace]);ticks=np.asarray([v['physics_step']//3 for v in trace]);ex=np.maximum(np.maximum(np.asarray(layout['lower'])-q,q-np.asarray(layout['upper'])),0)
            period=(ticks>=tick)&(ticks<tick+100);ix=np.flatnonzero(period);e=ex[np.ix_(ix,ids)];peak,j=np.unravel_index(e.argmax(),e.shape);i=ix[peak];k=ids[j];bad=np.flatnonzero(e.max(1)>.005)
            with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
                q20=f['robot/qpos'][:];a20=f['action/commanded'][:];end=min(tick+15,len(q20)-1)
                delta=(q20[end,distal]-q20[tick,distal]).tolist();targets=a20[end,distal].tolist()
            result.update(thumb_first100_peak_excess_rad=float(e[peak,j]),first100_peak_joint=names[k],first100_peak_physics_step=trace[i]['physics_step'],first100_peak_q_rad=float(q[i,k]),first100_peak_issued_rad=float(a[i,k]),first100_first_over005_physics_step=None if not len(bad) else trace[ix[bad[0]]]['physics_step'],thumb_distal_15tick_actual_delta_rad=delta,thumb_distal_15tick_issued_rad=targets,first100_complete=bool(ticks[-1]>=tick+99))
        rows.append(result)
    pairs=[]
    for pair in base['pairs']:
        both=[next(r for r in rows if r['card']==cid) for cid in [pair['A'],pair['B']]];b=next(r for r in both if r['method']=='thumb_preshape_v11');a=next(r for r in both if r['method']!='thumb_preshape_v11')
        ready=all(r.get('first100_complete') and r['cutoff']['status']=='verified' for r in both)
        delta=b['thumb_first100_peak_excess_rad']-a['thumb_first100_peak_excess_rad'] if ready else None
        consistent=ready and a['prediction']['zone']==b['prediction']['zone']
        pairs.append(dict(A=a['card'],B=b['card'],prefix=pair['prefix'],both_first100_verified=ready,regions_agree=consistent,region=a['prediction']['zone'] if consistent else 'discordant_or_unknown',thumb_peak_B_minus_A_rad=delta,lower_peak_in_B=None if delta is None else delta<0,G_A=a['G100'],G_B=b['G100'],final_golf_A=a['final_golf'],final_golf_B=b['final_golf'],scope='Layout-level physical comparison unless complete prefix audit matches; lower peak does not establish causal intervention benefit or a J pass.'))
    summary={}
    for name in sorted({r['method'] for r in rows}):
        rs=[r for r in rows if r['method']==name];summary[name]=dict(assigned=len(rs),arrived=sum(r['prediction'] is not None for r in rs),verified=sum(r['cutoff']['status']=='verified' for r in rs),regions=dict(Counter(r['prediction']['zone'] for r in rs if r['prediction'])),G100=sum(r['G100'] is True for r in rs),final_golf=sum(r['final_golf'] is True for r in rs),final_unknown=sum(r['final_golf'] is None for r in rs),native_strict=sum(r['native'] is True and r['strict_status']=='pass' for r in rs),Jfull_pass=sum(r['Jfull']=='pass' for r in rs))
    good=[p for p in pairs if p['both_first100_verified']]
    next_action='repeat_thumb_shape_and_address_later_scope' if good and any(p['lower_peak_in_B'] and p['G_B'] for p in good) else 'reject_fixed_thumb_shape_sufficiency_and_reinspect_support_geometry'
    out=dict(selection=selection,complete=True,rows=rows,pairs=pairs,groups=summary,next_action=next_action,forecast_scope='Relative thumb-loading prediction only; everyGforecast abstained. Region disagreement and incomplete windows remain separate. No pooled repeated-frame sample count.',time=time.time())
    write(target,out);append(SP/'choices_after_evidence.jsonl',dict(batch=selection,previous=base['new_next'],selected_next=next_action,evidence_sha256=sha(target),time=time.time()));return out


if __name__=='__main__':
    import json
    result=review(sys.argv[1]);print(json.dumps({k:v for k,v in result.items() if k!='rows'},ensure_ascii=False,indent=2))
