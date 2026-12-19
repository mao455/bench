"""Measured retreat and renewed entry; not a claim of possession or object identity."""
import numpy as np

def evaluate(palm,partner,box,peak,finished,reentries):
 unknown=box is None or peak is None
 drop=None if peak is None else float(peak-palm[2]);distance=None if box is None else float(np.linalg.norm(np.asarray(palm)[:2]-np.asarray(box)[:2]));separation=float(np.linalg.norm(np.asarray(palm)-partner))
 available=not unknown and finished and reentries<2 and drop>=.04 and distance>.20 and separation>.25
 return dict(available=bool(available),domain='unknown' if unknown else 'available' if available else 'unavailable',drop_since_retreat_m=drop,box_horizontal_distance_m=distance,partner_distance_m=separation,reentries=reentries,maximum_reentries=2,identity='single-hand work-area reentry; ball identity and possession unknown',prediction='restore checked compact distal approach during a newly measured entry' if available else 'retain existing preshape state')
