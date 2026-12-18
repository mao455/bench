"""Full archive denominator audit, retaining uncertain physical attempt counts."""
import sys,time
from collections import Counter,defaultdict
from b2d.lab.core import LAB,read,write,sha
from .signals import SP,extract
from .attempt_attribution import audit

def main():
 original=read(SP/'all_scan_radii_corrected.json');results=[];seen=Counter(r.get('layout') for r in original)
 for i,row in enumerate(original):
  meta={k:row.get(k) for k in ['run','layout','study','version','n','complete','native','strict']};meta['layout_repeated_in_archive']=seen[row.get('layout')]>1
  if not row.get('stages'):out=dict(**meta,status=row.get('status','unknown'),stages=[],rows=[])
  else:
   try:
    x,m=extract(LAB/'runs'/row['run'],row['layout']);result=audit(x,m,[s['strict_delivery_tick'] for s in row['stages']]);out=dict(**meta,status='available',**result)
   except Exception as e:out=dict(**meta,status='unknown',error=repr(e),stages=[],rows=[])
  write(SP/'attempt_attributions'/f"{row['run']}_{row['layout']}.json",out);results.append(out)
  if i%25==0:print(i,len(original),flush=True)
 summaries={}
 for study in sorted(set(str(r['study']) for r in results)):
  subset=[r for r in results if str(r['study'])==study];by_stage=[]
  for o in range(4):
   counts=Counter();independent=set();ambiguous=[]
   for r in subset:
    if not r['stages']:counts[r['status']]+=1;continue
    s=r['stages'][o];counts[s['status']]+=1;independent.add(r['layout'])
    if s['attempt_count_interval'][0]!=s['attempt_count_interval'][1]:ambiguous.append(r['run'])
   by_stage.append(dict(object=o,total_records=len(subset),available=sum(bool(r['stages']) for r in subset),independent_layouts=len(independent),statuses=dict(counts),ambiguous_runs=len(ambiguous)))
  summaries[study]=by_stage
 write(SP/'attempt_attribution_summary.json',dict(records=len(results),complete=sum(r['complete'] is True for r in results),truncated_or_unknown=sum(r['complete'] is not True for r in results),studies=summaries,source_sha256=sha(SP/'all_scan_radii_corrected.json'),algorithm_sha256=sha(__import__('pathlib').Path(__file__).with_name('attempt_attribution.py')),scope='screen denominators, no publication of unvalidated first-grasp rates; versions and repeats are retained per-record, successes are not independent by frame'))
 print('finished',len(results),flush=True)
if __name__=='__main__':main()
