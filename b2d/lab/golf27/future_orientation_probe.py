"""Before spending Full runs, check whether predicted hand geometry has alternatives."""
import sys
import numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.control import JointLayout
from b2d.lab.reach27.geometry import Geometry
from .state import SP

def main():
    root=PROJECT/'research/work/golf27/B/rep1/predictive_approach_v1';sys.path.insert(0,str(root));from forecast import alternatives
    geometry=Geometry();rows=[];spec=SP/'evidence/future_orientation_spec.json';value=dict(cards=[f'G{i:03d}' for i in range(1,29)],query_offsets=[0,20,40],source_sha256=sha(root/'forecast.py'),predictions='early current ACT forecast predicts surface conflict, and a cavity-preserving orientation may separate it from unavoidable translation loss',input_cutoff='one current ACT output chunk, current named q history and previously observed support plane; no future observations',assumption='original stationary table and fixed cameras; old support estimate is a static prior with explicit age, not a fresh observation')
    if spec.exists() and read(spec)!=value:raise ValueError('Prospective geometry spec drift')
    if not spec.exists():write(spec,value)
    for cid in value['cards']:
        c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));events=[e for e in lines(run/'audit/attempt27_layers.jsonl') if e.get('ACT_network_output') and e['legal_controller_state_before_observe'].get('bridge_done')]
        for offset in value['query_offsets']:
            if offset>=len(events):rows.append(dict(card=cid,query_offset=offset,status='not_reached'));continue
            e=events[offset];source=e['legal_controller_state_before_observe'].get('support_source',{});plane=source.get('plane');observed=source.get('observed')
            if plane is None:rows.append(dict(card=cid,query_offset=offset,tick=e['tick'],status='support_unknown'));continue
            path=run/e['ACT_network_output']['file'];chunk=np.load(path);report=alternatives(geometry,layout,chunk['denormalized'],chunk['model_joint_names'].tolist(),plane);row=dict(card=cid,tick=e['tick'],query_offset=offset,status='evaluated',support_age_ticks=None if observed is None else e['tick']-observed,plane=plane,report=report,chunk_sha256=sha(path));rows.append(row)
            print(cid,e['tick'],'age',row['support_age_ticks'],'original_mm',round(report['original_clearance_m']*1000,1),'best_mm',round(report['selected']['minimum_clearance_m']*1000,1),'admitted_geometry',report['geometric_orientation_exists'],flush=True)
    write(SP/'future_orientation_probe.json',dict(rows=rows,spec_sha256=sha(spec),simulation_calls=0,extra_ACT_calls=0,controller_admitted=False))

if __name__=='__main__':main()
