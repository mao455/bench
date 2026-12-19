"""Offline labels test the source gate's assumptions; labels never enter the gate."""
import importlib.util
import numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.lab.reach27.geometry import events,Geometry
from .state import SP

def audit():
    path=PROJECT/'research/work/golf27/B/rep1/precontact_source_v1/source_domain.py'
    spec=importlib.util.spec_from_file_location('source_domain_quality',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    geometry=Geometry();rotation=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);translation=np.array([.5,-.43,.75]);rows=[]
    for card in lines(SP/'experiments.jsonl'):
        run=LAB/'runs'/card['run_id'];record=SP/'records'/f'golf27_{card["id"]}.json'
        if not record.exists():continue
        data=np.load(SP/'signals'/f'{run.name}_{card["episodes"][0]}.npz')
        layers={e['tick']:e for e in lines(run/'audit/attempt27_layers.jsonl')}
        events_by_tick={e['tick']:e for e in events(run,card['episodes'][0]) if e['skill_event']=='attempt27_supported_source'}
        result=[];checked=0
        for tick,event in events_by_tick.items():
            layer=layers.get(tick);cal=event.get('calibration',{});proposals=event.get('observations',[])
            if layer is None or not proposals or not cal.get('available'):continue
            state=layer['legal_controller_state_before_observe'];previous=state.get('C');radius=state.get('radius')
            if previous is None or radius is None:continue
            primary=dict(center=np.array(proposals[0]['center_m']),source=proposals[0].get('source'),fill=0.)
            alternatives=[dict(center=np.array(v['center_m']),source=v.get('source'),fill=0.) for v in proposals[1:]]
            if event.get('changed'):
                selected=event.get('selected_center_m');primary=None if selected is None else dict(center=np.array(selected),source=event.get('selected_source'),fill=0.)
            gap=module.hand_gap(geometry,layer['names'],layer['q'],previous,radius)
            selected,report=module.choose(primary,alternatives,np.array(cal['plane_corrected']),event.get('plane_age_ticks'),np.array(previous),radius,gap,rotation,translation)
            checked+=1
            if not report['changed']:continue
            # Observation packet t is compared with the preceding post-step sample.
            label_tick=max(0,tick-1);truth=data['C'][label_tick,0]
            error=float(np.linalg.norm(primary['center']-truth))
            previous_error=float(np.linalg.norm(np.array(previous)-truth))
            alternative_error=None if selected is None else float(np.linalg.norm(selected['center']-truth))
            physical_motion=float(np.linalg.norm(data['C'][max(0,label_tick-1),0]-truth))
            result.append(dict(tick=tick,primary_error_m=error,previous_error_m=previous_error,alternative_error_m=alternative_error,
                               physical_motion_m=physical_motion,true_nominal_hand_gap_m=float(data['gap'][label_tick,0].min()),
                               primary_center_m=primary['center'].tolist(),previous_center_m=previous,gate=report))
        entry=dict(card=card['id'],checked=checked,alarms=result,confirmation=read(record).get('confirmations',[None])[0],
                   rejected_within_18mm=sum(x['primary_error_m']<=.018 for x in result),
                   rejected_over_50mm=sum(x['primary_error_m']>.050 for x in result))
        rows.append(entry)
        print(card['id'],len(result),entry['rejected_within_18mm'],entry['rejected_over_50mm'],
              [(x['tick'],round(x['primary_error_m']*1000,1),round(x['previous_error_m']*1000,1),x['alternative_error_m']) for x in result[:2]],flush=True)
    out=dict(rows=rows,gate_sha256=sha(path),simulation_calls=0,scope='gate computed from legal history first; independent object labels joined only for diagnostic error and assumption checking; same-input source tests are not closed-loop counterfactuals',
             error_bands_m=[.018,.050],band_origin='18mm existing support tolerance and50mm predeclared gross localization error; not new online thresholds')
    write(SP/'source_quality_audit.json',out)
    return out

if __name__=='__main__':audit()
