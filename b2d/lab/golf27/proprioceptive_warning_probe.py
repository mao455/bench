"""Chronological legal-input warnings, joined to physical first faults afterward."""
import numpy as np
from b2d.lab.core import LAB,read,write,lines
from .state import SP
from .fault_forecast_probe import risk

def main():
    rows=[]
    for i in range(1,29):
        cid=f'G{i:03d}';card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];layout=read(run/f'audit/layout_episode_{card["episodes"][0]:06d}.json');record=read(SP/'records'/f'golf27_{cid}.json');previous=None;forecasts=[];deflections=[]
        for event in lines(run/'audit/attempt27_layers.jsonl'):
            q=np.array(event['q']);last=event['last_command'];warnings=risk(event['names'],layout['lower'],layout['upper'],q,previous,last)
            if warnings:forecasts.append(dict(tick=event['tick'],joints=[r['joint'] for r in warnings]))
            if last is not None and previous is not None:
                lo=np.array(layout['lower']);hi=np.array(layout['upper']);direction=np.where(q-lo<hi-q,-1,1);margin=np.minimum(q-lo,hi-q);error=direction*(q-np.array(last));outward=direction*(q-previous);indices=[j for j,n in enumerate(event['names']) if 'finger' in n and 1e-4<margin[j]<.08 and error[j]>.04 and outward[j]>=0]
                if indices:deflections.append(dict(tick=event['tick'],joints=[event['names'][j] for j in indices]))
            previous=q
        fault=record.get('joint60_data',{}).get('first_formal')
        def join(warnings):
            matches=[] if fault is None else [r for r in warnings if fault['joint'] in r['joints'] and 0<fault['physics_step']-3*r['tick']<=60]
            return dict(warning_ticks=len(warnings),first_warning=None if not warnings else warnings[0],same_first_joint_lead_physics_steps=None if not matches else fault['physics_step']-3*matches[0]['tick'])
        rows.append(dict(card=cid,first_fault=fault,forecast=join(forecasts),near_limit_deflection=join(deflections)))
    write(SP/'proprioceptive_warning_probe.json',dict(rows=rows,simulation_calls=0,diagnostic_window_before_first_fault_physics_steps=60,scope='labels are joined only offline; candidate execution is not justified when warnings arrive after the required motion lead; absence does not prove reactive control impossible'))
    for key in ['forecast','near_limit_deflection']:
        leads=[r[key]['same_first_joint_lead_physics_steps'] for r in rows if r[key]['same_first_joint_lead_physics_steps'] is not None];print(key,'matched',len(leads),'timely_at_least6',sum(v>=6 for v in leads),'leads',leads)

if __name__=='__main__':main()
