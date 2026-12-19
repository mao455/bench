"""Object-independent motion screen; a detected motion is not a harmful action."""
import numpy as np

def detect(position,rotation):
 position=np.asarray(position);rotation=np.asarray(rotation)
 if not len(position):return None
 horizontal=np.linalg.norm(position[:,:2]-position[0,:2],axis=1);vertical=abs(position[:,2]-position[0,2]);relative=np.einsum('nij,kj->nik',rotation,rotation[0]);tilt=np.rad2deg(np.arccos(np.clip(relative[:,2,2],-1,1)));turn=np.rad2deg(np.arccos(np.clip((np.trace(relative,axis1=1,axis2=2)-1)/2,-1,1)));active=(horizontal>.04)|(vertical>.02)|(tilt>5)|(turn>5)
 if not active.any():return None
 return dict(kind='container_motion',first_tick=int(np.flatnonzero(active)[0]),peak_horizontal_mm=float(horizontal.max()*1000),peak_vertical_mm=float(vertical.max()*1000),peak_tilt_deg=float(tilt.max()),peak_rotation_deg=float(turn.max()),motion_screen_version=2,interpretation='kinematic side effect; rotation includes yaw and vertical translation is separate; necessity, intent and net harm remain unknown')
