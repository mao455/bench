"""Manifest-only loaders, duplicate-anchor guards and reproducible cache identities."""
from pathlib import Path
from .core import *
def anchor_inventory(paths,channel='none'):
    rows=[];seen=set()
    for p in paths:
        p=Path(p).resolve();h=sha(p)
        if h in seen:raise LabError('Duplicate anchor content is not a new layout','duplicate_anchor')
        seen.add(h);rows.append({'path':str(p),'sha256':h})
    return {'anchors':rows,'channel':channel,'complete_official_set':len(rows)>=50,'none_seed_does_not_expand_layouts':True}
def training_sources(run_ids):
    result=[];seen=set()
    for id in run_ids:
        p=within(LAB/'runs'/slug(id),LAB/'runs',True);m=read(p/'manifest.json');s=read(p/'status.json')
        if m['split']!='train' or s['state']!='completed':raise LabError('Training loader rejects test, non-training, failed or incomplete runs','data_partition')
        h=digest([m['source_hash'],m['plan']['expected_seeds'],m.get('checkpoint')])
        if h in seen:raise LabError('Repeated trajectory reference','duplicate_data')
        seen.add(h);result.append({'run':id,'path':str(p),'manifest_sha256':sha(p/'manifest.json')})
    return result
def cache_key(source,input,calibration,model,layout,config):return digest(dict(source=source,input=input,calibration=calibration,model=model,layout=layout,config=config))
def prediction_table(predictions,outcomes):
    p={};o={}
    for store,rows in ((p,predictions),(o,outcomes)):
        for row in rows:
            k=row['sample_key']
            if k in store:raise LabError('Duplicate sample label','duplicate_data')
            store[k]=row
    table={'pass_success':0,'pass_failure':0,'fail_success':0,'fail_failure':0,'unknown':0,'unrevealed':0}
    for k,row in p.items():
        if k not in o:table['unrevealed']+=1;continue
        if row['time']>=o[k]['time']:raise LabError('Prediction was not locked before reveal','prediction_leakage')
        pred=row['prediction']
        if pred=='unknown':table['unknown']+=1
        else:table[pred+('_success' if o[k]['native_success'] else '_failure')]+=1
    return table
