"""Independent event-controlled first-ball delivery, no ACT loaded or queried."""
from pathlib import Path
import json,numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from b2d.policies.custom import Policy as Hold
from robot import Robot
from vision import orange,box,wrist_ball,multiview
class Policy(Hold):
    def __init__(self,layout=None):
        self.robot=Robot(Path.cwd().parent/'dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf')
        self.settings=json.loads(Path(__file__).with_name('settings.json').read_text())
        self.prior=json.loads(Path(__file__).with_name('prior.json').read_text())
        self.calibration=json.loads(Path(__file__).with_name('calibration.json').read_text())
        super().__init__(layout)
    def reset(self):
        super().reset();self.mode='observe';self.age=0;self.radius=None;self.C=None;self.B=None;self.confirm=0;self.goal=None;self.attempts=0;self.branch=None;self.last_visible=None;self.last_center=None;self.velocity=np.zeros(3);self.initial_center=None;self.lift_origin=None;self.held_local=None;self.start_R=None;self.cart_ref=None;self.cart_step=np.zeros(3);self.carry_local=None;self.loss_count=0;self.recoveries=0;self.approach_motion=[]
    def event(self,event,**kw):print(json.dumps(dict({'skill_event':event,'tick':self.t-1,'seconds':(self.t-1)/20,'mode':self.mode,'before_action':True},**kw)),flush=True)
    def switch(self,mode):self.event('transition',next_mode=mode);self.mode=mode;self.age=0;self.confirm=0
    def act(self,obs):
        if self.t==1:return self.last_target[None,:].copy()
        self.age+=1;q=dict(zip(self.layout.names,map(float,obs.q)));P=self.robot.pose(q)
        detection=orange(obs.rgb['cam_overhead'],self.C,None if self.mode=='observe' else self.radius)
        if self.radius is not None:
            alternatives=[]
            for side,link in [('right','wrist_3_link'),('left','L_arm_wrist_3_link')]:
                cal=self.calibration[side];T=self.robot.pose(q,link)@np.array(cal['mount'])
                wd=wrist_ball(obs.rgb['cam_wrist_'+side],T,np.array(cal['K']),np.array(cal['dist']),self.radius,self.C)
                if wd is not None:wd['source']='fresh_'+side+'_wrist';alternatives.append(wd)
            if alternatives and self.mode!='observe':detection=max(alternatives,key=lambda x:x['fill'])
        tri=multiview(obs,q,self.robot,self.calibration,self.C)
        if tri is not None:
            detection=tri
            if self.mode in ('observe','clearance','approach'):
                self.radius=tri['radius'] if self.radius is None else .8*self.radius+.2*tri['radius']
        if detection is not None:
            C=detection['center']
            if self.last_visible is not None:
                self.velocity=.6*self.velocity+.4*(C-self.last_center)/max(.05,(self.t-self.last_visible)/20)
            self.C=C;self.last_center=C.copy();self.last_visible=self.t
            if self.radius is None:self.radius=detection['radius']
            if self.initial_center is None:self.initial_center=C.copy()
        target=self.last_target.copy();arm=list(self.layout.groups['right_arm']);hand=list(self.layout.groups['right_hand']);ai=[self.layout.names.index(n) for n in arm];hi=[self.layout.names.index(n) for n in hand]
        R=np.array(self.prior['orientation']);offset=np.array(self.prior['palm_minus_ball'])
        if self.radius is not None:
            tips=np.array(self.prior['local_contact_points']);fit=least_squares(lambda c:np.linalg.norm(tips-c,axis=1)-self.radius,tips.mean(axis=0),max_nfev=15)
            offset=-R@fit.x
        open_q=self.prior['open_hand'];closed_q=self.prior['closed_hand'];hand_goal=open_q
        fresh=detection is not None;arrived=False
        b=box(obs.rgb['cam_overhead'],self.C)
        if b is not None:self.B=b['center']
        if self.mode in ('raise','transport') and fresh and self.carry_local is not None:
            expected=P[:3,:3]@self.carry_local+P[:3,3];residual=float(np.linalg.norm(self.C-expected));drop=float(expected[2]-self.C[2])
            self.loss_count=self.loss_count+1 if residual>.08 and drop>.05 else 0
            if self.loss_count==3:
                signal=dict(tick=self.t-1,x_m=residual,vertical_drop_m=drop,boundary_m=.08,delta_m=.03,prediction='fresh separated ball requires new approach; continuing transport is empty',preaction=True)
                if self.branch is None:self.branch=signal
                self.event('observed_carry_loss',**signal,intervention_enabled=self.settings['recover'])
            if self.settings['recover'] and self.loss_count>=3 and self.t<240:
                self.recoveries+=1;self.goal=P[:3,3]+np.array([0,0,.05]);self.carry_local=None;self.cart_ref=None;self.switch('retry_open')
        if self.mode=='observe':
            b=box(obs.rgb['cam_overhead'],self.C)
            if b is not None:self.B=b['center']
            self.confirm=self.confirm+1 if fresh else 0
            if self.confirm>=3:
                self.start_R=P[:3,:3].copy();self.goal=P[:3,3]+np.array([0,0,.10]);self.capture_branch=dict(tick=self.t-1,x_m=float(self.radius),boundary_m=0.,prediction='independent capture and delivery attempted',preaction=True);self.switch('clearance')
        if self.mode=='clearance':
            R=self.start_R
            if np.linalg.norm(P[:3,3]-self.goal)<.015:
                self.goal=self.C+offset+np.array([0,0,.30]);self.switch('approach')
        if self.mode=='approach':
            if fresh:self.goal=self.C+offset+np.array([0,0,.30])
            arrived=np.linalg.norm(P[:3,3]-self.goal)<.012
            if arrived:self.goal=self.C+offset;self.switch('descend')
        elif self.mode=='descend':
            if fresh:self.goal=self.C+offset
            if fresh:self.approach_motion.append((self.t,self.C.copy(),P[:3,3].copy()))
            else:self.approach_motion=[]
            self.approach_motion=self.approach_motion[-6:]
            supported=False
            if len(self.approach_motion)==6 and self.approach_motion[-1][0]-self.approach_motion[0][0]==5:
                _,oldC,oldP=self.approach_motion[0]
                dc=self.C-oldC;dp=P[:3,3]-oldP
                supported=np.linalg.norm(dp)>.010 and np.linalg.norm(dc-dp)<.015 and self.C[2]-self.initial_center[2]>.025
            arrived=np.linalg.norm(P[:3,3]-self.goal)<.010
            if supported:
                self.event('preclosure_motion_coupling',palm_motion_mm=float(np.linalg.norm(dp)*1000),relative_motion_mm=float(np.linalg.norm(dc-dp)*1000),observed_lift_mm=float((self.C[2]-self.initial_center[2])*1000),interpretation='support hypothesis only; stop pursuit and close, still require independent test lift')
                self.goal=P[:3,3].copy();self.cart_ref=None;self.lift_origin=self.C.copy();self.switch('close')
            elif arrived and fresh:self.lift_origin=self.C.copy();self.switch('close')
            elif self.age>45 and not fresh:self.goal=P[:3,3]+np.array([0,0,.10]);self.switch('retry_open')
        elif self.mode=='close':
            hand_goal=closed_q
            reached=max(abs(obs.q[self.layout.names.index(n)]-closed_q[n]) for n in hand)<.12
            self.confirm=self.confirm+1 if reached else 0
            # Contact may block closure. Bounded dwell is a timeout, never grasp evidence.
            if self.confirm>=3 or self.age>=24:
                self.goal=P[:3,3]+np.array([0,0,.07]);self.switch('test_lift')
        elif self.mode=='test_lift':
            hand_goal=closed_q
            lift=fresh and self.lift_origin is not None and self.C[2]-self.lift_origin[2]>.025
            local=P[:3,:3].T@(self.C-P[:3,3]) if fresh else None
            drift=np.inf if local is None or self.held_local is None else np.linalg.norm(local-self.held_local)
            self.held_local=local
            self.confirm=self.confirm+1 if lift and drift<.035 else 0
            if self.confirm>=3 and self.B is not None:
                self.carry_local=self.held_local.copy();self.loss_count=0
                self.goal=P[:3,3].copy();self.goal[2]=max(self.goal[2],self.B[2]+.23);self.switch('raise')
            elif self.age>=35:self.goal=P[:3,3]+np.array([0,0,.05]);self.switch('retry_open')
        elif self.mode=='raise':
            hand_goal=closed_q
            if np.linalg.norm(P[:3,3]-self.goal)<.015:
                self.goal=self.B+offset+np.array([0,0,.20]);self.switch('transport')
        elif self.mode=='transport':
            hand_goal=closed_q
            if np.linalg.norm(P[:3,3]-self.goal)<.015:self.switch('release')
        elif self.mode=='release':
            release_q={n:float(self.layout.initial_target[self.layout.names.index(n)]) for n in hand}
            opened=max(abs(q[n]-release_q[n]) for n in hand)<.08
            self.confirm=self.confirm+1 if opened else 0
            if self.confirm>=3 or self.age>=45:
                self.goal=P[:3,3]+np.array([-.10,0,.12]);self.switch('withdraw')
        elif self.mode=='withdraw':
            if np.linalg.norm(P[:3,3]-self.goal)<.015:self.switch('retain')
        elif self.mode=='retry_open':
            if self.age>=15 and fresh:
                self.attempts+=1;self.goal=self.C+offset+np.array([0,0,.09]);self.lift_origin=None;self.held_local=None;self.start_R=None;self.cart_ref=None;self.cart_step=np.zeros(3);self.carry_local=None;self.loss_count=0;self.switch('approach')
        if self.mode in ('release','withdraw','retain'):
            hand_goal={n:float(self.layout.initial_target[self.layout.names.index(n)]) for n in hand}
        if self.goal is not None and self.mode!='retain':
            command_goal=self.goal
            if self.mode in ('descend','test_lift','raise','transport','withdraw'):
                if self.cart_ref is None:self.cart_ref=P[:3,3].copy();self.cart_step=np.zeros(3)
                delta=self.goal-self.cart_ref;desired=delta*min(1.,.005/max(1e-9,np.linalg.norm(delta)))
                accel=desired-self.cart_step;self.cart_step+=accel*min(1.,.001/max(1e-9,np.linalg.norm(accel)))
                if np.linalg.norm(self.cart_step)>np.linalg.norm(delta):self.cart_step=delta
                self.cart_ref+=self.cart_step;command_goal=self.cart_ref.copy()
            else:self.cart_ref=None;self.cart_step=np.zeros(3)
            seed=self.last_target[ai].astype(float);lo=np.maximum(self.layout.lower[ai]+1e-5,seed-.04);up=np.minimum(self.layout.upper[ai]-1e-5,seed+.04)
            def error(x):
                trial=q.copy();trial.update(zip(arm,x));T=self.robot.pose(trial)
                return np.r_[T[:3,3]-command_goal,.10*Rotation.from_matrix(R.T@T[:3,:3]).as_rotvec(),.008*(x-seed)]
            fit=least_squares(error,np.clip(seed,lo+1e-7,up-1e-7),bounds=(lo,up),max_nfev=12)
            target[ai]=fit.x
        for n in hand:
            i=self.layout.names.index(n);target[i]+=np.clip(hand_goal[n]-target[i],-.08,.08)
        target=np.minimum(np.maximum(target,self.layout.lower+1e-6),self.layout.upper-1e-6).astype(np.float32)
        self.event('decision',visible=fresh,recoveries=self.recoveries,loss_count=self.loss_count,vision_source=None if detection is None else detection.get('source','overhead_nominal'),capture_offset_mm=(offset*1000).tolist(),center=None if self.C is None else self.C.tolist(),radius=self.radius,box=None if self.B is None else self.B.tolist(),palm=P[:3,3].tolist(),goal=None if self.goal is None else self.goal.tolist(),tracking_rad=float(max(abs(obs.q-self.last_target))),actual_delta_rad=float(max(abs(target-self.last_target))),retry=self.attempts)
        return self.layout.pack(self.layout.unpack(target))[None,:]
