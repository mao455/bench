"""Small current research receipt, preserves the original study clock."""
from datetime import datetime
from b2d.lab.core import PROJECT,LAB,write,read,lines,sha
from .state import status
SP=LAB/'studies/attempt27'
def main():
 out=dict(status=status(),active_batch='S006 A017-A020 serial; original deadline unchanged',next_work=['S005 complete: parent3/1 versus candidate2/1 balls, no net gain; negative evidence retained','S006 A017-A020 running on1890/1891; harvest and inspect calibrated floor coverage and outcomes','consensus_surface_v1 changes real replay C035412 and C006448; independent consensus calibration49/60 accepted, max7.172mm','review A012 first-ball descend source oscillation and cross-layout frequency; not a held-ball stall','complete C035 source/timing and box profiles, physical attempt validation and candidate videos','publish new core code and Chinese static reports before final; original12hour deadline unchanged'],local_evidence=dict(C035_original='runs/lab/studies/choice27/videos/C035_1830_distal_preshape_v8r.mp4',clips='runs/lab/studies/attempt27/media/index.html',historical_scan='runs/lab/studies/attempt27/all_scan_radii_corrected.json',first_fork='runs/lab/studies/attempt27/C035_C036_first_fork.json'),known_limits=['attempt segmenter reports physical proximity episodes, not yet a validated first-grasp denominator','no closed-loop improvement claim yet','C035 right and left peak times differ; camera exposure stamps absent','radius correction and box initial orientation correction preserved prior frozen evidence','source contract observer identity remains a visual-track hypothesis'])
 write(SP/'RECOVERY.json',out)
 print(out['status'])
if __name__=='__main__':main()
