"""Targeted, offline-only per-joint audit on original issued actions and 60 Hz q."""
import json
from collections import Counter
import numpy as np
from b2d.lab.core import PROJECT, LAB, read, write, sha
from b2d.lab.attempt27.signals import blocks, RADII
from b2d.lab.reach27.geometry import events
SP = LAB / 'studies/golf27'
H = LAB / 'studies/handoff27'
OLD = LAB / 'studies/attempt27'


def first(mask):
    v = np.flatnonzero(mask)
    return int(v[0]) if len(v) else None


def load(cid):
    r = read(H / 'records' / f'attempt27_{cid}.json')
    run = LAB / 'runs' / r['run']
    layout = read(run / f'audit/layout_episode_{r["layout"]:06d}.json')
    path = OLD / 'signals' / f'{r["run"]}_{r["layout"]}.npz'
    x = dict(np.load(path)); m = read(path.with_suffix('.json'))
    x['gap'] = x['gap'] - (RADII - np.array(m['radii_m']))[None, :, None]
    return r, run, layout, x, m


def measure_window(q, a, ex, lo, hi, steps, start, end):
    """Half-open physical-step window; recovery is measured against full trace."""
    out = []
    for j in range(q.shape[1]):
        e = ex[start:end, j]; k = start + int(e.argmax()) if len(e) else None
        spans = blocks(ex[:, j] > 1e-4)
        crossed = [(max(start, l), min(end, u), u) for l, u in spans if l < end and u > start]
        out.append(dict(peak_excess_rad=None if k is None else float(ex[k, j]),
                        peak_step=None if k is None else int(steps[k]),
                        direction=None if k is None or ex[k, j] == 0 else 'lower' if q[k, j] < lo[j] else 'upper',
                        outside_seconds=sum(u-l for l, u, _ in crossed)/60,
                        diagnostic_seconds=float((e > .005).sum()/60),
                        spans=[dict(start_step=int(steps[l]),last_step=int(steps[u-1]),
                                    recovery_step=int(steps[full]) if full < len(steps) else None,
                                    recovery_after_window=full >= end, right_censored=full == len(steps))
                               for l, u, full in crossed]))
    return out


