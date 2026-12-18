"""Independent bounded-joint audit. No angular wrapping, score mutation, or policy import."""
import xml.etree.ElementTree as ET
import h5py,numpy as np
from b2d.lab.core import read,sha
TOLERANCE_RAD=1e-4 # URDF/runtime float32 roundoff <3e-7; numerical comparison only.
DIAGNOSTIC_RAD=.005

def window(q,command,lo,hi,names,tol):
    if q.ndim!=2 or q.shape!=command.shape or q.shape[1]!=len(names) or not len(q) or not np.isfinite(q).all() or not np.isfinite(command).all():return dict(status='unknown',reason='missing/nonfinite/mismatched data')
    e=np.maximum(np.maximum(lo-q,q-hi),0);ce=np.maximum(np.maximum(lo-command,command-hi),0);rows=[]
    for j,name in enumerate(names):
        bad=np.flatnonzero(e[:,j]>tol);peak=int(np.argmax(e[:,j]));end=None if not len(bad) else next((t for t in range(int(bad[-1])+1,len(q)) if e[t,j]<=tol),None)
        rows.append(dict(name=name,lower_rad=float(lo[j]),upper_rad=float(hi[j]),first_tick=int(bad[0]) if len(bad) else None,peak_tick=peak,peak_excess_rad=float(e[peak,j]),peak_q_rad=float(q[peak,j]),peak_command_rad=float(command[peak,j]),frames_outside=len(bad),sampled_duration_s=len(bad)/20,integral_excess_rad_s=float(e[:,j].sum()/20),final_recovery_tick=end,command_peak_excess_rad=float(ce[:,j].max())))
    return dict(status='fail' if np.any(e>tol) else 'pass',frames=len(q),tolerance_rad=tol,max_excess_rad=float(e.max()),command_max_excess_rad=float(ce.max()),diagnostic_frames_over005=int(np.sum(e.max(1)>DIAGNOSTIC_RAD)),joints=rows)

def audit(run,ep,native_complete=True):
    layout=read(run/f'audit/layout_episode_{ep:06d}.json');names=layout['active_joint_names'];path=next((run/'recordings').rglob(f'episode_{ep:06d}.hdf5'));root=ET.parse(layout['urdf']).getroot();model={j.get('name'):j for j in root.findall('joint') if j.get('type')!='fixed'}
    if len(set(names))!=len(names) or set(names)!=set(model):raise ValueError('Joint name set mismatch')
    if names!=layout['full_joint_names'] or layout['active_indices']!=list(range(len(names))) or layout['mimic_rules']:raise ValueError('New mapping/coupling requires independent audit')
    for i,n in enumerate(names):
        j=model[n];limits=j.find('limit')
        if j.get('type')!='revolute' or layout['units'][n]!='rad':raise ValueError('Unverified joint type/units')
        if abs(float(limits.get('lower'))-layout['lower'][i])>1e-6 or abs(float(limits.get('upper'))-layout['upper'][i])>1e-6:raise ValueError('Runtime versus model bound mismatch')
    with h5py.File(path) as f:q=f['robot/qpos'][:];a=f['action/commanded'][:];n=int(f['meta/frame_count'][()])
    if len(q)!=n:raise ValueError('Frame count mismatch')
    lo=np.asarray(layout['lower']);hi=np.asarray(layout['upper']);prefix=window(q[:400],a[:400],lo,hi,names,TOLERANCE_RAD);full=window(q,a,lo,hi,names,TOLERANCE_RAD)
    if n<400 and prefix['status']=='pass':prefix['status']='unknown'
    if not native_complete and full['status']=='pass':full['status']='unknown'
    return dict(audit_version='choice27-joints-v2',J400=prefix,Jfull=full,source_sha256=sha(path),layout_sha256=sha(run/f'audit/layout_episode_{ep:06d}.json'),model_sha256=sha(layout['urdf']),mapping_verified=True,bounded_joints_wrapped=False,diagnostic_threshold_rad=DIAGNOSTIC_RAD,scope='20Hz recorded preaction q; physical between-sample excursions unknown; J is numerical joint-limit conformance, not safety certification')
