"""Identify the earliest unequal actual A/A input; no assumed nondeterminism cause."""
import json,hashlib
from collections import Counter
import h5py,numpy as np
from b2d.lab.core import read,write,lines,LAB,PROJECT,sha
from b2d.lab.reach27.geometry import events
from .audit import SP,OLD,first

def main():
    cards=[read(OLD/'cards'/f'{c}.json') for c in ['A003','A004']];runs=[LAB/'runs'/c['run_id'] for c in cards];pairs=[];data=[]
    for c,r in zip(cards,runs):
        with h5py.File(next((r/'recordings').rglob('*.hdf5'))) as f:
            q=f['robot/qpos'][:];a=f['action/commanded'][:];rgb={k:[hashlib.sha256(bytes(f[f'cameras/{k}/rgb'][i])).hexdigest() for i in range(25)] for k in f['cameras']};sample=f['meta/scene_generalization_sample'][()].decode()
        layers=lines(r/'audit/attempt27_layers.jsonl');ev=events(r,c['episodes'][0]);rawrgb=[v.get('rgb_sha256') for v in layers[:25]]
        short=[e for e in ev if e.get('tick',999)<25 and e['skill_event'] not in ['choice27_raw_ACT_proposal']]
        data.append(dict(q=q,a=a,rgb=rgb,sample=json.loads(sample),rawrgb=rawrgb,events=short,layers=layers[:25]))
    x,y=data;n=min(len(x['q']),len(y['q']));dq=abs(x['q'][:n]-y['q'][:n]).max(1);da=abs(x['a'][:n]-y['a'][:n]).max(1)
    camera={k:next((i for i,(a,b) in enumerate(zip(x['rgb'][k],y['rgb'][k])) if a!=b),None) for k in x['rgb']}
    raw=next((i for i,(a,b) in enumerate(zip(x['rawrgb'],y['rawrgb'])) if a!=b),None)
    def eventmap(d):return {(e['tick'],e['skill_event']):e for e in d['events']}
    a,b=eventmap(x),eventmap(y);diff=[]
    for key in sorted(a.keys()&b.keys()):
        delta={k:[a[key].get(k),b[key].get(k)] for k in a[key].keys()|b[key].keys() if a[key].get(k)!=b[key].get(k)}
        if delta:diff.append(dict(tick=key[0],event=key[1],differences=delta))
    result=dict(cards=['A003','A004'],same_snapshot=cards[0]['snapshot']==cards[1]['snapshot'],same_scene_generalization_sample=x['sample']==y['sample'],first_q_difference_1e7=first(dq>1e-7),first_command_difference_1e7=first(da>1e-7),first_q_difference003=first(dq>.03),first_command_difference003=first(da>.03),first_encoded_image_difference_by_camera=camera,first_raw_RGB_hash_difference=raw,first_different_events=diff[:20],ACT_called_before_command_fork=any(v.get('ACT_calls',0)>0 for d in data for v in d['layers'][:19]),solver_randomness='finite fixed seeds in Routes.plan, no random call in routes.py; global RNG states not recorded',solver_budget='25s wall time and90 evaluations per endpoint in frozen Routes.plan; compare logged search counts and stops separately',random_state='not logged; same layout is not proof of full simulator or renderer state equality',interpretation='actual input differences precede0.03rad command divergence; this is not an equal-input A/A of the solver; causality among renderer/state/estimator/solver remains distinct')
    write(SP/'AA_earliest_input_audit.json',result);print({k:v for k,v in result.items() if k!='first_different_events'});print('first changed events',diff[:3])
if __name__=='__main__':main()