def audit(cid):
    r, run, layout, x, m = load(cid)
    raw = run / 'audit/action_trace.jsonl'
    with raw.open() as f:
        traces = [v for line in f if (v := json.loads(line))['episode'] == r['layout']]
    q = np.array([v['qpos_post_step'] for v in traces]); a = np.array([v['full_target'] for v in traces])
    steps = np.array([v['physics_step'] for v in traces]); ticks = np.array([v['policy_queries']-1 for v in traces])
    lo, hi = np.array(layout['lower']), np.array(layout['upper']); names = layout['active_joint_names']
    ex = np.maximum(np.maximum(lo-q, q-hi), 0)
    assert np.array_equal(steps, np.arange(len(steps)))
    assert np.max(abs(a-x['a'][ticks])) < 1e-7
    assert np.max(abs(q[2:3*(len(x['q'])-1):3]-x['q'][1:])) < 1e-7
    vel = np.vstack([(q[0]-x['q'][0])*60, np.diff(q, axis=0)*60])
    ev = events(run, r['layout'])
    layers_path = run / 'audit/attempt27_layers.jsonl'
    layers = {v['tick']:v for line in layers_path.open() if (v:=json.loads(line))['episode']==r['layout']} if layers_path.exists() else {}
    confirm = r['confirmations'][1]; cutoff = None if confirm is None else 3*confirm-1
    end = len(q) if cutoff is None else cutoff+1
    before = measure_window(q,a,ex,lo,hi,steps,0,end)
    after = measure_window(q,a,ex,lo,hi,steps,end,len(q))
    table_offset = m['sample']['spatial']['table_height']['height_offset_m']
    def context(k,j):
        if k is None:return None
        t = int(ticks[k]); layer = layers.get(t)
        history = [e for e in ev if e.get('tick',t+1)<=t and e['skill_event'] in ['native_ACT_loaded','bridge_measured_arrival','choice27_preshape_trigger','choice27_preshape_release','choice27_preshape_finished','ACT_tracking_brake','ACT_choice_revoked','transition']]
        ages = [e for e in ev if e.get('tick')==t and any('age' in key or 'source' in key for key in e)]
        same_tick = dict(physics_step=int(steps[k]),issued_policy_tick=t,next_observed_tick=int(steps[k]//3+1),q_rad=float(q[k,j]),issued_rad=float(a[k,j]),following_error_rad=float(q[k,j]-a[k,j]),velocity_rad_s=float(vel[k,j]),command_margin_rad=float(min(a[k,j]-lo[j],hi[j]-a[k,j])),measured_excess_rad=float(ex[k,j]),names=names,all_q_rad=q[k].tolist(),all_issued_rad=a[k].tolist(),nominal_finger_table_clearance_m=x['finger_min'][t,:,2].tolist(),offline_sample_table_clearance_m=(x['finger_min'][t,:,2]-table_offset).tolist(),nominal_object_gaps_m=x['gap'][t].tolist(),object_centers_m=x['C'][t].tolist(),both_palms_m=x['palm'][t,:,:3,3].tolist(),ownership_events=history[-8:],observation_events=ages,ACT_calls=None if layer is None else layer['ACT_calls'],action_layers=None if layer is None else layer['layers'],ACT_proposal=None if layer is None else layer['ACT_output_named'],geometry_tick=t,geometry_poststep=3*t-1,contact_force=None)
        return same_tick
    joints=[]
    for j,name in enumerate(names):
        f=first(ex[:,j]>1e-4);d=first(ex[:,j]>.005)
        joints.append(dict(joint=name,first_formal=context(f,j),first_diagnostic=context(d,j),before_confirmation=before[j] if confirm is not None else None,after_confirmation=after[j] if confirm is not None else None,whole=measure_window(q[:,j:j+1],a[:,j:j+1],ex[:,j:j+1],lo[j:j+1],hi[j:j+1],steps,0,len(q))[0]))
    f=first(ex.max(1)>1e-4);j=None if f is None else int(ex[f].argmax())
    result=dict(card=cid,run=r['run'],layout=r['layout'],version=r['version'],confirmation_tick=confirm,confirmation_end_physics_step=cutoff,first_formal=None if j is None else dict(joint=names[j],**context(f,j)),first_global_diagnostic_step=first(ex.max(1)>.005),joints=joints,phases=r.get('physical_stages'),ownership=r.get('ownership_transitions'),J20=r['joint20_recompute'],raw_trace_sha256=sha(raw),record_sha256=sha(H/'records'/f'attempt27_{cid}.json'),alignment=dict(command_max_rad=0.,measured_max_rad=0.),geometry='20 Hz pre-action nominal AABB gaps, not native contact; force and exposure timestamp unavailable')
    write(SP/'joint_records'/f'{cid}.json',result)
    np.savez_compressed(SP/'joint_records'/f'{cid}.npz',q60=q,a60=a,ex60=ex,velocity60=vel,physics_steps=steps,policy_ticks=ticks)
    return result


def main():
    coverage=read(H/'shape_replay_coverage.json')['records']
    source={r['card']:r for r in read(H/'records.json') if r['study']=='attempt27'}
    early=[r for r in coverage if source[r['card']]['selection']=='S009' and r.get('verified_same_input_fork') and r.get('lead_physics_steps',0)>0]
    # Focused contemporary controls, selected descriptively, never fed into a controller.
    focus=['A013','A014','A019']; controls=['A008','A017','A018','A023','A027']
    rows={cid:audit(cid) for cid in sorted({r['card'] for r in early}|set(focus+controls))}
    dist=Counter(rows[r['card']]['first_formal']['joint'] for r in early)
    distribution=[dict(card=r['card'],first_changed_tick=r['first_command']['tick'],first_formal_step=rows[r['card']]['first_formal']['physics_step'],first_joint=rows[r['card']]['first_formal']['joint'],lead_physics_steps=r['lead_physics_steps']) for r in early]
    # A/A fluctuations only on the still matching legal-input prefix. The full pair is NOT a noise calibration.
    ra,_,la,xa,ma=load('A003'); rb,_,lb,xb,mb=load('A004')
    names=la['active_joint_names']; direct=[i for i,n in enumerate(names) if n in {f'right_finger{k}_joint{j}' for k in range(2,6) for j in (3,4)}]
    qa=xa['q'];qb=xb['q'];thumb=[i for i,n in enumerate(names) if n.startswith('right_finger1_')]
    aa=dict(prefix_ticks=[0,9],direct_max_rad=float(abs(qa[:9,direct]-qb[:9,direct]).max()),thumb_max_rad=float(abs(qa[:9,thumb]-qb[:9,thumb]).max()),rgb_matched=False,limits='RGB differs at tick0; descriptive initial motion only, no matched closed-loop noise estimate')
    out=dict(early_S009=len(early),first_joints=dict(dist),distribution=distribution,focus=focus,controls=controls,controls_rule='contemporary A008/A017 larger-thumb failures; A018 same-version nearest prior to A019 (not larger); A023/A027 support_source failures. No causal matching claim.',AA_fluctuation=aa,simulation_runs=0)
    write(SP/'targeted_summary.json',out)
    print(json.dumps(out,ensure_ascii=False,indent=2))
    for cid in focus+controls:
        r=rows[cid];print(cid,'confirm',r['confirmation_tick'],'prefix',[(j['joint'],j['before_confirmation']) for j in r['joints'] if j['before_confirmation'] and j['before_confirmation']['outside_seconds']>0])

if __name__=='__main__':main()
