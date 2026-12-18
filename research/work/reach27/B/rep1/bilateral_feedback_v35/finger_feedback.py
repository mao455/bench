"""Unloading from observed kinematic blockage; no online contact or table truth."""
class FingerFeedback:
    def __init__(self):self.history=[];self.floor=None
    def update(self,tick,palm_z,lowest_z,command_palm_z,finger_error):
        if self.history and tick!=self.history[-1][0]+1:self.history=[]
        self.history.append((tick,palm_z,lowest_z));self.history=self.history[-6:]
        palm_drop=None if len(self.history)<6 else self.history[0][1]-palm_z
        tip_span=None if len(self.history)<6 else max(r[2] for r in self.history)-min(r[2] for r in self.history)
        trigger=self.floor is None and len(self.history)==6 and palm_drop>=.005 and tip_span<=.002 and finger_error>.12 and command_palm_z<palm_z-.001
        if trigger:self.floor=palm_z+.010
        active=self.floor is not None
        if active and palm_z>self.floor+.020 and command_palm_z>self.floor+.030:self.floor=None;active=False;self.history=[]
        goal=command_palm_z if not active else max(command_palm_z,self.floor)
        return dict(active=active,triggered=bool(trigger),palm_drop5_m=palm_drop,lowest_link_span5_m=tip_span,finger_tracking_error_rad=float(finger_error),minimum_palm_reference_m=self.floor,goal_z_m=float(goal),contact_certified=False)
