"""Current recovery receipt from authoritative ledgers; clock never restarts."""
from datetime import datetime
import subprocess
from b2d.lab.core import LAB,write,read,lines
from .state import status,SP

def main():
 current=status();scores={r['card_id']:r for r in lines(SP/'results.jsonl')}
 selections=lines(SP/'selections.jsonl');batches=[]
 for s in selections:
  complete=[i for i in s['order'] if i in scores];pending=[i for i in s['order'] if i not in scores]
  batches.append(dict(batch=s['id'],completed=complete,pending=pending))
 queue_path=SP/'queue_revision_S010_priority.json'
 queue=max((read(p) for p in SP.glob('queue_revision*.json')),key=lambda d:d.get('time',0),default=None)
 out=dict(updated_at=datetime.now().astimezone().isoformat(),status=current,batches=batches,queue_revision=queue,publication_sha=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),next_work=['Inspect actual PIDs/results and latest queue receipt, which supersede old session IDs; never launch a second simulator','S010 complete: parent[1,1],candidate[1,1]; expiry branch0/2, candidate Jfull0/2; do not attribute changed surface corrections to persistence','Complete frozen S00910+10 qualification; S011 A059..A062 queued after it, inspect actual PIDs/queue receipt' ,'Follow automatic all-stage events to earliest changeable decision; if model expiry fix fails, inspect initial model/calibration or capture preconditions rather than rename expiry thresholds','Update public core/reports and verify GitHub SHA before final delivery; original deadline remains2026-12-19T14:53:08+08:00'],local_evidence=dict(C035_original='runs/lab/studies/choice27/videos/C035_1830_distal_preshape_v8r.mp4',clips='runs/lab/studies/attempt27/media/index.html',all_viewer='runs/lab/studies/attempt27/review.html',historical_scan='runs/lab/studies/attempt27/all_scan_radii_corrected.json'),known_limits=['physical attempt counts remain provisional until multiview validation','no qualified net four-ball improvement','layout-paired prefixes often differ before intervention; no matched-prefix attribution','camera exposure timestamps absent','static support persistence does not bound initial calibration error','A026 native success but strict unknown at early stop; never upgrade missing stable window'])
 write(SP/'RECOVERY.json',out);print(current)
if __name__=='__main__':main()
